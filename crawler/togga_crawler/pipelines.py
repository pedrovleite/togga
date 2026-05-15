import hashlib
import logging
import os
import unicodedata

import psycopg2
import psycopg2.extras
from unidecode import unidecode

logger = logging.getLogger(__name__)


# VARCHAR column sizes from db/schema.sql. Anything longer than these would
# fail the INSERT — DGSI HTML occasionally produces over-long values
# (multiple relator names concatenated, garbage labels) that we'd rather
# truncate with a warning than drop the whole acordao.
VARCHAR_LIMITS = {
    "tribunal": 10,
    "processo": 100,
    "relator": 200,
    "votacao": 200,
    "meio_processual": 200,
    "area_tematica": 100,
    "seccao": 100,
    "n_convencional": 100,
    "n_documento": 200,
    "doc_id": 64,
    "hash_conteudo": 64,
}


def _normalize_descritor(raw: str) -> str:
    """Normalize a descritor: unidecode, lowercase, strip whitespace."""
    return unidecode(raw).lower().strip()


class PostgresPipeline:
    """Pipeline that upserts acordaos and their descritores into PostgreSQL."""

    BATCH_SIZE = 50

    def __init__(self):
        self.conn = None
        self.cursor = None
        self._items_since_commit = 0

    def open_spider(self, spider):
        database_url = os.environ.get("DATABASE_URL")
        if not database_url:
            logger.warning(
                "DATABASE_URL not set. PostgresPipeline will skip all writes."
            )
            self.conn = None
            return

        self.conn = psycopg2.connect(database_url)
        self.conn.autocommit = False
        self.cursor = self.conn.cursor()
        logger.info("PostgresPipeline connected to database.")

    def close_spider(self, spider):
        if self.conn is None:
            return
        try:
            self.conn.commit()
        except Exception:
            logger.exception("Failed to commit final batch.")
            self.conn.rollback()
        finally:
            self.cursor.close()
            self.conn.close()
            logger.info("PostgresPipeline connection closed.")

    def process_item(self, item, spider):
        if self.conn is None:
            return item

        # Defensive cleanup: NFKC-normalize (folds NBSP into space etc.),
        # strip, and enforce VARCHAR limits. Without this we lose rows to
        # encoding artifacts ("TRC/1516/98 " with NBSP suffix) and to
        # over-long values that don't fit the column width.
        for field, limit in VARCHAR_LIMITS.items():
            val = item.get(field)
            if isinstance(val, str):
                cleaned = unicodedata.normalize("NFKC", val).strip()
                if len(cleaned) > limit:
                    logger.warning(
                        "%s.%s exceeds %d chars (got %d) for %s/%s — truncating.",
                        spider.name, field, limit, len(cleaned),
                        item.get("tribunal"), item.get("processo"),
                    )
                    cleaned = cleaned[:limit]
                item[field] = cleaned or None

        # SAVEPOINT por item: um item mau (ex.: descritor estranho que
        # estoure alguma constraint futura) só faz rollback ao próprio
        # item; o resto do batch continua válido. Antes deste fix, o
        # `conn.rollback()` no except matava até 49 acórdãos válidos.
        try:
            self.cursor.execute("SAVEPOINT item_save")
            self._upsert_acordao(item)
            self._upsert_descritores(item)
            self.cursor.execute("RELEASE SAVEPOINT item_save")
            self._items_since_commit += 1

            if self._items_since_commit >= self.BATCH_SIZE:
                self.conn.commit()
                self._items_since_commit = 0
                logger.debug("Committed batch of %d items.", self.BATCH_SIZE)

        except Exception as e:
            # Include exception type+message inline so a single grep line
            # in the cron mail tells us why an item failed (overnight log
            # filter ate the full traceback). Full stack still goes to
            # the per-day log file via tee.
            logger.exception(
                "Failed to process item %s/%s — %s: %s",
                item.get("tribunal"),
                item.get("processo"),
                type(e).__name__,
                str(e)[:200].replace("\n", " "),
            )
            try:
                # ROLLBACK TO SAVEPOINT desfaz o trabalho do item mas
                # mantém o savepoint estabelecido (PG docs). Fazer
                # RELEASE a seguir evita acumular savepoints com o
                # mesmo nome dentro do batch (cada novo SAVEPOINT
                # criaria um shadow do anterior até ao commit).
                self.cursor.execute("ROLLBACK TO SAVEPOINT item_save")
                self.cursor.execute("RELEASE SAVEPOINT item_save")
            except Exception:
                # Savepoint indisponível (ex.: erro antes do SAVEPOINT
                # passar). Cair para rollback completo para recuperar a
                # ligação — perdemos o batch, mas pelo menos a conexão
                # fica utilizável para os próximos itens.
                self.conn.rollback()
                self._items_since_commit = 0

        return item

    def _upsert_acordao(self, item):
        """Insert or update an acordao. Only updates if the content hash differs."""
        # DGSI publica a mesma URL com múltiplos identificadores de processo
        # (ex.: "1384/03 – 1ª" e "1384/03 – 2ª" referenciam a mesma página).
        # A constraint UNIQUE(url_original) faria a INSERT falhar e fazia
        # rollback do batch inteiro (49 itens). Pre-check evita o conflito.
        self.cursor.execute(
            """
            SELECT 1 FROM acordaos
            WHERE url_original = %s
              AND (tribunal, processo) != (%s, %s)
            LIMIT 1
            """,
            (item.get("url_original"), item.get("tribunal"), item.get("processo")),
        )
        if self.cursor.fetchone():
            logger.info(
                "%s/%s: skipping — url_original já associada a outro processo",
                item.get("tribunal"), item.get("processo"),
            )
            return

        # Compute the "DGSI didn't publish texto_integral" flag based on
        # what the parser produced for this fetch. Story 11.9.
        texto = item.get("texto_integral") or ""
        sumario = item.get("sumario") or ""
        decisao = item.get("decisao_resumo") or ""
        unavailable = (
            len(texto) < 200
            and (len(sumario) >= 50 or len(decisao) >= 50)
        )
        params = dict(item)
        params["texto_integral_unavailable"] = unavailable
        # Default 'dgsi' permite que spiders DGSI legacy não precisem
        # de declarar source; novos spiders (ex.: tc_official) passam
        # explicitamente via item ou via SOURCE_OVERRIDE no spider.
        params.setdefault("source", "dgsi")

        self.cursor.execute(
            """
            INSERT INTO acordaos (
                tribunal, processo, data_sessao, relator, votacao,
                meio_processual, decisao_resumo, area_tematica, seccao,
                n_convencional, n_documento, privacidade, sumario,
                texto_integral, url_original, doc_id, hash_conteudo,
                legislacao_nacional, jurisprudencia_nacional,
                legislacao_comunitaria, texto_integral_unavailable,
                source
            ) VALUES (
                %(tribunal)s, %(processo)s, %(data_sessao)s, %(relator)s,
                %(votacao)s, %(meio_processual)s, %(decisao_resumo)s,
                %(area_tematica)s, %(seccao)s, %(n_convencional)s,
                %(n_documento)s, %(privacidade)s, %(sumario)s,
                %(texto_integral)s, %(url_original)s, %(doc_id)s,
                %(hash_conteudo)s, %(legislacao_nacional)s,
                %(jurisprudencia_nacional)s, %(legislacao_comunitaria)s,
                %(texto_integral_unavailable)s, %(source)s
            )
            ON CONFLICT (tribunal, processo)
            DO UPDATE SET
                data_sessao = EXCLUDED.data_sessao,
                relator = EXCLUDED.relator,
                votacao = EXCLUDED.votacao,
                meio_processual = EXCLUDED.meio_processual,
                decisao_resumo = EXCLUDED.decisao_resumo,
                area_tematica = EXCLUDED.area_tematica,
                seccao = EXCLUDED.seccao,
                n_convencional = EXCLUDED.n_convencional,
                n_documento = EXCLUDED.n_documento,
                privacidade = EXCLUDED.privacidade,
                sumario = EXCLUDED.sumario,
                texto_integral = EXCLUDED.texto_integral,
                url_original = EXCLUDED.url_original,
                doc_id = EXCLUDED.doc_id,
                hash_conteudo = EXCLUDED.hash_conteudo,
                legislacao_nacional = EXCLUDED.legislacao_nacional,
                jurisprudencia_nacional = EXCLUDED.jurisprudencia_nacional,
                legislacao_comunitaria = EXCLUDED.legislacao_comunitaria,
                texto_integral_unavailable = EXCLUDED.texto_integral_unavailable,
                source = EXCLUDED.source,
                atualizado_em = NOW()
            WHERE acordaos.hash_conteudo IS DISTINCT FROM EXCLUDED.hash_conteudo
            """,
            params,
        )

    # Sentinela: se um descritor exceder este tamanho, o mais provável é
    # que o parser não conseguiu separar os descritores (HTML do tribunal
    # X usa separador diferente) e devolveu um blob com múltiplos
    # descritores concatenados. Truncamos para gravar na BD (que agora é
    # TEXT, sem limite duro) mas logamos um warning para diagnosticar.
    DESCRITOR_LEN_WARN = 500

    def _upsert_descritores(self, item):
        """Insert descritores and link them to the acordao."""
        descritores = item.get("descritores") or []
        if not descritores:
            return

        tribunal = item["tribunal"]
        processo = item["processo"]

        # Get the acordao ID
        self.cursor.execute(
            "SELECT id FROM acordaos WHERE tribunal = %s AND processo = %s",
            (tribunal, processo),
        )
        row = self.cursor.fetchone()
        if not row:
            logger.warning(
                "Could not find acordao %s/%s for descritor linking.",
                tribunal,
                processo,
            )
            return
        acordao_id = row[0]

        # Remove old links for this acordao
        self.cursor.execute(
            "DELETE FROM acordao_descritores WHERE acordao_id = %s",
            (acordao_id,),
        )

        for entry in descritores:
            # Aceita (raw, normalized) — formato actual do parser — ou
            # string (compat retro caso algum spider novo entregue
            # strings cruas). Em ambos os casos o pipeline normaliza.
            if isinstance(entry, tuple):
                descritor_raw, normalized = entry
                descritor_raw = (descritor_raw or "").strip()
                if not normalized:
                    normalized = _normalize_descritor(descritor_raw)
            else:
                descritor_raw = (entry or "").strip()
                normalized = _normalize_descritor(descritor_raw)

            if not normalized:
                continue

            if len(descritor_raw) > self.DESCRITOR_LEN_WARN:
                logger.warning(
                    "%s/%s: descritor com %d chars (>%d) — possível"
                    " falha de separador no parser. Primeiros 100: %r",
                    tribunal, processo, len(descritor_raw),
                    self.DESCRITOR_LEN_WARN, descritor_raw[:100],
                )

            # Upsert the descritor
            self.cursor.execute(
                """
                INSERT INTO descritores (nome, nome_normalizado)
                VALUES (%s, %s)
                ON CONFLICT (nome_normalizado) DO NOTHING
                RETURNING id
                """,
                (descritor_raw, normalized),
            )
            result = self.cursor.fetchone()
            if result:
                descritor_id = result[0]
            else:
                self.cursor.execute(
                    "SELECT id FROM descritores WHERE nome_normalizado = %s",
                    (normalized,),
                )
                descritor_id = self.cursor.fetchone()[0]

            # Link acordao <-> descritor
            self.cursor.execute(
                """
                INSERT INTO acordao_descritores (acordao_id, descritor_id)
                VALUES (%s, %s)
                ON CONFLICT DO NOTHING
                """,
                (acordao_id, descritor_id),
            )

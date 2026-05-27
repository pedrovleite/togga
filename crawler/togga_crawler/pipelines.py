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
    "area_tematica": 500,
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
        # PRD backfill US-5.1: contadores de outcome por run. Persistidos
        # em crawl_run_stats no close_spider para a dashboard distinguir
        # trabalho útil (inserts_new + updates_changed) de desperdício
        # (updates_noop).
        self._counters = {
            "inserts_new": 0,
            "updates_changed": 0,
            "updates_noop": 0,
            "skipped_url_collision": 0,
        }
        import datetime as _dt
        self._started_at = _dt.datetime.utcnow()
        # Story 4.5: env activada pelo monthly-full-rescan.sh para que o
        # pipeline marque `acordaos.last_changed_in_rescan = NOW()` em
        # qualquer outcome=updates_changed. Permite auditar edições
        # retroactivas que o delta-only iria ignorar.
        self._monthly_rescan = os.environ.get("MONTHLY_RESCAN", "0") == "1"
        # PRD multi-acórdão FR-C1: feature flag para escolher chave de
        # ON CONFLICT. v1 = (tribunal, processo) [legacy, colapsa
        # multi-acórdão]. v2 = (tribunal, source, url_original) [new,
        # cada URL = row próprio].
        self._conflict_key = os.environ.get("PIPELINE_CONFLICT_KEY", "v1")
        if self._conflict_key not in ("v1", "v2"):
            logger.warning(
                "PIPELINE_CONFLICT_KEY=%s não reconhecido — fallback a v1",
                self._conflict_key,
            )
            self._conflict_key = "v1"
        logger.info(
            "PostgresPipeline using conflict_key=%s", self._conflict_key,
        )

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

        # PRD backfill US-5.1: persistir stats da run em crawl_run_stats.
        # Exposto ao Scrapy stats também para aparecer no log final.
        try:
            tribunal = getattr(spider, "tribunal", None) or spider.name.upper()
            finish_reason = getattr(spider, "_finish_reason_override", None)
            if finish_reason is None:
                # Scrapy não dá acesso fácil; usar a stats collector.
                try:
                    finish_reason = (
                        spider.crawler.stats.get_value("finish_reason")
                    )
                except Exception:
                    finish_reason = None

            # Reabrir conn se já fechada por shutdown — best effort.
            if self.conn.closed:
                self.conn = psycopg2.connect(os.environ["DATABASE_URL"])
                self.cursor = self.conn.cursor()
            self.cursor.execute(
                """
                INSERT INTO crawl_run_stats (
                    tribunal, spider, started_at, inserts_new,
                    updates_changed, updates_noop,
                    skipped_url_collision, finish_reason
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    tribunal,
                    spider.name,
                    self._started_at,
                    self._counters["inserts_new"],
                    self._counters["updates_changed"],
                    self._counters["updates_noop"],
                    self._counters["skipped_url_collision"],
                    str(finish_reason) if finish_reason else None,
                ),
            )
            self.conn.commit()

            stats = getattr(spider.crawler, "stats", None)
            if stats:
                for k, v in self._counters.items():
                    stats.set_value(f"togga/{k}", v)
            logger.info(
                "%s run stats: new=%d changed=%d noop=%d skip=%d",
                tribunal,
                self._counters["inserts_new"],
                self._counters["updates_changed"],
                self._counters["updates_noop"],
                self._counters["skipped_url_collision"],
            )

            # Refresh MVs de stats no fim de cada run (event-driven).
            # Migration 022. REFRESH CONCURRENTLY não bloqueia leituras;
            # se outro spider já está a fazer refresh em paralelo, o PG
            # serializa automaticamente. Cada MV em try separado — uma
            # falha não bloqueia as outras nem o close_spider.
            for mv in (
                "mv_stats_totals",
                "mv_stats_por_tribunal",
                "mv_stats_por_ano",
            ):
                try:
                    self.cursor.execute(
                        f"REFRESH MATERIALIZED VIEW CONCURRENTLY {mv}"
                    )
                    self.conn.commit()
                except Exception:
                    logger.warning("Failed to refresh %s", mv, exc_info=True)
                    try:
                        self.conn.rollback()
                    except Exception:
                        pass
        except Exception:
            logger.exception("Failed to persist crawl_run_stats.")
            try:
                self.conn.rollback()
            except Exception:
                pass
        finally:
            try:
                self.cursor.close()
                self.conn.close()
            except Exception:
                pass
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
            # Story 3.4: passa crawl_mode para o upsert decidir se
            # regista ingestion_lag. Default 'backfill' = não regista.
            crawl_mode = getattr(spider, "crawl_mode", "backfill")
            outcome, acordao_id = self._upsert_acordao(item, crawl_mode=crawl_mode)
            self._upsert_descritores(item, acordao_id=acordao_id)
            self.cursor.execute("RELEASE SAVEPOINT item_save")
            # outcome ∈ {"inserts_new","updates_changed","updates_noop",
            # "skipped_url_collision"}. Tudo o que o pipeline contabiliza
            # vai para a tabela crawl_run_stats (Fase 4 do PRD).
            if outcome in self._counters:
                self._counters[outcome] += 1
            # Story 4.2: expor count de inserts_new no spider para o
            # `_persist_cursor` decidir o `full_pass` na altura certa
            # (antes da pipeline persistir crawl_run_stats).
            if outcome == "inserts_new":
                spider._run_inserts_count = getattr(spider, "_run_inserts_count", 0) + 1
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

    def _upsert_acordao(self, item, crawl_mode="backfill"):
        """Insert or update an acordao. Only updates if the content hash differs.

        Returns: one of "inserts_new", "updates_changed", "updates_noop",
        or "skipped_url_collision" — usado pelo process_item para contar
        outcomes na tabela crawl_run_stats (Fase 4 do PRD).
        """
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
            return "skipped_url_collision", None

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
        # Default 'exact' para items que não declaram precisão (todos os
        # DGSI parsers e a maioria do tc_official). `year_only` é só
        # usado quando o parser não encontra date signature no texto.
        params.setdefault("data_sessao_precisao", "exact")
        # Story 3.4: ingestion_lag só em delta mode (backfill apanha
        # acórdãos antigos, lag artificial contamina p95). Calculado em
        # Python para evitar branch SQL.
        if crawl_mode == "delta" and params.get("data_sessao"):
            try:
                from datetime import datetime as _dt, timezone as _tz
                if isinstance(params["data_sessao"], str):
                    pub = _dt.fromisoformat(params["data_sessao"])
                else:
                    pub = _dt.combine(
                        params["data_sessao"], _dt.min.time()
                    )
                if pub.tzinfo is None:
                    pub = pub.replace(tzinfo=_tz.utc)
                lag = int((_dt.now(_tz.utc) - pub).total_seconds())
                params["ingestion_lag_seconds"] = max(lag, 0)
            except (ValueError, TypeError):
                params["ingestion_lag_seconds"] = None
        else:
            params["ingestion_lag_seconds"] = None

        # FR-C1: chave do ON CONFLICT switchável via env var.
        if self._conflict_key == "v2":
            on_conflict_cols = "(tribunal, source, url_original)"
        else:
            on_conflict_cols = "(tribunal, processo)"
        self.cursor.execute(
            f"""
            INSERT INTO acordaos (
                tribunal, processo, data_sessao, data_sessao_precisao,
                relator, votacao,
                meio_processual, decisao_resumo, area_tematica, seccao,
                n_convencional, n_documento, privacidade, sumario,
                texto_integral, url_original, doc_id, hash_conteudo,
                legislacao_nacional, jurisprudencia_nacional,
                legislacao_comunitaria, texto_integral_unavailable,
                source, ingestion_lag_seconds
            ) VALUES (
                %(tribunal)s, %(processo)s, %(data_sessao)s,
                COALESCE(%(data_sessao_precisao)s, 'exact'), %(relator)s,
                %(votacao)s, %(meio_processual)s, %(decisao_resumo)s,
                %(area_tematica)s, %(seccao)s, %(n_convencional)s,
                %(n_documento)s, %(privacidade)s, %(sumario)s,
                %(texto_integral)s, %(url_original)s, %(doc_id)s,
                %(hash_conteudo)s, %(legislacao_nacional)s,
                %(jurisprudencia_nacional)s, %(legislacao_comunitaria)s,
                %(texto_integral_unavailable)s, %(source)s,
                %(ingestion_lag_seconds)s
            )
            ON CONFLICT {on_conflict_cols}
            DO UPDATE SET
                -- TEXT fields: prefer longer (anti-degrade). DGSI republica
                -- o mesmo processo com vários doc_ids; alguns sao snippets
                -- ou previews, outros têm texto completo. Sample manual
                -- (2026-05-19) mostrou ~50%% de cases LOSS quando overwrite
                -- cego — i.e. texto de 41k chars substituído por 7k.
                texto_integral = CASE
                    WHEN COALESCE(LENGTH(EXCLUDED.texto_integral), 0)
                       >= COALESCE(LENGTH(acordaos.texto_integral), 0)
                    THEN EXCLUDED.texto_integral
                    ELSE acordaos.texto_integral
                END,
                sumario = CASE
                    WHEN COALESCE(LENGTH(EXCLUDED.sumario), 0)
                       >= COALESCE(LENGTH(acordaos.sumario), 0)
                    THEN EXCLUDED.sumario
                    ELSE acordaos.sumario
                END,
                legislacao_nacional = CASE
                    WHEN COALESCE(LENGTH(EXCLUDED.legislacao_nacional), 0)
                       >= COALESCE(LENGTH(acordaos.legislacao_nacional), 0)
                    THEN EXCLUDED.legislacao_nacional
                    ELSE acordaos.legislacao_nacional
                END,
                jurisprudencia_nacional = CASE
                    WHEN COALESCE(LENGTH(EXCLUDED.jurisprudencia_nacional), 0)
                       >= COALESCE(LENGTH(acordaos.jurisprudencia_nacional), 0)
                    THEN EXCLUDED.jurisprudencia_nacional
                    ELSE acordaos.jurisprudencia_nacional
                END,
                legislacao_comunitaria = CASE
                    WHEN COALESCE(LENGTH(EXCLUDED.legislacao_comunitaria), 0)
                       >= COALESCE(LENGTH(acordaos.legislacao_comunitaria), 0)
                    THEN EXCLUDED.legislacao_comunitaria
                    ELSE acordaos.legislacao_comunitaria
                END,
                decisao_resumo = CASE
                    WHEN COALESCE(LENGTH(EXCLUDED.decisao_resumo), 0)
                       >= COALESCE(LENGTH(acordaos.decisao_resumo), 0)
                    THEN EXCLUDED.decisao_resumo
                    ELSE acordaos.decisao_resumo
                END,
                -- SCALAR metadata: prefer existing non-empty (audit-safe).
                -- Os primeiros crawls passaram por parsing normal; re-crawls
                -- vindos do audit podem trazer valores divergentes (vimos
                -- data_sessao mudar em 12/15 amostras). Conservador: keep old.
                data_sessao = COALESCE(acordaos.data_sessao, EXCLUDED.data_sessao),
                relator = COALESCE(
                    NULLIF(acordaos.relator, ''), EXCLUDED.relator
                ),
                votacao = COALESCE(
                    NULLIF(acordaos.votacao, ''), EXCLUDED.votacao
                ),
                meio_processual = COALESCE(
                    NULLIF(acordaos.meio_processual, ''),
                    EXCLUDED.meio_processual
                ),
                area_tematica = COALESCE(
                    NULLIF(acordaos.area_tematica, ''), EXCLUDED.area_tematica
                ),
                seccao = COALESCE(
                    NULLIF(acordaos.seccao, ''), EXCLUDED.seccao
                ),
                n_convencional = COALESCE(
                    NULLIF(acordaos.n_convencional, ''),
                    EXCLUDED.n_convencional
                ),
                n_documento = COALESCE(
                    NULLIF(acordaos.n_documento, ''), EXCLUDED.n_documento
                ),
                privacidade = COALESCE(
                    NULLIF(acordaos.privacidade, ''), EXCLUDED.privacidade
                ),
                -- data_sessao_precisao: 'exact' wins sempre.
                data_sessao_precisao = CASE
                    WHEN acordaos.data_sessao_precisao = 'exact' THEN 'exact'
                    WHEN EXCLUDED.data_sessao_precisao = 'exact' THEN 'exact'
                    ELSE COALESCE(
                        acordaos.data_sessao_precisao,
                        EXCLUDED.data_sessao_precisao, 'exact'
                    )
                END,
                -- TRACKING: aponta sempre para o último fetch
                url_original = EXCLUDED.url_original,
                doc_id = EXCLUDED.doc_id,
                hash_conteudo = EXCLUDED.hash_conteudo,
                texto_integral_unavailable = EXCLUDED.texto_integral_unavailable,
                source = EXCLUDED.source,
                atualizado_em = NOW()
            WHERE acordaos.hash_conteudo IS DISTINCT FROM EXCLUDED.hash_conteudo
            RETURNING id, (xmax = 0) AS inserted
            """,
            params,
        )
        # PG truque: RETURNING devolve linha quando há INSERT ou quando o
        # UPDATE passa o WHERE filter. Em INSERT, xmax = 0; em UPDATE,
        # xmax > 0. Quando o WHERE filter recusa (hash igual), nenhuma
        # linha é devolvida — é o caso updates_noop.
        row = self.cursor.fetchone()
        if row is None:
            return "updates_noop", None
        acordao_id = row[0]
        outcome = "inserts_new" if row[1] else "updates_changed"
        # Story 4.5: flagar updates_changed durante a rescan mensal para
        # auditoria de edições retroactivas. Query barata (PK lookup);
        # só corre quando ambas as condições activas.
        # Multi-acórdão fix (FR-C1 v2): UPDATE pelo `id` específico em
        # vez de (tribunal, processo) — v2 permite múltiplas rows por
        # processo, lookup ambíguo. id é exact.
        if outcome == "updates_changed" and self._monthly_rescan:
            self.cursor.execute(
                "UPDATE acordaos SET last_changed_in_rescan = NOW() "
                "WHERE id = %s",
                (acordao_id,),
            )
        return outcome, acordao_id

    # Sentinela: se um descritor exceder este tamanho, o mais provável é
    # que o parser não conseguiu separar os descritores (HTML do tribunal
    # X usa separador diferente) e devolveu um blob com múltiplos
    # descritores concatenados. Truncamos para gravar na BD (que agora é
    # TEXT, sem limite duro) mas logamos um warning para diagnosticar.
    DESCRITOR_LEN_WARN = 500

    def _upsert_descritores(self, item, acordao_id: int | None = None):
        """Insert descritores and link them to the acordao.

        Anti-degrade: só substitui o set existente se o NEW tiver ≥
        descritores que o OLD. Senão preserva o set actual.

        `acordao_id`: id retornado pelo INSERT/UPDATE em _upsert_acordao.
        Em v2 mode múltiplas rows partilham (tribunal, processo) — não
        podemos lookup por (tribunal, processo) que é ambíguo.
        None = updates_noop, sem trabalho para fazer.

        Razão: DGSI republica acordaos com vários doc_ids, alguns
        snippets sem descritores completos. Sample manual (2026-05-19)
        mostrou que ~50% dos re-crawls têm menos descritores que a
        versão original. Replace cego destrói metadata legítima.
        """
        descritores = item.get("descritores") or []
        if not descritores or acordao_id is None:
            return

        # Anti-degrade: skipa replace se NEW < OLD (preserva conteúdo).
        self.cursor.execute(
            "SELECT COUNT(*) FROM acordao_descritores WHERE acordao_id = %s",
            (acordao_id,),
        )
        existing_count = self.cursor.fetchone()[0]
        # Count válidos no NEW (normalized non-empty).
        new_count = 0
        for entry in descritores:
            if isinstance(entry, tuple):
                _, normalized = entry
            else:
                normalized = _normalize_descritor((entry or "").strip())
            if normalized:
                new_count += 1
        if new_count < existing_count and existing_count > 0:
            logger.debug(
                "%s/%s descritores: NEW=%d < OLD=%d — preservando set",
                item.get("tribunal"), item.get("processo"), new_count, existing_count,
            )
            return

        # Remove old links for this acordao
        self.cursor.execute(
            "DELETE FROM acordao_descritores WHERE acordao_id = %s",
            (acordao_id,),
        )

        # Anti-deadlock: ordenar descritores deterministicamente antes do
        # loop. Sem isto, 2 spiders paralelos com descritores partilhados
        # (e.g. "direito penal", "processo penal" em TC items) adquirem
        # locks PG em ordens opostas → DeadlockDetected. Sort por nome
        # normalizado garante todos os spiders adquirem locks na mesma
        # ordem. Observado 2026-05-23 overnight 05:00 — 7 deadlocks/min.
        def _norm_key(entry):
            if isinstance(entry, tuple):
                _, n = entry
                return n or _normalize_descritor((entry[0] or "").strip())
            return _normalize_descritor((entry or "").strip())
        descritores = sorted(descritores, key=_norm_key)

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
                    item.get("tribunal"), item.get("processo"), len(descritor_raw),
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

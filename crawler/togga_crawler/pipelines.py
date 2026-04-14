import hashlib
import logging
import os

import psycopg2
import psycopg2.extras
from unidecode import unidecode

logger = logging.getLogger(__name__)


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

        try:
            self._upsert_acordao(item)
            self._upsert_descritores(item)
            self._items_since_commit += 1

            if self._items_since_commit >= self.BATCH_SIZE:
                self.conn.commit()
                self._items_since_commit = 0
                logger.debug("Committed batch of %d items.", self.BATCH_SIZE)

        except Exception:
            logger.exception(
                "Failed to process item %s/%s",
                item.get("tribunal"),
                item.get("processo"),
            )
            self.conn.rollback()
            self._items_since_commit = 0

        return item

    def _upsert_acordao(self, item):
        """Insert or update an acordao. Only updates if the content hash differs."""
        self.cursor.execute(
            """
            INSERT INTO acordaos (
                tribunal, processo, data_sessao, relator, votacao,
                meio_processual, decisao_resumo, area_tematica, seccao,
                n_convencional, n_documento, privacidade, sumario,
                texto_integral, url_original, doc_id, hash_conteudo,
                legislacao_nacional, jurisprudencia_nacional,
                legislacao_comunitaria
            ) VALUES (
                %(tribunal)s, %(processo)s, %(data_sessao)s, %(relator)s,
                %(votacao)s, %(meio_processual)s, %(decisao_resumo)s,
                %(area_tematica)s, %(seccao)s, %(n_convencional)s,
                %(n_documento)s, %(privacidade)s, %(sumario)s,
                %(texto_integral)s, %(url_original)s, %(doc_id)s,
                %(hash_conteudo)s, %(legislacao_nacional)s,
                %(jurisprudencia_nacional)s, %(legislacao_comunitaria)s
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
                atualizado_em = NOW()
            WHERE acordaos.hash_conteudo IS DISTINCT FROM EXCLUDED.hash_conteudo
            """,
            dict(item),
        )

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

        for descritor_raw in descritores:
            normalized = _normalize_descritor(descritor_raw)
            if not normalized:
                continue

            # Upsert the descritor
            self.cursor.execute(
                """
                INSERT INTO descritores (nome, nome_normalizado)
                VALUES (%s, %s)
                ON CONFLICT (nome_normalizado) DO NOTHING
                RETURNING id
                """,
                (descritor_raw.strip(), normalized),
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

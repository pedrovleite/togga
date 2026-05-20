"""Tests para PostgresPipeline — verifica feature flag PIPELINE_CONFLICT_KEY.

Não requer DB real; mocka `cursor.execute` para inspeccionar SQL.

Story 3.2 do PRD multi-acórdão.
"""

from __future__ import annotations

import os
from unittest.mock import MagicMock, patch

import pytest

from togga_crawler.pipelines import PostgresPipeline


def _setup_pipeline(conflict_key: str = "v1") -> PostgresPipeline:
    """Cria pipeline com conn/cursor mockados."""
    with patch.dict(os.environ, {"PIPELINE_CONFLICT_KEY": conflict_key}):
        pipe = PostgresPipeline()
    pipe.conn = MagicMock()
    pipe.cursor = MagicMock()
    # fetchone retorna None (updates_noop) por default — tests podem
    # override conforme necessidade
    pipe.cursor.fetchone.return_value = None
    return pipe


def _minimal_item() -> dict:
    return {
        "tribunal": "TC",
        "processo": "1059/04",
        "data_sessao": "2026-05-19",
        "relator": "X Y",
        "votacao": None,
        "meio_processual": None,
        "decisao_resumo": None,
        "area_tematica": None,
        "seccao": None,
        "n_convencional": None,
        "n_documento": "199/06",
        "privacidade": None,
        "sumario": None,
        "texto_integral": "texto",
        "url_original": "https://example.com/19990001.html",
        "doc_id": "19990001",
        "hash_conteudo": "abc123",
        "legislacao_nacional": None,
        "jurisprudencia_nacional": None,
        "legislacao_comunitaria": None,
        "source": "tc_official",
    }


class TestPipelineConflictKey:
    """Verifica que o env var muda o ON CONFLICT corretamente."""

    def test_default_is_v1(self, monkeypatch):
        monkeypatch.delenv("PIPELINE_CONFLICT_KEY", raising=False)
        pipe = PostgresPipeline()
        assert pipe._conflict_key == "v1"

    def test_v2_explicit(self):
        pipe = _setup_pipeline("v2")
        assert pipe._conflict_key == "v2"

    def test_unknown_falls_back_to_v1(self):
        pipe = _setup_pipeline("v3-invalid")
        assert pipe._conflict_key == "v1"

    def test_v1_sql_uses_tribunal_processo(self):
        pipe = _setup_pipeline("v1")
        pipe.process_item(_minimal_item(), MagicMock(name="spider"))
        # Captura o SQL passado ao cursor.execute
        # Procurar a call que contém INSERT INTO acordaos
        sql = next(
            call[0][0] for call in pipe.cursor.execute.call_args_list
            if "INSERT INTO acordaos" in call[0][0]
        )
        assert "ON CONFLICT (tribunal, processo)" in sql
        assert "ON CONFLICT (tribunal, source, url_original)" not in sql

    def test_v2_sql_uses_tribunal_source_url(self):
        pipe = _setup_pipeline("v2")
        pipe.process_item(_minimal_item(), MagicMock(name="spider"))
        # Procurar a call que contém INSERT INTO acordaos
        sql = next(
            call[0][0] for call in pipe.cursor.execute.call_args_list
            if "INSERT INTO acordaos" in call[0][0]
        )
        assert "ON CONFLICT (tribunal, source, url_original)" in sql
        assert "ON CONFLICT (tribunal, processo)" not in sql

    def test_v1_content_preserving_clauses_present(self):
        """Sanity: longest-wins CASE expressions continuam em v1."""
        pipe = _setup_pipeline("v1")
        pipe.process_item(_minimal_item(), MagicMock(name="spider"))
        # Procurar a call que contém INSERT INTO acordaos
        sql = next(
            call[0][0] for call in pipe.cursor.execute.call_args_list
            if "INSERT INTO acordaos" in call[0][0]
        )
        # Verifica que a clause CASE longest-wins continua presente
        assert "WHEN COALESCE(LENGTH(EXCLUDED.texto_integral), 0)" in sql
        assert ">= COALESCE(LENGTH(acordaos.texto_integral), 0)" in sql

    def test_v2_content_preserving_clauses_present(self):
        """Sanity: longest-wins CASE expressions continuam em v2."""
        pipe = _setup_pipeline("v2")
        pipe.process_item(_minimal_item(), MagicMock(name="spider"))
        # Procurar a call que contém INSERT INTO acordaos
        sql = next(
            call[0][0] for call in pipe.cursor.execute.call_args_list
            if "INSERT INTO acordaos" in call[0][0]
        )
        assert "WHEN COALESCE(LENGTH(EXCLUDED.texto_integral), 0)" in sql
        assert ">= COALESCE(LENGTH(acordaos.texto_integral), 0)" in sql

    def test_returning_id_for_descritores_lookup(self):
        """Multi-acórdão fix MA-1: RETURNING inclui id para descritores
        link sem ambiguidade em v2 mode (múltiplas rows por processo).
        """
        pipe = _setup_pipeline("v2")
        pipe.process_item(_minimal_item(), MagicMock(name="spider"))
        sql = next(
            call[0][0] for call in pipe.cursor.execute.call_args_list
            if "INSERT INTO acordaos" in call[0][0]
        )
        assert "RETURNING id, (xmax = 0) AS inserted" in sql

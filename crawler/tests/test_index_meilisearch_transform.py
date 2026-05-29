"""Tests for the Meili indexer transform helpers.

Cobre o helper `_datetime_to_timestamp` (introduzido para emitir
`criado_em` ao Meili, requerido pelo fix do digest 2026-05-29) e o
`transform_row` para garantir que o campo chega ao payload.
"""

import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

from index_meilisearch import (  # noqa: E402
    _datetime_to_timestamp,
    transform_row,
)


class TestDatetimeToTimestamp:
    def test_none_returns_none(self):
        assert _datetime_to_timestamp(None) is None

    def test_aware_datetime_uses_its_timezone(self):
        dt = datetime(2026, 5, 29, 0, 0, 0, tzinfo=timezone.utc)
        assert _datetime_to_timestamp(dt) == int(dt.timestamp())

    def test_naive_datetime_is_treated_as_utc(self):
        # Postgres devolve `timestamp without time zone`; assumimos UTC
        # consistente com `criado_em DEFAULT now()` (server em UTC).
        naive = datetime(2026, 5, 29, 0, 0, 0)
        aware_utc = naive.replace(tzinfo=timezone.utc)
        assert _datetime_to_timestamp(naive) == int(aware_utc.timestamp())


class TestTransformRowCriadoEm:
    def _base_row(self):
        return {
            "id": 1,
            "tribunal": "STJ",
            "processo": "P1",
            "data_sessao": None,
            "data_sessao_precisao": "exact",
            "relator": None,
            "votacao": None,
            "meio_processual": None,
            "decisao_resumo": None,
            "area_tematica": None,
            "sumario": None,
            "texto_integral": None,
            "url_original": "http://x",
            "descritores": None,
        }

    def test_criado_em_present_emits_epoch(self):
        row = self._base_row()
        row["criado_em"] = datetime(2026, 5, 29, 0, 0, 0, tzinfo=timezone.utc)
        doc = transform_row(row)
        assert doc["criado_em"] == int(row["criado_em"].timestamp())

    def test_criado_em_missing_emits_none(self):
        # `row.get("criado_em")` retorna None se a coluna não vier
        # (defesa para scripts ad-hoc que façam SELECT custom).
        row = self._base_row()
        doc = transform_row(row)
        assert doc["criado_em"] is None

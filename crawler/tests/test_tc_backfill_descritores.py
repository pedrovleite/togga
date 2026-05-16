"""Tests para crawler/scripts/tc_backfill_descritores.py (Story 2.3).

Cobre:
- `build_acordao_index` com e sem `since_job_id` (queries SQL diferentes).
- `compute_descritores_coverage` retorna `(with_desc, total)` e divide bem
  por scope (job vs. global).
- `acordao_label_to_n_documento` aplica heurística TC '60-99 → 19xx'.

A reverse-index HTTP loop (POSTs para a v22) já está coberta na execução
real do script; aqui isolamos só as queries SQL e helpers, que são o que
muda na Story 2.3.
"""

from unittest.mock import MagicMock

import importlib.util
from pathlib import Path

SCRIPT_PATH = (
    Path(__file__).parent.parent / "scripts" / "tc_backfill_descritores.py"
)
spec = importlib.util.spec_from_file_location("tc_backfill_descritores", SCRIPT_PATH)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


# ---------------- acordao_label_to_n_documento ----------------


class TestLabelConversion:
    def test_modern_year_2025(self):
        assert mod.acordao_label_to_n_documento("1212/25") == "1212/2025"

    def test_year_2000_boundary(self):
        assert mod.acordao_label_to_n_documento("1/00") == "1/2000"

    def test_year_1999_boundary(self):
        # 60..99 → 19xx por heurística do TC (começou em 1983).
        assert mod.acordao_label_to_n_documento("500/99") == "500/1999"

    def test_year_1985_modern(self):
        assert mod.acordao_label_to_n_documento("17/85") == "17/1985"

    def test_year_2059_modern(self):
        assert mod.acordao_label_to_n_documento("17/59") == "17/2059"

    def test_invalid_label(self):
        assert mod.acordao_label_to_n_documento("not-a-label") is None

    def test_whitespace_trimmed(self):
        assert mod.acordao_label_to_n_documento(" 42 / 24 ") == "42/2024"


# ---------------- build_acordao_index ----------------


class TestBuildAcordaoIndex:
    def test_no_job_filter_uses_global_query(self):
        cur = MagicMock()
        cur.fetchall.return_value = [(1, "100/2020"), (2, "200/2021")]
        conn = MagicMock()
        conn.cursor.return_value = cur

        idx = mod.build_acordao_index(conn, since_job_id=None)

        assert idx == {"100/2020": 1, "200/2021": 2}
        sql = cur.execute.call_args[0][0]
        assert "tc_backfill_jobs" not in sql
        assert "source = 'tc_official'" in sql

    def test_with_job_filter_uses_join_query(self):
        cur = MagicMock()
        cur.fetchall.return_value = [(99, "1/2026")]
        conn = MagicMock()
        conn.cursor.return_value = cur

        idx = mod.build_acordao_index(conn, since_job_id="abc-123")

        assert idx == {"1/2026": 99}
        args, params = cur.execute.call_args[0]
        assert "JOIN tc_backfill_jobs" in args
        assert "criado_em >= j.started_at" in args
        assert params == ("abc-123",)


# ---------------- compute_descritores_coverage ----------------


class TestComputeCoverage:
    def test_returns_tuple_when_no_job(self):
        cur = MagicMock()
        cur.fetchone.return_value = (180, 200)
        conn = MagicMock()
        conn.cursor.return_value = cur

        with_desc, total = mod.compute_descritores_coverage(conn)

        assert (with_desc, total) == (180, 200)
        sql = cur.execute.call_args[0][0]
        assert "tc_backfill_jobs" not in sql

    def test_returns_tuple_when_scoped_to_job(self):
        cur = MagicMock()
        cur.fetchone.return_value = (45, 50)
        conn = MagicMock()
        conn.cursor.return_value = cur

        with_desc, total = mod.compute_descritores_coverage(
            conn, since_job_id="job-uuid-xyz"
        )

        assert (with_desc, total) == (45, 50)
        args, params = cur.execute.call_args[0]
        assert "JOIN tc_backfill_jobs" in args
        assert params == ("job-uuid-xyz",)

    def test_zero_total_safe(self):
        """Job sem nada: ambos campos NULL → (0, 0)."""
        cur = MagicMock()
        cur.fetchone.return_value = (None, None)
        conn = MagicMock()
        conn.cursor.return_value = cur

        assert mod.compute_descritores_coverage(conn) == (0, 0)


# ---------------- normalize ----------------


class TestNormalize:
    def test_accents_stripped(self):
        assert mod._normalize_descritor("Açórdão") == "acordao"

    def test_lowercase(self):
        assert mod._normalize_descritor("RECURSO") == "recurso"

    def test_trim(self):
        assert mod._normalize_descritor("  habeas corpus  ") == "habeas corpus"


# ---------------- fetch_grid_for_descritor ----------------


class TestFetchGridParam:
    """Regression: filtro v22 só responde ao `DescritoresTo` (lista da
    direita = selecção). `DescritoresFrom` (esquerda = disponíveis) é
    silenciosamente ignorado e devolve grid sem filtro. Em 2026-05-15
    o bug propagou 60k+ links bogus."""

    def test_post_uses_descritores_to_not_from(self):
        session = MagicMock()
        response = MagicMock()
        response.text = "<html></html>"
        response.raise_for_status.return_value = None
        session.post.return_value = response

        mod.fetch_grid_for_descritor(session, 5065, page=2)

        _, kwargs = session.post.call_args
        data = kwargs["data"]
        assert data.get("DescritoresTo") == "5065", (
            "POST deve usar `DescritoresTo` — `DescritoresFrom` é ignorado"
            " pelo backend v22."
        )
        assert "DescritoresFrom" not in data
        assert data.get("Page") == "2"


# ---------------- avg_descritores_per_acordao ----------------


class TestAvgDescritores:
    def test_no_job_global(self):
        cur = MagicMock()
        cur.fetchone.return_value = (12.5, 56)
        conn = MagicMock()
        conn.cursor.return_value = cur

        avg, mx = mod.avg_descritores_per_acordao(conn)

        assert (avg, mx) == (12.5, 56)
        sql = cur.execute.call_args[0][0]
        assert "tc_backfill_jobs" not in sql

    def test_with_job(self):
        cur = MagicMock()
        cur.fetchone.return_value = (8.0, 25)
        conn = MagicMock()
        conn.cursor.return_value = cur

        avg, mx = mod.avg_descritores_per_acordao(conn, since_job_id="job-1")

        assert (avg, mx) == (8.0, 25)
        _, params = cur.execute.call_args[0]
        assert params == ("job-1",)

    def test_null_safe(self):
        cur = MagicMock()
        cur.fetchone.return_value = (None, None)
        conn = MagicMock()
        conn.cursor.return_value = cur

        assert mod.avg_descritores_per_acordao(conn) == (0.0, 0)

    def test_contamination_thresholds_sane(self):
        """Limites razoáveis: legítimo é 3-15 desc/acordao; bug deu 921."""
        assert 30 <= mod.MAX_AVG_DESCRITORES_PER_ACORDAO <= 100
        assert 100 <= mod.MAX_DESCRITORES_PER_ACORDAO <= 300

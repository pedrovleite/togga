"""Tests para crawler/scripts/discover_universe.py (Story 1.0)."""

from unittest.mock import MagicMock, patch

import pytest

# O script vive em scripts/, não é módulo regular — importamos via path.
import importlib.util
import os
from pathlib import Path

SCRIPT_PATH = Path(__file__).parent.parent / "scripts" / "discover_universe.py"
spec = importlib.util.spec_from_file_location("discover_universe", SCRIPT_PATH)
discover_universe = importlib.util.module_from_spec(spec)
spec.loader.exec_module(discover_universe)


class TestLoadTribunalConfigs:
    def test_loads_all_11_dgsi_spiders(self):
        configs = discover_universe.load_tribunal_configs()
        codes = sorted(c.code for c in configs)
        assert codes == sorted(
            ["STJ", "STA", "TC", "TCON", "TRL", "TRP", "TRC", "TRG", "TRE", "TCAS", "TCAN"]
        )

    def test_each_config_has_url_and_view_id(self):
        configs = discover_universe.load_tribunal_configs()
        for c in configs:
            assert c.base_url.startswith("https://www.dgsi.pt/")
            assert len(c.view_id) > 20  # DGSI view_ids são hex strings longos
            assert c.code  # not empty


class TestProbeIndexCount:
    def test_zero_hits_on_404(self):
        with patch.object(discover_universe.requests, "get") as mock_get:
            mock_get.return_value.status_code = 404
            mock_get.return_value.text = ""
            result = discover_universe.probe_index_count(
                "https://www.dgsi.pt/jsta.nsf", "view123", 99999
            )
            assert result == 0

    def test_counts_opendocument_links(self):
        html = """
        <html><body>
          <a href="/foo.nsf/abc?OpenDocument">A1</a>
          <a href="/foo.nsf/def?OpenDocument">A2</a>
          <a href="/foo.nsf/ghi?OpenDocument">A3</a>
          <a href="/help.html">Help</a>
        </body></html>
        """
        with patch.object(discover_universe.requests, "get") as mock_get:
            mock_get.return_value.status_code = 200
            mock_get.return_value.text = html
            result = discover_universe.probe_index_count(
                "https://www.dgsi.pt/jsta.nsf", "view123", 100
            )
            assert result == 3

    def test_request_exception_returns_zero(self):
        import requests as req_mod
        with patch.object(discover_universe.requests, "get") as mock_get:
            mock_get.side_effect = req_mod.Timeout("simulated timeout")
            result = discover_universe.probe_index_count(
                "https://www.dgsi.pt/jsta.nsf", "view123", 100
            )
            assert result == 0

    def test_parse_failure_returns_zero(self):
        """Resposta 200 mas HTML não-parseable → returns 0 (não rebenta)."""
        with patch.object(discover_universe.requests, "get") as mock_get:
            mock_get.return_value.status_code = 200
            # Forçar BeautifulSoup falhar no parse via mock que rebenta find_all.
            mock_get.return_value.text = "<html>"  # tag não fechada — parser real recupera
            # Para garantir o exception path, patch BeautifulSoup.
            with patch.object(discover_universe, "BeautifulSoup", side_effect=ValueError("bad parse")):
                result = discover_universe.probe_index_count(
                    "https://www.dgsi.pt/jsta.nsf", "view123", 100
                )
                assert result == 0


class TestDiscoverFor:
    @pytest.fixture
    def conn(self):
        return MagicMock()

    @pytest.fixture
    def cursor(self, conn):
        cur = MagicMock()
        conn.cursor.return_value.__enter__.return_value = cur
        return cur

    @pytest.fixture
    def cfg(self):
        return discover_universe.TribunalConfig(
            code="STA",
            base_url="https://www.dgsi.pt/jsta.nsf",
            view_id="35fbbbf22e1bb1e680256f8e003ea931",
        )

    def test_unchanged_when_probe_returns_zero(self, conn, cursor, cfg):
        cursor.fetchone.return_value = (89_700, "2026-05-15")
        with patch.object(discover_universe, "probe_index_count", return_value=0):
            old, new, action = discover_universe.discover_for(conn, cfg, dry_run=False)
        assert old == 89_700
        assert new == 89_700
        assert action == "unchanged"

    def test_grows_when_probe_returns_hits(self, conn, cursor, cfg):
        cursor.fetchone.return_value = (89_700, "2026-05-15")
        # probe @ 89900 (= 89700 + 200), retorna 50 hits
        # new_size = max(89700, 89900 + 50 + 100) = 90050
        with patch.object(discover_universe, "probe_index_count", return_value=50):
            old, new, action = discover_universe.discover_for(conn, cfg, dry_run=False)
        assert old == 89_700
        assert new == 90_050
        assert action == "grew"

    def test_never_decreases(self, conn, cursor, cfg):
        """Mesmo que probe devolva número estranhamente baixo, NUNCA descer."""
        cursor.fetchone.return_value = (100_000, "2026-05-15")
        # probe @ 100200, 5 hits → calculated new = 100200 + 5 + 100 = 100305
        # max(100000, 100305) = 100305 — ok, sobe ligeiramente
        with patch.object(discover_universe, "probe_index_count", return_value=5):
            _, new, _ = discover_universe.discover_for(conn, cfg, dry_run=False)
        assert new >= 100_000  # nunca desce

    def test_dry_run_does_not_write(self, conn, cursor, cfg):
        cursor.fetchone.return_value = (89_700, "2026-05-15")
        with patch.object(discover_universe, "probe_index_count", return_value=50):
            discover_universe.discover_for(conn, cfg, dry_run=True)
        # UPDATE não foi chamado (só SELECT). UPDATE seria o 2º execute.
        assert cursor.execute.call_count == 1  # apenas o SELECT
        conn.commit.assert_not_called()

    def test_skip_when_no_row(self, conn, cursor, cfg):
        cursor.fetchone.return_value = None
        with patch.object(discover_universe, "probe_index_count", return_value=99):
            old, new, action = discover_universe.discover_for(conn, cfg, dry_run=False)
        assert action == "skip_no_row"


# ---------------- Story 5.1: TC oficial probe ----------------


class TestProbeTcOfficial:
    def test_parses_total_count_from_grid(self):
        html = '<span class="gridTotalRowCount">Resultado da pesquisa: 29225 registos.</span>'
        with patch.object(discover_universe.requests, "post") as mock_post:
            mock_post.return_value.status_code = 200
            mock_post.return_value.text = html
            n = discover_universe.probe_tc_official_universe()
        assert n == 29225

    def test_handles_thousands_separator(self):
        """O site pode renderizar '29.225 registos' (locale PT)."""
        html = 'Resultado da pesquisa: 29.225 registos.'
        with patch.object(discover_universe.requests, "post") as mock_post:
            mock_post.return_value.status_code = 200
            mock_post.return_value.text = html
            n = discover_universe.probe_tc_official_universe()
        assert n == 29225

    def test_returns_zero_on_http_error(self):
        with patch.object(discover_universe.requests, "post") as mock_post:
            mock_post.return_value.status_code = 503
            mock_post.return_value.text = ""
            n = discover_universe.probe_tc_official_universe()
        assert n == 0

    def test_returns_zero_when_regex_misses(self):
        """Mudança no formato do site → não rebenta, mantém valor anterior."""
        with patch.object(discover_universe.requests, "post") as mock_post:
            mock_post.return_value.status_code = 200
            mock_post.return_value.text = "<html>some other format</html>"
            n = discover_universe.probe_tc_official_universe()
        assert n == 0


class TestUpsertSourceUniverse:
    def test_dry_run_does_not_write(self):
        conn = MagicMock()
        discover_universe.upsert_source_universe(conn, "TC", "tc_official", 29225, dry_run=True)
        conn.cursor.assert_not_called()
        conn.commit.assert_not_called()

    def test_writes_insert_on_conflict(self):
        conn = MagicMock()
        cur = MagicMock()
        conn.cursor.return_value.__enter__.return_value = cur
        discover_universe.upsert_source_universe(conn, "TC", "tc_official", 29225, dry_run=False)
        # SQL chamado, commit chamado
        cur.execute.assert_called_once()
        sql = cur.execute.call_args[0][0]
        assert "ON CONFLICT (tribunal, source) DO UPDATE" in sql
        assert "GREATEST" in sql  # nunca desce
        conn.commit.assert_called_once()

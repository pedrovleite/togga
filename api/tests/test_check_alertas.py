"""Tests for the digest filter logic in check_alertas.py.

Cobre o bug histórico (filtro por `data_sessao` em vez de `criado_em`):
durante 8 dias o digest mandou 0 emails a Pro users porque acordaos
crawled hoje têm `data_sessao` no passado e o filtro perguntava
"decisões posteriores à última digest". Substituído por:
  criado_em >= since_ts AND data_sessao >= cutoff_ts

Os testes garantem que o filtro é construído correctamente e que os
helpers `compute_since_ts` / `compute_cutoff_ts` lidam com edge cases
(welcome digest, clock skew).
"""

import os
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import MagicMock

from scripts.check_alertas import (
    DEFAULT_CUTOFF_DAYS,
    WELCOME_DAYS,
    _quote_meili_string,
    compute_cutoff_ts,
    compute_since_ts,
    search_alerta_hits,
    send_digest_email,
)


NOW = datetime(2026, 5, 29, 7, 0, 0, tzinfo=timezone.utc)


def _make_meili():
    """Build a Meili client mock that captures `index.search(query, opts)` calls."""
    client = MagicMock()
    index = MagicMock()
    index.search = MagicMock(return_value={"hits": []})
    client.index = MagicMock(return_value=index)
    return client, index


class TestComputeSinceTs:
    def test_welcome_window_when_ultimo_is_none(self):
        result = compute_since_ts(None, NOW)
        expected = int(NOW.timestamp()) - WELCOME_DAYS * 86400
        assert result == expected

    def test_normal_uses_ultimo(self):
        ultimo = NOW - timedelta(hours=2)
        result = compute_since_ts(ultimo, NOW)
        assert result == int(ultimo.timestamp())

    def test_clock_skew_caps_at_now(self):
        # ultimo no futuro (DB write com clock skew, ou migration que setou now()+1h)
        future = NOW + timedelta(hours=3)
        result = compute_since_ts(future, NOW)
        assert result == int(NOW.timestamp())


class TestComputeCutoffTs:
    def test_default_180_days_back(self):
        result = compute_cutoff_ts(NOW, DEFAULT_CUTOFF_DAYS)
        expected = int(NOW.timestamp()) - 180 * 86400
        assert result == expected

    def test_custom_window(self):
        result = compute_cutoff_ts(NOW, 365)
        expected = int(NOW.timestamp()) - 365 * 86400
        assert result == expected


class TestSearchAlertaFilter:
    """O filtro DEVE incluir os dois predicados temporais novos.

    Regression guard contra reintrodução do bug: se alguém voltar a
    filtrar por `data_sessao >= since_ts` (semântica errada de "novo"),
    estes asserts apanham.
    """

    def test_filter_uses_criado_em_for_freshness(self):
        client, index = _make_meili()
        alerta = {"query": "concorrência desleal", "tribunais": None, "area_tematica": None}
        since_ts = 1748504401
        cutoff_ts = 1700000000

        search_alerta_hits(client, alerta, since_ts, cutoff_ts)

        opts = index.search.call_args.args[1]
        assert f"criado_em >= {since_ts}" in opts["filter"]
        # Garante que NÃO voltamos a usar data_sessao como watermark de "novo"
        assert f"data_sessao >= {since_ts}" not in opts["filter"]

    def test_filter_includes_cutoff_on_data_sessao(self):
        client, index = _make_meili()
        alerta = {"query": "foo", "tribunais": None, "area_tematica": None}

        search_alerta_hits(client, alerta, since_ts=1, cutoff_ts=999)

        opts = index.search.call_args.args[1]
        assert "data_sessao >= 999" in opts["filter"]

    def test_filter_includes_tribunais_when_specified(self):
        client, index = _make_meili()
        alerta = {"query": "x", "tribunais": ["STJ", "STA"], "area_tematica": None}

        search_alerta_hits(client, alerta, since_ts=0, cutoff_ts=0)

        opts = index.search.call_args.args[1]
        assert '(tribunal = "STJ" OR tribunal = "STA")' in opts["filter"]

    def test_filter_includes_area_tematica_when_specified(self):
        client, index = _make_meili()
        alerta = {"query": "x", "tribunais": None, "area_tematica": "Direito Civil"}

        search_alerta_hits(client, alerta, since_ts=0, cutoff_ts=0)

        opts = index.search.call_args.args[1]
        assert 'area_tematica = "Direito Civil"' in opts["filter"]

    def test_matching_strategy_all(self):
        # Alinhado com a pesquisa (#206): todas as palavras da query do
        # alerta têm de aparecer — sem isto o Meili descarta termos e o
        # digest dispara com matching mais solto do que a pesquisa.
        client, index = _make_meili()
        alerta = {"query": "concorrência desleal", "tribunais": None, "area_tematica": None}

        search_alerta_hits(client, alerta, since_ts=0, cutoff_ts=0)

        opts = index.search.call_args.args[1]
        assert opts["matchingStrategy"] == "all"

    def test_sort_by_data_sessao_desc(self):
        client, index = _make_meili()
        alerta = {"query": "x", "tribunais": None, "area_tematica": None}

        search_alerta_hits(client, alerta, since_ts=0, cutoff_ts=0)

        opts = index.search.call_args.args[1]
        assert opts["sort"] == ["data_sessao:desc"]

    def test_filter_escapes_double_quotes_in_tribunais(self):
        # Defesa contra input malformado a partir do DB: garante que `"`
        # no valor não quebra a sintaxe do filtro Meili.
        client, index = _make_meili()
        alerta = {"query": "x", "tribunais": ['EVIL"'], "area_tematica": None}

        search_alerta_hits(client, alerta, since_ts=0, cutoff_ts=0)

        opts = index.search.call_args.args[1]
        assert 'tribunal = "EVIL\\""' in opts["filter"]

    def test_filter_escapes_double_quotes_in_area(self):
        client, index = _make_meili()
        alerta = {
            "query": "x",
            "tribunais": None,
            "area_tematica": 'Foo " Bar',
        }

        search_alerta_hits(client, alerta, since_ts=0, cutoff_ts=0)

        opts = index.search.call_args.args[1]
        assert 'area_tematica = "Foo \\" Bar"' in opts["filter"]


class TestQuoteMeiliString:
    def test_no_special_chars_passthrough(self):
        assert _quote_meili_string("STJ") == "STJ"

    def test_escapes_double_quote(self):
        assert _quote_meili_string('a"b') == 'a\\"b'

    def test_escapes_backslash_before_quote(self):
        # backslash deve ser escapado primeiro para evitar `\` + `\"` colapsar
        assert _quote_meili_string('a\\b') == 'a\\\\b'


class TestSendDigestDryRun:
    def test_dry_run_writes_html_and_returns_true(self, monkeypatch, tmp_path):
        monkeypatch.setenv("DIGEST_DRY_RUN", "1")
        # Redireccionar /tmp para tmp_path para não poluir disco real
        # nem disputar com runs paralelos.
        original_open = open

        def open_in_tmp(path, *args, **kwargs):
            if isinstance(path, str) and path.startswith("/tmp/digest-dry-run-"):
                path = str(tmp_path / Path(path).name)
            return original_open(path, *args, **kwargs)

        monkeypatch.setattr("builtins.open", open_in_tmp)

        ok = send_digest_email(
            "test@example.com", "Subject X", "<html>body</html>", user_id=42,
        )

        assert ok is True
        files = list(tmp_path.glob("digest-dry-run-42-*.html"))
        assert len(files) == 1
        contents = files[0].read_text(encoding="utf-8")
        assert "to: test@example.com" in contents
        assert "subject: Subject X" in contents
        assert "<html>body</html>" in contents

    def test_dry_run_off_skips_html_dump(self, monkeypatch, tmp_path):
        monkeypatch.setenv("DIGEST_DRY_RUN", "0")
        monkeypatch.delenv("RESEND_API_KEY", raising=False)

        ok = send_digest_email(
            "test@example.com", "Subject", "<html></html>", user_id=42,
        )

        # Sem RESEND_API_KEY → False; importantemente, NÃO escreve /tmp.
        assert ok is False
        assert not list(tmp_path.glob("digest-dry-run-*"))

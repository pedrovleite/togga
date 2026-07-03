"""Tests for the search service (pesquisa directa) + helpers.

Pesquisa directa (#206): single-pass Meili com matchingStrategy=all —
todos os termos da query têm de aparecer no doc. Sem RRF fusion, sem
toggle any/all. Aspas a envolver a query fazem phrase search nativa.

Edge cases cobertos:
- matchingStrategy=all enviado SEMPRE (a guarda central do #206)
- user phrase (aspas) → todos os hits phrase_match=True
- phrase 0 hits → suggestion_strip_quotes devolvida
- single word / date sort → phrase_match=False
"""

from datetime import date
from unittest.mock import MagicMock

import pytest

from services.search_service import (
    _date_to_epoch,
    _hit_to_summary,
    _user_wrote_phrase,
    search_acordaos,
)


class TestDateToEpoch:
    """Regression guard: Meili armazena data_sessao como epoch int,
    logo o filtro tem de ser numérico não string ISO. Bug histórico:
    `data_sessao >= \"2004-12-31\"` devolve invalid_search_filter.
    """

    def test_unix_epoch_utc_midnight(self):
        # 2004-12-31 00:00 UTC = 1104451200
        assert _date_to_epoch(date(2004, 12, 31)) == 1104451200

    def test_corpus_min_year(self):
        # 1932-01-01 — corpus min, must produce valid epoch
        assert _date_to_epoch(date(1932, 1, 1)) < 0  # pré-1970 epoch é negativo
        assert isinstance(_date_to_epoch(date(1932, 1, 1)), int)

    def test_today_year(self):
        result = _date_to_epoch(date(2026, 5, 29))
        assert result > 1700000000  # sanidade


class TestHitToSummary:
    def _base_hit(self):
        return {
            "id": 42,
            "processo": "P42",
            "tribunal": "STJ",
            "data_sessao_str": "2025-05-29",
            "data_sessao_precisao": "exact",
            "sumario": "Sumário do acórdão",
            "relator": "Relator X",
            "area_tematica": "Direito Civil",
        }

    def test_basic_mapping(self):
        s = _hit_to_summary(self._base_hit())
        assert s.id == "42"
        assert s.processo == "P42"
        assert s.tribunal == "STJ"
        assert s.phrase_match is False

    def test_phrase_match_flag_propagates(self):
        s = _hit_to_summary(self._base_hit(), phrase_match=True)
        assert s.phrase_match is True

    def test_highlights_extracted_from_formatted(self):
        hit = self._base_hit()
        hit["_formatted"] = {
            "sumario": "Sumário com <mark>match</mark>",
            "texto_integral": "Texto com <mark>match</mark>",
        }
        s = _hit_to_summary(hit)
        assert "<mark>match</mark>" in s.highlights["sumario"]
        assert "<mark>match</mark>" in s.highlights["texto_integral"]

    def test_no_formatted_means_no_highlights(self):
        s = _hit_to_summary(self._base_hit())
        assert s.highlights == {}

    def test_data_sessao_str_preferred_over_numeric(self):
        hit = self._base_hit()
        hit["data_sessao"] = 1700000000  # epoch
        hit["data_sessao_str"] = "2024-01-01"
        s = _hit_to_summary(hit)
        # AcordaoSummary.data_sessao é date | None; pydantic parseia a string
        assert s.data_sessao is not None


class TestUserWrotePhrase:
    """Detecta se o user já meteu phrase com aspas (1 par a envolver tudo)."""

    def test_simple_phrase(self):
        assert _user_wrote_phrase('"exceção por não cumprimento"') is True

    def test_phrase_with_extra_whitespace(self):
        assert _user_wrote_phrase('  "abuso de direito"  ') is True

    def test_no_quotes(self):
        assert _user_wrote_phrase("exceção de não cumprimento") is False

    def test_only_one_quote(self):
        assert _user_wrote_phrase('"abuso') is False
        assert _user_wrote_phrase('abuso"') is False

    def test_multiple_phrases_returns_false(self):
        """`"foo" "bar"` tem 4 aspas — não é 1 phrase global."""
        assert _user_wrote_phrase('"foo" "bar"') is False

    def test_empty_string(self):
        assert _user_wrote_phrase("") is False
        assert _user_wrote_phrase('""') is False  # só aspas, sem conteúdo

    def test_quotes_only_in_middle(self):
        assert _user_wrote_phrase('foo "bar" baz') is False


def _mock_meili(hits):
    client = MagicMock()
    index = MagicMock()
    index.search = MagicMock(return_value={
        "hits": hits,
        "estimatedTotalHits": len(hits),
        "facetDistribution": {},
    })
    client.index = MagicMock(return_value=index)
    return client


class TestMatchingStrategyAll:
    """Guarda central do #206: TODAS as pesquisas exigem todas as
    palavras da query (matchingStrategy=all). Com "last" o Meili
    descartava termos quando havia poucos hits — pesquisar 3 palavras
    devolvia docs com só 2.
    """

    @pytest.mark.asyncio
    async def test_multiword_default_sends_all(self):
        meili = _mock_meili([])
        await search_acordaos(meili, q="abuso de direito")
        index = meili.index.return_value
        assert index.search.call_count == 1  # single-pass, sem fusion
        _, params = index.search.call_args[0]
        assert params["matchingStrategy"] == "all"

    @pytest.mark.asyncio
    async def test_date_sort_sends_all(self):
        meili = _mock_meili([])
        await search_acordaos(meili, q="abuso de direito", sort="date")
        _, params = meili.index.return_value.search.call_args[0]
        assert params["matchingStrategy"] == "all"

    @pytest.mark.asyncio
    async def test_query_sent_verbatim_no_extra_quotes(self):
        # Sem fusion não há segunda query com aspas injectadas.
        meili = _mock_meili([])
        await search_acordaos(meili, q="abuso de direito")
        sent_q, _ = meili.index.return_value.search.call_args[0]
        assert sent_q == "abuso de direito"


class TestSortSimples:
    """Só há ordenação por data (feedback Mariana 2026-07-03). Default
    mais-recentes; sort=relevance legado (bookmarks) cai para o default
    em vez de deixar o Meili fazer ranking por relevância.
    """

    @pytest.mark.asyncio
    async def test_default_sorts_by_date_desc(self):
        meili = _mock_meili([])
        await search_acordaos(meili, q="juros")
        _, params = meili.index.return_value.search.call_args[0]
        assert params["sort"] == ["data_sessao:desc"]

    @pytest.mark.asyncio
    async def test_date_asc_respected(self):
        meili = _mock_meili([])
        await search_acordaos(meili, q="juros", sort="date_asc")
        _, params = meili.index.return_value.search.call_args[0]
        assert params["sort"] == ["data_sessao:asc"]

    @pytest.mark.asyncio
    async def test_legacy_relevance_falls_back_to_date_desc(self):
        meili = _mock_meili([])
        await search_acordaos(meili, q="juros", sort="relevance")
        _, params = meili.index.return_value.search.call_args[0]
        assert params["sort"] == ["data_sessao:desc"]


class TestSearchAcordaosPhraseMatchPropagation:
    """Integração: quando user pesquisa com aspas (phrase nativa),
    Meili só devolve hits que contêm a frase exacta. Logo TODOS os
    hits devem ganhar phrase_match=True.

    Regression: PR #193 (suggestion strip-quotes) deixou o else path
    com phrase_match=False hardcoded — docs phrase-matched ficaram sem
    badge. Detectado pelo Pedro 2026-05-29 (pesquisa `"exceção de não
    cumprimento"` sem ver tag exact match).
    """

    @pytest.mark.asyncio
    async def test_user_phrase_marks_all_hits_phrase_match_true(self):
        hits = [
            {"id": 5215, "tribunal": "TRP", "processo": "P1"},
            {"id": 15624, "tribunal": "TRP", "processo": "P2"},
        ]
        meili = _mock_meili(hits)
        resp = await search_acordaos(
            meili, q='"exceção de não cumprimento"',
        )
        assert all(r.phrase_match is True for r in resp.results)
        assert resp.suggestion_strip_quotes is None  # tem hits, sem sugestão

    @pytest.mark.asyncio
    async def test_user_phrase_zero_hits_returns_suggestion(self):
        meili = _mock_meili([])
        resp = await search_acordaos(
            meili, q='"exceção por não cumprimento"',
        )
        assert resp.results == []
        assert resp.suggestion_strip_quotes == "exceção por não cumprimento"

    @pytest.mark.asyncio
    async def test_single_word_no_phrase_match(self):
        hits = [{"id": 100, "tribunal": "STJ", "processo": "P"}]
        meili = _mock_meili(hits)
        resp = await search_acordaos(meili, q="indemnização")
        assert all(r.phrase_match is False for r in resp.results)

    @pytest.mark.asyncio
    async def test_multiword_without_quotes_no_phrase_match(self):
        hits = [{"id": 100, "tribunal": "STJ", "processo": "P"}]
        meili = _mock_meili(hits)
        resp = await search_acordaos(
            meili, q="exceção de não cumprimento",
        )
        assert all(r.phrase_match is False for r in resp.results)

    @pytest.mark.asyncio
    async def test_date_sort_no_phrase_match(self):
        hits = [{"id": 100, "tribunal": "STJ", "processo": "P"}]
        meili = _mock_meili(hits)
        resp = await search_acordaos(
            meili, q="exceção de não cumprimento", sort="date",
        )
        assert all(r.phrase_match is False for r in resp.results)

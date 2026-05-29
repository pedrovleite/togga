"""Tests for the search service RRF fusion + helpers.

RRF (Reciprocal Rank Fusion, Cormack et al. SIGIR 2009) combina os
rankings de bag-of-words e phrase-search numa única ordem que tem o
recall do bag e a precisão do phrase. Sem o user precisar de aspas.

Edge cases cobertos:
- 1-word query → fusion não se aplica (single-pass path)
- sort=date → fusion não se aplica (date domina ranking)
- phrase 0 hits → bag domina, todos com phrase_match=False
- bag 0 hits → phrase domina (cenário raro mas possível)
- ambas 0 hits → empty results sem crash
- doc nas duas listas → phrase_match=True
- doc só em bag → phrase_match=False
- RRF scoring matemático: rank 1 em ambas > rank 1 em só uma
"""

from datetime import date
from unittest.mock import MagicMock

import pytest

from services.search_service import (
    RRF_K,
    _date_to_epoch,
    _fuse_rrf,
    _hit_to_summary,
    _should_use_fusion,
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


class TestShouldUseFusion:
    def test_relevance_multiword_uses_fusion(self):
        assert _should_use_fusion("exceção de não cumprimento", "relevance") is True

    def test_relevance_single_word_skips_fusion(self):
        assert _should_use_fusion("indemnização", "relevance") is False

    def test_relevance_whitespace_single_word_skips(self):
        assert _should_use_fusion("   abuso   ", "relevance") is False

    def test_date_sort_skips_fusion_even_with_multi_word(self):
        assert _should_use_fusion("exceção de não cumprimento", "date") is False

    def test_date_asc_skips_fusion(self):
        assert _should_use_fusion("abuso de direito", "date_asc") is False

    def test_empty_query_skips_fusion(self):
        assert _should_use_fusion("", "relevance") is False

    def test_user_phrase_with_quotes_skips_fusion(self):
        # User já meteu phrase; Meili faz phrase nativo, não inflate
        # com mais aspas (geraria '""..."""' mal-formada).
        assert _should_use_fusion('"exceção por não cumprimento"', "relevance") is False

    def test_user_phrase_with_extra_whitespace_skips(self):
        assert _should_use_fusion('  "abuso de direito"  ', "relevance") is False

    def test_quotes_only_in_middle_still_fusion(self):
        # Aspas no meio da query (não wrap toda) — fusion segue normal
        # porque user não fez phrase global.
        assert _should_use_fusion('mixed "internal" content', "relevance") is True

    def test_multiple_phrases_still_fusion(self):
        # `"foo" AND "bar"` tem 4 aspas — não é "1 phrase global".
        # Fusion segue normal (não é o caso óptimo mas não estraga).
        assert _should_use_fusion('"foo" "bar"', "relevance") is True


class TestFuseRrf:
    def _make_hit(self, doc_id: int) -> dict:
        return {"id": doc_id, "tribunal": "STJ", "processo": f"P{doc_id}"}

    def test_empty_both_returns_empty(self):
        assert _fuse_rrf([], [], top_n=10) == []

    def test_bag_only_when_phrase_empty(self):
        bag = [self._make_hit(i) for i in range(1, 6)]
        result = _fuse_rrf(bag, [], top_n=3)
        assert len(result) == 3
        assert all(h["_phrase_match"] is False for h in result)
        # Ordem do bag preservada (RRF score decrescente em rank crescente)
        assert [h["id"] for h in result] == [1, 2, 3]

    def test_phrase_only_when_bag_empty(self):
        phrase = [self._make_hit(i) for i in range(1, 6)]
        result = _fuse_rrf([], phrase, top_n=3)
        assert len(result) == 3
        assert all(h["_phrase_match"] is True for h in result)
        assert [h["id"] for h in result] == [1, 2, 3]

    def test_doc_in_both_lists_marked_phrase_match(self):
        bag = [self._make_hit(10), self._make_hit(20)]
        phrase = [self._make_hit(20), self._make_hit(30)]
        result = _fuse_rrf(bag, phrase, top_n=5)
        by_id = {h["id"]: h for h in result}
        assert by_id[20]["_phrase_match"] is True
        assert by_id[10]["_phrase_match"] is False
        assert by_id[30]["_phrase_match"] is True

    def test_doc_in_both_outranks_doc_in_one(self):
        # Doc 100 está rank 1 em bag E rank 1 em phrase → score 2/(k+1)
        # Doc 200 está rank 1 só em bag → score 1/(k+1)
        # Doc 100 deve ficar acima.
        bag = [self._make_hit(100), self._make_hit(200)]
        phrase = [self._make_hit(100)]
        result = _fuse_rrf(bag, phrase, top_n=5)
        assert result[0]["id"] == 100
        assert result[0]["_phrase_match"] is True

    def test_rrf_math_rank1_both_beats_rank1_one_plus_rank2_other(self):
        # rank 1 nas duas: 2/(60+1) = 0.0328
        # rank 1 numa + rank 2 noutra: 1/(60+1) + 1/(60+2) = 0.0164 + 0.0161 = 0.0325
        # Diferença pequena mas previsível.
        score_both_rank1 = 2.0 / (RRF_K + 1)
        score_split = 1.0 / (RRF_K + 1) + 1.0 / (RRF_K + 2)
        assert score_both_rank1 > score_split

    def test_top_n_caps_output(self):
        bag = [self._make_hit(i) for i in range(1, 20)]
        result = _fuse_rrf(bag, [], top_n=5)
        assert len(result) == 5

    def test_does_not_mutate_input_hits(self):
        bag = [self._make_hit(1)]
        phrase = [self._make_hit(1)]
        _fuse_rrf(bag, phrase, top_n=5)
        # Original hits sem _phrase_match injectado
        assert "_phrase_match" not in bag[0]
        assert "_phrase_match" not in phrase[0]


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
        from services.search_service import _user_wrote_phrase
        assert _user_wrote_phrase('"exceção por não cumprimento"') is True

    def test_phrase_with_extra_whitespace(self):
        from services.search_service import _user_wrote_phrase
        assert _user_wrote_phrase('  "abuso de direito"  ') is True

    def test_no_quotes(self):
        from services.search_service import _user_wrote_phrase
        assert _user_wrote_phrase("exceção de não cumprimento") is False

    def test_only_one_quote(self):
        from services.search_service import _user_wrote_phrase
        assert _user_wrote_phrase('"abuso') is False
        assert _user_wrote_phrase('abuso"') is False

    def test_multiple_phrases_returns_false(self):
        """`"foo" "bar"` tem 4 aspas — não é 1 phrase global."""
        from services.search_service import _user_wrote_phrase
        assert _user_wrote_phrase('"foo" "bar"') is False

    def test_empty_string(self):
        from services.search_service import _user_wrote_phrase
        assert _user_wrote_phrase("") is False
        assert _user_wrote_phrase('""') is False  # só aspas, sem conteúdo

    def test_quotes_only_in_middle(self):
        from services.search_service import _user_wrote_phrase
        assert _user_wrote_phrase('foo "bar" baz') is False


class TestSearchAcordaosPhraseMatchPropagation:
    """Integração: quando user pesquisa com aspas (phrase nativa),
    Meili só devolve hits que contêm a frase exacta. Logo TODOS os
    hits do single-pass path devem ganhar phrase_match=True.

    Regression: PR #193 (suggestion strip-quotes) deixou o else path
    com phrase_match=False hardcoded — docs phrase-matched ficaram sem
    badge. Detectado pelo Pedro 2026-05-29 (pesquisa `"exceção de não
    cumprimento"` sem ver tag exact match).
    """

    def _mock_meili(self, hits):
        client = MagicMock()
        index = MagicMock()
        index.search = MagicMock(return_value={
            "hits": hits,
            "estimatedTotalHits": len(hits),
            "facetDistribution": {},
        })
        client.index = MagicMock(return_value=index)
        return client

    @pytest.mark.asyncio
    async def test_user_phrase_marks_all_hits_phrase_match_true(self):
        hits = [
            {"id": 5215, "tribunal": "TRP", "processo": "P1"},
            {"id": 15624, "tribunal": "TRP", "processo": "P2"},
        ]
        meili = self._mock_meili(hits)
        resp = await search_acordaos(
            meili, q='"exceção de não cumprimento"', sort="relevance",
        )
        assert all(r.phrase_match is True for r in resp.results)
        assert resp.suggestion_strip_quotes is None  # tem hits, sem sugestão

    @pytest.mark.asyncio
    async def test_user_phrase_zero_hits_returns_suggestion(self):
        meili = self._mock_meili([])
        resp = await search_acordaos(
            meili, q='"exceção por não cumprimento"', sort="relevance",
        )
        assert resp.results == []
        assert resp.suggestion_strip_quotes == "exceção por não cumprimento"

    @pytest.mark.asyncio
    async def test_single_word_no_phrase_match(self):
        hits = [{"id": 100, "tribunal": "STJ", "processo": "P"}]
        meili = self._mock_meili(hits)
        resp = await search_acordaos(meili, q="indemnização", sort="relevance")
        assert all(r.phrase_match is False for r in resp.results)

    @pytest.mark.asyncio
    async def test_date_sort_no_phrase_match(self):
        hits = [{"id": 100, "tribunal": "STJ", "processo": "P"}]
        meili = self._mock_meili(hits)
        resp = await search_acordaos(
            meili, q="exceção de não cumprimento", sort="date",
        )
        assert all(r.phrase_match is False for r in resp.results)


class TestFuseRrfRegressionGuards:
    """Guardam contra regressões específicas no comportamento RRF."""

    def test_phrase_match_set_correctly_when_phrase_hits_subset_of_bag(self):
        # Phrase é tipicamente subset semântico do bag → marcamos os
        # IDs que aparecem na phrase, mantemos ordem fundida.
        bag = [{"id": i} for i in [1, 2, 3, 4, 5]]
        phrase = [{"id": 2}, {"id": 4}]
        result = _fuse_rrf(bag, phrase, top_n=5)
        by_id = {h["id"]: h["_phrase_match"] for h in result}
        assert by_id[2] is True
        assert by_id[4] is True
        assert by_id[1] is False
        assert by_id[3] is False
        assert by_id[5] is False

    def test_doc_only_in_phrase_no_bag_still_appears(self):
        # Cenário raro: doc match phrase mas não bag (impossível em
        # teoria, mas se acontecer não queremos crash).
        bag = [{"id": 1}]
        phrase = [{"id": 999}]
        result = _fuse_rrf(bag, phrase, top_n=5)
        ids = {h["id"] for h in result}
        assert 999 in ids
        assert 1 in ids

"""Tests for the parser and normalizer modules."""

import hashlib
import os

import pytest

from parsers.normalizers import normalize_descritor, normalize_relator, parse_date
from parsers.encoding_utils import decode_response
from parsers.acordao_parser import parse_acordao
from parsers.tc_parser import parse_tc_acordao

FIXTURES_DIR = os.path.join(os.path.dirname(__file__), "..", "fixtures")


class TestParseDate:
    """Tests for the parse_date function."""

    def test_mm_dd_yyyy_slash(self):
        assert parse_date("01/15/2024") == "2024-01-15"

    def test_mm_dd_yyyy_with_leading_zeros(self):
        assert parse_date("03/05/2023") == "2023-03-05"

    def test_already_iso(self):
        assert parse_date("2024-01-15") == "2024-01-15"

    def test_dd_mm_yyyy_dash(self):
        assert parse_date("15-01-2024") == "2024-01-15"

    def test_empty_string(self):
        assert parse_date("") is None

    def test_none(self):
        assert parse_date(None) is None

    def test_garbage_input(self):
        assert parse_date("not a date") is None

    def test_whitespace_stripped(self):
        assert parse_date("  01/15/2024  ") == "2024-01-15"


class TestNormalizeDescritor:
    """Tests for the normalize_descritor function."""

    def test_basic_normalization(self):
        assert normalize_descritor("Direito Penal") == "direito penal"

    def test_accents_removed(self):
        assert normalize_descritor("Acção") == "accao"

    def test_cedilla_removed(self):
        assert normalize_descritor("Execução") == "execucao"

    def test_whitespace_stripped(self):
        assert normalize_descritor("  Contrato  ") == "contrato"

    def test_empty_string(self):
        assert normalize_descritor("") == ""

    def test_none_returns_empty(self):
        assert normalize_descritor(None) == ""

    def test_mixed_accents(self):
        assert normalize_descritor("Constituição da República") == "constituicao da republica"


class TestNormalizeRelator:
    """Tests for the normalize_relator function."""

    def test_basic_name(self):
        assert normalize_relator("JOÃO SILVA") == "João Silva"

    def test_prepositions_lowercase(self):
        assert normalize_relator("MARIA DA SILVA") == "Maria da Silva"

    def test_removes_parenthetical(self):
        result = normalize_relator("João Silva (Relator)")
        assert result == "João Silva"

    def test_collapses_whitespace(self):
        assert normalize_relator("  João   Silva  ") == "João Silva"

    def test_empty_string(self):
        assert normalize_relator("") == ""


class TestDecodeResponse:
    """Tests for the decode_response function."""

    def test_utf8_bytes(self):
        text = "Acórdão do Supremo Tribunal"
        raw = text.encode("utf-8")
        # Will be decoded as iso-8859-1 by default (no charset meta),
        # but let's test with a meta tag
        html = f'<meta charset="utf-8"><body>{text}</body>'
        result = decode_response(html.encode("utf-8"))
        assert "Supremo Tribunal" in result

    def test_iso_8859_1_bytes(self):
        text = "Acórdão"
        raw = text.encode("iso-8859-1")
        result = decode_response(raw)
        assert "Ac" in result  # At minimum the ASCII prefix survives

    def test_empty_bytes(self):
        assert decode_response(b"") == ""


class TestSTJFixtures:
    """Tests against real STJ HTML fixtures."""

    @pytest.fixture
    def fixture_1(self):
        path = os.path.join(FIXTURES_DIR, "stj", "acordao_1.html")
        with open(path, "rb") as f:
            return parse_acordao(f.read(), "STJ")

    @pytest.fixture
    def fixture_2(self):
        path = os.path.join(FIXTURES_DIR, "stj", "acordao_2.html")
        with open(path, "rb") as f:
            return parse_acordao(f.read(), "STJ")

    @pytest.fixture
    def fixture_3(self):
        path = os.path.join(FIXTURES_DIR, "stj", "acordao_3.html")
        with open(path, "rb") as f:
            return parse_acordao(f.read(), "STJ")

    def test_fixture_1_parses(self, fixture_1):
        assert fixture_1 is not None
        assert fixture_1["tribunal"] == "STJ"
        assert fixture_1["processo"] == "3799/20.4JAPRT.3.P1.S1"
        assert fixture_1["relator"] == "Carlos Campos Lobo"
        assert fixture_1["data_sessao"] == "2026-03-25"
        assert len(fixture_1["descritores"]) >= 10
        assert fixture_1["hash_conteudo"] is not None

    def test_fixture_1_has_texto_integral(self, fixture_1):
        assert len(fixture_1["texto_integral"]) > 10000

    def test_fixture_1_has_sumario(self, fixture_1):
        assert len(fixture_1["sumario"]) > 100

    def test_fixture_2_parses(self, fixture_2):
        assert fixture_2 is not None
        assert fixture_2["processo"] == "120/25.9JDLSB-A.E1.S1"
        assert fixture_2["relator"] == "Jorge Raposo"

    def test_fixture_2_has_texto_integral(self, fixture_2):
        assert len(fixture_2["texto_integral"]) > 10000

    def test_fixture_3_parses(self, fixture_3):
        assert fixture_3 is not None
        assert fixture_3["processo"] == "2041/24.3JAPRT.P1.S1"
        assert len(fixture_3["descritores"]) >= 10

    def test_fixture_3_has_texto_integral(self, fixture_3):
        assert len(fixture_3["texto_integral"]) > 10000

    def test_all_fixtures_have_required_fields(self, fixture_1, fixture_2, fixture_3):
        for fix in [fixture_1, fixture_2, fixture_3]:
            assert fix["tribunal"]
            assert fix["processo"]
            assert fix["data_sessao"]
            assert fix["relator"]
            assert fix["hash_conteudo"]
            assert fix["descritores"]


class TestAcordaoParser:
    """Tests for the full acordao parser."""

    def test_parse_simple_html(self):
        html = """
        <html><head><meta charset="utf-8"></head><body>
        <table>
            <tr><td><b>Processo:</b></td><td>08A1234</td></tr>
            <tr><td><b>Relator:</b></td><td>JOÃO DA SILVA</td></tr>
            <tr><td><b>Data do Acordão:</b></td><td>01/15/2024</td></tr>
            <tr><td><b>Descritores:</b></td><td>Direito Penal
Recurso
Homicídio</td></tr>
            <tr><td><b>Sumário:</b></td><td>Este é o sumário do acordão.</td></tr>
            <tr><td><b>Votação:</b></td><td>Unanimidade</td></tr>
        </table>
        </body></html>
        """.encode("utf-8")

        result = parse_acordao(html, "STJ")

        assert result is not None
        assert result["tribunal"] == "STJ"
        assert result["processo"] == "08A1234"
        assert result["relator"] == "João da Silva"
        assert result["data_sessao"] == "2024-01-15"
        assert result["votacao"] == "Unanimidade"
        assert result["sumario"] == "Este é o sumário do acordão."
        assert len(result["descritores"]) == 3
        # Parser entrega (raw, normalized): raw preserva a forma
        # original do HTML para display; normalized vai para o
        # nome_normalizado (chave UNIQUE).
        assert result["descritores"][0] == ("Direito Penal", "direito penal")
        assert result["descritores"][1] == ("Recurso", "recurso")
        assert result["descritores"][2] == ("Homicídio", "homicidio")
        assert result["hash_conteudo"] is not None

    def test_tcan_descritores_split_by_space_dash_space(self):
        """TCAN: descritores chegam numa só linha separados por ' - ' em vez
        de <br>+\\n como STJ. Fallback do parser tem de produzir N
        descritores em vez de 1 blob gigante."""
        path = os.path.join(FIXTURES_DIR, "tcan", "acordao_1.html")
        with open(path, "rb") as f:
            result = parse_acordao(f.read(), "TCAN")
        assert result is not None
        assert result["processo"] == "00140/04"
        # 4 descritores separados por " - ":
        # CGA - REPOSIÇÃO DE PENSÃO - ART. 140º E 141º DO CPA -
        # ART. 14º N.º2 DO DL N.º 134/79, DE 18/5
        assert len(result["descritores"]) == 4
        nomes_raw = [d[0] for d in result["descritores"]]
        assert "CGA" in nomes_raw
        assert "REPOSIÇÃO DE PENSÃO" in nomes_raw
        # Cada descritor é razoavelmente curto agora (não há blob > 300)
        assert max(len(n) for n in nomes_raw) < 100

    def test_parse_missing_processo_returns_none(self):
        html = b"""
        <html><body>
        <table>
            <tr><td><b>Relator:</b></td><td>Someone</td></tr>
        </table>
        </body></html>
        """
        result = parse_acordao(html, "STJ")
        assert result is None


class TestTCOfficialParser:
    """Tests para o parser do TC oficial (tribunalconstitucional.pt).

    Source: page YYYYNNNN.html — HTML completamente diferente do DGSI.
    """

    @pytest.fixture
    def fixture_409_2026(self):
        path = os.path.join(
            FIXTURES_DIR, "tc_official", "acordao_20260409.html"
        )
        with open(path, "rb") as f:
            return parse_tc_acordao(
                f.read(),
                "https://www.tribunalconstitucional.pt/tc/acordaos/20260409.html",
            )

    def test_parses_essentials(self, fixture_409_2026):
        r = fixture_409_2026
        assert r is not None
        assert r["tribunal"] == "TC"
        assert r["source"] == "tc_official"
        assert r["processo"] == "595/2026"
        assert r["n_documento"] == "409/2026"
        assert r["seccao"] == "Plenário"
        assert r["relator"] == "Mariana Canotilho"
        assert r["data_sessao"] == "2026-05-08"
        assert r["doc_id"] == "20260409"

    def test_texto_integral_present(self, fixture_409_2026):
        # >10k chars confirma que o div.textoacordao foi extraído.
        assert len(fixture_409_2026["texto_integral"]) > 10000

    def test_fields_unavailable_on_individual_page(self, fixture_409_2026):
        # Pass 1 não tem descritores nem sumário (vêm via Pass 2 backfill).
        assert fixture_409_2026["descritores"] == []
        assert fixture_409_2026["sumario"] is None
        assert fixture_409_2026["votacao"] is None

    def test_returns_none_on_missing_block(self):
        html = b"<html><body><p>no textoacordao here</p></body></html>"
        result = parse_tc_acordao(
            html, "https://www.tribunalconstitucional.pt/tc/acordaos/00000000.html"
        )
        assert result is None

    def test_inline_spans_stay_on_same_line(self, fixture_409_2026):
        """Regression: BS4 `get_text("\\n")` partia "Relatora: Conselheira X Y"
        em "Relatora:\\nConselheira\\nX\\nY" porque cada `<span>` inline
        gerava um line break. Fix: agrupar inline com espaço, só usar
        newline em fronteiras de bloco (<p>, <div>, <br>)."""
        t = fixture_409_2026["texto_integral"]
        # Relator deve ficar numa única linha (mesma do "Relatora:").
        assert "Relatora: Conselheira Mariana Canotilho" in t

    def test_paragraphs_separated_by_double_newline(self, fixture_409_2026):
        """Parágrafos legítimos (em <p>) ficam separados por linha em
        branco. Permite frontend renderizar prose com formatação."""
        t = fixture_409_2026["texto_integral"]
        # Deve haver pelo menos 50 parágrafos no acórdão (o 409/2026 tem 254 <p>).
        assert t.count("\n\n") >= 50

    def test_no_runs_of_whitespace_within_lines(self, fixture_409_2026):
        """Cada linha não deve ter runs de 2+ espaços seguidos."""
        t = fixture_409_2026["texto_integral"]
        assert "  " not in t

    def test_relator_extracted_correctly_after_fix(self, fixture_409_2026):
        """Sanity: o regex de relator ainda funciona após mudança no
        formato do block_text (de \\n-separated para space-separated em
        inline + \\n em bloco)."""
        assert fixture_409_2026["relator"] == "Mariana Canotilho"

    def test_word_soft_wrap_within_paragraph_flattened(self, fixture_409_2026):
        """Páginas TC são exportadas do Word ("Microsoft Word 15
        (filtered)") — o HTML tem `\\n` literais DENTRO do text content
        de cada `<p>` (visual soft-wrap do source .docx). Estes devem
        ser tratados como espaço (uma frase contínua), não como quebra
        lógica."""
        t = fixture_409_2026["texto_integral"]
        # Frase do § 1 do Relatório que originalmente vinha partida em
        # ~5 linhas dentro do <p> ("1. Um grupo de cinquenta e\num
        # Deputados à Assembleia da República vem,\nao abrigo do…").
        # Tem de ficar contínua agora.
        assert "1. Um grupo de cinquenta e um Deputados à Assembleia da República" in t

    def test_no_isolated_newlines_within_paragraphs(self, fixture_409_2026):
        """Cada `\\n` isolado deve ser sempre seguido por outro `\\n`
        (fim de parágrafo). Single `\\n` ao meio de prose é Word
        soft-wrap não tratado."""
        t = fixture_409_2026["texto_integral"]
        # Conta `\n` que não fazem parte de `\n\n`.
        import re
        isolated = re.findall(r"(?<!\n)\n(?!\n)", t)
        assert len(isolated) == 0, (
            f"{len(isolated)} `\\n` isolados ainda presentes — soft-wrap"
            " não foi totalmente tratado"
        )

    def test_processo_regex_accepts_pre_2010_colon_format(self):
        """Regression: páginas TC ~1989-2000s formatam "Processo: n.º 189/89"
        com dois-pontos depois de "Processo". O regex antigo
        `Processo\\s+n\\.` exigia whitespace puro e falhava.

        Confirmado empiricamente em 2026-05-19 via audit_coverage_tc
        sample: 6/9 parse fails eram deste formato. O regex captura
        "189/89" em group(1) por causa do `(\\d+(?:[\\-/]\\d+)*)` greedy
        — comportamento existente, OK porque o parser usa group(1)
        directamente quando group(2) é None.
        """
        from parsers.tc_parser import _RE_PROCESSO
        m = _RE_PROCESSO.search("Processo: n.º 189/89.")
        assert m is not None
        assert m.group(1) == "189/89"

    def test_acordao_num_regex_accepts_no_n_prefix(self):
        """Regression: páginas TC anos 80 só têm "Acórdão 170/1986" no
        title (sem o "Nº" prefix). O regex antigo exigia
        `AC[ÓO]RD[ÃA]O\\s+N` e falhava. Tornámos o "N" opcional para
        cobrir este formato — 3/9 parse fails do sample 2026-05-19.
        """
        from parsers.tc_parser import _RE_ACORDAO_NUM
        m = _RE_ACORDAO_NUM.search("Acórdão 170/1986")
        assert m is not None
        assert m.group(1) == "170"
        assert m.group(2) == "1986"

    def test_acordao_num_regex_still_accepts_n_prefix(self):
        """Confirma que o formato moderno "Acórdão Nº 409/2026" continua
        a funcionar após o "N" se tornar opcional."""
        from parsers.tc_parser import _RE_ACORDAO_NUM
        m = _RE_ACORDAO_NUM.search("Acórdão Nº 409/2026")
        assert m is not None
        assert m.group(1) == "409"
        assert m.group(2) == "2026"

    def test_acordao_num_regex_accepts_n_dot_ordinal(self):
        """Regression: TC moderno (~2017+) usa "N.º" (N + período + ordinal)
        no header: "ACÓRDÃO N.º 417/17". O regex antigo
        `N[º\\.°]?` aceitava UM char depois do N e falhava em "N.º"
        (dois chars). Confirmado em sample 2026-05-21 sobre tc_missing_v4:
        ~13% dos URLs missing eram modern format dropped por esta razão.
        """
        from parsers.tc_parser import _RE_ACORDAO_NUM
        m = _RE_ACORDAO_NUM.search("ACÓRDÃO N.º 417/17")
        assert m is not None
        assert m.group(1) == "417"
        assert m.group(2) == "17"

    def test_processo_regex_accepts_no_n_prefix(self):
        """Regression: TC moderno escreve "Processo 771/2016" sem o "n.º"
        prefix entre "Processo" e o número. Ex: o header completo é
        "ACÓRDÃO N.º 417/17 Processo 771/2016 1.ª Secção".
        Confirmado em sample 2026-05-21 sobre tc_missing_v4.
        """
        from parsers.tc_parser import _RE_PROCESSO
        m = _RE_PROCESSO.search("Processo\n771/2016 1.ª")
        assert m is not None
        assert m.group(1) == "771/2016"

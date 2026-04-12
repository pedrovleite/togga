"""Tests for the parser and normalizer modules."""

import hashlib

import pytest

from parsers.normalizers import normalize_descritor, normalize_relator, parse_date
from parsers.encoding_utils import decode_response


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


class TestAcordaoParser:
    """Tests for the full acordao parser."""

    def test_parse_simple_html(self):
        from parsers.acordao_parser import parse_acordao

        html = """
        <html><body>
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
        assert result["descritores"][0] == "direito penal"
        assert result["hash_conteudo"] is not None

    def test_parse_missing_processo_returns_none(self):
        from parsers.acordao_parser import parse_acordao

        html = b"""
        <html><body>
        <table>
            <tr><td><b>Relator:</b></td><td>Someone</td></tr>
        </table>
        </body></html>
        """
        result = parse_acordao(html, "STJ")
        assert result is None

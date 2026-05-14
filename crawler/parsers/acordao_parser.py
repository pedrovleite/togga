import hashlib
import logging
from typing import Optional

from bs4 import BeautifulSoup

from parsers.encoding_utils import decode_response
from parsers.normalizers import (
    extract_decision_date_from_text,
    normalize_descritor,
    normalize_relator,
    parse_date,
)

logger = logging.getLogger(__name__)

# Maps DGSI label text (lowercased, stripped) to item field names.
# Includes known variations (with/without colon, extra spaces, accents).
FIELD_MAP = {
    "processo": "processo",
    "processo:": "processo",
    "nº convencional": "n_convencional",
    "nº convencional:": "n_convencional",
    "n.º convencional": "n_convencional",
    "relator": "relator",
    "relator:": "relator",
    "descritores": "descritores",
    "descritores:": "descritores",
    "nº do documento": "n_documento",
    "nº do documento:": "n_documento",
    "n.º do documento": "n_documento",
    "data do acordão": "data_sessao",
    "data do acordão:": "data_sessao",
    "data do acórdão": "data_sessao",
    "data do acórdão:": "data_sessao",
    "data da decisão sumária": "data_sessao",
    "data da decisão sumária:": "data_sessao",
    # NOTE: do not alias the bare label "data" — some acórdãos contain
    # nested tables in the texto integral with columns like
    # "Data | Meio pagamento" that would otherwise overwrite the real
    # data_sessao with garbage strings.
    "votação": "votacao",
    "votação:": "votacao",
    "votacao": "votacao",
    "texto integral": "texto_integral",
    "texto integral:": "texto_integral",
    "decisão texto integral": "texto_integral",
    "decisão texto integral:": "texto_integral",
    "decisao texto integral": "texto_integral",
    "decisao texto integral:": "texto_integral",
    "privacidade": "privacidade",
    "privacidade:": "privacidade",
    "meio processual": "meio_processual",
    "meio processual:": "meio_processual",
    "decisão": "decisao_resumo",
    "decisão:": "decisao_resumo",
    "decisao": "decisao_resumo",
    "área temática": "area_tematica",
    "área temática:": "area_tematica",
    "area tematica": "area_tematica",
    "secção": "seccao",
    "secção:": "seccao",
    "seccao": "seccao",
    "sumário": "sumario",
    "sumário:": "sumario",
    "sumário :": "sumario",
    "sumario": "sumario",
    "legislação nacional": "legislacao_nacional",
    "legislação nacional:": "legislacao_nacional",
    "legislacao nacional": "legislacao_nacional",
    "jurisprudência nacional": "jurisprudencia_nacional",
    "jurisprudência nacional:": "jurisprudencia_nacional",
    "jurisprudencia nacional": "jurisprudencia_nacional",
    "legislação comunitária": "legislacao_comunitaria",
    "legislação comunitária:": "legislacao_comunitaria",
    "legislacao comunitaria": "legislacao_comunitaria",
}


def _compute_hash(data: dict) -> str:
    """Compute SHA-256 hash of the content-bearing fields."""
    parts = [
        data.get("sumario", "") or "",
        data.get("texto_integral", "") or "",
        data.get("processo", "") or "",
    ]
    combined = "|".join(parts)
    return hashlib.sha256(combined.encode("utf-8")).hexdigest()


def _extract_doc_id_from_url(url: str) -> Optional[str]:
    """Extract the DGSI document ID from a URL, if present."""
    # URLs typically look like: .../jstj.nsf/<view_id>/<doc_id>
    if not url:
        return None
    parts = url.rstrip("/").split("/")
    if len(parts) >= 2:
        return parts[-1].split("?")[0]
    return None


def parse_acordao(raw_body: bytes, tribunal: str) -> Optional[dict]:
    """Parse a DGSI acordao HTML page into a structured dict.

    Args:
        raw_body: Raw HTTP response body (likely ISO-8859-1 encoded).
        tribunal: Tribunal code (e.g. "STJ").

    Returns:
        Dict with parsed fields, or None if parsing fails.
    """
    html = decode_response(raw_body)
    soup = BeautifulSoup(html, "lxml")

    data = {
        "tribunal": tribunal,
        "processo": None,
        "data_sessao": None,
        "relator": None,
        "votacao": None,
        "meio_processual": None,
        "decisao_resumo": None,
        "area_tematica": None,
        "seccao": None,
        "n_convencional": None,
        "n_documento": None,
        "privacidade": None,
        "sumario": None,
        "texto_integral": None,
        "url_original": None,
        "doc_id": None,
        "hash_conteudo": None,
        "descritores": [],
        "legislacao_nacional": None,
        "jurisprudencia_nacional": None,
        "legislacao_comunitaria": None,
    }

    # DGSI pages use a table layout with label/value pairs in rows.
    # Labels are typically in bold or in the first cell, values in the second.
    rows = soup.find_all("tr")
    for row in rows:
        cells = row.find_all("td")
        if len(cells) < 2:
            continue

        label_cell = cells[0]
        value_cell = cells[1]

        # Get label text, normalize for matching
        label_text = label_cell.get_text(strip=True).lower()
        # Remove trailing colons for lookup, but also try with colon
        label_clean = label_text.rstrip(":").strip()

        field_name = FIELD_MAP.get(label_text) or FIELD_MAP.get(label_clean)
        if not field_name:
            continue

        # Extract value: use full text with whitespace preserved for sumario
        # and texto_integral; stripped text for other fields.
        if field_name in ("sumario", "texto_integral"):
            value = value_cell.get_text(separator="\n").strip()
        else:
            value = value_cell.get_text(separator=" ").strip()

        if not value:
            continue

        # Keep the longer value when a field appears multiple times
        # (e.g. "Texto Integral: S" vs "Decisão Texto Integral: <full text>")
        existing = data.get(field_name)
        if existing and isinstance(existing, str) and len(value) <= len(existing):
            continue

        data[field_name] = value

    # Post-processing

    # Parse date: DGSI uses MM/DD/YYYY format. If parsing fails, set to
    # None — otherwise the raw garbage string would propagate to the
    # SQL INSERT and crash on the DATE column (saw "Meio pagamento" land
    # in this field on a few TCAN acórdãos with mis-aligned HTML).
    if data["data_sessao"]:
        parsed = parse_date(data["data_sessao"])
        if parsed:
            data["data_sessao"] = parsed
        else:
            logger.warning(
                "Acordao %s/%s has unparseable data_sessao %r; setting to NULL.",
                data.get("tribunal"), data.get("processo"), data["data_sessao"],
            )
            data["data_sessao"] = None

    # Fallback: DGSI ocasionalmente publica ano mangled (ex.: "0201-06-29"
    # em vez de "2017-06-29"). A data real está no fim do texto integral.
    if data["data_sessao"] and data["data_sessao"][:4].isdigit() and int(data["data_sessao"][:4]) < 1000:
        recovered = extract_decision_date_from_text(data.get("texto_integral") or "")
        if recovered:
            logger.warning(
                "Acordao %s/%s: data_sessao mangled (%s) — recovered from texto: %s",
                data.get("tribunal"), data.get("processo"),
                data["data_sessao"], recovered,
            )
            data["data_sessao"] = recovered
        else:
            logger.warning(
                "Acordao %s/%s: data_sessao mangled (%s) e sem marker no texto — NULL.",
                data.get("tribunal"), data.get("processo"),
                data["data_sessao"],
            )
            data["data_sessao"] = None

    # Normalize relator name
    if data["relator"]:
        data["relator"] = normalize_relator(data["relator"])

    # Split descritores. Cada tribunal usa o seu separador:
    #   STJ/TRC/TRP/... usam `<br>` -> get_text() preserva os \n no texto.
    #   TCAN agrega tudo numa linha separada por " - " (verificado em
    #   3 fixtures do dgsi.pt/jtcn.nsf — ver crawler/fixtures/tcan/).
    # Se split por \n devolver 1 elemento E houver " - " no conteúdo,
    # cai para split por " - ". Edge case: descritores STJ legítimos não
    # contêm " - " rodeado de espaços, então o fallback é seguro.
    #
    # Devolve pares (raw, normalized): raw preserva acentos/capitalização
    # para display em `descritores.nome`; normalized vai para
    # `nome_normalizado` (chave UNIQUE de lookup).
    raw_descritores = data.get("descritores", "")
    if isinstance(raw_descritores, str) and raw_descritores:
        lines = raw_descritores.replace("\r", "").split("\n")
        parts = [line.strip() for line in lines if line.strip()]
        if len(parts) == 1 and " - " in parts[0]:
            parts = [p.strip() for p in parts[0].split(" - ") if p.strip()]
        data["descritores"] = [
            (p, normalize_descritor(p))
            for p in parts
        ]
    elif not raw_descritores:
        data["descritores"] = []

    # Compute content hash
    data["hash_conteudo"] = _compute_hash(data)

    # Skip items that have no processo (essential field)
    if not data["processo"]:
        logger.warning("Parsed acordao has no processo number, skipping.")
        return None

    return data

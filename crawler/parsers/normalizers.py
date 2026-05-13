import logging
import re
from typing import Optional

from dateutil import parser as dateutil_parser
from unidecode import unidecode

logger = logging.getLogger(__name__)


def normalize_descritor(raw: str) -> str:
    """Normalize a descritor string for consistent storage and lookup.

    Applies: unidecode (remove accents) -> lowercase -> strip whitespace.

    Args:
        raw: Raw descritor text from the parsed HTML.

    Returns:
        Normalized descritor string.
    """
    if not raw:
        return ""
    return unidecode(raw).lower().strip()


def normalize_relator(raw: str) -> str:
    """Normalize a relator (judge) name.

    Strips extra whitespace, normalizes case to title case,
    and removes common suffixes like "(Relator)".

    Args:
        raw: Raw relator name from the parsed HTML.

    Returns:
        Normalized relator name.
    """
    if not raw:
        return ""
    name = raw.strip()
    # Remove parenthetical notes like "(Relator)"
    name = re.sub(r"\s*\(.*?\)\s*", " ", name)
    # Collapse multiple spaces
    name = re.sub(r"\s+", " ", name).strip()
    # Title case, but keep Portuguese prepositions lowercase
    words = name.split()
    prepositions = {"de", "da", "do", "das", "dos", "e"}
    normalized_words = []
    for i, word in enumerate(words):
        if i > 0 and word.lower() in prepositions:
            normalized_words.append(word.lower())
        else:
            normalized_words.append(word.capitalize())
    return " ".join(normalized_words)


def parse_date(raw: str) -> Optional[str]:
    """Parse a DGSI date string to ISO-8601 format (YYYY-MM-DD).

    DGSI primarily uses MM/DD/YYYY, but some entries use DD-MM-YYYY
    or DD/MM/YYYY. This function tries multiple formats.

    Args:
        raw: Raw date string from the parsed HTML.

    Returns:
        ISO-formatted date string (YYYY-MM-DD), or None on failure.
    """
    if not raw:
        return None

    raw = raw.strip()

    # Try explicit formats first (most common DGSI format: MM/DD/YYYY)
    formats = [
        "%m/%d/%Y",  # 01/15/2024 (DGSI primary)
        "%d/%m/%Y",  # 15/01/2024 (alternative)
        "%d-%m-%Y",  # 15-01-2024
        "%Y-%m-%d",  # 2024-01-15 (already ISO)
        "%d.%m.%Y",  # 15.01.2024
    ]

    for fmt in formats:
        try:
            dt = __import__("datetime").datetime.strptime(raw, fmt)
            return dt.strftime("%Y-%m-%d")
        except ValueError:
            continue

    # Fallback: use dateutil parser (handles many formats, but may be ambiguous)
    try:
        dt = dateutil_parser.parse(raw, dayfirst=False)
        return dt.strftime("%Y-%m-%d")
    except (ValueError, OverflowError):
        logger.warning("Could not parse date: '%s'", raw)
        return None


MONTHS_PT = {
    "janeiro": 1, "fevereiro": 2, "marco": 3, "março": 3, "abril": 4,
    "maio": 5, "junho": 6, "julho": 7, "agosto": 8,
    "setembro": 9, "outubro": 10, "novembro": 11, "dezembro": 12,
}


def extract_decision_date_from_text(texto: str) -> Optional[str]:
    """Find the decision date inside the body of an acordão.

    DGSI occasionally publishes acordãos with a mangled year in the
    metadata field (e.g., 0201-06-29 in vez de 2017-06-29). A data real
    quase sempre aparece no fim do texto integral, junto às assinaturas
    ("Cidade, DD de Mês de AAAA" ou "Cidade, DD/MM/AAAA").

    Estratégia: procurar todas as datas candidatas nos últimos 3000
    caracteres e devolver a que aparece mais perto do fim do texto
    (data de decisão tende a vir antes das assinaturas, não nas citações).
    """
    if not texto:
        return None

    # Procuramos no texto inteiro: a data da decisão pode aparecer
    # antes de footnotes longos (caso TCAS/00664/05). O filtro por
    # marker de cidade abaixo desempata.
    tail = texto
    candidates: list[tuple[int, str]] = []

    def _maybe_add(pos: int, year: int, month: int, day: int) -> None:
        if not (1 <= day <= 31 and 1 <= month <= 12 and 1990 <= year <= 2100):
            return
        candidates.append((pos, f"{year:04d}-{month:02d}-{day:02d}"))

    # "DD de Mês de AAAA"
    for m in re.finditer(
        r"(\d{1,2})\s+de\s+([A-Za-zçÇãÃéÉêÊóÓ]+)\s+de\s+(\d{4})",
        tail,
    ):
        month = MONTHS_PT.get(m.group(2).lower())
        if month:
            _maybe_add(m.start(), int(m.group(3)), month, int(m.group(1)))

    # "DD/MM/AAAA", "DD-MM-AAAA", "DD.MM.AAAA" (also 3-dig year like "013").
    # Lookbehind/ahead evitam matches dentro de "2017/10/26" como "17/10/26".
    for m in re.finditer(r"(?<!\d)(\d{1,2})[/.-](\d{1,2})[/.-](\d{2,4})(?!\d)", tail):
        day, month, year_raw = int(m.group(1)), int(m.group(2)), int(m.group(3))
        # 2-3 digit year → assume 2000s (00-30 = 2000-2030; otherwise skip)
        if year_raw < 100:
            year = 2000 + year_raw if year_raw <= 30 else 1900 + year_raw
        elif year_raw < 1000:
            year = 2000 + (year_raw % 100) if year_raw % 100 <= 30 else None
        else:
            year = year_raw
        if year:
            _maybe_add(m.start(), year, month, day)

    # "AAAA/MM/DD"
    for m in re.finditer(r"(?<!\d)(\d{4})[/.-](\d{1,2})[/.-](\d{1,2})(?!\d)", tail):
        _maybe_add(m.start(), int(m.group(1)), int(m.group(2)), int(m.group(3)))

    if not candidates:
        return None

    # Preferir candidatos imediatamente precedidos por uma cidade portuguesa
    # ("Lisboa, 26/09/2006") — isto distingue a data da decisão de datas
    # citadas em footnotes (que não vêm precedidas por uma cidade).
    cities_pat = re.compile(
        r"(Lisboa|Porto|Coimbra|Guimarães|Évora|Faro|Bragança|Viseu|Aveiro|Beja|"
        r"Castelo Branco|Funchal|Leiria|Madeira|Portalegre|Santarém|Setúbal|"
        r"Viana do Castelo|Vila Real|Ponta Delgada),\s*$",
        re.IGNORECASE,
    )
    with_city = [c for c in candidates if cities_pat.search(tail[:c[0]])]
    if not with_city:
        # Sem marker de cidade não há forma fiável de distinguir a data
        # da decisão de citações em footnotes — preferimos NULL a um
        # palpite errado.
        return None

    # Posição mais à frente → mais perto das assinaturas
    with_city.sort(key=lambda c: c[0])
    return with_city[-1][1]

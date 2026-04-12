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

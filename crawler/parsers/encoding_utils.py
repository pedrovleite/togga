import logging
import re

logger = logging.getLogger(__name__)


def decode_response(raw_body: bytes) -> str:
    """Decode a raw HTTP response body from ISO-8859-1 to a Python str.

    DGSI.pt pages are served as ISO-8859-1 (Latin-1) but sometimes contain
    a meta charset declaration. This function attempts to detect the encoding
    from the HTML meta tag and falls back to ISO-8859-1, then UTF-8.

    Args:
        raw_body: Raw bytes from the HTTP response.

    Returns:
        Decoded string (UTF-8 compatible).
    """
    if not raw_body:
        return ""

    # Try to detect charset from HTML meta tag
    # Look in the first 2048 bytes (enough for the <head>)
    head_bytes = raw_body[:2048]
    try:
        head_text = head_bytes.decode("ascii", errors="ignore")
    except Exception:
        head_text = ""

    charset = None
    # Match <meta charset="..."> or <meta http-equiv="Content-Type" content="...charset=...">
    match = re.search(r'charset[="\s]+([a-zA-Z0-9_-]+)', head_text, re.IGNORECASE)
    if match:
        charset = match.group(1).strip().lower()

    # Try detected charset first
    if charset:
        try:
            return raw_body.decode(charset)
        except (UnicodeDecodeError, LookupError):
            logger.debug("Failed to decode with detected charset '%s'.", charset)

    # Fallback chain: ISO-8859-1 (never fails for single-byte), then UTF-8
    try:
        return raw_body.decode("iso-8859-1")
    except UnicodeDecodeError:
        pass

    try:
        return raw_body.decode("utf-8", errors="replace")
    except UnicodeDecodeError:
        return raw_body.decode("latin-1")

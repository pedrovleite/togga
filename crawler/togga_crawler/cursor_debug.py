"""Story 1.1 — Debug logging para diagnosticar cursor jump (FR-A1).

Activado por env `CURSOR_DEBUG=1`. Sem essa flag, `emit()` é no-op puro
(zero overhead). NDJSON files: `${TOGGA_LOG_DIR:-/var/log/togga}/
cursor-debug-{YYYY-MM-DD}.log`. Cleanup do >30d é feito pelo
`overnight-crawl.sh` (Story 1.1 AC #5).

Output usado pela RCA `cursor-jump-rca.md` (Story 1.2) para correlacionar
cada persist com o `picked_href` e `response_from_cache` do next-page.
"""
from __future__ import annotations

import json
import logging
import os
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

_ENABLED: bool | None = None
_LOCK = threading.Lock()


def is_enabled() -> bool:
    global _ENABLED
    if _ENABLED is None:
        _ENABLED = os.environ.get("CURSOR_DEBUG", "0").strip() == "1"
    return _ENABLED


def new_run_id() -> str:
    return uuid.uuid4().hex[:12]


def _log_path() -> Path:
    log_dir = Path(os.environ.get("TOGGA_LOG_DIR", "/var/log/togga"))
    log_dir.mkdir(parents=True, exist_ok=True)
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    return log_dir / f"cursor-debug-{today}.log"


def emit(event: str, *, spider: str, run_id: str, **fields: Any) -> None:
    """Append one NDJSON record. No-op se CURSOR_DEBUG != 1."""
    if not is_enabled():
        return
    record = {
        "ts": datetime.now(timezone.utc).isoformat(timespec="milliseconds"),
        "spider": spider,
        "event": event,
        "run_id": run_id,
        **fields,
    }
    try:
        line = json.dumps(record, ensure_ascii=False, default=str)
    except (TypeError, ValueError):
        logger.exception("cursor_debug: failed to serialize record")
        return
    try:
        with _LOCK:
            with open(_log_path(), "a", encoding="utf-8") as fh:
                fh.write(line + "\n")
    except OSError as e:
        logger.warning("cursor_debug: write failed (%s)", e)


def response_from_cache(response) -> bool:
    """Scrapy `HttpCacheMiddleware` adiciona o flag 'cached' à response."""
    flags = getattr(response, "flags", None) or []
    return "cached" in flags

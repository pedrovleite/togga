"""Lógica pura de decisão de cursor mode (backfill vs delta-only).

Story 1.1 do PRD backfill-efficiency. Função separada (sem deps de
Scrapy/DB) torna a decisão testável standalone. Decisão depende de:

- `coverage_pct` (count em DB / estimated_universe_size)
- `had_full_pass` (Story 4.2 — DB-driven, 2 runs consecutivos)
- `DELTA_ONLY_ENABLED` (env flag — permite rollback rápido sem redeploy)
- `LOOKBACK_BUFFER` (margem para apanhar re-publicações tardias)
"""

from __future__ import annotations

DEFAULT_DELTA_THRESHOLD_PCT = 95.0
DEFAULT_LOOKBACK_BUFFER = 500


def compute_cursor_mode(
    *,
    last_start: int,
    coverage_pct: float | None,
    had_full_pass: bool,
    delta_only_enabled: bool = True,
    threshold_pct: float = DEFAULT_DELTA_THRESHOLD_PCT,
    lookback_buffer: int = DEFAULT_LOOKBACK_BUFFER,
) -> tuple[int, str]:
    """Devolve `(cursor_start, mode)`.

    `mode` ∈ {"delta", "backfill"}.

    Regra:
        if coverage_pct >= threshold AND had_full_pass AND delta_only_enabled:
            cursor_start = max(0, last_start - lookback_buffer)
            mode = "delta"
        else:
            cursor_start = last_start
            mode = "backfill"

    `coverage_pct is None` (universo desconhecido) força backfill.
    `had_full_pass=False` força backfill (rede de segurança — não
    fazer delta antes de confirmar que esgotámos o índice).
    `delta_only_enabled=False` força backfill (kill-switch para
    rollback rápido — Story 4.4).
    """
    if (
        delta_only_enabled
        and had_full_pass
        and coverage_pct is not None
        and coverage_pct >= threshold_pct
    ):
        return max(0, last_start - lookback_buffer), "delta"
    return last_start, "backfill"

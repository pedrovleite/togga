"""Story 4.3: lógica de detecção de spiders em re-scan inútil.

Função pura — recebe lista de runs (cada uma com inserts_new,
updates_changed, scraped) e devolve decisão de flag.

Regras:
- pct_util de uma run = (inserts_new + updates_changed) / scraped.
- Run conta como "inútil" se pct_util < threshold (default 10%).
- Spider é flagged se as últimas N runs (default 3) consecutivas são
  inúteis. Reset de consecutive quando uma run é >= threshold.
- Runs com scraped=0 não contam para nenhum lado (skipped).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence

DEFAULT_THRESHOLD = 0.10
DEFAULT_CONSECUTIVE = 3


@dataclass
class RunStats:
    inserts_new: int
    updates_changed: int
    scraped: int


def pct_util(run: RunStats) -> float | None:
    if run.scraped <= 0:
        return None
    return (run.inserts_new + run.updates_changed) / run.scraped


def compute_consecutive_useless(
    runs: Sequence[RunStats],
    threshold: float = DEFAULT_THRESHOLD,
) -> int:
    """Conta runs *mais recentes* consecutivas com pct_util < threshold.

    `runs` deve vir ordenado da mais recente para a mais antiga (DESC).
    Para a contagem assim que encontra uma run útil OU sem dados.
    """
    n = 0
    for r in runs:
        p = pct_util(r)
        if p is None:
            break  # run sem dados quebra a sequência (conservador)
        if p >= threshold:
            break
        n += 1
    return n


def should_flag(
    runs: Sequence[RunStats],
    threshold: float = DEFAULT_THRESHOLD,
    consecutive_needed: int = DEFAULT_CONSECUTIVE,
) -> tuple[bool, int]:
    """Devolve `(flag, consecutive)`. Útil para escrever em DB."""
    consecutive = compute_consecutive_useless(runs, threshold)
    return (consecutive >= consecutive_needed, consecutive)

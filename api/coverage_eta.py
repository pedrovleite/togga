"""Story 3.2: cálculo de ETA para 50%, 80% e 100% de cobertura.

Função pura — recebe métricas calculadas, devolve milestones.

Estratégia de rate fallback: prefere o ritmo mais recente disponível
(3d → 7d → 14d → insufficient_data). 3d capta mudanças recentes
(deploy de delta-only ontem deveria reflectir-se hoje); 7d e 14d
suavizam ruído.

ETA = ceil((target_count - current_count) / rate_per_day) days.
Se current >= target → eta_date é hoje, days_remaining=0.
Se rate=0 ou todos os rates None → milestone marca insufficient_data.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
from math import ceil
from typing import Literal, Optional


@dataclass
class Milestone:
    pct: int
    eta_date: Optional[date]  # None se insufficient_data
    days_remaining: Optional[int]
    rate_used: Literal["3d", "7d", "14d", "insufficient_data"]
    target_count: int
    reached: bool  # True se current_count >= target


DEFAULT_MILESTONES = (50, 80, 100)


def pick_rate(
    rate_3d: Optional[float],
    rate_7d: Optional[float],
    rate_14d: Optional[float],
) -> tuple[Optional[float], Literal["3d", "7d", "14d", "insufficient_data"]]:
    """Devolve o primeiro rate > 0 disponível ou (None, 'insufficient_data')."""
    if rate_3d is not None and rate_3d > 0:
        return rate_3d, "3d"
    if rate_7d is not None and rate_7d > 0:
        return rate_7d, "7d"
    if rate_14d is not None and rate_14d > 0:
        return rate_14d, "14d"
    return None, "insufficient_data"


def compute_eta(
    current_count: int,
    total_universe: int,
    rate_3d: Optional[float],
    rate_7d: Optional[float],
    rate_14d: Optional[float],
    today: date,
    milestones: tuple[int, ...] = DEFAULT_MILESTONES,
) -> list[Milestone]:
    """Devolve milestones por pct ordem crescente."""
    rate, rate_label = pick_rate(rate_3d, rate_7d, rate_14d)
    out: list[Milestone] = []
    for pct in milestones:
        target = ceil(total_universe * pct / 100)
        if current_count >= target:
            out.append(Milestone(
                pct=pct, eta_date=today, days_remaining=0,
                rate_used=rate_label, target_count=target, reached=True,
            ))
            continue
        if rate is None:
            out.append(Milestone(
                pct=pct, eta_date=None, days_remaining=None,
                rate_used="insufficient_data", target_count=target, reached=False,
            ))
            continue
        days = ceil((target - current_count) / rate)
        out.append(Milestone(
            pct=pct,
            eta_date=today + timedelta(days=days),
            days_remaining=days,
            rate_used=rate_label,
            target_count=target,
            reached=False,
        ))
    return out

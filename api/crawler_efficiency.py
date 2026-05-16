"""Story 3.1: cálculo do `% útil` a partir da MV `mv_crawler_efficiency`.

Função pura — recebe os rows da MV (1 por dia, últimos 14d) e devolve
`(sparkline_14d, pct_util_7d)`. Extraída para poder ser testada sem
montar FastAPI + asyncpg.

A média 7d é ponderada por `scraped` (mais robusto que mean dos
pct_util diários — não enviesa quando um dia teve só 2 hits).
"""

from __future__ import annotations

from datetime import date, timedelta
from typing import Mapping, Sequence


def compute_efficiency_metrics(
    days_map: Mapping[date, Mapping[str, float | int | None]],
    today: date,
    window_days: int = 14,
    avg_window: int = 7,
) -> tuple[list[float | None], float | None]:
    """Devolve (sparkline_<window_days>, pct_util_<avg_window>d).

    `days_map`: dict[date, row]; cada row tem `pct_util`, `inserts_new`,
    `updates_changed`, `scraped` (chaves opcionais, robusto a Nones).

    `sparkline`: lista com `window_days` entradas, oldest first. Cada
    entrada é o `pct_util` desse dia (float 0..1) ou None se sem runs.

    `pct_util_avg_window`: weighted average dos últimos `avg_window`
    dias da janela. None se nenhum dia tem `scraped > 0`.
    """
    day_range = [today - timedelta(days=i) for i in range(window_days - 1, -1, -1)]

    sparkline: list[float | None] = []
    for d in day_range:
        row = days_map.get(d)
        if row and row.get("pct_util") is not None:
            sparkline.append(float(row["pct_util"]))
        else:
            sparkline.append(None)

    last_n_days = day_range[-avg_window:]
    sum_util = 0
    sum_scraped = 0
    for d in last_n_days:
        row = days_map.get(d)
        if row and row.get("scraped"):
            sum_util += (row.get("inserts_new") or 0) + (row.get("updates_changed") or 0)
            sum_scraped += row["scraped"]
    pct_util = (sum_util / sum_scraped) if sum_scraped else None

    return sparkline, pct_util

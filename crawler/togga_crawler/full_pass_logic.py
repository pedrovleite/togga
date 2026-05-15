"""Lógica pura de decisão de `full_pass` para spiders DGSI.

Story 4.2 do PRD backfill-efficiency. Manter como módulo puro (sem
import Scrapy/psycopg2) torna a decisão testável standalone — não é
preciso instanciar um spider real nem mockar DB.
"""

from __future__ import annotations


def compute_full_pass_decision(
    *,
    new_start: int,
    inserts_this_run: int,
    prev_consecutive: int,
    universe_size,  # int | None
    had_full_pass: bool,
    reached_end_hint: bool = False,
) -> tuple[int, bool]:
    """Devolve `(new_consecutive_zero_inserts, should_mark_full_pass)`.

    Semântica:

    - `reached_end` = OR de dois sinais:
        1. universo conhecido E `new_start >= universe_size` (DB-driven)
        2. `reached_end_hint` — sinal do spider que detectou
           natural-end-of-index (sem mais páginas), independente do
           universe estimate. Necessário quando o universo está
           overestimated (auto-discover ainda não correu).
    - reached_end + inserts > 0 → reset `consecutive` a 0
      (encontraste algo novo no fim, ainda há trabalho).
    - reached_end + inserts == 0 → incrementa `consecutive`
      (nada novo neste pass; precisa de outro para confirmar).
    - !reached_end → não toca `consecutive`
      (run incompleto não conta — não chegou ao fim do índice).
    - Marca `full_pass` apenas se reached_end E consecutive ≥ 2
      E ainda não estava marcado (evita touch repetido em DB).
    """
    reached_end = reached_end_hint or (
        universe_size is not None and new_start >= universe_size
    )
    if reached_end:
        new_consecutive = 0 if inserts_this_run > 0 else prev_consecutive + 1
    else:
        new_consecutive = prev_consecutive
    should_mark = reached_end and new_consecutive >= 2 and not had_full_pass
    return new_consecutive, should_mark

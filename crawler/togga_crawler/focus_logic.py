"""Lógica pura de selecção/ordenação de spiders para overnight-crawl.

Story 1.2 do PRD backfill-efficiency. Função pura testável standalone.

Regras (em ordem de aplicação):

1. **Override por env** — `FOCUS_TRIBUNAIS_OVERRIDE="sta trl"` bypassa
   tudo (debug/emergência).
2. **Cobertura overall ≥ 70%** — inclui todos os spiders excepto os
   que estão em "delta-only" (cov ≥ 95% + had_full_pass), porque
   esses já estão a ser tratados pelo modo delta automaticamente.
3. **Cobertura overall < 70%** — foco: só tribunais com cov < 70%,
   ordenados por cobertura ascendente (os mais atrasados primeiro)
   e depois staleness (`last_run_finished_at` ascendente).

Spiders extras (tc_official) ficam sempre no fim (não estão em
`crawl_cursor`, têm a sua própria lógica).
"""

from __future__ import annotations

from typing import Iterable

# Spiders fora de `crawl_cursor` (mecanismos próprios). Sempre no fim
# da lista — usam crawl slots mas não são candidatos a foco dinâmico.
EXTRA_SPIDERS = ["tc_official"]

# Quando overall coverage ≥ este valor, deixamos de focar agressivamente.
FOCUS_THRESHOLD_PCT = 70.0

# Acima deste threshold, o spider está em "delta-only mode" (Story 1.1).
DELTA_THRESHOLD_PCT = 95.0


def compute_focused_spiders(
    rows: Iterable[dict],
    overall_coverage_pct: float,
) -> list[str]:
    """Devolve a ordem dos spiders a correr no overnight.

    `rows` é uma lista de dicts (uma por tribunal) com keys:
      - `tribunal` (str): código (e.g. "STA")
      - `coverage_pct` (float): % de cobertura
      - `had_full_pass` (bool)
      - `last_run_finished_at_epoch` (int|float|None): timestamp para staleness

    A função é determinística e idempotente — nenhum side effect.
    """
    rows_list = list(rows)

    if overall_coverage_pct >= FOCUS_THRESHOLD_PCT:
        # Sem foco agressivo — todos excepto delta-only.
        # Delta-only já progride no overnight via Phase delta + cursor
        # displaced; não vale a pena gastar slot dedicado.
        focused = [
            r for r in rows_list
            if not (r["coverage_pct"] >= DELTA_THRESHOLD_PCT and r["had_full_pass"])
        ]
    else:
        # Foco: tribunais com cov < 70%. Os já cobertos saem do overnight
        # (são apanhados pelo daily-update do topo).
        focused = [r for r in rows_list if r["coverage_pct"] < FOCUS_THRESHOLD_PCT]

    # Ordenar: cobertura asc (os mais atrasados primeiro), depois
    # staleness asc (os que correram há mais tempo primeiro).
    focused.sort(
        key=lambda r: (
            r.get("coverage_pct", 0),
            r.get("last_run_finished_at_epoch") or 0,
        )
    )

    spiders = [r["tribunal"].lower() for r in focused]
    spiders.extend(EXTRA_SPIDERS)
    return spiders

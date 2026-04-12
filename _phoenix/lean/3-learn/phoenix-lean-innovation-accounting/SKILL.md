---
name: phoenix-lean-innovation-accounting
description: Track progress toward product-market fit using innovation accounting — a framework for measuring learning velocity instead of traditional financial metrics. Use leap-of-faith metrics, per-cohort tracking, and learning milestones.
---

# Innovation Accounting

## Workflow

1. **Establish baseline** — Measure current state with the MVP (where are we now?)
2. **Tune the engine** — Each experiment attempts to improve metrics from baseline toward the ideal
3. **Decide** — After several cycles, are we converging on the ideal? If not, pivot

## Three Stages

### Stage 1 — Establish Baseline
- Launch MVP
- Measure starting values for key metrics (activation, retention, revenue per user)
- This is the "before" snapshot

### Stage 2 — Tune the Engine
- Each Build-Measure-Learn cycle tries to improve one metric
- Track per cohort, not aggregate
- Compare each cohort's metrics to the previous one

### Stage 3 — Pivot or Persevere
- Are cohort metrics improving cycle over cycle?
- If yes → persevere (keep tuning)
- If no → pivot (change strategy)

## Innovation Accounting Dashboard

```markdown
# Innovation Accounting — {{product_name}}

## Baseline (Cycle 1)
| Metric | Value |
|---|---|
| Activation | {{pct}}% |
| Week-1 Retention | {{pct}}% |
| Revenue/User | ${{val}} |

## Cohort Progress
| Cycle | Cohort Size | Activation | Retention | Revenue/User | Δ from Baseline |
|---|---|---|---|---|---|
| 1 | {{n}} | {{pct}}% | {{pct}}% | ${{val}} | — |
| 2 | {{n}} | {{pct}}% | {{pct}}% | ${{val}} | +{{Δ}}% |
| 3 | {{n}} | {{pct}}% | {{pct}}% | ${{val}} | +{{Δ}}% |

## Learning Velocity
- Hypotheses tested: {{count}}
- Validated: {{count}}
- Invalidated: {{count}}
- Pivots: {{count}}

## Verdict
[Converging / Stagnating / Declining] → [Persevere / Pivot]
```

## Rules

- Always compare cohorts, never aggregate totals
- Learning velocity (hypotheses tested per cycle) is itself a metric
- Innovation accounting replaces traditional revenue/growth metrics until product-market fit

## Governance

- CONST-004: Only actionable, per-cohort metrics
- CONST-001: Verdicts backed by data

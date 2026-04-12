---
name: phoenix-spiral-risk-analysis
description: Analyze risks with probability and impact scoring, prioritize by risk score, and recommend mitigation strategies. The core analytical skill of the Spiral methodology.
---

# Risk Analysis

## Workflow

1. **Load risk register** — All identified risks for this spiral
2. **Score probability** — How likely is this risk to materialize? (1-5)
3. **Score impact** — If it materializes, how bad is it? (1-5)
4. **Calculate risk score** — Probability × Impact (1-25)
5. **Classify** — Critical (≥20), High (15-19), Medium (8-14), Low (≤7)
6. **Assign mitigation strategy** — For each Critical and High risk
7. **Update register** — Save to `{{planning_artifacts}}/spiral-{{n}}/risk-register.md`

## Probability Scale

| Score | Label | Description |
|---|---|---|
| 1 | Rare | < 10% chance |
| 2 | Unlikely | 10-30% chance |
| 3 | Possible | 30-50% chance |
| 4 | Likely | 50-80% chance |
| 5 | Almost Certain | > 80% chance |

## Impact Scale

| Score | Label | Description |
|---|---|---|
| 1 | Negligible | Minor inconvenience, no schedule/cost impact |
| 2 | Minor | Small delay or cost increase, workaround available |
| 3 | Moderate | Noticeable delay/cost, requires re-planning |
| 4 | Major | Significant delay/cost, threatens spiral objectives |
| 5 | Catastrophic | Project failure, safety issue, or irrecoverable loss |

## Mitigation Strategies

| Strategy | When to Use |
|---|---|
| **Avoid** | Change the plan to eliminate the risk entirely |
| **Transfer** | Shift risk to a third party (insurance, outsourcing) |
| **Mitigate** | Reduce probability or impact (prototyping, redundancy) |
| **Accept** | Acknowledge and monitor — for low-score risks only |

## Governance

- CONST-001: Critical and High risks must have mitigation strategies assigned
- CONST-002: Critical risks require prototyping before the spiral advances

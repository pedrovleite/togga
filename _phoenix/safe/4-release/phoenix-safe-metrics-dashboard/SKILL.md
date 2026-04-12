---
name: phoenix-safe-metrics-dashboard
description: Define and maintain a SAFe metrics dashboard — track flow, quality, predictability, and business outcomes at team, ART, and portfolio levels.
---

# Metrics Dashboard

## Workflow

1. **Select level** — Team, ART, portfolio, or solution
2. **Identify metrics** — Choose from the categories below
3. **Define targets** — Set thresholds (green/yellow/red)
4. **Collect data** — Pull from iteration results, CI/CD, and business KPIs
5. **Visualize** — Build the dashboard artifact
6. **Review cadence** — Team: every iteration; ART: every PI; Portfolio: quarterly
7. **Save** — Write to `{{planning_artifacts}}/dashboards/metrics-{{level}}.md`

## Metric Categories

### Flow Metrics
| Metric | Description | Target |
|---|---|---|
| Flow Distribution | % of features, defects, risks, debt | Balanced |
| Flow Velocity | Features completed per time period | Trending up |
| Flow Time | Time from idea to production | Trending down |
| Flow Load | WIP at each stage | Within limits |
| Flow Efficiency | Active time / total time | > 25% |

### Quality Metrics
| Metric | Description | Target |
|---|---|---|
| Defect Trend | Defects found per iteration | Trending down |
| Test Coverage | % of code covered by automated tests | > 80% |
| Escaped Defects | Defects found in production | Near zero |

### Predictability Metrics
| Metric | Description | Target |
|---|---|---|
| PI Predictability | Achieved / committed objectives | 80-100% |
| Velocity Variance | Std dev of velocity across iterations | Low |

### Business Outcomes
| Metric | Description | Target |
|---|---|---|
| Feature Cycle Time | Idea to production for features | Trending down |
| Customer Satisfaction | NPS or survey score | Trending up |
| Business Value Delivered | Value points achieved per PI | Trending up |

## Governance

- CONST-005: Metrics must be transparent and visible to all levels
- CONST-001: Use metrics to inform, not punish — they drive improvement

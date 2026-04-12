---
name: phoenix-lean-define-metrics
description: Define actionable metrics for an experiment — distinguish vanity metrics from actionable ones, set up the pirate metrics funnel (AARRR), and ensure every metric is tied to a hypothesis.
---

# Define Metrics

## Workflow

1. **Review hypothesis** — What prediction are we testing?
2. **Identify metric type** — Which pirate metric is most relevant?
3. **Define primary metric** — The one number that answers the hypothesis
4. **Define guardrail metrics** — Metrics that must not degrade
5. **Set threshold** — What value = success? (set before experiment)
6. **Check for vanity** — Is this metric actionable, accessible, auditable?
7. **Save** — Write to `{{planning_artifacts}}/metrics/metrics-{{hypothesis_id}}.md`

## Pirate Metrics (AARRR)

| Metric | Question | Example |
|---|---|---|
| **Acquisition** | How do users find us? | Landing page visits |
| **Activation** | Do users have a great first experience? | Completed onboarding |
| **Retention** | Do users come back? | Week-2 return rate |
| **Revenue** | Do users pay? | Conversion to paid |
| **Referral** | Do users tell others? | Invites sent per user |

## Vanity vs. Actionable

| Vanity (avoid) | Actionable (use) |
|---|---|
| Total users | New users per cohort |
| Page views | Conversion rate |
| Total revenue | Revenue per user per cohort |
| Downloads | Active usage after 7 days |

## Rules

- Every metric must answer a specific question tied to the hypothesis
- Set the success threshold *before* running the experiment
- Prefer rate/ratio metrics over cumulative totals
- Always include at least one guardrail metric

## Governance

- CONST-004: Only actionable metrics drive decisions
- CONST-002: Metrics must be tied to a hypothesis

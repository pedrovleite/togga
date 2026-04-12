---
name: phoenix-kanban-retrospective
description: Kanban retrospective — analyze bottlenecks, blocked items, and improvement opportunities. Use periodically to improve your flow.
---

# Kanban Retrospective

## Workflow

1. **Generate metrics** — Run `phoenix-kanban-metrics` for current period
2. **Analyze board history**:
   - Cards that exceeded P85 lead time — why?
   - Cards that were blocked — root causes?
   - Columns that hit WIP limits most often — bottleneck?
   - Cards that bounced back — quality issue?
3. **Facilitate reflection** — Ask the user:
   - "What flowed well this period?"
   - "Where did work get stuck?"
   - "What surprised you?"
4. **Identify improvements** — Propose 1-3 actionable experiments:
   - Each experiment has: hypothesis, metric to track, duration
   - Small changes only — one variable at a time
5. **Record actions** — Write retrospective to planning artifacts
6. **Update agent memory** — Add patterns to `learned-patterns.yaml`

## Retrospective Format

```
Kanban Retrospective — {{date}}
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Period: {{start}} to {{end}}

## Metrics Summary
(from phoenix-kanban-metrics)

## What Flowed Well
- ...

## Where We Got Stuck
- ...

## Improvement Experiments
1. Hypothesis: ...
   Metric: ...
   Duration: ...

## Actions
- [ ] Action 1
- [ ] Action 2
```

## Frequency

- Recommended: every 2 weeks or after every 10 completed cards (whichever comes first)
- Not time-boxed — unlike Scrum, Kanban retros happen when there's enough data

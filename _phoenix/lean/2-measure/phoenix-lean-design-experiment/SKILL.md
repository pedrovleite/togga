---
name: phoenix-lean-design-experiment
description: Design a rigorous experiment to validate or invalidate a hypothesis. Define control and treatment, sample size, duration, and success criteria before running.
---

# Design Experiment

## Workflow

1. **State hypothesis** — Link to the hypothesis being tested
2. **Choose experiment type**:
   - **A/B Test** — Two variants, random assignment
   - **Cohort Analysis** — Compare groups over time
   - **Funnel Analysis** — Measure drop-off at each step
   - **Survey / Interview** — Qualitative validation
   - **Smoke Test** — Fake door, measure intent
3. **Define groups** — Control (current) vs. treatment (change)
4. **Calculate sample size** — Enough to reach statistical significance
5. **Set duration** — How long to run before analyzing
6. **Document** — Save to `{{planning_artifacts}}/experiments/experiment-{{id}}.md`

## Experiment Template

```markdown
# Experiment {{id}}

**Hypothesis**: {{hypothesis_id}}
**Type**: A/B test | cohort | funnel | survey | smoke test
**Primary Metric**: [metric name]
**Threshold**: [value]

## Design
- **Control**: [what users see without the change]
- **Treatment**: [what users see with the change]
- **Sample Size**: [minimum per group]
- **Duration**: [timeframe]
- **Randomization**: [method]

## Guardrail Metrics
- [metric that must not degrade]

## Status
- [ ] Designed
- [ ] Approved
- [ ] Running
- [ ] Data collected
- [ ] Analyzed
```

## Rules

- Never change the experiment mid-flight (invalidates results)
- Sample size must be determined upfront (no peeking and stopping early)
- One primary metric per experiment; others are secondary

## Governance

- CONST-002: Experiment must test a specific hypothesis
- CONST-004: Primary metric must be actionable

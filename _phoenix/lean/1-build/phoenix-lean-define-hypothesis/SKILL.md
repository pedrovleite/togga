---
name: phoenix-lean-define-hypothesis
description: Write a testable, falsifiable hypothesis that links a belief about customers to a measurable prediction. Every Build-Measure-Learn cycle starts here.
---

# Define Hypothesis

## Workflow

1. **State the belief** — What do we believe about customers, their problem, or our solution?
2. **Identify the assumption** — What must be true for this belief to hold?
3. **Write the prediction** — A measurable outcome we expect if the assumption is correct
4. **Set the threshold** — The minimum metric value that validates the hypothesis
5. **Define the timeframe** — When will we have enough data to judge?
6. **Save** — Write to `{{planning_artifacts}}/hypotheses/hypothesis-{{id}}.md`

## Hypothesis Template

```markdown
# Hypothesis {{id}}

**Belief**: We believe that [customer segment] has [problem/need].
**Assumption**: [specific assumption being tested]
**Prediction**: If we [build/do X], then [measurable outcome Y] will happen.
**Threshold**: Success = [metric] ≥ [value] within [timeframe].
**Falsification**: If [metric] < [value] after [timeframe], the hypothesis is invalidated.

**Status**: draft | testing | validated | invalidated
**Cycle**: {{cycle_number}}
```

## Examples

- "We believe freelancers struggle to find clients. If we build a matching MVP, ≥10% of signups will request a match within 7 days."
- "We believe users abandon checkout due to complexity. If we reduce steps from 5 to 2, conversion will increase by ≥15%."

## Rules

- A hypothesis must be falsifiable — if you can't fail, it's not a hypothesis
- One hypothesis per cycle; don't test multiple at once
- Threshold must be set *before* running the experiment (no post-hoc justification)

## Governance

- CONST-002: Every cycle requires a hypothesis before building
- CONST-004: Threshold must be an actionable metric

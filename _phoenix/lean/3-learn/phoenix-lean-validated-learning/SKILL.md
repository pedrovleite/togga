---
name: phoenix-lean-validated-learning
description: Document a validated learning — what we now know to be true (or false) based on experiment evidence. Validated learnings are the primary output of the Build-Measure-Learn cycle.
---

# Validated Learning

## Workflow

1. **Identify the learning** — What did the experiment prove or disprove?
2. **Link evidence** — Which experiment(s) and data support this?
3. **State the insight** — Clear, concise statement of what we learned
4. **Impact on business model** — Does this change the Lean Canvas?
5. **Next action** — What does this learning imply for the next cycle?
6. **Save** — Append to `{{planning_artifacts}}/validated-learnings.md`

## Validated Learning Format

```markdown
## Learning {{id}} — Cycle {{cycle_number}}

**Date**: {{date}}
**Hypothesis**: {{hypothesis_id}}
**Experiment**: {{experiment_id}}
**Result**: Validated | Invalidated

**Insight**: [One clear sentence: what we now know]

**Evidence**:
- Primary metric: [value] vs. threshold [value]
- p-value: [value], significant: yes/no

**Impact on Business Model**:
- [Which Lean Canvas box changes, if any]

**Next Action**: Persevere (test next assumption) | Pivot ([type])
```

## Examples

- "Users do NOT abandon checkout due to step count — our 2-step checkout had no significant impact on conversion (p=0.34). The problem is elsewhere."
- "Freelancers actively seek matching services — 18% of visitors clicked 'Find a Client' (threshold was 10%). Value hypothesis validated."

## Rules

- A validated learning must cite specific experiment data
- Both validations and invalidations are valuable — document both
- Learnings accumulate; never delete old learnings

## Governance

- CONST-001: Learnings must be evidence-based
- CONST-005: Learnings inform pivot/persevere decisions

---
name: phoenix-spiral-plan-next-iteration
description: Plan the next spiral iteration — incorporate stakeholder feedback, updated risk register, and lessons learned into objectives and scope for the next cycle.
---

# Plan Next Iteration

## Workflow

1. **Inputs** — Cycle review, stakeholder feedback, updated risk register
2. **Assess graduation** — Are graduation criteria met? If yes → graduate
3. **Identify focus** — What is the top priority for the next spiral?
4. **Draft objectives** — Primary and secondary objectives for spiral {{n+1}}
5. **Adjust constraints** — Budget, schedule, or team changes
6. **Update risk register** — Carry forward open risks, add new ones from feedback
7. **Save** — Write to `{{planning_artifacts}}/spiral-{{n+1}}/plan.md`

## Next Iteration Plan Template

```markdown
# Spiral {{n+1}} — Plan

**Preceded by**: Spiral {{n}} ([result summary])
**Focus**: [Primary area of focus]

## Objectives (draft — to be refined in Q1)
1. [Objective 1]
2. [Objective 2]

## Constraint Changes
- [Any budget, schedule, or team changes from spiral {{n}}]

## Carried-Forward Risks
| Risk ID | Description | Score | Mitigation Status |
|---|---|---|---|
| R-{{id}} | [desc] | [score] | [status] |

## New Inputs from Stakeholder Review
- [Feedback item 1] → [how it affects next spiral]
- [Feedback item 2] → [how it affects next spiral]

## Expected Outcome
[What we expect to achieve — paper prototype? working prototype? operational system?]
```

## Rules

- Always check graduation criteria before planning another spiral
- The next spiral's objectives should target the current top risks
- Incorporate stakeholder feedback — do not ignore it
- If graduation criteria are met, transition to the graduation skill

## Governance

- CONST-005: Graduation criteria must be checked before starting a new spiral
- CONST-003: Stakeholder feedback must be incorporated
- CONST-001: Next spiral targets the highest remaining risks

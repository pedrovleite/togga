---
name: phoenix-spiral-define-objectives
description: Define objectives for the current spiral iteration — what must this cycle achieve in terms of risk reduction, feature delivery, and knowledge gained?
---

# Define Objectives

## Workflow

1. **Review context** — Previous spiral results, remaining risks, stakeholder feedback
2. **Set primary objective** — The single most important outcome for this spiral
3. **Set secondary objectives** — Additional goals (2-4)
4. **Link to risks** — Which risks will these objectives address?
5. **Define success criteria** — Measurable conditions for "objective met"
6. **Save** — Write to `{{planning_artifacts}}/spiral-{{n}}/objectives.md`

## Objectives Template

```markdown
# Spiral {{n}} — Objectives

**Primary Objective**: [The most important outcome]
**Success Criterion**: [Measurable condition]

## Secondary Objectives
| # | Objective | Risk Addressed | Success Criterion |
|---|-----------|---------------|-------------------|
| 1 | [Obj] | R-{{id}} | [Criterion] |
| 2 | [Obj] | R-{{id}} | [Criterion] |

## Context
- Previous spiral achieved: [summary]
- Top remaining risks: [list]
- Stakeholder priorities: [list]
```

## Rules

- Each spiral must have exactly one primary objective
- Objectives must address the highest-priority risks (CONST-001)
- Objectives are scoped to what can realistically be achieved in one spiral
- Success criteria are set before work begins, not after

## Governance

- CONST-001: Risk-driven — objectives target the highest risks
- CONST-004: Each spiral must produce measurable advancement

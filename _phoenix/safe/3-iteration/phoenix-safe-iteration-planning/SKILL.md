---
name: phoenix-safe-iteration-planning
description: Plan an iteration — decompose features into stories, estimate, assign, and commit to an iteration goal. Use at the start of each iteration within a PI.
---

# Iteration Planning

## Workflow

1. **Review PI objectives** — What features need progress this iteration?
2. **Check capacity** — Team availability, velocity, holidays
3. **Select stories** — Pull from the team backlog in priority order
4. **Decompose** — Break large stories into tasks if needed
5. **Estimate** — Story points or hours per task
6. **Commit** — State the iteration goal; team agrees on scope
7. **Save plan** — Write to `{{planning_artifacts}}/pi-{{pi_id}}/iterations/iteration-{{n}}.md`

## Iteration Plan Format

```markdown
# Iteration {{n}} Plan

**Iteration Goal**: [One-sentence description]
**Capacity**: [X story points]
**Dates**: [Start] → [End]

## Stories
| # | Story | Points | Owner | Status |
|---|-------|--------|-------|--------|
| 1 | [Name] | 5 | Dev-A | Planned |
| 2 | [Name] | 3 | Dev-B | Planned |

## Risks
- [Risk 1]
```

## Rules

- Never plan beyond team capacity (respect sustainable pace)
- Include both business stories and enabler stories
- Leave ~10% buffer for unplanned work
- Iteration goal must tie to PI objectives

## Governance

- CONST-001: Iteration work aligns with PI plan
- CONST-003: Every story must have acceptance criteria

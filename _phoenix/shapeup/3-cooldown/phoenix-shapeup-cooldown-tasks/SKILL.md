---
name: phoenix-shapeup-cooldown-tasks
description: Plan and execute cooldown tasks — the 2-week period between cycles for bug fixes, technical debt, exploration, and personal development. Cooldown is unstructured time, not sprint zero.
---

# Cooldown Tasks

## Workflow

1. **Collect inputs** — Bugs from the cycle, tech debt items, exploration ideas
2. **Categorize**:
   - **Bug fixes** — Issues found during or after the cycle
   - **Technical debt** — Cleanup, refactoring, dependency updates
   - **Exploration** — Prototype ideas, research, learning
   - **Personal** — Skill development, tooling improvements
3. **Prioritize** — Critical bugs first, then team choice
4. **Execute** — Work through items at a sustainable pace
5. **Save** — Write to `{{planning_artifacts}}/cycles/cycle-{{n}}/cooldown.md`

## Cooldown Plan Format

```markdown
# Cooldown — Cycle {{n}}

**Period**: {{start}} → {{end}}

## Bug Fixes
| Bug | Severity | Owner | Status |
|---|---|---|---|
| [Bug 1] | Critical | [person] | Fixed |
| [Bug 2] | Medium | [person] | Deferred |

## Technical Debt
- [ ] [Item 1]
- [ ] [Item 2]

## Exploration
- [ ] [Prototype idea A]
- [ ] [Research topic B]

## Personal Development
- [ ] [Learning goal]
```

## Rules

- Cooldown is NOT for starting the next cycle's work early
- Cooldown is NOT for overflow work from the build cycle
- The mix of bug fixes, tech debt, and exploration is up to the team
- Critical bugs take priority; everything else is team's choice

## Governance

- CONST-005: Cooldown is sacred — bugs, tech debt, exploration, recovery only

---
name: phoenix-spiral-review-cycle
description: Review the completed spiral iteration — assess what was achieved against objectives, how risks changed, what was learned, and whether the project is on track.
---

# Review Cycle

## Workflow

1. **Compare objectives vs. results** — Were primary and secondary objectives met?
2. **Risk delta** — How did the risk register change?
   - Risks resolved this spiral
   - Risks that increased or emerged
   - Overall risk score trend (decreasing = healthy)
3. **Prototype outcomes** — What did prototypes reveal?
4. **Quality status** — Verification results summary
5. **Lessons learned** — What went well, what didn't
6. **Save** — Write to `{{planning_artifacts}}/spiral-{{n}}/cycle-review.md`

## Cycle Review Template

```markdown
# Cycle Review — Spiral {{n}}

## Objectives Assessment
| Objective | Target | Achieved | Notes |
|---|---|---|---|
| [Primary] | [criterion] | Yes / No | [detail] |
| [Secondary 1] | [criterion] | Yes / No | [detail] |

## Risk Delta
| Metric | Previous Spiral | This Spiral | Trend |
|---|---|---|---|
| Total risks | {{n}} | {{n}} | ↓ ↑ → |
| Critical risks | {{n}} | {{n}} | ↓ ↑ → |
| Resolved this spiral | — | {{n}} | — |
| New this spiral | — | {{n}} | — |

## Prototype Learnings
- [Learning 1]
- [Learning 2]

## Lessons Learned
| What Went Well | What Didn't | Action |
|---|---|---|
| [Item] | [Item] | [Action] |
```

## Rules

- Honest assessment — do not inflate progress
- Risk trend is the primary health indicator in Spiral
- Lessons learned must produce actionable items, not just observations

## Governance

- CONST-004: Review must demonstrate measurable advancement
- CONST-001: Risk trend is the primary indicator of progress

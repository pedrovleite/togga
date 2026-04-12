---
name: phoenix-safe-pi-review
description: Conduct a PI review — assess progress against PI objectives, gather stakeholder feedback, and capture lessons learned at the end of a PI boundary.
---

# PI Review

## Workflow

1. **Compile results** — Which PI objectives were achieved vs. missed?
2. **Calculate predictability** — Achieved objectives / committed objectives × 100
3. **Stakeholder walkthrough** — Present the PI increment to business stakeholders
4. **Gather feedback** — Satisfaction, change requests, new priorities
5. **Capture lessons** — What helped? What hindered?
6. **Write report** — Save to `{{planning_artifacts}}/pi-{{pi_id}}/pi-review.md`

## PI Review Format

```markdown
# PI Review — PI {{pi_id}}

**Period**: [Start date] → [End date]
**Predictability**: {{pct}}%

## Objectives Summary
| # | Objective | Committed | Achieved | Delta |
|---|-----------|-----------|----------|-------|
| 1 | [Obj] | Yes | Yes | — |
| 2 | [Obj] | Yes | No | [reason] |

## Key Accomplishments
- [Accomplishment 1]
- [Accomplishment 2]

## Stakeholder Feedback
- [Feedback 1]
- [Feedback 2]

## Lessons Learned
| What went well | What didn't | Action |
|---|---|---|
| [Item] | [Item] | [Action] |
```

## Governance

- CONST-005: Results must be transparently shared with all stakeholders
- CONST-001: Lessons feed into the next PI plan

---
name: phoenix-shapeup-cycle-review
description: Review the completed cycle — what shipped, what was cut, how hill charts evolved, and what was learned. Feeds into the next shaping and betting cycle.
---

# Cycle Review

## Workflow

1. **What shipped** — List all scopes that were completed
2. **What was cut** — Nice-to-haves or scopes that were dropped
3. **Hill chart evolution** — How did scopes progress over the cycle?
4. **Bugs found** — Summary from bug smash
5. **Lessons learned** — What went well, what to improve
6. **Unfinished business** — Anything that might need re-pitching
7. **Save** — Write to `{{planning_artifacts}}/cycles/cycle-{{n}}/cycle-review.md`

## Cycle Review Format

```markdown
# Cycle Review — Cycle {{n}}

**Period**: {{start}} → {{end}}

## Shipped
| Bet | Scopes Shipped | Scopes Cut | Outcome |
|---|---|---|---|
| [Pitch A] | 4/5 | 1 (nice-to-have) | Shipped ✓ |
| [Pitch B] | 3/3 | 0 | Shipped ✓ |

## Cut Scopes
| Scope | Reason | Re-pitch? |
|---|---|---|
| [Scope X] | Nice-to-have, ran out of time | Maybe |

## Hill Chart Summary
- [Pitch A]: All core scopes downhill by week 4, cut 1 nice-to-have
- [Pitch B]: Scope C stuck uphill until week 3, then rapid progress after re-approach

## Bug Smash Summary
- Fixed: {{count}}
- Accepted: {{count}}
- Re-pitch: {{count}}

## Lessons Learned
| What Went Well | What to Improve |
|---|---|
| [Item] | [Item] |

## Input for Next Cycle
- [Ideas or raised issues for shaping consideration]
```

## Rules

- The review is lightweight — not a formal ceremony
- Focus on outcomes, not process compliance
- Lessons feed into future shaping, not into a retrospective backlog
- Unfinished scopes are not carried forward — they must be re-pitched

## Governance

- CONST-003: Unchosen/unfinished work is not carried forward
- CONST-001: Cycle review respects the time boundary

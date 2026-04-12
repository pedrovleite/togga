---
name: phoenix-shapeup-bet-table
description: Run the betting table — senior stakeholders review pitches and decide which ones to bet on for the next cycle. Unchosen pitches are discarded (no backlog). This is the commitment ceremony.
---

# Betting Table

## Workflow

1. **Gather pitches** — All shaped pitches for this cycle
2. **Review each pitch** — Problem, appetite, solution, rabbit holes
3. **Evaluate fit** — Does this pitch align with current priorities?
4. **Decide — bet or pass**:
   - **Bet**: This pitch gets a team for the cycle
   - **Pass**: This pitch is discarded (can be re-pitched later)
5. **Assign teams** — Which builder + designer pair gets each bet?
6. **Commit** — No changes after the betting table concludes
7. **Save** — Write to `{{planning_artifacts}}/cycles/cycle-{{n}}/bets.md`

## Betting Table Format

```markdown
# Betting Table — Cycle {{n}}

**Date**: {{date}}
**Attendees**: [decision-makers]

## Bets
| Pitch | Appetite | Team | Rationale |
|---|---|---|---|
| [Pitch A] | 6 weeks | Builder-1 + Designer-1 | [why this matters now] |
| [Pitch B] | 2 weeks | Builder-2 | [why this matters now] |

## Passed
| Pitch | Reason |
|---|---|
| [Pitch C] | Not a priority this cycle |
| [Pitch D] | Needs more shaping |

## Capacity
- Available teams: {{count}}
- Bets placed: {{count}}
- Remaining capacity: [any unallocated team capacity]
```

## Rules

- Unchosen pitches are **discarded**, not deferred (CONST-003: no backlog)
- If a pitch is still relevant next cycle, it must be re-pitched (possibly reshaped)
- Betting table participants are limited to decision-makers (CEO, CTO, senior product)
- Once bets are placed, they cannot be changed mid-cycle
- A team can only work on one bet at a time

## Governance

- CONST-003: No backlog — betting, not planning
- CONST-002: Only shaped pitches can be bet on
- CONST-004: Once bet, teams have full autonomy

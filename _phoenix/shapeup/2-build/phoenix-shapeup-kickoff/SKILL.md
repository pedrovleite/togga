---
name: phoenix-shapeup-kickoff
description: Kick off the build cycle — assign teams to bets, share pitches, and let teams start discovering scopes. The kickoff is lightweight — no detailed planning, just enough context to begin.
---

# Kickoff

## Workflow

1. **Share bets** — Announce which pitches were bet on and which teams are assigned
2. **Distribute pitches** — Each team gets their pitch document
3. **Set the clock** — Cycle starts now, ends in {{cycle_length}}
4. **Team reads pitch** — Builder and Designer study the pitch together
5. **Begin scope discovery** — Teams start mapping scopes (next skill)
6. **Save** — Write to `{{planning_artifacts}}/cycles/cycle-{{n}}/kickoff.md`

## Kickoff Format

```markdown
# Cycle {{n}} Kickoff

**Start Date**: {{date}}
**End Date**: {{date}} ({{cycle_length}})
**Cooldown**: {{cooldown_start}} → {{cooldown_end}}

## Bets
| Pitch | Team |
|---|---|
| [Pitch A] | Builder-1 + Designer-1 |
| [Pitch B] | Builder-2 |

## Reminders
- Teams have full autonomy during the cycle
- Progress is tracked via hill charts, not status meetings
- If you hit a rabbit hole, cut scope — don't ask for more time
- Cooldown starts on [date], no matter what
```

## Rules

- Kickoff is lightweight — no sprint planning, no task breakdown
- Teams read the pitch and start working — that's it
- No status meetings are scheduled during the cycle
- The Shaper is available for questions but does not direct the work

## Governance

- CONST-004: Autonomy starts at kickoff
- CONST-002: Only shaped, bet-on work enters the cycle

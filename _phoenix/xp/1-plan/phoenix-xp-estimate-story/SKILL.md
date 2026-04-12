---
name: phoenix-xp-estimate-story
description: Estimate stories using ideal engineering days — how long would this take with zero interruptions? Use during release and iteration planning.
---

# Estimate Story

## Workflow

1. **Present story** — Title, description, acceptance tests
2. **Estimate in ideal days** — Uninterrupted, focused work:
   - 0.5 — Trivial, well-understood
   - 1 — Small, straightforward
   - 2 — Moderate complexity
   - 3 — Complex — consider splitting
   - 5+ — Too large — MUST split
3. **Record estimate** — Update story card
4. **Flag large stories** — > 3 ideal days → recommend split to customer

## Estimation Rules

- Estimates are by the developer, not the customer
- Customer chooses scope; developers estimate effort
- If uncertain → do a spike first (time-boxed investigation)
- Estimates are not commitments — they're planning inputs
- Never pad estimates — use velocity to convert ideal → real

## Velocity

- Track how many ideal days of stories completed per iteration
- Use rolling average (last 3 iterations) for planning
- Velocity naturally accounts for interruptions, meetings, etc.

## Governance

- CONST-005: Sustainable pace — honest estimates, no heroics
- Customer decides priority, developers decide estimates

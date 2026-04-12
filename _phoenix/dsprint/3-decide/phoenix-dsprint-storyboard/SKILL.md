---
name: phoenix-dsprint-storyboard
description: Create the storyboard — a step-by-step blueprint of the prototype to be built on Day 4. The storyboard translates the winning sketch into a testable user flow.
---

# Storyboard

## Workflow

1. **Start with the entry point** — How does the user arrive? (search result, ad, email, direct URL)
2. **Walk through the flow** — 5-15 frames showing each step the user takes
3. **Use the winning sketch** — The storyboard is the winning sketch expanded into a flow
4. **Add detail** — Enough detail that the Maker can build it on Day 4 without guessing
5. **Decider approves** — The storyboard is the contract for Day 4
6. **Save** — Write to `{{planning_artifacts}}/dsprint/storyboard.md`

## Storyboard Format

```markdown
# Storyboard — Day 3

## Entry Point
**How the user arrives**: [search / email / direct link / etc.]

## Frames
| # | Frame | Description | User Action | What They See |
|---|---|---|---|---|
| 1 | Landing | User arrives at... | Reads headline | [Content] |
| 2 | Explore | User clicks... | Clicks [button] | [Next screen] |
| 3 | Core | User interacts with... | [Action] | [Response] |
| 4 | Result | User sees... | Reviews result | [Outcome] |
| 5 | Exit | User completes... | [Final action] | [Confirmation] |

## Key Interactions
- Frame 3 is the critical moment — this tests our sprint question
- [Any special interaction detail]

## Decider Approved
- [x] Decider reviewed and approved this storyboard
```

## Rules

- The storyboard is the ONLY reference for Day 4 — if it's not in the storyboard, it's not in the prototype
- Keep it linear — one path through the experience (no branching for a 5-day sprint)
- The entry point matters — start the test where a real user would start
- The Decider approves the storyboard before Day 4 begins

## Governance

- CONST-004: Decider approves the storyboard
- CONST-005: The storyboard defines the prototype scope — nothing more

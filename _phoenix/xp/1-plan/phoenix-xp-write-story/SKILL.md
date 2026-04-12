---
name: phoenix-xp-write-story
description: Write an XP user story — small, valuable, estimable, with customer-defined acceptance tests. Use when adding work items.
---

# Write XP Story

## Workflow

1. **Collect story** — From customer in plain language:
   - Title (action-oriented, concise)
   - Description (1-3 sentences of context)
   - Acceptance tests (customer-language conditions)
2. **Validate** — XP story rules:
   - Small enough for 1-3 ideal days
   - Valuable to the user (not a technical task)
   - Testable with concrete acceptance criteria
   - Independent (minimally coupled to other stories)
3. **Assign ID** — Sequential: `ST-NNN`
4. **Add to map** — Place in story map under appropriate activity/task
5. **Present card** — Show formatted story

## XP Story Card

```
ST-NNN: [Title]

[1-3 sentence description]

Acceptance Tests:
- When [action], then [expected result]
- When [action], then [expected result]

Priority: [1-High / 2-Medium / 3-Low]
Estimate: [pending]
```

## XP vs Traditional Stories

- No "As a... I want... So that..." required (though acceptable)
- Focus on the conversation, not the card
- Card is a reminder of a conversation, not a spec
- Acceptance tests are written by the customer, not the developer

## Governance

- CONST-006: Must trace to a customer need
- CONST-002: Keep it simple — card + conversation + confirmation

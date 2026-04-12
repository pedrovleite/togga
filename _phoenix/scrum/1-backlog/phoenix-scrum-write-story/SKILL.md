---
name: phoenix-scrum-write-story
description: Write a user story with acceptance criteria, priority, and dependencies. Use when adding new work to the product backlog.
---

# Write User Story

## Workflow

1. **Collect story details**:
   - Role (As a...)
   - Capability (I want...)
   - Value (So that...)
   - Acceptance criteria (Given/When/Then — minimum 2)
   - Priority: Must / Should / Could / Won't
   - Dependencies (other stories this depends on)
   - Notes / technical context
2. **Validate story** — INVEST criteria:
   - **I**ndependent — Can be developed without other stories
   - **N**egotiable — Details can be discussed
   - **V**aluable — Delivers user/business value
   - **E**stimable — Team can estimate it
   - **S**mall — Fits within a sprint
   - **T**estable — Acceptance criteria are verifiable
3. **Assign ID** — Sequential: `US-NNN`
4. **Add to backlog** — Append to product-backlog.md in priority order
5. **Present story** — Show formatted story card

## Story Card Format

```
US-NNN: [Title]
Priority: [Must/Should/Could/Won't]

As a [role],
I want [capability],
So that [business value].

Acceptance Criteria:
1. Given [context], When [action], Then [outcome]
2. Given [context], When [action], Then [outcome]

Dependencies: [US-XXX, US-YYY] or None
Notes: ...
```

## Governance

- CONST-005: Story must trace to a requirement
- SURF-005: Story must have acceptance criteria before entering a sprint

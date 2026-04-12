---
name: phoenix-kanban-dev-card
description: Implement a card from pull to done — the core development workflow. Use when working on a card.
---

# Develop Card

## Workflow

1. **Pull card** — Ensure card is in "In Progress" (run `phoenix-kanban-pull-card` if needed)
2. **Read card** — Load card details, acceptance criteria, dependencies
3. **Create branch** — `card/{card-id}-{short-title}`
4. **Plan implementation** — Break into sub-tasks if needed
5. **Implement** — Write code following acceptance criteria:
   - Read existing code for context
   - Follow project conventions
   - Write tests alongside code
   - Commit frequently with clear messages
6. **Self-review** — Before moving to Review:
   - All acceptance criteria met?
   - Tests passing?
   - Lint clean?
   - No unnecessary changes?
7. **Update card** — Mark implementation complete, move to Review column
8. **Create handoff** — If another agent will review, create handoff artifact

## Commit Convention

```
[CARD-NNN] Brief description

- Detail of change
- Another detail

Co-Developed-By: Phoenix AI
```

## Governance

- CONST-001: Card must be on the board
- CONST-002: Must be within WIP limit of In Progress column
- CONST-004: Must meet exit criteria before moving to Review
- CONST-005: No work beyond what the card specifies

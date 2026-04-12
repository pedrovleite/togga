---
name: phoenix-kanban-review-card
description: Review a completed card against definition of done and quality standards. Use when a card reaches the Review column.
---

# Review Card

## Workflow

1. **Load card** — Read card details and acceptance criteria
2. **Load handoff** — If handoff artifact exists, read context from previous agent
3. **Review checklist**:
   - [ ] All acceptance criteria met
   - [ ] Tests passing (unit + integration)
   - [ ] Lint/format clean
   - [ ] No unrelated changes
   - [ ] Code follows project conventions
   - [ ] No security issues
   - [ ] Documentation updated if needed
4. **Verdict**:
   - **PASS** → Move card to Done column
   - **MINOR** → Approve with comments, move to Done
   - **FAIL** → Move card back to In Progress with clear feedback
5. **Update board** — Record column transition and timestamp
6. **Update metrics** — Card completion contributes to throughput

## Review Criteria

| Category | Check |
|----------|-------|
| Correctness | Meets acceptance criteria exactly |
| Quality | Tests, lint, no regressions |
| Scope | No gold-plating, no missing items |
| Conventions | Follows project standards |

## Governance

- CONST-004: Exit criteria for Review must be met before moving to Done
- STUCK-003: If card bounces back more than once, escalate

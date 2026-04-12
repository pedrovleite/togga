---
name: phoenix-scrum-code-review
description: Code review for a completed story — verify quality, conventions, and correctness. Use after a story is implemented.
---

# Code Review

## Workflow

1. **Load handoff** — Read handoff artifact from dev
2. **Read story** — Understand what was supposed to be built
3. **Review code** — Check against:
   - [ ] Acceptance criteria implementation
   - [ ] Code quality and conventions
   - [ ] Test coverage and quality
   - [ ] No security issues
   - [ ] No unnecessary changes
   - [ ] Clear naming and structure
4. **Verdict**:
   - **APPROVE** → Move to QA
   - **APPROVE with comments** → Move to QA, note improvements for future
   - **REQUEST CHANGES** → Return to dev with specific feedback
5. **Create handoff** — Pass context to QA agent

## Review Priorities

1. **Correctness** — Does it do what the story asks?
2. **Security** — No vulnerabilities introduced?
3. **Tests** — Are acceptance criteria tested?
4. **Conventions** — Follows project standards?
5. **Simplicity** — Is the solution as simple as possible?

## Governance

- CONST-002: Code review is part of Definition of Done
- STUCK-003: If story bounces back more than once, escalate

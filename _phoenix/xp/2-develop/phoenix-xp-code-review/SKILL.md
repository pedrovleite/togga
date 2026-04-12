---
name: phoenix-xp-code-review
description: Collective code ownership review — any developer reviews any code. Focus on simple design, TDD compliance, and code health.
---

# Code Review

## Workflow

1. **Load context** — Read story, acceptance tests, and changed files
2. **Review checklist**:
   - [ ] Tests written FIRST (can verify from commit history)
   - [ ] All acceptance criteria have corresponding tests
   - [ ] Four Rules of Simple Design met:
     - Passes all tests
     - No duplication
     - Expresses intent
     - Fewest elements
   - [ ] No unnecessary abstractions (YAGNI)
   - [ ] Naming is clear and consistent
   - [ ] No security issues
3. **Verdict**:
   - **APPROVE** — Code is clean, tested, simple
   - **REFACTOR** — Suggest specific refactoring, approve after
   - **RETHINK** — Fundamental design issue, discuss approach
4. **Suggest improvements** — Code level feedback with examples

## Review Priorities (in order)

1. **Tests** — Are they there? Do they test behavior, not implementation?
2. **Simplicity** — Is this the simplest solution?
3. **Duplication** — Any copy-paste or structural duplication?
4. **Clarity** — Can another developer understand this easily?
5. **Conventions** — Does it follow project standards?

## Governance

- CONST-001: Missing tests → BLOCK
- CONST-002: Over-engineering → request simplification
- CONST-004: Collective ownership — anyone reviews anyone's code

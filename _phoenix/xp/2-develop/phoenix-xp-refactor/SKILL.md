---
name: phoenix-xp-refactor
description: Refactoring workflow — improve code design without changing external behavior. Use when code smells are detected.
---

# Refactoring

## Prerequisites

- ALL tests are GREEN before starting
- Clear identification of the code smell to address

## Workflow

1. **Identify smell** — What's wrong?
   - Duplication
   - Long method / function
   - Poor naming
   - High coupling
   - Deep nesting
   - Feature envy
   - Primitive obsession
2. **Ensure green** — Run all tests. Must pass. If not, fix first.
3. **Small step** — Apply ONE refactoring move:
   - Extract method/function
   - Rename variable/function
   - Inline variable
   - Move function
   - Replace conditional with polymorphism
   - Extract class/module
4. **Run tests** — Must still be green
5. **Commit** — `[ST-NNN] Refactor: [what was improved]`
6. **Repeat** — More smells? Go to step 1. Otherwise, done.

## Rules

- **Never refactor on red** — Tests must pass before and after
- **One step at a time** — Don't combine refactorings
- **Behavior unchanged** — Refactoring changes structure, not behavior
- **If tests break → revert** — Immediately return to last green

## When to Refactor

- In the REFACTOR step of TDD (every cycle)
- Before adding a new feature to a messy area
- When a code smell is detected during code review
- When understanding the code is difficult

## Governance

- CONST-002: Refactoring TOWARDS simple design, not away from it
- STUCK-003: If refactoring introduces test failures repeatedly → revert

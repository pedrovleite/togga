---
name: phoenix-xp-tdd-cycle
description: Red-Green-Refactor TDD cycle — write a failing test, make it pass with minimal code, then refactor. The heart of XP development.
---

# TDD Cycle

## The Three Steps

### 🔴 RED — Write a Failing Test
1. Read the next acceptance criterion or task
2. Write the smallest test that could fail
3. Run the test — confirm it FAILS
4. If it passes without new code → test is wrong or feature already exists

### 🟢 GREEN — Make It Pass
1. Write the MINIMUM code to make the test pass
2. Don't worry about elegance — just make it green
3. Run ALL tests — must be green
4. Commit: `[ST-NNN] Green: [what the test verifies]`

### 🔵 REFACTOR — Clean Up
1. Look for code smells (duplication, long methods, poor names)
2. Improve structure WITHOUT changing behavior
3. Run ALL tests — must still be green
4. Commit: `[ST-NNN] Refactor: [what was improved]`

## Repeat

Go back to RED. Pick the next behavior to test.

## Rules

- **Never write production code without a failing test**
- **Never write more than enough code to pass the test**
- **Refactor only when green**
- **If stuck, revert to last green and try again**
- **Small steps — the smaller the better**

## TDD Rhythm

```
🔴 Write test → Run → FAIL
🟢 Write code → Run → PASS
🔵 Refactor  → Run → PASS
🔴 Next test → ...
```

## Anti-patterns

- Writing all tests first → loses the feedback loop
- Skipping refactor → accumulates technical debt
- Writing too much code in GREEN → over-engineering (SURF-002)
- Test that tests implementation, not behavior → brittle tests

## Governance

- CONST-001: Test-first is sacred
- CONST-002: Simplest code to pass
- SURF-001: Missing test → BLOCK

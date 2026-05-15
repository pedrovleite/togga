---
name: phoenix-tdd-loop
description: Red-green-refactor TDD loop enforced as the default implementation workflow. Use when implementing any feature, bugfix, or refactor — no production code without a failing test first.
agent_owner: dev
phase: 4-implementation
source:
  origin: awesome-skills
  upstream_name: test-driven-development
  upstream_date: 2026-02-27
---

# TDD Loop

Test-driven development as a non-negotiable default for production code. Write the test first, watch it fail, write minimal code to pass, refactor. Loop. The iron law: **no production code without a failing test first**.

## Prerequisites
- Story has acceptance criteria (testable, not vague)
- Repo has a working test runner (e.g. Vitest, Jest, pytest)
- [[phoenix-testing-patterns]] applied for unit-test conventions

## When to use
- Implementing a new feature or behaviour
- Fixing a bug (reproduce as failing test first, then fix)
- Refactoring (tests pin behaviour; refactor without changing them)
- Hardening an under-tested module before significant changes

## When NOT to use
- Throwaway prototypes that will be deleted within hours (ask first)
- Pure configuration files (declarative, no logic)
- Generated code (test the generator, not the output)
- One-shot data migrations (test the transform with sample data, but the loop pattern is overkill)

## The iron law

```
NO PRODUCTION CODE WITHOUT A FAILING TEST FIRST.
```

If you write code before the test: **delete it**. Don't keep it as reference. Don't adapt it while writing tests. Don't look at it. Implement fresh from the tests. Period.

> *"Skip TDD just this once"* is rationalisation. Stop.

## Workflow (per acceptance criterion)

1. **RED** — write the smallest test that captures the criterion. Run it.
2. **Verify RED** — confirm the test fails with the expected message. A failing test for the wrong reason is worse than no test.
3. **GREEN** — write the minimum code to pass. Hardcode if the test is too narrow; the next test forces the generalisation.
4. **Verify GREEN** — all tests pass, not just the new one. No regressions.
5. **REFACTOR** — improve the code without changing behaviour. Tests stay green throughout. Stop when "good enough" — don't gold-plate.
6. **Commit** — atomic commit with message "feat: <criterion>" or "fix: <bug>". One criterion → one commit.
7. **Next** — pick the next acceptance criterion. Loop until story is done.

## Output
No standalone artifact — this is a *workflow*, not a *document*. Output is committed source code + passing tests in the project repo.

## Handoff
- → [[phoenix-code-review]]: review the diffs once the story's criteria are all GREEN
- → [[phoenix-qa-loop]]: integration / E2E pass after unit coverage is solid
- → [[phoenix-testing-patterns]]: when stuck on test design, consult patterns

## Principles
- **Smallest failing test wins** — never write 3 assertions when 1 isolates the failure
- **GREEN means GREEN** — flaky test = broken. Fix the flakiness before next RED
- **Refactor moves**: rename, extract, inline, move, simplify. Not "rewrite"
- **One reason to change** per test — coupling tests to multiple behaviours hurts later
- **Test names describe behaviour**, not implementation: `accepts_iso_8601_dates` not `parses_with_regex_X`

## Anti-patterns
- Writing production code "to inform" the test (a.k.a. cheating)
- Skipping RED because "I know it'll fail"
- Refactoring while RED — only refactor on GREEN
- Tests that depend on order or shared mutable state
- Asserting on implementation details (private methods, internal collaborators) instead of observable behaviour
- "I'll add tests later" — there is no later

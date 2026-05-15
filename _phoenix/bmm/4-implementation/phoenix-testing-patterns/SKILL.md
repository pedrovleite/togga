---
name: phoenix-testing-patterns
description: Unit and integration testing patterns — AAA structure, factories, mocking, fixtures. Use when establishing test conventions, designing test suites, or unsticking a test that's hard to write.
agent_owner: qa
phase: 4-implementation
source:
  origin: awesome-skills
  upstream_name: testing-patterns
  upstream_date: 2026-02-27
---

# Testing Patterns

Reusable patterns for unit and integration tests: how to structure (AAA), how to build inputs (factories), how to isolate (mocks and seams), how to handle async, how to keep tests fast. Complements [[phoenix-tdd-loop]] (the workflow) and [[phoenix-e2e-testing-patterns]] (the user-flow layer).

## Prerequisites
- Project has a test runner (Vitest, Jest, pytest, JUnit, etc.)
- Source code is testable (or refactor first — see Anti-patterns)

## When to use
- Setting up the first test suite in a new project
- Adding tests to a previously-untested module
- A test is too painful to write — the pain signals a design problem
- Defining team conventions to prevent test rot
- Debugging flaky tests (most flakiness is patterns, not luck)

## When NOT to use
- E2E / user-journey tests → use [[phoenix-e2e-testing-patterns]]
- Workflow questions ("when do I write the test?") → use [[phoenix-tdd-loop]]
- Pure manual / exploratory testing — patterns here assume automated suite

## The three layers
| Layer | What it tests | Speed | Coverage target |
|---|---|---|---|
| **Unit** | Single function / class in isolation | ms | ~80% of business logic |
| **Integration** | 2+ collaborators across a real boundary (DB, HTTP) | tens of ms | Critical paths |
| **E2E** | Full user journey via the UI | seconds | Top 5-10 CUJs only |

Spend test budget bottom-up. Many fast unit tests, fewer integration, fewest E2E. Inverted pyramid = pain.

## Structural pattern: AAA

```
// Arrange
const user = makeUser({ plan: 'pro' });

// Act
const result = canExportNotes(user);

// Assert
expect(result).toBe(true);
```

Always in this order. Blank lines between sections. One Act per test (multiple Acts → split tests).

## Factories over fixtures
```typescript
// Bad — fixed shape, hard to express the variation under test
const user = userFixture;

// Good — overrides express what's relevant
const user = makeUser({ plan: 'free', mfa_enabled: false });
```

Build factories that produce valid defaults; let each test override only what matters. Use `Pick<>` / partial types to keep overrides type-safe.

## Mocking — seams, not internals
- **Mock at the seam**: where your code meets the outside world (HTTP, FS, clock, randomness)
- **Don't mock collaborators inside your unit** — that's a sign the unit is too big or the boundary is wrong
- **Prefer fakes over mocks**: an in-memory implementation of an interface beats a verify-was-called assertion

```typescript
// Mock at the seam
vi.mock('node:fs', () => ({ readFileSync: () => 'fake' }));

// Better: inject a fake
const repo = new InMemoryNotesRepo();
const service = new NotesService(repo);
```

## Async pattern
- `async/await` always. No `.then` chains in tests.
- `expect(...).resolves.toBe(x)` for promise outcomes; `expect(fn).rejects.toThrow(...)` for failures.
- Use `vi.useFakeTimers()` / `jest.useFakeTimers()` for time-dependent logic — never real `sleep`.

## Output
Test files alongside source (`foo.test.ts` next to `foo.ts`) OR in parallel `tests/` directory. Convention picked once per project — document in `tests/README.md`.

## Handoff
- → [[phoenix-tdd-loop]]: workflow that uses these patterns per acceptance criterion
- → [[phoenix-e2e-testing-patterns]]: same hygiene at the user-journey layer
- → [[phoenix-code-review]]: review checks tests follow the patterns

## Principles
- **Tests are first-class production code** — apply the same quality bar
- **A failing test should tell you exactly what broke** in the failure message
- **No test depends on another test** — order independence is non-negotiable
- **Tests describe behaviour, not implementation** — rename without breaking
- **Fast** — < 50ms per unit test; if slower, it's an integration test in disguise

## Anti-patterns
- One giant `setup()` that primes 12 things — split into per-test factories
- Asserting on private methods or `this.internalState` — couples to refactors
- `expect(fn).toHaveBeenCalledWith(...)` as the *only* assertion — verify outcome, not call shape
- Re-using a global `db.reset()` between tests — slow and order-coupled; use transactions or per-test DBs
- "Just adding `await sleep(100)`" — find the real signal (state change, event) and wait for that
- A test class with 20 tests for one method — split by behaviour, not by SUT

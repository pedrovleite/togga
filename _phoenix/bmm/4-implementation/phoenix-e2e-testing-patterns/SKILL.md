---
name: phoenix-e2e-testing-patterns
description: Patterns for reliable, fast, maintainable E2E test suites. Complements phoenix-qa-generate-e2e-tests (which generates tests) with design principles. Invoked by QA (Margaret).
agent_owner: qa
phase: 4-implementation
source:
  origin: awesome-skills
  upstream_name: e2e-testing-patterns
  upstream_date: 2026-02-27
---

# Phoenix E2E Testing Patterns

Design principles for end-to-end suites that give confidence to ship — without flakiness or slow suites no one runs.

## Relationship to other skills
- [[phoenix-qa-generate-e2e-tests]] — **generates** tests from acceptance criteria
- **This skill** — defines **how** tests should be structured, executed, and maintained
- Invoke this BEFORE generating the first batch; reuse afterwards as a reference

## When to use
- Initial E2E setup in a project
- Debugging flaky / slow / poorly structured tests
- Defining team E2E standards
- Adding cross-browser, responsive, or a11y coverage
- E2E CI pipeline failing intermittently

## When NOT to use
- Unit / integration tests → out of scope
- Environment can't support stable UI automation (e.g. legacy without stable DOM)
- No safe test data / accounts → resolve first

## Principles

### 1. User journeys, not pages
- Tests follow complete user flows (signup → create → pay → view)
- Avoid "click tests" without behavioural assertions
- Critical user journeys (CUJ) first; long tail later

### 2. Stable selectors
- **Prefer**: `data-testid="..."` or ARIA roles (`getByRole`)
- **Avoid**: structural CSS selectors (`.col > div:nth-child(2)`), Tailwind classes, translatable text
- Selectors are part of the contract; changing them without updating tests is a regression

### 3. Isolated test data
- Each test creates its own data (factories or API setup)
- **Never** depend on pre-existing shared data
- Automatic cleanup (afterEach) or ephemeral environments
- Tenant/namespace per test in parallel CI

### 4. Anti-flakiness
- **No fixed `sleep`/`waitFor(timeout)`** → rely on auto-retrying assertions
- Wait on state (`expect(locator).toBeVisible()`), not time
- Network idle is a brittle signal; prefer waiting on a concrete element
- Retry at the TEST level (max 2), not per step
- Trace + screenshot + video on failure (Playwright trace is the gold standard)

### 5. Performance
- Parallelisation per worker (Playwright `fullyParallel: true`)
- Reuse auth state via `storageState` (login once per worker)
- Shard in CI by suite or file
- Budget: full suite < 10 min in CI; smoke < 3 min

### 6. Layers
- **Smoke** (5–10 tests) — runs on every push, < 3 min
- **Regression** (50–200 tests) — runs on PR before merge
- **Full** (all) — runs nightly and before release
- **A11y/visual/cross-browser** — runs nightly; failure notifies but doesn't block merge

## Workflow
1. Inventory CUJs with PM/UX → prioritise top 5–10
2. Define `data-testid` convention (kebab-case, domain semantics)
3. Set up fixtures (auth state, factories, tenant isolation)
4. Implement the smoke suite first (pure happy path)
5. Add error states and edge cases progressively
6. Integrate with CI: parallelisation, artifacts (trace + video on failure)
7. Metric: flakiness rate < 1% — above that, stop and investigate

## Output
- `tests/e2e/` structured by journey
- `tests/e2e/fixtures/` for auth state and factories
- `tests/e2e/README.md` documenting patterns and how to run
- `.github/workflows/e2e.yml` (or equivalent) with sharding

## Handoff
- → [[phoenix-qa-generate-e2e-tests]]: generate tests following these patterns
- → DevOps (Kent): CI pipeline with artifacts and parallelisation
- → Dev (Linus): ensure `data-testid` on components when shipping features

## Anti-patterns
- `await page.waitForTimeout(3000)`
- Selectors like `.btn.btn-primary.active`
- Logging in via UI in every test
- Tests that depend on execution order
- Visual-only assertions without behavioural ones
- `if (element.isVisible()) { ... }` (conditional indicates hidden flakiness)
- Skipping flaky tests instead of fixing them
- 45-min suite no one runs locally

## Safety
- Never run destructive E2E against production
- Dedicated test accounts with automatic cleanup
- Scrub PII in shared screenshots/traces

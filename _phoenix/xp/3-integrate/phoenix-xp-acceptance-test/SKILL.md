---
name: phoenix-xp-acceptance-test
description: Run acceptance tests written by the customer — verify stories deliver the expected behavior from the user perspective.
---

# Acceptance Test

## Workflow

1. **Load story** — Read story card and customer-defined acceptance criteria
2. **Translate to tests** — Each acceptance criterion becomes a test:
   - Use customer language (Given/When/Then or plain conditions)
   - Focus on observable behavior, not implementation
3. **Run tests** — Execute acceptance test suite
4. **Report results**:
   - Per-story pass/fail
   - Per-criterion pass/fail
   - Any unexpected behaviors found
5. **Verdict**:
   - **ALL PASS** → Story accepted by customer
   - **ANY FAIL** → Story rejected, back to developer with details

## Acceptance Test Format

```
Story ST-NNN: [Title]
━━━━━━━━━━━━━━━━━━━━
  ✅ When [action], then [expected] — PASS
  ❌ When [action], then [expected] — FAIL
      Actual: [what happened instead]
  ✅ When [action], then [expected] — PASS

Result: FAIL (1/3 criteria failed)
```

## Key Principles

- Acceptance tests are written by the CUSTOMER (or tester with customer)
- They test the WHAT, not the HOW
- They run automatically in CI
- They are the contract between customer and developer
- A story is not done until all acceptance tests pass

## Governance

- CONST-001: Acceptance tests are the ultimate test-first artifact
- Customer defines acceptance, developers implement

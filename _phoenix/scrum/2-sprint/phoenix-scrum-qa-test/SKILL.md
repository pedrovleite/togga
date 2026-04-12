---
name: phoenix-scrum-qa-test
description: QA testing loop for a story — verify acceptance criteria, run regression, check edge cases. Use after code review approval.
---

# QA Test

## Workflow

1. **Load handoff** — Read context from dev/reviewer
2. **Load story** — Read acceptance criteria
3. **Test each criterion**:
   - Execute Given/When/Then scenarios
   - Record PASS or FAIL with evidence
4. **Regression check** — Run existing test suite
5. **Edge case check** — Test boundaries and error conditions
6. **Verdict**:
   - **PASS** → Story is Done. Update sprint backlog.
   - **FAIL** → Create handoff back to dev with:
     - Which criteria failed
     - Steps to reproduce
     - Expected vs actual behavior
7. **Update metrics** — Record test results

## Test Report Format

```
QA Report — US-NNN
━━━━━━━━━━━━━━━━━━
Acceptance Criteria:
  ✅ AC-1: [description] — PASS
  ❌ AC-2: [description] — FAIL (expected X, got Y)
  ✅ AC-3: [description] — PASS

Regression: ✅ All passing (N tests)
Edge Cases: ✅ 3/3 passed

Verdict: FAIL — 1 acceptance criterion not met
```

## Governance

- CONST-002: QA is part of Definition of Done
- CONST-003: QA owns the quality verdict
- SURF-006: DoD violation blocks the story from Done

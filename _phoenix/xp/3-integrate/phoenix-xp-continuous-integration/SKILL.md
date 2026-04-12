---
name: phoenix-xp-continuous-integration
description: CI workflow — integrate code, build, and test on every commit. Broken builds are fixed immediately. Use to maintain continuous integration.
---

# Continuous Integration

## Workflow

1. **Pre-integration check**:
   - All local tests passing
   - Code is on a story branch
   - Recent main branch merged in (no conflicts)
2. **Integrate** — Merge story branch into main
3. **Build** — Full build must succeed
4. **Test** — Run full test suite:
   - Unit tests
   - Acceptance tests
   - Integration tests
5. **Result**:
   - 🟢 **GREEN** — Integration successful, continue working
   - 🔴 **RED** — Build broken → FIX IMMEDIATELY
     - All other work stops
     - Revert or fix within 10 minutes
     - If can't fix → revert the commit

## CI Dashboard

```
CI Status — {{timestamp}}
━━━━━━━━━━━━━━━━━━━━━━━━
Build:      🟢 GREEN
Unit Tests: 147/147 passing
Acceptance: 23/23 passing
Last Green: {{timestamp}}
Commits Today: {{n}}
```

## CI Rules

- Integrate at LEAST once per day (more is better)
- Never go home on red
- Never integrate on someone else's broken build
- Keep the build fast (target < 10 min)
- Fix broken builds BEFORE doing anything else

## Governance

- CONST-003: CI is mandatory — integrate daily, fix breaks instantly
- SURF-003: Broken build → all work stops

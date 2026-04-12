---
name: phoenix-shapeup-bug-smash
description: Run a bug smash session — a focused, time-boxed effort during cooldown to fix the most impactful bugs from the build cycle. Triage, fix, and close.
---

# Bug Smash

## Workflow

1. **Collect bugs** — All bugs found during the cycle and cooldown testing
2. **Triage** — Categorize each bug:
   - **Fix Now** — Critical or high-impact, fix during this cooldown
   - **Accept** — Known limitation, document and move on
   - **Re-pitch** — Too large for cooldown, needs to be shaped as a future bet
3. **Fix** — Work through "Fix Now" bugs in a focused session
4. **Verify** — Confirm each fix resolves the issue without regression
5. **Report** — Document outcomes
6. **Save** — Write to `{{planning_artifacts}}/cycles/cycle-{{n}}/bug-smash.md`

## Bug Smash Report Format

```markdown
# Bug Smash — Cycle {{n}}

**Date**: {{date}}
**Participants**: [list]

## Results
| Bug | Severity | Triage | Resolution |
|---|---|---|---|
| [Bug 1] | Critical | Fix Now | Fixed ✓ |
| [Bug 2] | High | Fix Now | Fixed ✓ |
| [Bug 3] | Medium | Accept | Documented |
| [Bug 4] | High | Re-pitch | Needs shaping |

## Totals
- Fixed: {{count}}
- Accepted: {{count}}
- Re-pitch: {{count}}
```

## Rules

- Bug smash is time-boxed — it happens within cooldown, not beyond it
- Large bugs are re-pitched, not squeezed into cooldown
- "Accept" is a valid outcome — not every bug needs to be fixed
- Verify fixes before closing

## Governance

- CONST-005: Bug smash happens during cooldown only
- CONST-001: Large fixes must be shaped and bet on, not crammed in

---
name: phoenix-safe-solution-demo
description: Prepare and conduct a Solution Demo — demonstrate the integrated solution across multiple ARTs to stakeholders, validating that the full solution delivers end-to-end value.
---

# Solution Demo

## Workflow

1. **Coordinate ARTs** — Ensure each ART has integrated their increment
2. **Solution integration** — Merge ART-level increments into full solution
3. **Prepare demo script** — End-to-end value flow across ARTs
4. **Conduct demo** — Show integrated solution to solution-level stakeholders
5. **Gather feedback** — Capture cross-ART concerns, alignment issues
6. **Update solution backlog** — Create capabilities or enablers from feedback
7. **Save** — Write to `{{planning_artifacts}}/pi-{{pi_id}}/solution-demo.md`

## Solution Demo Format

```markdown
# Solution Demo — PI {{pi_id}}

**Date**: {{date}}
**ARTs**: [list of ARTs]
**Attendees**: [solution stakeholders]

## Value Flow Demonstrated
1. [Step 1 — ART Alpha delivers X]
2. [Step 2 — ART Beta consumes X and produces Y]
3. [Step 3 — End user sees Z]

## Cross-ART Integration Status
| Integration Point | ART A | ART B | Status |
|---|---|---|---|
| [API/Interface] | Alpha | Beta | Working |

## Feedback
- [Item 1]
- [Item 2]

## Action Items
- [ ] [Action]
```

## When to Use

- Large solutions with multiple ARTs (Solution Train)
- When end-to-end integration validation is needed
- At PI boundaries for solution-level stakeholders

## Governance

- CONST-003: Only demonstrate tested, integrated software
- CONST-002: Solution must align with value stream objectives

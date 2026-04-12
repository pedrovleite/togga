---
name: phoenix-safe-system-demo
description: Prepare and conduct a System Demo — showcase the integrated increment to stakeholders at the end of each iteration. Gathers feedback and validates PI progress.
---

# System Demo

## Workflow

1. **Coordinate teams** — RTE ensures all teams have demoed stories ready
2. **Integrate** — Merge all team increments into a single integrated build
3. **Prepare script** — Outline what will be demonstrated, in value-flow order
4. **Conduct demo** — Show working software to stakeholders and Product Management
5. **Gather feedback** — Capture reactions, change requests, concerns
6. **Update backlog** — Create new stories from feedback if needed
7. **Record notes** — Save to `{{planning_artifacts}}/pi-{{pi_id}}/system-demo-iteration-{{n}}.md`

## System Demo Format

```markdown
# System Demo — PI {{pi_id}}, Iteration {{n}}

**Date**: {{date}}
**Attendees**: [list]

## Features Demonstrated
| Feature | Team | Status | Feedback |
|---------|------|--------|----------|
| [Name] | Alpha | Complete | Approved |
| [Name] | Beta | Partial | Needs rework |

## Feedback Summary
- [Item 1]
- [Item 2]

## Action Items
- [ ] [Action from feedback]
```

## Rules

- Demo working software, not slides
- Every iteration should produce a demonstrable increment
- Feedback is captured and triaged into the backlog

## Governance

- CONST-003: Only demonstrate tested, quality code
- CONST-005: Feedback and issues must be visible

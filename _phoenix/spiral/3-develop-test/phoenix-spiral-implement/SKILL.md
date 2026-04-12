---
name: phoenix-spiral-implement
description: Implement the solution for the current spiral — write production code based on the detailed design, integrate with prior spiral work, and maintain build stability.
---

# Implement

## Workflow

1. **Review detailed design** — Understand components, interfaces, and NFRs
2. **Plan tasks** — Break implementation into focused tasks
3. **Implement** — Write production code with unit tests
4. **Integrate** — Merge with prior spiral codebase
5. **Verify build** — CI green, unit tests passing, no regressions
6. **Document** — Note any deviations from the design
7. **Save status** — Update `{{implementation_artifacts}}/spiral-{{n}}/implementation-log.md`

## Implementation Log Format

```markdown
# Implementation Log — Spiral {{n}}

## Components Implemented
| Component | Status | Tests | Notes |
|---|---|---|---|
| [Name] | Complete | 12/12 pass | — |
| [Name] | Partial | 8/10 pass | 2 edge cases pending |

## Integration Points
| Integration | Status | Notes |
|---|---|---|
| [A ↔ B] | Working | — |

## Deviations from Design
- [Deviation 1] — Reason: [why]

## Build Status
- CI: Passing / Failing
- Unit Tests: {{pass}} / {{total}}
- Coverage: {{pct}}%
```

## Rules

- Follow the detailed design; deviate only with documented justification
- Never reuse prototype code directly — rewrite informed by prototype learnings
- Unit tests are mandatory for all new code
- Integration must be verified, not assumed

## Governance

- CONST-004: Implementation must produce a working, more complete increment
- CONST-002: Implementation informed by prototypes, not copying them

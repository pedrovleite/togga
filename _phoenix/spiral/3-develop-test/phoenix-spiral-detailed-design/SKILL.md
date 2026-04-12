---
name: phoenix-spiral-detailed-design
description: Create or refine the detailed design for the current spiral — informed by prototype learnings, risk analysis, and objectives. Each spiral's design builds on the previous one.
---

# Detailed Design

## Workflow

1. **Review inputs** — Objectives, prototype results, risk mitigations, prior design
2. **Identify design scope** — What components are designed or refined this spiral?
3. **Design** — Architecture, data model, interfaces, flows
4. **Address NFRs** — Performance, security, reliability, scalability
5. **Review** — Peer review with Architect and Risk Analyst
6. **Save** — Write to `{{planning_artifacts}}/spiral-{{n}}/design/detailed-design.md`

## Design Document Template

```markdown
# Detailed Design — Spiral {{n}}

## Design Scope
[Which components are new or updated in this spiral]

## Architecture
[System architecture — updated from prior spiral]

## Component Design
### Component A
- Purpose: [what it does]
- Interfaces: [API contracts]
- Data Model: [schema]

### Component B
...

## NFR Considerations
| NFR | Requirement | Design Approach |
|---|---|---|
| Performance | [target] | [approach] |
| Security | [target] | [approach] |

## Prototype Learnings Applied
- [Learning from prototype X → design decision Y]

## Changes from Previous Spiral
- [What changed and why]
```

## Rules

- Design is incremental — each spiral refines, not rewrites
- Prototype learnings must be explicitly referenced in design decisions
- The design document is the source of truth for the Developer
- NFRs are designed in, not bolted on after implementation

## Governance

- CONST-002: Design decisions for high-risk areas must cite prototype evidence
- CONST-004: Design must advance beyond the previous spiral

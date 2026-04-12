---
name: phoenix-safe-dev-story
description: Write a SAFe user story with acceptance criteria, link it to a feature, and estimate it. Use for all team-level backlog items.
---

# Dev Story

## Workflow

1. **Identify parent** — Which feature does this story deliver?
2. **Write story** — Use standard format (As a… I want… So that…)
3. **Define acceptance criteria** — Testable conditions for "done"
4. **Estimate** — Story points (Fibonacci)
5. **Tag** — Business or enabler; link to feature ID
6. **Add to team backlog** — Priority set by Product Owner

## Story Template

```markdown
## Story: {{story_name}}

**Feature**: {{feature_id}}
**Type**: Business | Enabler
**Points**: {{estimate}}

### Description
As a [role], I want [action], so that [benefit].

### Acceptance Criteria
- [ ] Given [context], when [action], then [result]
- [ ] Given [context], when [action], then [result]

### Technical Notes
- [Implementation hints, constraints, dependencies]
```

## Definition of Done

- Code complete and reviewed
- Unit tests passing
- Acceptance criteria verified by QA
- No regressions in CI
- Documentation updated (if applicable)

## Rules

- Stories should be completable within one iteration
- If a story is too large (>8 points), split it
- Enabler stories follow the same quality standards as business stories

## Governance

- CONST-003: Acceptance criteria are mandatory
- CONST-002: Stories must trace to features

---
name: phoenix-dsprint-pick-target
description: Pick the target — choose one specific area on the map to focus on for the rest of the sprint. The Decider has final say. This focuses the entire sprint on one testable moment.
---

# Pick Target

## Workflow

1. **Review the map** — Look at the full user journey
2. **Review sprint questions** — Which area of the map, if we got it right, would answer the biggest questions?
3. **Vote** — Each team member places a dot on the map area they think is most critical
4. **Discuss briefly** — 2 minutes per top-voted area
5. **Decider picks** — The Decider makes the final call on the target
6. **Save** — Write to `{{planning_artifacts}}/dsprint/target.md`

## Target Selection Template

```markdown
# Sprint Target

**Selected Area**: [Step/moment on the map]
**Rationale**: [Why this area — which sprint questions does it address?]
**Decided by**: [Decider name]

## Sprint Questions Addressed
- [Question 1] — this target directly tests it
- [Question 3] — partially addressed

## What We'll Prototype
[One sentence: the specific moment/interaction we'll prototype and test]
```

## Rules

- Pick ONE target, not multiple — focus wins
- The target should address the most critical sprint question(s)
- The Decider has final authority — if votes are split, they choose
- The target determines what gets sketched on Day 2 and prototyped on Day 4

## Governance

- CONST-004: The Decider picks the target
- CONST-002: The target must connect to sprint questions

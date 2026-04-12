---
name: phoenix-xp-release-plan
description: Create a release plan mapping stories to iterations based on priority and velocity. Use to plan the next release.
---

# Release Plan

## Workflow

1. **Load stories** — All stories from story map with estimates
2. **Calculate velocity** — From history or initial estimate
3. **Customer sorts by priority** — Most valuable first
4. **Map to iterations** — Fill iterations to velocity capacity
5. **Identify risks** — Large stories, unknowns, dependencies
6. **Present plan** — Release timeline with iterations
7. **Write artifact** — Save to `{{planning_artifacts}}/release-plan.md`

## Release Plan Format

```markdown
# Release Plan — {{project_name}}
Velocity: {{n}} ideal days/iteration
Iteration Length: {{iteration_length}} weeks

## Iteration 1
| Story | Estimate | Priority |
|-------|----------|----------|
| ST-001 | 1d | High |
| ST-002 | 2d | High |
Capacity used: 3/{{velocity}} days

## Iteration 2
...

## Risks
- ST-005 needs spike before estimation
```

## Key Principles

- Release plan is a forecast, not a commitment
- Customer can change priorities between iterations
- Adding a story means removing one of equal size
- Velocity adjusts automatically with experience

## Governance

- CONST-005: Plan at sustainable pace
- CONST-006: All stories trace to customer needs

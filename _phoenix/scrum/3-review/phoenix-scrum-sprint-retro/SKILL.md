---
name: phoenix-scrum-sprint-retro
description: Sprint Retrospective — reflect on what went well, what did not, and define improvement actions. Use after Sprint Review.
---

# Sprint Retrospective

## Workflow

1. **Load sprint data** — Velocity, burndown, impediment log, stories completed
2. **Facilitate reflection**:
   - **What went well?** — Practices, tools, collaboration that worked
   - **What didn't go well?** — Bottlenecks, surprises, frustrations
   - **What will we change?** — Concrete improvement actions
3. **Identify patterns** — Compare with previous retros (if available):
   - Recurring issues → systemic problem
   - Improvements that stuck → celebrate
   - Actions not taken → why?
4. **Define actions** — 1-3 specific, measurable improvement actions:
   - Each action has: owner, target, how to measure success
5. **Write artifact** — Save to `{{planning_artifacts}}/sprint-{{N}}/sprint-retro.md`
6. **Update agent memory** — Add patterns to `learned-patterns.yaml`

## Retro Format

```markdown
# Sprint {{N}} Retrospective

## What Went Well
- ...

## What Didn't Go Well
- ...

## Improvement Actions
1. Action: ...
   Owner: ...
   Measure: ...
   Target: Next sprint

## Metrics
- Velocity: {{n}} points (trend: ↑↓→)
- Stories completed: {{n}}/{{total}}
- Impediments: {{n}} raised, {{n}} resolved
```

## Governance

- CONST-004: Sprint Retrospective is mandatory
- Actions from retro should be tracked in the next sprint

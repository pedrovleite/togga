---
name: phoenix-xp-iteration-plan
description: Plan the next iteration — customer selects stories, developers break into tasks. Use at the start of each iteration.
---

# Iteration Plan

## Workflow

1. **Load context** — Velocity, available stories, previous iteration results
2. **Customer selects stories** — Fill to velocity capacity, highest priority first
3. **Break into tasks** — For each story, developers identify technical tasks:
   - Each task is 0.5-1 ideal day
   - Tasks include writing tests, implementation, integration
4. **Sign up for tasks** — Developers volunteer for tasks
5. **Create iteration plan** — Stories, tasks, assignments
6. **Write artifact** — Save to `{{planning_artifacts}}/iteration-{{N}}/plan.md`

## Iteration Plan Format

```markdown
# Iteration {{N}} Plan
Duration: {{iteration_length}} weeks
Velocity Budget: {{n}} ideal days

## Stories
### ST-001: [Title] (1d)
- [ ] Task: Write acceptance tests
- [ ] Task: Implement [component]
- [ ] Task: Integrate and verify

### ST-002: [Title] (2d)
- [ ] Task: ...
```

## Iteration Rules

- Iteration length is fixed — never extend
- Customer can swap stories of equal size between iterations
- If iteration finishes early → pull next story
- If behind → customer drops lowest-priority story

## Governance

- Customer owns scope, team owns execution
- CONST-005: Sustainable pace

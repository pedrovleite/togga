---
name: phoenix-scrum-sprint-planning
description: Sprint Planning ceremony — select stories from the backlog, define sprint goal, commit to sprint backlog. Use at the start of each sprint.
---

# Sprint Planning

## Prerequisites

- Product backlog exists with estimated, refined stories
- Previous sprint completed (or first sprint)

## Workflow

1. **Load context** — Read product backlog, team velocity (if available), sprint length
2. **Set sprint goal** — Ask Product Owner: "What is the most important outcome this sprint?"
3. **Calculate capacity** — Based on sprint length and historical velocity (or estimate for first sprint)
4. **Select stories** — Product Owner proposes stories by priority; team accepts based on capacity:
   - Pull from top of backlog
   - Check: total estimate ≤ velocity
   - Check: all stories have acceptance criteria (SURF-005)
   - Check: dependencies resolved
5. **Create sprint backlog** — Lock selected stories
6. **Present sprint plan** — Table with story, estimate, assignee placeholder
7. **Write artifact** — Save to `{{planning_artifacts}}/sprint-{{N}}/sprint-plan.md`

## Sprint Plan Format

```markdown
# Sprint {{N}} Plan
Sprint Goal: {{goal}}
Duration: {{sprint_length}} weeks
Capacity: {{velocity}} points

| # | Story ID | Title | Estimate | Status |
|---|----------|-------|----------|--------|
| 1 | US-001   | ...   | 5        | To Do  |
```

## Governance

- CONST-001: Sprint backlog is LOCKED after this ceremony
- CONST-004: Sprint Planning is mandatory
- SURF-001: No new stories can be added mid-sprint without PO + SM approval

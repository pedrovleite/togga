---
name: phoenix-scrum-sprint-review
description: Sprint Review ceremony — demonstrate the increment to stakeholders, collect feedback, update backlog. Use at the end of each sprint.
---

# Sprint Review

## Prerequisites

- Sprint is complete (all days elapsed)
- Stories have been developed and tested

## Workflow

1. **Load sprint results** — Stories completed, stories incomplete, burndown data
2. **Present sprint summary**:
   - Sprint goal — achieved? yes/no
   - Stories completed vs planned
   - Velocity this sprint
   - Incomplete stories — why?
3. **Demo increment** — For each completed story:
   - Show what was built
   - Map to acceptance criteria
   - Note any deviations
4. **Collect feedback** — Ask user/stakeholder:
   - Does the increment meet expectations?
   - Any changes needed?
   - New insights or priorities?
5. **Update backlog** — Based on feedback:
   - Incomplete stories return to product backlog
   - New stories from feedback added
   - Priorities adjusted
6. **Write artifact** — Save review to `{{planning_artifacts}}/sprint-{{N}}/sprint-review.md`

## Sprint Review Format

```markdown
# Sprint {{N}} Review

## Sprint Goal: {{goal}}
Status: ✅ Achieved / ❌ Not Achieved

## Completed Stories ({{n}}/{{total}})
| Story | Points | Status |
|-------|--------|--------|
| US-001 | 5 | ✅ Done |
| US-003 | 3 | ❌ Incomplete — moved to backlog |

## Velocity: {{n}} points
## Feedback: ...
## Backlog Adjustments: ...
```

## Governance

- CONST-004: Sprint Review is mandatory
- Product Owner has final say on acceptance of each story

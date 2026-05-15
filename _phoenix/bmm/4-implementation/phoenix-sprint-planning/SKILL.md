---
name: phoenix-sprint-planning
description: Generate a sprint plan from available stories. Required before starting implementation. Use when you have stories ready and need to plan a sprint.
agent_owner: sm
phase: 4-implementation
---

# Sprint Planning

Generates a sprint plan by selecting and ordering stories for the next sprint.

## When to use
- Epics and stories exist; ready to commit to the next iteration
- Re-planning after a sprint slips or scope changes
- Starting a new methodology adoption that needs a structured first sprint

## When NOT to use
- No stories yet → run `phoenix-create-epics-and-stories` first
- No PRD/architecture → planning will be guess-work; run those first
- Quick solo work that doesn't need sprint structure → use `phoenix-quick-dev`

## Workflow
1. Load available stories from epics-and-stories document
2. Assess team capacity
3. Select stories for the sprint based on priority and dependencies
4. Order stories within the sprint
5. Generate sprint plan with status tracking

## Output
Save to `{implementation_artifacts}/sprint-plan.yaml`

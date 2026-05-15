---
name: phoenix-create-story
description: Prepare a story for implementation by expanding details and creating the implementation file. Required before dev-story. Use when a story is selected for development.
agent_owner: sm
phase: 4-implementation
---

# Create Story

Expands a user story from the sprint plan into a detailed implementation-ready file.

## When to use
- A story is selected from the sprint plan and ready for development prep
- Re-preparing a story after scope changes (`phoenix-correct-course`)

## When NOT to use
- No sprint plan yet → run `phoenix-sprint-planning` first
- Story is already prepared → go directly to `phoenix-dev-story`
- Story doesn't have validated acceptance criteria → fix in `phoenix-create-epics-and-stories`

## Workflow
1. Select story from sprint plan
2. Load story details and acceptance criteria
3. Add technical implementation notes
4. Define subtasks
5. Create story file

## Output
Save to `{implementation_artifacts}/stories/story-{id}.md`

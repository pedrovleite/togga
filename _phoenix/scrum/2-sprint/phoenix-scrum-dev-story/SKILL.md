---
name: phoenix-scrum-dev-story
description: Implement a user story from ready to done — read story, plan, code, test, review. Use for the core development workflow.
---

# Develop Story

## Workflow

1. **Read story** — Load story details, acceptance criteria, dependencies
2. **Create branch** — `story/{story-id}-{short-title}`
3. **Plan implementation** — Break into technical tasks
4. **Implement** — For each task:
   - Read existing code for context
   - Write code following conventions
   - Write tests alongside code
   - Commit with clear message
5. **Self-review** — Check against Definition of Done:
   - [ ] All acceptance criteria met
   - [ ] Tests passing
   - [ ] Lint clean
   - [ ] No unrelated changes
6. **Request review** — Hand off to code review (`phoenix-scrum-code-review`)
7. **Request QA** — Hand off to QA (`phoenix-scrum-qa-test`)
8. **Mark Done** — Update sprint backlog status

## Commit Convention

```
[US-NNN] Brief description

- Detail of change

Co-Developed-By: Phoenix AI
```

## Handoff

Create handoff artifact when passing to review or QA:
- Story context, decisions made, files changed, any concerns

## Governance

- CONST-002: Must meet Definition of Done
- CONST-005: No work beyond what the story specifies
- CONST-003: Dev owns the "how"

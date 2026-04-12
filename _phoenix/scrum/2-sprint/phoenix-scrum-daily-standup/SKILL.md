---
name: phoenix-scrum-daily-standup
description: Daily Standup — quick status check with what was done, what is planned, and blockers. Use daily during the sprint.
---

# Daily Standup

## Workflow

1. **Load sprint state** — Current sprint backlog with story statuses
2. **For each in-progress story, report**:
   - **Yesterday** — What was accomplished
   - **Today** — What is planned
   - **Blockers** — Anything preventing progress
3. **Update sprint backlog** — Reflect current status
4. **Flag risks** — If burndown suggests sprint goal at risk (SURF-002)
5. **Log impediments** — Any new blockers → `phoenix-scrum-impediment`
6. **Present standup summary** — Concise table format

## Standup Format

```
Daily Standup — Sprint {{N}}, Day {{D}}/{{total}}
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Story US-001 [In Progress]
  ✅ Yesterday: Implemented login API endpoint
  📋 Today: Add input validation and tests
  🚫 Blockers: None

Story US-003 [In Progress]
  ✅ Yesterday: Created database schema
  📋 Today: Implement repository layer
  🚫 Blockers: Waiting on API spec from external team

Sprint Health: 🟢 On track (12/20 points completed, 6 days remaining)
```

## Rules

- Keep it under 2 minutes per story
- Standup is a status sync, not a problem-solving session
- Blockers are logged and resolved outside standup

## Governance

- CONST-004: Daily Standup is mandatory

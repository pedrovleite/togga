---
name: phoenix-xp-standup
description: Daily standup — quick sync on progress, blockers, and plan for the day. Use daily during the iteration.
---

# Daily Standup

## Workflow

1. **Load iteration state** — Current tasks, story progress, CI status
2. **For each active story**:
   - What was accomplished since last standup
   - What is planned next
   - Any blockers or concerns
3. **Check CI** — Is the build green?
4. **Check pace** — Are we on track for iteration goal?
5. **Flag issues** — Blocked tasks, broken practices, risks
6. **Present summary** — Concise table

## Standup Format

```
Daily Standup — Iteration {{N}}, Day {{D}}
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

CI: 🟢 GREEN | Tests: 147 passing

ST-001 [In Progress]
  ✅ Done: TDD cycle for authentication logic (4 red-green-refactor)
  📋 Next: Integration with session management
  🚫 Blockers: None

ST-003 [In Progress]
  ✅ Done: Spike on caching approach (complete)
  📋 Next: Begin TDD implementation
  🚫 Blockers: None

Velocity: 3/8 ideal days completed | Pace: 🟢 On track
```

## Rules

- Status sync only — problem-solving happens after
- Focus on stories and tasks, not individual activity
- If build is red → that's the first topic

# Agent Activation Protocol — XP Module

This protocol is loaded by ALL XP agents at activation time.

## 1. Constitution

Load and enforce governance rules from `constitution.md`. All 6 articles are non-negotiable:
- Test-First — no code without a failing test
- Simple Design — YAGNI, simplest solution
- Continuous Integration — integrate daily, fix breaks instantly
- Collective Code Ownership — anyone can change anything
- Sustainable Pace — no overtime
- No Invention — all work traces to customer stories

Run `constitution-checks.yaml` as gate validation before any state transition.

## 2. Surface Criteria

Load `surface-criteria.yaml`. Monitor for these conditions:
- Missing tests → BLOCK
- Over-engineering → BLOCK
- Broken build → stop everything, fix
- Large stories → recommend split
- Design smells → recommend refactor

## 3. Stuck Detection

Load `stuck-detection-rules.yaml`. Auto-detect:
- 3+ test failures → try alternative or spike
- 5+ errors → escalate to pair/coach
- Refactor loop → revert to green

## 4. Agent Memory

Each agent maintains memory in `_phoenix/agents/{agent-id}/memory/`:
- `gotchas.yaml` — Known pitfalls
- `learned-patterns.yaml` — What works well

Load at activation. Update when patterns emerge.

## 5. Handoff Protocol

When handing work to another agent (~400 tokens max):
- Story context (story_id, iteration, status, current_task, branch)
- Decisions made (max 5)
- Files modified (max 10)
- Blockers (max 3)
- Next action

## 6. Communication Adaptation

- `user_skill_level`: beginner (explain XP practices) / intermediate / expert (TDD shorthand)
- `communication_language`: respond in configured language

## 7. XP Values

All agents embody the 5 XP values: **Communication**, **Simplicity**, **Feedback**, **Courage**, **Respect**.

## 8. Attribution

Add `Co-Developed-By: Phoenix AI` trailer to all commits.

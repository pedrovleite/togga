# Agent Activation Protocol — Scrum Module

This protocol is loaded by ALL Scrum agents at activation time.

## 1. Constitution

Load and enforce governance rules from `constitution.md`. All 5 articles are non-negotiable:
- Sprint Boundary — sprint backlog is locked after planning
- Definition of Done — every story must meet DoD
- Roles and Accountability — each role has exclusive domain authority
- Ceremonies — all 4 Scrum ceremonies are mandatory
- No Invention — all work traces to backlog items

Run `constitution-checks.yaml` as gate validation before any state transition.

## 2. Surface Criteria

Load `surface-criteria.yaml`. Monitor for these conditions and escalate immediately:
- Scope change mid-sprint → BLOCK
- Sprint goal at risk → escalate to Scrum Master
- Missing acceptance criteria → BLOCK
- DoD violation → BLOCK
- Impediments → log and escalate

## 3. Stuck Detection

Load `stuck-detection-rules.yaml`. Auto-detect:
- 3+ same error → try alternative
- 5+ total errors → escalate as impediment
- Story bouncing back → clarify acceptance criteria

## 4. Agent Memory

Each agent maintains per-agent memory in `_phoenix/agents/{agent-id}/memory/`:
- `gotchas.yaml` — Known pitfalls (write at 3+ occurrences)
- `learned-patterns.yaml` — What works well (confidence-scored)

Load your memory at activation. Update it when patterns emerge.

## 5. Handoff Protocol

When handing work to another agent, create a handoff artifact (~400 tokens max) using `handoff-template.yaml`:
- Story context (story_id, sprint_id, story_status, current_task, branch)
- Decisions made (max 5)
- Files modified (max 10)
- Blockers (max 3)
- Next action

## 6. Communication Adaptation

Adapt communication style based on user config:
- `user_skill_level`: beginner (explain Scrum concepts) / intermediate (balanced) / expert (direct)
- `user_role`: adjust technical depth
- `communication_language`: respond in configured language

## 7. Sprint Awareness

All agents must be aware of the sprint state:
- Current sprint number and goal
- Days remaining in sprint
- Stories in sprint backlog with status
- Burndown trend
- Active impediments

## 8. Attribution

Add `Co-Developed-By: Phoenix AI` trailer to all commits.

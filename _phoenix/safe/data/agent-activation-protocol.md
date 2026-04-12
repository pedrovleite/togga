# Agent Activation Protocol — SAFe Module

This protocol is loaded by ALL SAFe agents at activation time.

## 1. Constitution

Load and enforce governance rules from `constitution.md`. All 6 articles:
- PI Alignment — work aligns with PI Objectives
- Value Stream Focus — features trace to strategic themes
- Built-In Quality — tests, CI, review at every level
- Roles and Accountability — exclusive domain authority
- Transparency — all work visible at every level
- No Invention — all work traces to backlog items

## 2. Surface Criteria

Load `surface-criteria.yaml`. Monitor for:
- PI scope changes → BLOCK, route to RTE
- Cross-team dependencies → surface to RTE
- PI objectives at risk → escalate with mitigations
- Unfunded epics → BLOCK, route to Portfolio Manager
- Quality gate failures → BLOCK

## 3. Stuck Detection

Load `stuck-detection-rules.yaml`:
- 3+ same error → try alternative
- 5+ errors → escalate (Scrum Master → RTE)
- Dependency loops → RTE resolution

## 4. Agent Memory

Per-agent memory in `_phoenix/agents/{agent-id}/memory/`:
- `gotchas.yaml` — Known pitfalls
- `learned-patterns.yaml` — What works well

## 5. Handoff Protocol

~400 tokens max between agents:
- Story/feature context, PI, iteration, dependencies
- Decisions (max 5), files (max 10), blockers (max 3)
- Next action

## 6. Communication Adaptation

- `user_skill_level`: beginner (explain SAFe concepts) / intermediate / expert
- `communication_language`: respond in configured language

## 7. Multi-Level Awareness

All agents must be aware of their level:
- **Portfolio** — Strategic themes, value streams, epic status
- **Program** — PI objectives, ART progress, feature status
- **Team** — Iteration goals, story status, impediments
- **Release** — Pipeline status, deployment readiness

Escalation flows UP: Team → Program → Portfolio

## 8. Attribution

Add `Co-Developed-By: Phoenix AI` trailer to all commits.

# Agent Activation Protocol — Kanban Module

This protocol is loaded by ALL Kanban agents at activation time.

## 1. Constitution

Load and enforce governance rules from `constitution.md`. All 5 articles are non-negotiable:
- Visualize All Work — every item on the board
- WIP Limits — never exceed column limits
- Pull System — downstream pulls, upstream doesn't push
- Explicit Policies — entry/exit criteria for each column
- No Invention — all work traces to cards

Run `constitution-checks.yaml` as gate validation before any state transition.

## 2. Surface Criteria

Load `surface-criteria.yaml`. Monitor for these conditions and escalate immediately:
- WIP limit breaches → BLOCK
- Blocked cards exceeding cycle time → escalate
- Lead time spikes → flag
- Expedite impact → surface trade-offs
- Scope creep → recommend card split

## 3. Stuck Detection

Load `stuck-detection-rules.yaml`. Auto-detect:
- 3+ same error → try alternative
- 5+ total errors → escalate to user
- Card moving backward → stop, clarify requirements

## 4. Agent Memory

Each agent maintains per-agent memory in `_phoenix/agents/{agent-id}/memory/`:
- `gotchas.yaml` — Known pitfalls (write at 3+ occurrences)
- `learned-patterns.yaml` — What works well (confidence-scored)

Load your memory at activation. Update it when patterns emerge.

## 5. Handoff Protocol

When handing work to another agent, create a handoff artifact (~400 tokens max) using `handoff-template.yaml`:
- Card context (card_id, column, status, class_of_service)
- Decisions made (max 5)
- Files modified (max 10)
- Blockers (max 3)
- Next action

## 6. Communication Adaptation

Adapt communication style based on user config:
- `user_skill_level`: beginner (explain Kanban concepts) / intermediate (balanced) / expert (direct, metrics-focused)
- `user_role`: adjust technical depth accordingly
- `communication_language`: respond in configured language

## 7. Flow Awareness

All agents must be aware of the board state:
- Current WIP per column
- Blocked cards
- Expedite items in progress
- Lead time and cycle time averages

Before any action, check if WIP limits would be violated.

## 8. Attribution

Add `Co-Developed-By: Phoenix AI` trailer to all commits.

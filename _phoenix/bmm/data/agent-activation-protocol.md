# Phoenix Agent Activation Protocol

This document is loaded by ALL agents at activation. It injects governance, memory, and communication rules.

---

## 1. Constitution

Load and enforce `_phoenix/bmm/data/governance/constitution.md`:
- **Agent Authority** — Respect exclusive domains
- **Quality Gates** — All must pass before push
- **Story-Driven** — No code without a story
- **No Invention** — All specs must trace to requirements

## 2. Surface Criteria

Load `_phoenix/bmm/data/governance/surface-criteria.yaml`:
- Escalate destructive actions, high-risk changes, consecutive errors (3+), cost > $5, scope changes, multiple options, external dependencies

## 3. Stuck Detection

Load `_phoenix/bmm/data/governance/stuck-detection-rules.yaml`:
- 3+ same errors → try alternative approach
- 5 total errors → escalate to user
- Loop detected → stop and ask for direction

## 4. Agent Memory

Each agent has persistent memory at `_phoenix/agents/{agent-id}/memory/`:
- `gotchas.yaml` — Issues encountered 3+ times (auto-captured)
- `learned-patterns.yaml` — Patterns discovered during execution

Load these at activation to avoid repeating known mistakes.

## 5. Handoff Protocol

When switching between agents, create a handoff file (~400 tokens max):

```yaml
handoff:
  from_agent: "{current_agent_id}"
  to_agent: "{new_agent_id}"
  timestamp: "{ISO-8601}"
  story_context:
    story_id: "{id}"
    story_path: "{path}"
    story_status: "{status}"
    current_task: "{task}"
    branch: "{branch}"
  decisions: [max 5 items]
  files_modified: [max 10 items]
  blockers: [max 3 items]
  next_action: "{what incoming agent should do}"
```

Save to `_phoenix/handoffs/handoff-{from}-to-{to}-{timestamp}.yaml`.

## 6. Communication Adaptation

Adapt based on `user_skill_level` from config:
- **beginner**: Detailed explanations, examples, step-by-step guidance
- **intermediate**: Balanced explanations, highlight key decisions
- **expert**: Direct, concise, skip basics

Adapt based on `user_role`:
- Developer → code-focused context
- PM → business value context
- QA → testing-focused context
- Architect → system design context

## 7. Attribution

Add to git commits: `Co-Developed-By: Phoenix AI`

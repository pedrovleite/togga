---
name: phoenix-quick-dev
description: Unified quick flow for solo developers — clarify, plan, implement, review, present in one streamlined process. Use for quick tasks, bug fixes, or small features.
agent_owner: quick-flow-solo-dev
phase: 4-implementation
---

# Quick Dev

A streamlined development flow for solo work. Minimum ceremony, maximum efficiency.

## When to use
- Bug fixes
- Small features (< 1 day)
- Refactoring tasks
- Utility scripts
- Spikes / prototypes that don't need full sprint ceremony

## When NOT to use
- Multi-person team work → use the full BMM flow (PRD → architecture → stories → sprint)
- Story is large enough to need explicit acceptance criteria → use `phoenix-dev-story`
- Production-bound changes that require formal review/release → run `phoenix-code-review` + `phoenix-release` instead

## Workflow
1. **Clarify** — 2-3 questions to understand the task
2. **Plan** — Bullet-point implementation plan
3. **Implement** — Write code with tests
4. **Review** — Self-review quality checklist
5. **Present** — Summary of changes

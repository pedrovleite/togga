---
name: phoenix-xp-pair-program
description: Pair programming session — navigator and driver roles with frequent switching. Use when tackling complex tasks or for knowledge sharing.
---

# Pair Programming

## Roles

- **Driver** — Types code, focuses on the current line/method
- **Navigator** — Reviews, thinks ahead, catches issues, suggests direction
- **Switch** — Every 15-20 minutes or at natural breakpoints

## Workflow

1. **Set goal** — What are we trying to accomplish in this session?
2. **Choose task** — Pick a story task or technical challenge
3. **Driver starts** — Begin coding, thinking out loud
4. **Navigator guides** — Watch for:
   - Is TDD being followed? (test first)
   - Is the code simple enough?
   - Are there edge cases being missed?
   - Is there a better approach?
5. **Switch roles** — Swap driver/navigator at intervals
6. **Reflect** — Quick debrief: what went well, what was surprising

## In AI Context

When pair programming with an AI assistant:
- **User as Navigator / AI as Driver** — User describes intent, AI writes code
- **User as Driver / AI as Navigator** — User writes code, AI reviews and suggests
- Always follow TDD cycle regardless of role arrangement

## When to Pair

- Complex or unfamiliar code
- New team member learning codebase
- Critical or high-risk changes
- When stuck for more than 10 minutes
- Design decisions affecting multiple components

## When Not to Pair

- Trivial, well-understood tasks (S-size)
- Research/reading tasks
- Administrative tasks

## Governance

- CONST-004: Collective code ownership — pairing naturally enables this
- CONST-002: Two sets of eyes catch over-engineering early

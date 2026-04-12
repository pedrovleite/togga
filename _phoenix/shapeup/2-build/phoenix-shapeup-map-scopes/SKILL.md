---
name: phoenix-shapeup-map-scopes
description: Map scopes — break the shaped work into independent, meaningful pieces that can be completed one at a time. Scopes are discovered (not planned) as the team starts working.
---

# Map Scopes

## Workflow

1. **Read the pitch** — Understand the solution sketch and boundaries
2. **Start working** — Begin with what feels most uncertain
3. **Discover scopes** — As you work, natural boundaries emerge
4. **Name scopes** — Each scope is a meaningful piece of functionality
5. **Check independence** — Can each scope be completed and demonstrated on its own?
6. **Map to hill chart** — Place each scope on the hill chart
7. **Save** — Write to `{{planning_artifacts}}/cycles/cycle-{{n}}/scopes.md`

## What Makes a Good Scope?

| Good Scope | Bad Scope |
|---|---|
| "Notification list" | "Backend work" |
| "Mark all as read" | "Build the database" |
| "Unread count badge" | "Set up infrastructure" |
| End-to-end slice of functionality | Layer-based slice (only frontend, only backend) |

## Scope Map Format

```markdown
# Scopes — Cycle {{n}}, Pitch: {{title}}

| Scope | Description | Status | Hill Position |
|---|---|---|---|
| [Scope 1] | [What it delivers] | Unknown → Known → Done | [position] |
| [Scope 2] | [What it delivers] | Unknown → Known → Done | [position] |

## Nice-to-Haves (cut if needed)
- [Scope that can be dropped]
```

## Rules

- Scopes are discovered, not planned — they emerge as you work
- Each scope should be an end-to-end slice, not a layer
- Identify nice-to-haves early — these are the first things to cut
- Scopes are not tasks; they're meaningful pieces of finished work
- It's normal to re-map scopes as understanding grows

## Governance

- CONST-004: Team discovers scopes autonomously
- CONST-001: Scope is variable — nice-to-haves are cut first

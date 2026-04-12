---
name: phoenix-kanban-set-wip-limits
description: Set or adjust WIP limits per column. Use when tuning flow capacity or responding to team size changes.
---

# Set WIP Limits

## Workflow

1. **Load board** — Read current column WIP limits
2. **Present current limits** — Table with column, current WIP, limit, utilization %
3. **Collect changes** — Ask which columns to adjust
4. **Validate** — WIP limit must be ≥ 1 for active columns
5. **Update board** — Write new limits to `kanban-board.yaml`
6. **Show impact** — Present expected effect on flow

## WIP Limit Guidelines

| Team Size | Recommended WIP/Column |
|-----------|----------------------|
| 1 person | 1-2 |
| 2-3 people | 2-3 |
| 4-6 people | 3-5 |
| 7+ people | 5-8 |

**Rule of thumb**: Start with `team_size / 2` rounded up, then adjust based on metrics.

## Common Adjustments

- **Too much WIP** (high lead time, context switching) → Lower limits
- **Starvation** (empty columns, idle capacity) → Raise upstream limits
- **Bottleneck** (one column always full) → Add capacity or split column

## Governance

- CONST-002: WIP limits are sacred — this is the mechanism to change them
- SURF-001: If adjustment would breach current WIP, blocked items must finish first

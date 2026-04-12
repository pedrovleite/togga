---
name: phoenix-kanban-create-board
description: Create a new Kanban board with columns, WIP limits, and policies. Use at the start of a project or when restructuring workflow.
---

# Create Kanban Board

## Prerequisites

- Project name configured
- Board columns defined (or use defaults)

## Workflow

1. **Load config** — Read `board_columns` and `default_wip_limit` from config
2. **Define columns** — For each column, establish:
   - Name
   - WIP limit (0 = unlimited, only for Backlog and Done)
   - Entry criteria (what must be true to pull into this column)
   - Exit criteria (what must be true to move to next column)
3. **Define card types** — Feature, Bug, Tech Debt, Maintenance, Research
4. **Define classes of service** — Standard, Expedite (max 1), Fixed-Date, Intangible
5. **Generate board file** — Write `kanban-board.yaml` to planning artifacts
6. **Present board** — Show the board as a table with column headers and WIP limits

## Default Board Structure

| Column | WIP Limit | Entry Criteria | Exit Criteria |
|--------|-----------|----------------|---------------|
| Backlog | ∞ | Card created with required fields | Prioritized and sized |
| Ready | 5 | Prioritized, sized, acceptance criteria defined | All dependencies identified |
| In Progress | 3 | Dependencies resolved, capacity available | Code complete, self-reviewed |
| Review | 2 | Code complete, tests passing | Code review approved, QA passed |
| Done | ∞ | Review approved | Deployed or merged |

## Output

Write `kanban-board.yaml` with full board configuration to `{{planning_artifacts}}/kanban-board.yaml`.

## Governance

- CONST-001: Every work item must be visible on the board
- CONST-004: All columns must have explicit entry/exit criteria

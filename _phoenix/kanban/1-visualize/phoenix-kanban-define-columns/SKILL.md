---
name: phoenix-kanban-define-columns
description: Define or reconfigure board columns with WIP limits and entry/exit policies. Use when adapting the board to changing team needs.
---

# Define Columns

## Workflow

1. **Load current board** — Read `kanban-board.yaml`
2. **Present current columns** — Show table with WIP limits and policies
3. **Collect changes** — Ask user what to add, remove, or modify
4. **Validate** — Ensure at least Backlog + 1 active column + Done exist
5. **Update board** — Write updated `kanban-board.yaml`
6. **Show diff** — Present before/after comparison

## Column Rules

- Minimum 3 columns: Backlog, at least one active column, Done
- WIP limits required for all active columns (not Backlog/Done)
- Entry criteria required for all columns except Backlog
- Exit criteria required for all columns except Done
- Buffer columns (e.g., "Ready") are recommended between phases

## Common Patterns

- **Simple**: Backlog → In Progress → Done
- **Standard**: Backlog → Ready → In Progress → Review → Done
- **Extended**: Backlog → Analysis → Ready → Dev → Code Review → QA → Done
- **With Buffers**: Backlog → Ready → Dev → Dev Done → QA → QA Done → Deploy → Done

## Governance

- CONST-004: Explicit policies — all columns must have defined policies

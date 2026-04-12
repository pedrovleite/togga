---
name: phoenix-kanban-pull-card
description: Pull the next card into a column respecting WIP limits and priority. Use when ready to start new work.
---

# Pull Card

## Workflow

1. **Check WIP** — Verify target column is below WIP limit
2. **If at limit** — BLOCK. Surface to user: "Column X is at WIP limit (N/N). Finish or move a card before pulling."
3. **Select card** — Pick from previous column by priority:
   - Expedite cards first (max 1 active system-wide)
   - Fixed-Date cards by deadline proximity
   - Standard cards by order (FIFO)
   - Intangible cards only when no other work available
4. **Validate entry criteria** — Check card meets target column's entry criteria
5. **Pull card** — Move card to target column, update board state
6. **Record timestamp** — Track when card entered column (for metrics)
7. **Present update** — Show updated board state

## Priority Rules

1. **Expedite** — Bypasses WIP limit (but only 1 system-wide). Immediately pulled.
2. **Fixed-Date** — Pulled when deadline is within 2x average lead time
3. **Standard** — FIFO within the Ready column
4. **Intangible** — Only pulled when slack capacity exists

## Governance

- CONST-002: WIP limits enforced — no pull if at limit (except Expedite)
- CONST-003: Pull system — downstream pulls, never pushed

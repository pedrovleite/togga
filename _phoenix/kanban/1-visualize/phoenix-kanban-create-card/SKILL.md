---
name: phoenix-kanban-create-card
description: Create a new work card with type, size, class of service, and acceptance criteria. Use when adding work to the board.
---

# Create Card

## Workflow

1. **Collect card details**:
   - Title (clear, action-oriented)
   - Type: Feature / Bug / Tech Debt / Maintenance / Research
   - Description (brief context)
   - Acceptance criteria (when is this done?)
   - Size: S (≤2h) / M (≤1d) / L (≤3d) / XL (≤1w)
   - Class of service: Standard / Expedite / Fixed-Date / Intangible
   - Requester (who asked for this?)
   - Dependencies (other cards this depends on)
2. **Validate size** — If XL, recommend splitting into smaller cards
3. **Check expedite** — If Expedite, warn about impact (max 1 expedite active)
4. **Assign card ID** — Sequential: `CARD-NNN`
5. **Place on board** — Add to Backlog column
6. **Update board file** — Append card to `kanban-board.yaml`
7. **Present card** — Show card summary

## Card Sizing Guide

| Size | Time | Guideline |
|------|------|-----------|
| S | ≤2h | Simple change, well-understood |
| M | ≤1d | Moderate complexity, mostly clear |
| L | ≤3d | Complex, may need investigation |
| XL | ≤1w | Very complex — SPLIT into S/M/L cards |

## Governance

- CONST-001: Card must be visible on the board
- CONST-005: Card must trace to a clear request — no invented work

---
name: phoenix-kanban-unblock
description: Diagnose and resolve a blocked card. Use when a card is stuck and cannot progress.
---

# Unblock Card

## Workflow

1. **Identify blocked card** — Find card marked as blocked or ask user
2. **Diagnose root cause**:
   - **Dependency** — Waiting on another card or external system
   - **Technical** — Code issue, environment problem, failing tests
   - **Clarity** — Unclear requirements or acceptance criteria
   - **Capacity** — Needs expertise not currently available
   - **External** — Waiting on third party, approval, or resource
3. **Resolution strategy**:
   - **Dependency** → Check if dependency can be expedited or work can be reordered
   - **Technical** → Debug, investigate, propose fix
   - **Clarity** → Surface to user with specific questions
   - **Capacity** → Suggest pair work or simplification
   - **External** → Document wait, set reminder, suggest parallel work
4. **Apply resolution** — Execute the strategy
5. **Update card** — Remove blocked status, add resolution notes
6. **Update board** — Resume flow

## Blocked Card Rules

- A blocked card still counts toward WIP but produces zero flow
- Blocked cards should be visible (marked RED on board)
- If blocked > 1 average cycle time → auto-escalate (SURF-002)
- Max 2 resolution attempts before escalating to user (STUCK-002)

## Governance

- SURF-002: Blocked cards exceeding cycle time are escalated
- STUCK-001: 3+ same error → try alternative approach
- STUCK-002: 5+ errors → escalate to user

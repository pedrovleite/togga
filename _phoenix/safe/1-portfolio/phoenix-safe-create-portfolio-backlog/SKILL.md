---
name: phoenix-safe-create-portfolio-backlog
description: Create the portfolio backlog with epics organized by strategic themes and value streams. Use to establish the enterprise work pipeline.
---

# Create Portfolio Backlog

## Workflow

1. **Load strategic themes** — Business drivers that guide all work
2. **Identify epics** — Large initiatives that span multiple PIs or ARTs:
   - Business Epics — deliver direct business value
   - Enabler Epics — technical foundation, infrastructure, compliance
3. **For each epic**:
   - Title and description
   - Strategic theme alignment
   - Value stream assignment
   - T-shirt size estimate (S/M/L/XL)
   - WSJF priority score (Weighted Shortest Job First)
4. **Prioritize** — WSJF = (Business Value + Time Criticality + Risk Reduction) / Job Size
5. **Write artifact** — Save to `{{planning_artifacts}}/portfolio-backlog.md`

## Portfolio Backlog Format

```markdown
# Portfolio Backlog

| # | Epic ID | Title | Type | Theme | Value Stream | Size | WSJF |
|---|---------|-------|------|-------|-------------|------|------|
| 1 | E-001 | ... | Business | Growth | Customer | L | 15 |
```

## WSJF Scoring

| Factor | Scale | Description |
|--------|-------|-------------|
| Business Value | 1-13 (Fibonacci) | Revenue, market, user impact |
| Time Criticality | 1-13 | Deadline pressure, market window |
| Risk Reduction | 1-13 | Technical risk, compliance risk |
| Job Size | 1-13 | Effort to implement |

WSJF = (BV + TC + RR) / Size → Higher = Higher Priority

## Governance

- CONST-002: Epics must map to value streams
- CONST-006: No invented work — all epics trace to strategic needs

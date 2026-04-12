---
name: phoenix-lean-identify-riskiest-assumption
description: Rank all assumptions by risk and select the single riskiest one to test first. The riskiest assumption is the one that, if wrong, invalidates the entire business model.
---

# Identify Riskiest Assumption

## Workflow

1. **List all assumptions** — Extract from Lean Canvas, hypothesis, and team beliefs
2. **Categorize** — Value (do customers want this?), Growth (can we reach them?), Feasibility (can we build it?)
3. **Score risk** — For each assumption:
   - **Impact** if wrong (1-5): How badly does it hurt if this is false?
   - **Uncertainty** (1-5): How little evidence do we have?
   - **Risk = Impact × Uncertainty**
4. **Rank** — Sort by risk score descending
5. **Select the top one** — This is what we test next
6. **Save** — Write to `{{planning_artifacts}}/assumptions/assumption-ranking.md`

## Assumption Ranking Format

```markdown
# Assumption Ranking — Cycle {{cycle_number}}

| # | Assumption | Category | Impact | Uncertainty | Risk | Status |
|---|------------|----------|--------|-------------|------|--------|
| 1 | [Riskiest] | Value | 5 | 5 | 25 | Testing |
| 2 | [Next] | Growth | 4 | 4 | 16 | Queued |
| 3 | [Next] | Feasibility | 3 | 4 | 12 | Queued |

**Selected for testing**: Assumption #1
```

## Common Assumption Categories

- **Value**: Customers have this problem, they'll pay for a solution
- **Growth**: We can reach customers through channel X, they'll refer others
- **Feasibility**: We can build it with current tech/team/budget

## Rules

- Always test the riskiest assumption first — don't waste cycles on safe bets
- Re-rank after every experiment (learnings change uncertainty scores)
- If the riskiest assumption is validated, move to the next one

## Governance

- CONST-003: MVP targets the riskiest assumption, not the easiest
- CONST-001: Risk scores must be evidence-informed, not gut-feel

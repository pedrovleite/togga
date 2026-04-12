---
name: phoenix-safe-create-program-backlog
description: Create and maintain the program backlog — the prioritized list of features for the ART. Use WSJF for ordering and ensure traceability to epics and strategic themes.
---

# Program Backlog

## Workflow

1. **Source features** — Derive from portfolio epics, stakeholder requests, and enablers
2. **Write features** — Each feature includes benefit hypothesis and acceptance criteria
3. **Estimate** — Use relative sizing (story points or t-shirt) at feature level
4. **Prioritize with WSJF** — Weighted Shortest Job First:
   - Cost of Delay = User-Business Value + Time Criticality + Risk Reduction/Opportunity
   - WSJF = Cost of Delay ÷ Job Duration
5. **Refine** — Decompose features into stories before PI Planning
6. **Save** — Write to `{{planning_artifacts}}/program-backlog.md`

## Program Backlog Format

```markdown
| # | Feature | WSJF | Epic | Strategic Theme | Status |
|---|---------|------|------|-----------------|--------|
| 1 | [Name]  | 21   | E-01 | Customer Exp.  | Ready  |
| 2 | [Name]  | 13   | E-03 | Reliability    | Refine |
```

## Rules

- Features must be independent enough for one team to deliver in one PI
- If a feature spans multiple teams, split into team-level features
- Enablers (technical debt, infrastructure) live alongside business features
- Re-prioritize at least once per PI

## Governance

- CONST-002: Every feature must trace to an epic and strategic theme
- CONST-003: Built-in quality — acceptance criteria are mandatory

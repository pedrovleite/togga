---
name: phoenix-spiral-risk-identification
description: Identify and catalogue risks for the current spiral — technical, schedule, cost, operational, and external. Build a comprehensive risk register that drives the entire spiral iteration.
---

# Risk Identification

## Workflow

1. **Review inputs** — Objectives, constraints, alternatives, prior risk register
2. **Brainstorm** — Team-based risk identification session
3. **Use checklists** — Common risk categories (see below)
4. **Review history** — Risks from previous spirals and similar projects
5. **Document** — Add to risk register
6. **Save** — Write to `{{planning_artifacts}}/spiral-{{n}}/risk-register.md`

## Risk Categories

| Category | Examples |
|---|---|
| **Technical** | Unproven technology, integration complexity, scalability limits |
| **Schedule** | Dependency delays, resource unavailability, scope creep |
| **Cost** | Budget overrun, underestimated effort, hidden costs |
| **Operational** | Deployment complexity, maintainability, monitoring gaps |
| **External** | Vendor dependency, regulatory change, market shift |
| **Personnel** | Key person dependency, skill gaps, turnover |

## Risk Register Format

```markdown
# Risk Register — Spiral {{n}}

| ID | Risk | Category | Probability | Impact | Score | Status |
|---|---|---|---|---|---|---|
| R-001 | [Risk description] | Technical | High | High | 25 | Open |
| R-002 | [Risk description] | Schedule | Medium | High | 15 | Mitigated |
```

## Rules

- Every risk needs a clear, specific description (not vague "technology risk")
- Carry forward unresolved risks from previous spirals
- New risks can be added at any point, not just during identification
- Do not pre-filter — capture all risks, then score and prioritize

## Governance

- CONST-001: All identified risks must be scored and prioritized

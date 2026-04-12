---
name: phoenix-safe-create-features
description: Write well-formed SAFe features with benefit hypothesis, acceptance criteria, and WSJF scoring. Use to decompose epics into deliverable program-level increments.
---

# Create Features

## Workflow

1. **Identify need** — Decompose an epic or capture a new stakeholder request
2. **Write benefit hypothesis** — "If we deliver [feature], we expect [measurable benefit]"
3. **Define acceptance criteria** — Observable conditions that confirm the feature works
4. **Estimate job size** — Relative size for WSJF denominator
5. **Score WSJF** — Calculate Cost of Delay components and divide by size
6. **Classify type** — Business feature or enabler
7. **Save** — Append to program backlog

## Feature Template

```markdown
## Feature: {{feature_name}}

**Epic**: {{epic_id}}
**Type**: Business | Enabler
**Benefit Hypothesis**: If we [action], then [measurable outcome]

### Acceptance Criteria
- [ ] [Criterion 1]
- [ ] [Criterion 2]
- [ ] [Criterion 3]

### WSJF
| Component | Score (1-21 Fibonacci) |
|---|---|
| User-Business Value | |
| Time Criticality | |
| Risk Reduction / Opportunity | |
| Job Duration | |
| **WSJF** | **[calculated]** |

### Notes
- Dependencies: [list]
- Target PI: [PI number]
```

## Governance

- CONST-002: Features must link to epics and strategic themes
- CONST-003: Acceptance criteria are mandatory (built-in quality)

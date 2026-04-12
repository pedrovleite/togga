---
name: phoenix-lean-pivot-or-persevere
description: Make the pivot-or-persevere decision — the most critical moment in the Lean Startup cycle. Based on validated learnings, decide whether to change direction (pivot) or stay the course (persevere).
---

# Pivot or Persevere

## Workflow

1. **Gather inputs** — All validated learnings, experiment results, innovation accounting
2. **Assess progress** — Are we making measurable progress toward product-market fit?
3. **Review pivot history** — How many pivots so far? Approaching the configured maximum?
4. **Evaluate options**:
   - **Persevere** — Hypothesis validated or partially validated; continue to next assumption
   - **Pivot** — Hypothesis invalidated; change one aspect of the strategy
   - **Kill** — Fundamental value proposition disproven; stop and reassess entirely
5. **If pivot — choose type** (see pivot types below)
6. **Document decision** — Save to `{{planning_artifacts}}/decisions/pivot-persevere-cycle-{{n}}.md`
7. **Update Lean Canvas** — Reflect the pivot in the business model

## Pivot Types

| Pivot Type | What Changes | Example |
|---|---|---|
| Zoom-in | A single feature becomes the whole product | Chat feature → messaging app |
| Zoom-out | The product becomes one feature of a larger product | Messaging → collaboration suite |
| Customer Segment | Same product, different customer | B2C → B2B |
| Customer Need | Same customer, different problem | Expense tracking → budgeting |
| Platform | Change from app to platform (or vice versa) | App → API marketplace |
| Business Architecture | High margin/low volume ↔ low margin/high volume | Enterprise → self-serve |
| Value Capture | Change monetization model | Subscription → freemium |
| Engine of Growth | Switch growth strategy | Viral → paid acquisition |
| Channel | Different distribution channel | Direct sales → app store |
| Technology | Different tech approach, same value | Native app → PWA |

## Decision Template

```markdown
# Pivot/Persevere Decision — Cycle {{cycle_number}}

**Decision**: PIVOT | PERSEVERE | KILL
**Pivot Type**: [if applicable]
**Evidence**: [summary of validated learnings]
**Rationale**: [why this decision]
**New Hypothesis**: [if pivot — what we'll test next]
**Lean Canvas Changes**: [which boxes change]
```

## Governance

- CONST-005: Decision must be documented with evidence and rationale
- CONST-001: No decisions without experiment data

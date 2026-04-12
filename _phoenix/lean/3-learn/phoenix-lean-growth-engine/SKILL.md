---
name: phoenix-lean-growth-engine
description: Identify and optimize the engine of growth — the mechanism that drives sustainable customer acquisition. Choose between sticky, viral, or paid growth engines and optimize the key lever for each.
---

# Engine of Growth

## Workflow

1. **Identify current engine** — Which growth mechanism fits the product?
2. **Measure the key lever** — The one metric that drives the engine
3. **Optimize** — Run experiments to improve the key lever
4. **Evaluate sustainability** — Is growth compounding or plateauing?
5. **Pivot engine if needed** — Sometimes the growth model, not the product, needs to change
6. **Save** — Write to `{{planning_artifacts}}/growth-engine.md`

## Three Engines of Growth

### Sticky Engine
- **Mechanism**: High retention drives growth (new users > churn = growth)
- **Key Lever**: Retention rate / churn rate
- **Focus**: Reduce churn, increase engagement
- **Example**: SaaS tools, subscription services

### Viral Engine
- **Mechanism**: Each user brings new users (viral coefficient > 1 = growth)
- **Key Lever**: Viral coefficient (invites × conversion rate)
- **Focus**: Make sharing intrinsic to the product
- **Example**: Social networks, communication tools

### Paid Engine
- **Mechanism**: Revenue per customer > cost to acquire (LTV > CAC = growth)
- **Key Lever**: LTV/CAC ratio
- **Focus**: Increase lifetime value or reduce acquisition cost
- **Example**: E-commerce, marketplace businesses

## Growth Engine Template

```markdown
# Growth Engine — {{product_name}}

**Engine Type**: Sticky | Viral | Paid
**Key Lever**: [metric]
**Current Value**: [value]
**Target Value**: [value]

## Optimization Experiments
| Cycle | Experiment | Key Lever Before | After | Δ |
|---|---|---|---|---|
| {{n}} | [experiment] | [value] | [value] | [change] |

## Sustainability Assessment
[Is the engine compounding? Plateauing? Time to switch engines?]
```

## Rules

- Focus on one engine at a time — don't spread effort across all three
- The engine choice should align with the Lean Canvas revenue model
- If the engine plateaus after optimization, consider an engine pivot

## Governance

- CONST-004: Track the key lever with actionable metrics
- CONST-001: Engine choice backed by data, not assumption

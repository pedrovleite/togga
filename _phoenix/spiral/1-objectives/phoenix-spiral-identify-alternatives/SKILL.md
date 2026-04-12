---
name: phoenix-spiral-identify-alternatives
description: Identify alternative approaches for achieving the spiral's objectives. At least two alternatives must be evaluated before committing to a path — this is the core of risk-driven decision-making.
---

# Identify Alternatives

## Workflow

1. **State the decision** — What key decision does this spiral face?
2. **Generate alternatives** — At least 2, preferably 3-5 approaches
3. **Evaluate each** — Pros, cons, risks, cost, and feasibility
4. **Score** — Weighted criteria comparison
5. **Recommend** — The preferred approach with rationale
6. **Save** — Write to `{{planning_artifacts}}/spiral-{{n}}/alternatives.md`

## Alternatives Analysis Template

```markdown
# Alternatives Analysis — Spiral {{n}}

**Decision**: [What are we deciding?]

## Alternatives
| # | Alternative | Pros | Cons | Risk Level | Cost |
|---|------------|------|------|------------|------|
| A | [Approach] | [+] | [-] | Low/Med/High | [$$] |
| B | [Approach] | [+] | [-] | Low/Med/High | [$$] |
| C | [Approach] | [+] | [-] | Low/Med/High | [$$] |

## Evaluation Criteria
| Criterion | Weight | Alt A | Alt B | Alt C |
|-----------|--------|-------|-------|-------|
| Risk reduction | 40% | [score] | [score] | [score] |
| Feasibility | 30% | [score] | [score] | [score] |
| Cost | 20% | [score] | [score] | [score] |
| Time | 10% | [score] | [score] | [score] |

**Recommended**: Alternative [X]
**Rationale**: [Why this is the best choice given the constraints]
```

## Rules

- Never commit to a single approach without evaluating alternatives
- "Do nothing" is always a valid alternative — include it when relevant
- Risk reduction should be the highest-weighted criterion (CONST-001)
- Document rejected alternatives — they may become relevant in future spirals

## Governance

- CONST-001: Alternatives are evaluated by risk-reduction potential first
- CONST-002: High-risk alternatives require prototyping before commitment

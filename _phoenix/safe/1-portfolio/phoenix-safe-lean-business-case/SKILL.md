---
name: phoenix-safe-lean-business-case
description: Create a Lean Business Case for an epic — lightweight investment analysis to decide go/no-go. Use before committing significant resources to an epic.
---

# Lean Business Case

## Workflow

1. **Load epic** — Read epic details from portfolio backlog
2. **Solution Description** — Brief overview of the proposed solution
3. **Business Outcome Hypothesis** — What business result do we expect?
4. **Leading Indicators** — How will we know early if it's working?
5. **NFRs** — Non-functional requirements (performance, security, scale)
6. **Cost/Benefit Analysis** — Estimated investment vs expected return
7. **MVP Definition** — Minimum viable product to test the hypothesis
8. **Go/No-Go Recommendation** — Based on analysis
9. **Write artifact** — Save to `{{planning_artifacts}}/lbc-{{epic-id}}.md`

## Lean Business Case Format

```markdown
# Lean Business Case — E-NNN: [Title]

## Solution Description
[Brief overview]

## Business Outcome Hypothesis
We believe that [solution] will result in [outcome].
We will know we are right when [leading indicator].

## Leading Indicators
- [Measurable indicator 1]
- [Measurable indicator 2]

## NFRs
- Performance: [target]
- Security: [requirements]
- Scalability: [target]

## Estimated Cost/Benefit
- Investment: [T-shirt size]
- Expected Return: [qualitative/quantitative]

## MVP
[Minimum scope to validate the hypothesis]

## Recommendation: [GO / NO-GO / NEED MORE DATA]
```

## Key Principle

This is LEAN — keep it lightweight. The goal is informed decision-making, not analysis paralysis.

## Governance

- SURF-004: Work without a Lean Business Case is unfunded → BLOCK

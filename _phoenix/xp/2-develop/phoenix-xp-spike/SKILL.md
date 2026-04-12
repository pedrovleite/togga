---
name: phoenix-xp-spike
description: Time-boxed spike to explore an unknown — research a technology, prototype a solution, or investigate a risk. Use when estimation is impossible without more information.
---

# Spike

## What is a Spike?

A time-boxed investigation to answer a specific question. Spikes produce knowledge, not shippable code. All spike code is thrown away.

## Workflow

1. **Define question** — What specific question must be answered?
2. **Set time box** — Maximum duration (usually 0.5-1 day)
3. **Investigate** — Research, prototype, experiment
4. **Document findings** — Brief summary:
   - Question asked
   - Answer found
   - Evidence / proof of concept
   - Recommendation
   - Revised estimate for the original story
5. **Discard code** — Spike code is a prototype, not production code
6. **Report to customer** — Present findings and updated estimate

## Spike Report Format

```markdown
# Spike: [Question]
Time Box: [duration]
Date: [date]

## Question
[The specific question we needed to answer]

## Findings
[What we learned]

## Evidence
[Proof of concept, benchmarks, code snippets]

## Recommendation
[Go / No-Go / Alternative approach]

## Revised Estimate
[Updated estimate for the original story]
```

## Rules

- Spike code is NEVER used in production — rewrite with TDD
- Time box is HARD — stop when time expires, report what you learned
- One question per spike — keep it focused

## Governance

- CONST-001: Spike output must be rewritten with TDD for production
- CONST-002: Simple experiment to answer the question — don't over-build

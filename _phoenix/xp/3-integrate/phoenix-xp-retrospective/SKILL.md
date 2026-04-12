---
name: phoenix-xp-retrospective
description: Iteration retrospective — reflect on XP practices, identify improvements, and adapt the process. Use at the end of each iteration.
---

# Iteration Retrospective

## Workflow

1. **Load iteration data** — Stories completed, velocity, CI status, test coverage
2. **XP Practice Health Check**:
   - TDD compliance — Were tests written first?
   - CI discipline — Any broken builds? How long to fix?
   - Pair programming — Used for complex tasks?
   - Refactoring — Done regularly?
   - Simple design — Any over-engineering detected?
   - Customer involvement — Available when needed?
3. **Facilitate reflection**:
   - "What XP practices are working well?"
   - "Which practices are we struggling with?"
   - "What experiment should we try next iteration?"
4. **Define experiment** — ONE process improvement to try:
   - Hypothesis, metric, duration
5. **Write artifact** — Save to `{{planning_artifacts}}/iteration-{{N}}/retro.md`
6. **Update agent memory** — Add patterns to `learned-patterns.yaml`

## Retro Format

```markdown
# Iteration {{N}} Retrospective

## XP Practice Health
| Practice | Health | Notes |
|----------|--------|-------|
| TDD | 🟢 | Tests written first consistently |
| CI | 🟡 | Build broken once, fixed in 8 min |
| Pair Programming | 🟢 | Used for all complex tasks |
| Refactoring | 🟡 | Skipped twice during time pressure |
| Simple Design | 🟢 | No over-engineering detected |

## Velocity: {{n}} ideal days (trend: ↑↓→)

## Experiment for Next Iteration
Hypothesis: ...
Metric: ...
```

## Governance

- Retrospectives focus on PRACTICES, not just outcomes
- One experiment per iteration — measure before changing more

---
name: phoenix-safe-inspect-adapt
description: Facilitate the Inspect & Adapt (I&A) event at PI boundary — quantitative review, qualitative retrospective, and problem-solving workshop to drive continuous improvement.
---

# Inspect & Adapt

## Workflow

### Part 1 — PI System Demo (Quantitative)

1. **Present final PI increment** — Demonstrate all completed features
2. **Review PI objectives** — Compare committed vs. achieved
3. **Measure predictability** — % of objectives met (target: 80-100%)
4. **Review metrics** — Velocity, quality, dependency resolution

### Part 2 — Retrospective (Qualitative)

5. **Team retrospectives** — Each team identifies what went well / what didn't
6. **ART retrospective** — Roll up themes across teams
7. **Prioritize problems** — Dot-vote on top improvement areas

### Part 3 — Problem-Solving Workshop

8. **Root cause analysis** — Fishbone or 5 Whys on top problem
9. **Define improvement stories** — Specific, actionable items
10. **Add to backlog** — Improvement stories go into next PI planning

## Artifact

```markdown
# Inspect & Adapt — PI {{pi_id}}

## PI Objective Results
| Objective | Committed | Achieved | Notes |
|-----------|-----------|----------|-------|
| [Obj 1]   | Yes       | Yes      | — |
| [Obj 2]   | Yes       | No       | [reason] |

**Predictability**: {{achieved}} / {{committed}} = {{pct}}%

## Top Improvement Areas
1. [Problem] → Root Cause: [cause] → Improvement Story: [story]
2. [Problem] → Root Cause: [cause] → Improvement Story: [story]

## Action Items
- [ ] [Action 1]
- [ ] [Action 2]
```

## Governance

- CONST-005: All issues and improvements must be visible and tracked
- CONST-001: Improvement stories feed into next PI planning

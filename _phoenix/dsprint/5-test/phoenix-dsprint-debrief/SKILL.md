---
name: phoenix-dsprint-debrief
description: Debrief — analyze patterns across the 5 user tests, answer the sprint questions, and decide next steps. This is the culmination of the entire 5-day sprint.
---

# Debrief

## Workflow

1. **Review sprint questions** — Put them back on the board
2. **Compile notes** — Collect all observer notes from the 5 tests
3. **Find patterns** — What did 3 or more users do/say/feel?
4. **Map to sprint questions** — Does the data answer our questions?
5. **Classify results** — For each sprint question: answered, partially answered, or unanswered
6. **Decide next steps** — What does the team do with these learnings?
7. **Save** — Write to `{{planning_artifacts}}/dsprint/debrief.md`

## Debrief Template

```markdown
# Debrief — Day 5

## Sprint Questions Results
| Sprint Question | Answer | Evidence | Confidence |
|---|---|---|---|
| [Q1] | [Yes / No / Partial] | [3/5 users did X] | High / Medium / Low |
| [Q2] | [Yes / No / Partial] | [4/5 users said Y] | High / Medium / Low |

## Patterns Observed
| Pattern | Users (out of 5) | Impact |
|---|---|---|
| [Pattern 1] | 4/5 | High — validates core assumption |
| [Pattern 2] | 3/5 | Medium — suggests usability issue |
| [Pattern 3] | 2/5 | Low — worth monitoring |

## What Worked
- [Aspect of the prototype that users responded positively to]

## What Didn't Work
- [Aspect that confused or frustrated users]

## Next Steps
| Action | Type | Priority |
|---|---|---|
| [Action 1] | Build it | High |
| [Action 2] | Run another sprint | Medium |
| [Action 3] | More research needed | Low |
```

## Possible Next Steps

| Result | Next Step |
|---|---|
| Sprint questions confidently answered — positive | Proceed to build the real thing |
| Sprint questions answered — negative | Pivot: reshape the solution and sprint again |
| Sprint questions partially answered | Run a focused follow-up sprint on the unclear parts |
| Unexpected insights discovered | Explore the new direction — possibly re-shape and sprint |

## Rules

- Patterns require 3+ users — don't overfit to one user's opinion
- Answer the sprint questions directly — that's what the sprint was for
- Be honest — negative results are valuable; they save months of wasted building
- Next steps must be concrete and actionable

## Governance

- CONST-002: Debrief must answer the sprint questions from Day 1
- CONST-001: Debrief happens on Day 5 — same day as testing

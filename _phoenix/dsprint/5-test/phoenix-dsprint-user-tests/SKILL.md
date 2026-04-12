---
name: phoenix-dsprint-user-tests
description: Conduct user tests with 5 real users — one at a time, following the interview script. The team observes live and takes structured notes. Five users reveal ~85% of usability issues.
---

# User Tests

## Workflow

1. **Set up** — Recording running, note-taking grid ready, observers in place
2. **Test 5 users** — One at a time, ~30 minutes each
3. **Observe** — Rest of team watches live (or recording) and takes notes
4. **Note-taking grid** — Each observer tracks reactions per frame/moment
5. **Between sessions** — Quick team check-in (5 min) — just observations, no conclusions yet
6. **Save** — Write notes to `{{planning_artifacts}}/dsprint/test-notes/`

## Note-Taking Grid

```markdown
# Test Notes — User {{n}}

| Frame / Moment | User Reaction | Quote | Positive / Negative / Neutral |
|---|---|---|---|
| Entry point | [what happened] | "[what they said]" | Positive |
| Core interaction | [what happened] | "[what they said]" | Negative |
| Result screen | [what happened] | "[what they said]" | Neutral |

## Key Observations
- [Observation 1]
- [Observation 2]

## Sprint Question Answers
- Q1 [sprint question]: [what this user's experience suggests]
- Q2 [sprint question]: [what this user's experience suggests]
```

## Why 5 Users?

- 5 users reveal approximately 85% of usability problems
- After 5 users, patterns become clear and repetitive
- More users add diminishing returns for a sprint-speed validation
- Each session should be with a different person from the target audience

## Rules

- Real users from the target audience — not team members, not friends
- One at a time — never test users in groups
- Observers do not interact with the user during the test
- Notes are individual — observers write separately, merge at debrief
- No conclusions between sessions — just observations

## Governance

- CONST-001: All 5 tests happen on Day 5
- CONST-002: Tests must answer the sprint questions

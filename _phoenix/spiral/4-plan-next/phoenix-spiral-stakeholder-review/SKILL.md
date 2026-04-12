---
name: phoenix-spiral-stakeholder-review
description: Conduct a stakeholder review at the spiral boundary — present progress, gather feedback, validate direction, and obtain sign-off to proceed. No spiral advances without stakeholder approval.
---

# Stakeholder Review

## Workflow

1. **Prepare** — Compile cycle review, verification report, risk register
2. **Present progress** — Show the increment, objectives met, and risk delta
3. **Demonstrate** — Working software or prototype (appropriate to the spiral stage)
4. **Gather feedback** — Stakeholder reactions, concerns, new priorities
5. **Obtain sign-off** — Approval to proceed to the next spiral (or graduate)
6. **Save** — Write to `{{planning_artifacts}}/spiral-{{n}}/stakeholder-review.md`

## Stakeholder Review Template

```markdown
# Stakeholder Review — Spiral {{n}}

**Date**: {{date}}
**Attendees**: [list]

## Progress Summary
- Objectives achieved: {{count}} / {{total}}
- Risk score trend: [decreasing / stable / increasing]
- Increment maturity: [paper prototype | working prototype | partial system | operational system]

## Demonstration
[What was demonstrated — software, prototype, or document]

## Feedback
| Stakeholder | Feedback | Priority | Action |
|---|---|---|---|
| [Name] | [feedback] | High/Med/Low | [action] |

## Decision
**[PROCEED / PROCEED WITH CONDITIONS / PIVOT / STOP]**
**Conditions**: [if applicable]

## Sign-off
- [ ] [Stakeholder 1]
- [ ] [Stakeholder 2]
```

## Rules

- Every spiral boundary requires a stakeholder review (CONST-003)
- Present working artifacts, not just status reports
- Stakeholder feedback is captured and triaged — it informs the next spiral
- "Stop" is a valid outcome — the spiral model supports early termination to save investment

## Governance

- CONST-003: No spiral advances without stakeholder sign-off
- CONST-005: Stakeholder input informs graduation criteria evaluation

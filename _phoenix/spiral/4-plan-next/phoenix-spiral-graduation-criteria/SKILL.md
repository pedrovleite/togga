---
name: phoenix-spiral-graduation-criteria
description: Define, evaluate, and enforce graduation criteria — the conditions under which the project exits the spiral and transitions to operational delivery. Without clear criteria, spirals can loop indefinitely.
---

# Graduation Criteria

## Workflow

### Defining (Spiral 1 only)

1. **Identify dimensions** — Technical, risk, quality, stakeholder, business
2. **Set criteria** — Specific, measurable conditions for each dimension
3. **Get stakeholder agreement** — Criteria must be approved
4. **Save** — Write to `{{planning_artifacts}}/graduation-criteria.md`

### Evaluating (Every spiral boundary)

1. **Load criteria** — Current graduation criteria
2. **Assess each** — Met, partially met, or not met (with evidence)
3. **Overall verdict** — Graduate or continue spiraling
4. **If not graduating** — Identify which criteria to target in the next spiral
5. **Update** — Criteria can be revised (with justification and stakeholder approval)

## Graduation Criteria Template

```markdown
# Graduation Criteria

## Technical
- [ ] All critical risks scored ≤ 7 (Low)
- [ ] System architecture validated through implementation
- [ ] All NFRs verified

## Quality
- [ ] Verification pass rate ≥ 95%
- [ ] Zero critical defects open
- [ ] Regression suite complete

## Stakeholder
- [ ] Stakeholder sign-off obtained
- [ ] User acceptance criteria met

## Business
- [ ] Core value proposition demonstrated
- [ ] Deployment feasibility confirmed

## Evaluation — Spiral {{n}}
| Criterion | Status | Evidence |
|---|---|---|
| [Criterion 1] | Met | [reference] |
| [Criterion 2] | Not Met | [gap] |

**Verdict**: GRADUATE | CONTINUE (target criteria [X, Y] in next spiral)
```

## Rules

- Graduation criteria are defined before the first spiral begins
- They can be amended, but only with documented justification and stakeholder approval
- "Continue spiraling" is not a default — the burden of proof is on continuing, not graduating
- If criteria are consistently unmet, escalate to stakeholders for scope/strategy review

## Governance

- CONST-005: Graduation criteria are formally evaluated at every spiral boundary
- CONST-003: Stakeholders must approve any criteria changes

---
name: phoenix-lean-build-mvp
description: Design and build a minimum viable product — the smallest artifact that tests the riskiest assumption with real customers. Choose the right MVP type and keep scope ruthlessly minimal.
---

# Build MVP

## Workflow

1. **Review inputs** — Hypothesis, riskiest assumption, success threshold
2. **Select MVP type** — Match assumption type to MVP type:
   - Value assumption → Landing page, video, or smoke test
   - Usability assumption → Prototype or Wizard of Oz
   - Feasibility assumption → Single feature or technical spike
   - Growth assumption → Referral test or channel experiment
3. **Define scope** — Explicit in/out list
4. **Build** — Create the MVP (hours to days, not weeks)
5. **Quality check** — Does it test the assumption? Is it minimal?
6. **Deploy** — Get it in front of target users
7. **Save** — Document in `{{implementation_artifacts}}/mvps/mvp-{{id}}.md`

## MVP Specification Format

```markdown
# MVP {{id}} — {{name}}

**Hypothesis**: {{hypothesis_id}}
**Assumption**: [what we're testing]
**MVP Type**: [landing page | concierge | wizard-of-oz | prototype | single-feature | video]

## Scope
**In**: [what's included]
**Out**: [what's explicitly excluded]

## Success Threshold
[metric] ≥ [value] within [timeframe]

## Status
- [ ] Built
- [ ] Deployed
- [ ] Experiment started
```

## Rules

- If it takes more than one cycle to build, it's not an MVP — descope
- The MVP doesn't need to be pretty; it needs to produce data
- Don't build infrastructure; test the value first

## Governance

- CONST-003: Minimal scope — one assumption, one test
- CONST-002: No MVP without a hypothesis

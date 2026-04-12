---
name: phoenix-spiral-define-constraints
description: Document the constraints for the current spiral — budget, schedule, technical limitations, regulatory requirements, and team capacity. Constraints shape what is achievable in each iteration.
---

# Define Constraints

## Workflow

1. **Budget constraints** — How much can be spent in this spiral?
2. **Schedule constraints** — When must this spiral complete?
3. **Technical constraints** — Platform, language, infrastructure, compatibility limits
4. **Regulatory constraints** — Compliance, security, legal requirements
5. **Team constraints** — Available skills, capacity, dependencies on other teams
6. **Save** — Write to `{{planning_artifacts}}/spiral-{{n}}/constraints.md`

## Constraints Template

```markdown
# Constraints — Spiral {{n}}

## Budget
- Available: [amount]
- Committed: [amount]
- Remaining: [amount]

## Schedule
- Spiral start: [date]
- Spiral end: [date]
- Key milestones: [list]

## Technical
- Platform: [constraints]
- Compatibility: [constraints]
- Performance: [NFRs]

## Regulatory
- Compliance: [standards]
- Security: [requirements]

## Team
- Available capacity: [person-days or hours]
- Skill gaps: [if any]
- External dependencies: [if any]
```

## Rules

- Constraints must be documented before alternatives are evaluated
- Constraints are facts, not negotiable wishes — be realistic
- Update constraints if conditions change mid-spiral (document the change)
- Constraints carry forward to the risk analysis phase

## Governance

- CONST-003: Stakeholders must validate constraints at spiral boundary
- CONST-001: Constraints inform risk priorities

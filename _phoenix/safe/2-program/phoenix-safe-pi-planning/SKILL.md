---
name: phoenix-safe-pi-planning
description: Facilitate a PI Planning event — the heartbeat of the ART. Teams align on vision, plan iterations, identify risks, and commit to PI objectives with a confidence vote.
---

# PI Planning

## Workflow

### Day 1

1. **Business context** — Portfolio Manager presents strategic themes and vision
2. **Product vision** — Product Management presents the top features for this PI
3. **Architecture vision** — Architect presents enablers, NFRs, and guardrails
4. **Team breakouts** — Teams create iteration plans, estimate capacity, draft PI objectives
5. **Draft plan review** — Teams present plans; RTE captures risks and dependencies

### Day 2

6. **Planning adjustments** — Teams resolve dependencies, adjust scope
7. **Final plan review** — Teams present final plans
8. **Program risks** — RTE facilitates ROAM (Resolved / Owned / Accepted / Mitigated)
9. **Confidence vote** — All teams vote (1-5 fingers); re-plan if average < 3
10. **PI objectives** — Lock committed and uncommitted objectives

## Artifacts

| Artifact | Owner | Location |
|---|---|---|
| PI Objectives | Teams | `{{planning_artifacts}}/pi-{{pi_id}}/objectives.md` |
| Program Board | RTE | `{{planning_artifacts}}/pi-{{pi_id}}/program-board.md` |
| ROAM Board | RTE | `{{planning_artifacts}}/pi-{{pi_id}}/roam-risks.md` |
| Iteration Plans | Scrum Masters | `{{planning_artifacts}}/pi-{{pi_id}}/iterations/` |

## Governance

- CONST-001: PI alignment — all planned work must trace to PI objectives
- CONST-005: Risks must be captured and ROAM-classified
- Confidence vote below 3 triggers re-planning; never force a commit

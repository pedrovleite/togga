---
name: phoenix-safe-define-art
description: Define or update an Agile Release Train (ART) — the long-lived team-of-teams that delivers value in a value stream. Specify teams, roles, cadence, and PI schedule.
---

# Define ART

## Workflow

1. **Identify value stream** — Which value stream does this ART serve?
2. **Define teams** — 5-12 agile teams, cross-functional, 5-11 members each
3. **Assign roles** — RTE, Product Management, System Architect
4. **Set cadence** — PI length (typically 8-12 weeks / 4-6 iterations)
5. **Plan PI schedule** — Dates for PI Planning, System Demo, I&A
6. **Write artifact** — Save to `{{planning_artifacts}}/art-{{art_id}}.md`

## ART Definition Format

```markdown
# ART: {{art_name}}

**Value Stream**: {{value_stream}}
**PI Length**: {{pi_length}} weeks ({{iteration_count}} iterations)
**Iteration Length**: {{iteration_length}} weeks

## Roles
- RTE: [name/assignment]
- Product Management: [name]
- System Architect: [name]

## Teams
| Team | Focus | Size |
|---|---|---|
| Team Alpha | Frontend | 7 |
| Team Beta | Backend | 8 |
| Team Gamma | Platform | 6 |

## PI Calendar
| Event | Cadence | Duration |
|---|---|---|
| PI Planning | Every {{pi_length}} weeks | 2 days |
| ART Sync | Weekly | 30 min |
| System Demo | Every 2 weeks | 1 hour |
| Inspect & Adapt | End of PI | 3 hours |
```

## Rules

- An ART should have 50-125 people (5-12 teams)
- All teams in an ART share the same PI cadence
- Favor long-lived teams over project-based staffing

## Governance

- CONST-002: ART must be aligned to a value stream
- CONST-004: Respect role definitions — RTE, PM, Architect are distinct

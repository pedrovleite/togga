---
name: phoenix-safe-define-value-streams
description: Define value streams and map them to Agile Release Trains. Use to establish the organizational structure for value delivery.
---

# Define Value Streams

## Workflow

1. **Identify value streams** — How does value flow from concept to customer?
   - Operational value streams (how the business delivers value)
   - Development value streams (how software supports the business)
2. **Map ARTs** — For each development value stream, define Agile Release Trains:
   - ART name and mission
   - Teams within the ART (5-12 teams ideal)
   - ART boundaries and interfaces
3. **Identify dependencies** — Between ARTs and value streams
4. **Define cadence** — PI length, iteration length for each ART
5. **Write artifact** — Save to `{{planning_artifacts}}/value-streams.md`

## Value Stream Format

```markdown
# Value Streams — {{project_name}}

## Value Stream: [Name]
Mission: [How this stream delivers value]

### ART: [Name]
- Teams: [list]
- PI Length: {{pi_length}} iterations
- Iteration Length: {{iteration_length}} weeks
- Dependencies: [other ARTs]
```

## Guidelines

- Value streams are long-lived — they outlast projects
- ARTs should be as independent as possible (minimize cross-ART dependencies)
- Each ART should be able to deliver value independently

## Governance

- CONST-002: All work flows through value streams
- CONST-005: Value stream structure is visible to all levels

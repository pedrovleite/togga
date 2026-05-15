---
name: phoenix-document-project
description: Analyze an existing project and generate comprehensive documentation. Use when joining a brownfield project that needs documentation.
agent_owner: analyst
phase: 1-analysis
---

# Document Project

Analyzes an existing codebase and generates comprehensive project documentation.

## Workflow

1. **Scan** — Analyze project structure, dependencies, and patterns
2. **Architecture** — Document the system architecture
3. **Components** — Document key components and their responsibilities
4. **Data Model** — Document data structures and schemas
5. **APIs** — Document API endpoints and contracts
6. **Generate** — Create structured documentation files

## Output

Generates files in `{planning_artifacts}/project-docs/`:
- `overview.md` — Project overview and purpose
- `architecture.md` — System architecture
- `components.md` — Component catalog
- `data-model.md` — Data structures
- `api-reference.md` — API documentation

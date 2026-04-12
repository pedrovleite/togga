---
name: phoenix-scrum-create-backlog
description: Create an initial product backlog from requirements, product brief, or PRD. Use at the start of a project to build the ordered list of everything needed.
---

# Create Product Backlog

## Prerequisites

- Product brief or PRD exists, OR user provides requirements verbally

## Workflow

1. **Gather inputs** — Load product brief, PRD, or ask user for requirements
2. **Identify themes** — Group related requirements into themes/epics
3. **Write stories** — For each requirement, create a user story with:
   - Title, role, capability, business value
   - Acceptance criteria (Given/When/Then)
   - Priority: Must Have / Should Have / Could Have / Won't Have (MoSCoW)
4. **Order backlog** — Sort by priority, dependencies, and value
5. **Present backlog** — Show ordered table with story ID, title, priority, estimate placeholder
6. **Write artifact** — Save to `{{planning_artifacts}}/product-backlog.md`

## Backlog Format

```markdown
# Product Backlog — {{project_name}}

| # | Story ID | Title | Priority | Estimate | Status |
|---|----------|-------|----------|----------|--------|
| 1 | US-001   | ...   | Must     | -        | New    |
```

## Governance

- CONST-005: All stories must trace to requirements — no invented work
- Every story MUST have acceptance criteria

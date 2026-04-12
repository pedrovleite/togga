---
name: phoenix-create-epics-and-stories
description: Break PRD into epics and user stories with acceptance criteria. Required before sprint planning. Use when you have a validated PRD and architecture.
---

# Create Epics and Stories

Breaks down the PRD into epics and implementation-ready user stories.

## Prerequisites
- PRD at `{planning_artifacts}/prd.md`
- Architecture at `{planning_artifacts}/architecture.md`

## Workflow
1. Extract features from PRD
2. Group into epics
3. Break epics into user stories
4. Write acceptance criteria for each story
5. Estimate complexity (S/M/L/XL)
6. Define dependencies between stories
7. Generate epics and stories document

## Story Format
```markdown
### Story: [Story Title]
**As a** [persona], **I want** [goal], **so that** [benefit].

**Acceptance Criteria:**
- [ ] Given [context], when [action], then [result]
- [ ] Given [context], when [action], then [result]

**Complexity:** M
**Dependencies:** [list]
```

## Output
Save to `{planning_artifacts}/epics-and-stories.md`

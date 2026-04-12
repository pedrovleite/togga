---
name: phoenix-xp-create-story-map
description: Create a story map organizing user activities, tasks, and stories into a visual map of the product. Use at project start.
---

# Create Story Map

## Workflow

1. **Gather inputs** — Product brief, requirements, or user discussion
2. **Identify activities** — Top-level user goals (horizontal axis)
3. **Break into tasks** — Steps within each activity
4. **Write stories** — Specific implementable items under each task
5. **Prioritize vertically** — Walking skeleton on top, nice-to-haves below
6. **Draw release slices** — Horizontal lines grouping stories into releases
7. **Write artifact** — Save to `{{planning_artifacts}}/story-map.md`

## Story Map Format

```markdown
# Story Map — {{project_name}}

## Activities (left → right)
| Activity 1 | Activity 2 | Activity 3 |
|------------|------------|------------|
| Task 1.1   | Task 2.1   | Task 3.1   |
| Task 1.2   | Task 2.2   | Task 3.2   |

## Release 1 (Walking Skeleton)
- ST-001: [story under Task 1.1]
- ST-002: [story under Task 2.1]

## Release 2
- ST-003: [story under Task 1.2]
...
```

## Key Principle

The **walking skeleton** (Release 1) delivers a thin end-to-end slice through all activities. It's the simplest thing that could possibly work across the whole system.

## Governance

- CONST-006: All stories must trace to requirements
- CONST-002: Walking skeleton = simplest design

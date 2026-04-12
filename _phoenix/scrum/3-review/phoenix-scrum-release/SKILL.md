---
name: phoenix-scrum-release
description: Create a release from the sprint increment with semantic versioning and changelog. DevOps exclusive.
---

# Release

## Prerequisites

- Sprint Review completed
- Product Owner accepted the increment
- All quality gates passing

## Workflow

1. **Verify quality gates**:
   - [ ] All tests passing
   - [ ] Build succeeds
   - [ ] Code review approved
   - [ ] QA approved
   - [ ] Sprint Review completed
2. **Determine version** — Semantic versioning:
   - MAJOR — Breaking changes
   - MINOR — New features, backward compatible
   - PATCH — Bug fixes only
3. **Generate changelog** — From completed stories:
   - Features, fixes, improvements grouped
4. **Create release** — Tag, changelog, release notes
5. **Update tracking** — Record release in sprint artifacts

## Release Format

```markdown
# Release v{{version}}

## Sprint {{N}} — {{date}}

### Features
- US-001: [description]

### Fixes
- US-005: [description]

### Improvements
- US-003: [description]
```

## Governance

- CONST-003: DevOps has EXCLUSIVE authority over releases
- Quality gates are non-negotiable (CONST-002)

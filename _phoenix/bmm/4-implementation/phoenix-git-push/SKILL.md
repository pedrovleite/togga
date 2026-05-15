---
name: phoenix-git-push
description: Git push workflow with quality gate validation. DevOps exclusive. Use when code is ready to push to remote.
agent_owner: devops
phase: 4-implementation
---

# Git Push

DevOps-exclusive git push workflow.

## Prerequisites (Quality Gates)
- [ ] Lint passes
- [ ] Tests pass
- [ ] Build succeeds
- [ ] Code review completed

## Workflow
1. Validate all quality gates
2. Stage changes
3. Create descriptive commit message
4. Push to remote branch

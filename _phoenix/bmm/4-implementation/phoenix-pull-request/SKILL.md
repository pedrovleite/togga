---
name: phoenix-pull-request
description: Create a pull request with description, labels, and reviewers. DevOps exclusive. Use when a feature branch is ready for review.
agent_owner: devops
phase: 4-implementation
---

# Pull Request

DevOps-exclusive PR creation workflow.

## Workflow
1. Validate branch has all commits pushed
2. Generate PR description from story and changes
3. Add labels and link to story
4. Create PR via gh CLI
5. Notify team

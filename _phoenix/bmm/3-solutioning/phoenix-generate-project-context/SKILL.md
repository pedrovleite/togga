---
name: phoenix-generate-project-context
description: Generate a project-context.md file that gives LLM agents comprehensive context about the project. Use when agents need background information.
agent_owner: analyst
phase: 3-solutioning
---

# Generate Project Context

Creates a `project-context.md` file that provides comprehensive project context for all agents.

## Workflow
1. Scan project structure
2. Read key config files (package.json, tsconfig, etc.)
3. Summarize architecture and tech stack
4. List key conventions and patterns
5. Generate `project-context.md`

## Output
Save to project root as `project-context.md`

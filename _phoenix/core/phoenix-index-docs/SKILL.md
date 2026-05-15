---
name: phoenix-index-docs
description: Lightweight document indexing for LLM scanning. Creates an index of project documentation for quick agent reference. Use when agents need project context.
agent_owner: core
phase: core
---

# Phoenix Index Docs

Creates a lightweight index of project documentation to help agents quickly find relevant information.

## Workflow

1. Scan the project for documentation files (.md, .txt, .rst)
2. Extract title, first paragraph, and key topics from each
3. Generate a `doc-index.yaml` with paths, titles, and summaries
4. Output is optimized for LLM token efficiency

## Output

```yaml
# _phoenix/_config/doc-index.yaml
documents:
  - path: "docs/architecture.md"
    title: "System Architecture"
    summary: "Describes the microservices architecture with 5 services..."
    topics: [architecture, microservices, API gateway]
  - path: "README.md"
    title: "Project Overview"
    summary: "E-commerce platform built with Next.js and PostgreSQL..."
    topics: [overview, setup, getting-started]
```

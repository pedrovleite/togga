---
name: phoenix-shard-doc
description: Split large documents into smaller, manageable files. Use when a document is too large for effective processing or review.
agent_owner: core
phase: core
---

# Phoenix Shard Doc

Splits large documents into smaller, logically coherent files.

## Workflow

1. Analyze the document structure (headings, sections, topics)
2. Identify natural split points
3. Split into files, each with:
   - Proper heading hierarchy
   - Self-contained content
   - Cross-references to related shards
4. Generate an index file linking all shards

## Splitting Strategies

| Strategy | When to Use |
|----------|-------------|
| **By Heading** | Document has clear heading structure |
| **By Size** | Target a specific token/line count per shard |
| **By Topic** | Group related content regardless of structure |

## Output

```
{original-file}-shards/
├── index.md         → Table of contents with links
├── shard-01-{topic}.md
├── shard-02-{topic}.md
└── shard-03-{topic}.md
```

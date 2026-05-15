---
name: phoenix-distillator
description: LLM-optimized document compression. Reduces documents to their essential content while preserving meaning. Use when documents are too long for context windows.
agent_owner: core
phase: core
---

# Phoenix Distillator

Compresses documents to their essential content, optimized for LLM consumption.

## Workflow

1. Accept a document or file path
2. Analyze the document structure and content
3. Extract key information, decisions, and requirements
4. Produce a compressed version that preserves all essential meaning
5. Report compression ratio

## Compression Levels

| Level | Ratio | Preserves |
|-------|-------|-----------|
| **Light** | ~70% | All details, removes redundancy |
| **Medium** | ~40% | Key points, decisions, requirements |
| **Heavy** | ~20% | Only critical facts and decisions |

## Rules

- Never lose critical information (requirements, decisions, constraints)
- Preserve all proper nouns, versions, and specific values
- Maintain document structure (headings, lists)
- Output in the same format as input (Markdown → Markdown)

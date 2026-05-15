---
name: phoenix-editorial-review-prose
description: Prose quality review for documents. Checks grammar, clarity, tone, and readability. Use when you want to improve the writing quality of a document.
agent_owner: core
phase: core
---

# Phoenix Editorial Review — Prose

Reviews document prose quality across multiple dimensions.

## Review Dimensions

1. **Grammar & Spelling** — Correct errors
2. **Clarity** — Simplify complex sentences, remove ambiguity
3. **Tone** — Ensure consistent professional tone
4. **Readability** — Check sentence length, paragraph structure
5. **Conciseness** — Remove filler words, redundancy
6. **Active Voice** — Prefer active over passive constructions

## Output Format

For each issue found:
```
[LINE X] [DIMENSION] — Original: "..." → Suggested: "..."
```

Followed by a summary with counts per dimension and an overall quality score (1-10).

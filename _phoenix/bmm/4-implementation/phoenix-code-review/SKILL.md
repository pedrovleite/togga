---
name: phoenix-code-review
description: Code review workflow. Reviews code changes against quality standards and best practices. Use when code needs review.
---

# Code Review

Reviews code changes for quality, correctness, and adherence to standards.

## Review Checklist
1. Correctness — Does it do what the story requires?
2. Tests — Adequate test coverage?
3. Security — No vulnerabilities (OWASP Top 10)?
4. Performance — No obvious bottlenecks?
5. Readability — Clear naming, good structure?
6. Patterns — Follows project conventions?

## Severity Levels
- **CRITICAL** — Must fix before merge (security, data loss, crash)
- **HIGH** — Should fix before merge (bugs, missing tests)
- **MEDIUM** — Improve before merge (readability, minor issues)
- **LOW** — Consider fixing (style, optimization suggestions)

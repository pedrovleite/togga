---
name: phoenix-code-review
description: Code review workflow. Reviews code changes against quality standards and best practices. Use when code needs review.
agent_owner: dev
phase: 4-implementation
---

# Code Review

Reviews code changes for quality, correctness, and adherence to standards.

## When to use
- A story's `phoenix-dev-story` is complete and ready for review
- A pull request is opened and needs human-level sign-off
- A risky change (security-sensitive, refactor, performance-critical) ships
- Re-reviewing after CRITICAL/HIGH findings are fixed

## When NOT to use
- Pure documentation changes (use `phoenix-editorial-review-prose` instead)
- Auto-generated code (review the generator, not the output)
- WIP that the author hasn't finished — review polished work, not drafts

## Workflow
1. Read the story and acceptance criteria
2. Walk the diff systematically against the checklist below
3. Categorise each finding by severity
4. CRITICAL/HIGH → block; MEDIUM/LOW → comment for discussion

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

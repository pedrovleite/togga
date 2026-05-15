---
name: phoenix-validate-prd
description: Validate an existing PRD for completeness, consistency, and quality. Use when you want to verify a PRD before moving to architecture.
agent_owner: pm
phase: 2-plan-workflows
---

# Validate PRD

Reviews an existing PRD for completeness and quality.

## When to use
- PRD has been drafted (via `phoenix-create-prd` or hand-written) and is about to inform architecture
- Returning to a PRD after edits — verify nothing regressed
- As a readiness gate before invoking `phoenix-create-architecture`

## When NOT to use
- PRD doesn't exist yet → `phoenix-create-prd` first
- The PRD needs significant rewriting → `phoenix-edit-prd` first; validate after
- Only checking acceptance criteria of stories → use `phoenix-check-implementation-readiness` instead

## Checks
- All FRs have acceptance criteria
- NFRs have measurable targets
- No orphan requirements (all trace to user needs)
- Consistent terminology
- No contradicting requirements
- Priority assigned to all items

## Output
Validation report with pass/fail per check and recommendations.

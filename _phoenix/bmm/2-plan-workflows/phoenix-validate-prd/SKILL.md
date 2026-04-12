---
name: phoenix-validate-prd
description: Validate an existing PRD for completeness, consistency, and quality. Use when you want to verify a PRD before moving to architecture.
---

# Validate PRD

Reviews an existing PRD for completeness and quality.

## Checks
- All FRs have acceptance criteria
- NFRs have measurable targets
- No orphan requirements (all trace to user needs)
- Consistent terminology
- No contradicting requirements
- Priority assigned to all items

## Output
Validation report with pass/fail per check and recommendations.

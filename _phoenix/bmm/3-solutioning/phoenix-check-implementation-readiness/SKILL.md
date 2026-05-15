---
name: phoenix-check-implementation-readiness
description: Validate alignment between PRD, architecture, and stories. Required gate before implementation. Use when you want to verify everything is ready for development.
agent_owner: architect
phase: 3-solutioning
---

# Check Implementation Readiness

Validates that all planning artifacts are aligned and ready for implementation.

## Checks
1. All PRD requirements are covered by stories
2. Architecture supports all functional requirements
3. NFRs have corresponding architectural provisions
4. All stories have acceptance criteria
5. Dependencies are identified and ordered
6. No contradictions between documents

## Output
Pass/fail report with any gaps identified.

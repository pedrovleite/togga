---
name: phoenix-qa-loop
description: Iterative QA testing loop with automatic escalation. Review → fix → review cycle. Use when code needs quality validation.
agent_owner: qa
phase: 4-implementation
---

# QA Loop

## When to use
- `phoenix-dev-story` has completed and code is in "review" state
- A story needs QA validation before merge
- A previous QA pass left findings that have now been addressed (re-enter the loop)

## When NOT to use
- Code is not yet implementation-complete → wait for `phoenix-dev-story` to finish
- Documentation-only PR → editorial review skills, not QA
- E2E test design / patterns question → use `phoenix-e2e-testing-patterns`

## Workflow
Iterative quality assurance loop:
1. Review implementation against acceptance criteria
2. Identify issues and report them
3. Developer fixes issues
4. Re-review
5. Max 3 iterations before escalation to user

## Self-Healing
If review finds only CRITICAL issues (max 2), attempt automatic fix before reporting.

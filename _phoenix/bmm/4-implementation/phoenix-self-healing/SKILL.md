---
name: phoenix-self-healing
description: Self-recovery workflow for automatic fixing of CRITICAL code review issues. Max 2 iterations.
agent_owner: core
phase: 4-implementation
---

# Self-Healing

Automatic fix workflow for CRITICAL issues found during code review.

## Rules
- Only triggers for CRITICAL severity issues
- Maximum 2 fix iterations
- If not resolved after 2 attempts → escalate to user
- Always re-run full validation after each fix attempt

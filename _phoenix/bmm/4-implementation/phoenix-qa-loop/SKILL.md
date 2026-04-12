---
name: phoenix-qa-loop
description: Iterative QA testing loop with automatic escalation. Review → fix → review cycle. Use when code needs quality validation.
---

# QA Loop

Iterative quality assurance loop:
1. Review implementation against acceptance criteria
2. Identify issues and report them
3. Developer fixes issues
4. Re-review
5. Max 3 iterations before escalation to user

## Self-Healing
If review finds only CRITICAL issues (max 2), attempt automatic fix before reporting.

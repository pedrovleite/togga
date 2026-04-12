---
name: phoenix-dev-story
description: Full story implementation workflow — from reading the story to marking it complete. Required for each story. Use when you're ready to implement a specific story.
---

# Dev Story

Complete story implementation workflow with 10 steps.

## Workflow

<step id="1" name="find-story">
Find the next ready story from sprint-status.yaml or accept a direct path.
</step>

<step id="2" name="load-context">
Load project context, architecture, and related documentation.
</step>

<step id="3" name="detect-continuation">
Check if this is a continuation of previous work (review feedback, etc.).
</step>

<step id="4" name="mark-in-progress">
Update sprint-status.yaml to mark story as "in-progress".
</step>

<step id="5" name="implement">
Implement each task using red-green-refactor cycle:
1. Write a failing test
2. Implement the minimum code to pass
3. Refactor for quality
</step>

<step id="6" name="write-tests">
Author comprehensive tests (unit, integration as needed).
</step>

<step id="7" name="run-validations">
Run lint, tests, and build. Fix any failures.
</step>

<step id="8" name="validate-task">
Validate against acceptance criteria, mark task complete.
</step>

<step id="9" name="story-complete">
All tasks done → update status to "review".
</step>

<step id="10" name="communicate">
Present implementation summary to the user.
</step>

## Critical Rules
- Execute ALL tasks sequentially
- NEVER stop for "milestones" — continue until the step is complete
- Only HALT on explicit blocking conditions
- NEVER execute git push (DevOps exclusive)

---
name: phoenix-xp-dev-story
description: Implement a story end-to-end using XP practices — acceptance tests, TDD cycles, integration. Use for the full development workflow.
---

# Develop Story (XP Style)

## Workflow

1. **Read story** — Load story card with acceptance tests from customer
2. **Write acceptance tests** — Translate customer criteria into automated tests (with Tester)
3. **Break into tasks** — Small technical tasks, each 0.5-1 ideal day
4. **Create branch** — `story/{story-id}-{short-title}`
5. **For each task, TDD cycle**:
   - 🔴 Write failing unit test
   - 🟢 Write minimum code to pass
   - 🔵 Refactor
   - Commit at each green step
6. **Run acceptance tests** — All customer criteria met?
7. **Integrate** — Merge to main branch, CI runs full suite
8. **Code review** — Another developer reviews (collective ownership)
9. **Customer acceptance** — Customer verifies acceptance tests pass
10. **Mark done** — Update iteration plan

## Commit Flow

```
[ST-NNN] Red: Failing test for [behavior]
[ST-NNN] Green: [behavior] implemented
[ST-NNN] Refactor: [improvement]
[ST-NNN] Red: Failing test for [next behavior]
[ST-NNN] Green: [next behavior] implemented
...
[ST-NNN] Story complete: all acceptance tests pass

Co-Developed-By: Phoenix AI
```

## Quality Gates

- [ ] All TDD cycles followed (red → green → refactor)
- [ ] All acceptance tests passing
- [ ] All unit tests passing
- [ ] CI build green
- [ ] Code review approved
- [ ] Customer accepted

## Governance

- CONST-001: Every line of code has a test
- CONST-002: Simplest implementation
- CONST-003: Integrated into main at least daily
- CONST-006: No work beyond the story

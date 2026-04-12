---
name: phoenix-scrum-increment
description: Define and validate the potentially shippable increment — what is being delivered this sprint. Use to formalize what the sprint produced.
---

# Sprint Increment

## Workflow

1. **Load completed stories** — All stories marked Done in the sprint
2. **Verify each story**:
   - Meets Definition of Done?
   - Code reviewed and approved?
   - QA tested and passed?
   - Product Owner accepted?
3. **Define increment** — The sum of all completed stories forms the increment:
   - List of features/changes delivered
   - What the user can now do that they couldn't before
   - Integration points with existing functionality
4. **Validate** — Is the increment potentially shippable?
   - All tests passing on main/develop branch
   - No blocking bugs
   - Documentation complete
5. **Present increment** — Summary of what was delivered
6. **Decide** — Ship now, or bundle with next sprint?

## Increment Format

```markdown
# Sprint {{N}} Increment

## New Capabilities
- Users can now [capability from US-001]
- System now supports [capability from US-003]

## Stories Included
| Story | Title | Points |
|-------|-------|--------|
| US-001 | ... | 5 |

## Quality Status
- Tests: ✅ All passing
- Build: ✅ Clean
- Review: ✅ All approved

## Ship Decision: [Ship / Bundle into next sprint]
```

## Governance

- CONST-002: Increment must meet Definition of Done
- Product Owner makes the final ship/hold decision

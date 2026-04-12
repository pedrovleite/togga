---
name: phoenix-safe-strategic-themes
description: Define or update strategic themes — the business drivers that guide portfolio investment decisions. Use to align all work with business strategy.
---

# Strategic Themes

## Workflow

1. **Gather business context** — Current strategy, market conditions, competitive landscape
2. **Define themes** — 3-5 strategic themes that guide investment:
   - Each theme has a name, description, and success metric
   - Themes are stable (change quarterly at most)
3. **Map to value streams** — Which value streams serve each theme?
4. **Set investment allocation** — Percentage of budget per theme
5. **Write artifact** — Save to `{{planning_artifacts}}/strategic-themes.md`

## Strategic Themes Format

```markdown
# Strategic Themes — {{project_name}}

## Theme 1: [Name]
Description: [What business outcome are we driving?]
Success Metric: [How do we know we're succeeding?]
Budget Allocation: [XX%]
Value Streams: [list]

## Theme 2: [Name]
...
```

## Examples

- "Improve Customer Onboarding" — Reduce time-to-first-value by 50%
- "Platform Reliability" — Achieve 99.9% uptime
- "Market Expansion" — Launch in 3 new markets this year
- "Developer Experience" — Reduce build time to under 5 minutes

## Governance

- CONST-002: All epics must align to at least one strategic theme
- Themes are reviewed quarterly (or at portfolio sync events)

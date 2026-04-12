---
name: phoenix-scrum-burndown
description: Generate sprint burndown chart data showing remaining work over time. Use to track sprint progress.
---

# Sprint Burndown

## Workflow

1. **Load sprint** — Current sprint plan, story estimates, completion dates
2. **Calculate burndown data** — For each day of the sprint:
   - Total remaining points = sum of incomplete story estimates
   - Ideal burndown = linear decrease from total to 0
3. **Analyze trend**:
   - **On track** 🟢 — Actual ≤ ideal line
   - **At risk** 🟡 — Actual > ideal by < 20%
   - **Off track** 🔴 — Actual > ideal by ≥ 20%
4. **Generate output** — CSV data for visualization
5. **Present summary** — Text-based burndown with trend

## Output Format

```csv
day,remaining_points,ideal_points
1,20,18
2,18,16
3,15,14
...
```

## Burndown Analysis

| Pattern | Meaning | Action |
|---------|---------|--------|
| Tracking ideal | Healthy sprint | Continue |
| Above ideal early | Slow start | Monitor, may recover |
| Above ideal mid-sprint | Sprint goal at risk | Raise in standup (SURF-002) |
| Below ideal | Ahead of schedule | Consider pulling from backlog |
| Flat line | Work stuck | Check for impediments |
| Sudden drop | Large story completed | Normal — verify quality |

## Governance

- SURF-002: If burndown shows sprint goal at risk, escalate to Scrum Master

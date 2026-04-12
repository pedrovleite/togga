---
name: phoenix-kanban-cumulative-flow
description: Generate cumulative flow diagram data showing cards in each column over time. Use for deep flow analysis and bottleneck detection.
---

# Cumulative Flow Diagram

## Workflow

1. **Load board history** — Card transitions with timestamps
2. **Build CFD data** — For each day/period:
   - Count cards in each column (cumulative stacking)
   - Record: date, backlog_count, ready_count, in_progress_count, review_count, done_count
3. **Analyze CFD**:
   - **Widening band** → WIP growing (bad)
   - **Narrowing band** → WIP decreasing (good)
   - **Flat top line** → No new work entering (starvation risk)
   - **Flat done line** → Nothing completing (blockage)
   - **Parallel bands** → Stable flow (ideal)
   - **Bulging band** → Bottleneck in that column
4. **Generate output** — Write CFD data as CSV for visualization
5. **Present insights** — Textual analysis of what the CFD reveals

## Output Format

```csv
date,backlog,ready,in_progress,review,done
2026-04-01,12,3,2,1,5
2026-04-02,11,3,3,1,5
...
```

## Reading the CFD

| Pattern | Meaning | Action |
|---------|---------|--------|
| Bands roughly parallel | Stable flow | Maintain current WIP limits |
| Band widening | WIP growing | Lower WIP limits |
| Done line flat | Nothing completing | Investigate bottleneck |
| Top line flat | No new input | Check backlog health |
| One band bulging | Column bottleneck | Add capacity or split |

## Output

Write `cfd-data.csv` to `{{planning_artifacts}}/cfd-data.csv`.

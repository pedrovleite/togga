---
name: phoenix-kanban-metrics
description: Generate flow metrics report — lead time, cycle time, throughput, WIP, and flow efficiency. Use to understand your process health.
---

# Flow Metrics

## Workflow

1. **Load board history** — Read card transitions with timestamps
2. **Calculate metrics**:
   - **Lead Time** — Average, P50, P85, P95 (creation → Done)
   - **Cycle Time** — Average, P50, P85, P95 (In Progress → Done)
   - **Throughput** — Cards/week rolling average (4-week window)
   - **WIP** — Current count per column
   - **Flow Efficiency** — Active time vs wait time
   - **Blocked Rate** — % of time cards spent blocked
3. **Detect trends** — Compare current period vs previous period
4. **Identify bottlenecks** — Column with highest average wait time
5. **Present report** — Table format with trend indicators (↑↓→)

## Report Format

```
Flow Metrics Report — Week of {{date}}
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Lead Time:       Avg {{n}}d | P85 {{n}}d  {{trend}}
Cycle Time:      Avg {{n}}d | P85 {{n}}d  {{trend}}
Throughput:      {{n}} cards/week          {{trend}}
Current WIP:     {{n}} / {{limit}}
Flow Efficiency: {{n}}%                    {{trend}}
Blocked Rate:    {{n}}%                    {{trend}}
Bottleneck:      {{column}} (avg {{n}}d wait)
```

## Health Indicators

- 🟢 Flow efficiency > 40%
- 🟡 Flow efficiency 15-40%
- 🔴 Flow efficiency < 15%

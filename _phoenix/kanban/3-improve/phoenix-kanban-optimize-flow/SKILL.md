---
name: phoenix-kanban-optimize-flow
description: Recommend flow optimizations based on metrics and board analysis. Use when flow metrics indicate room for improvement.
---

# Optimize Flow

## Workflow

1. **Load metrics** — Current lead time, cycle time, throughput, WIP, blocked rate
2. **Diagnose issues** — Pattern matching:
   - High lead time + normal cycle time → **Queue problem** (too much waiting in Ready)
   - High cycle time → **Execution problem** (cards too big or unclear)
   - Low throughput + high WIP → **Too much WIP** (context switching)
   - High blocked rate → **Dependency problem**
   - Column always full → **Bottleneck**
   - Column always empty → **Starvation**
3. **Recommend changes** — One at a time, with expected impact:
   - Adjust WIP limits
   - Split a column into sub-columns
   - Add a buffer column
   - Change card sizing policy
   - Introduce swimlanes
   - Add explicit policies
4. **Present recommendation** — With before/after projection
5. **Track experiment** — Record in retrospective if accepted

## Common Optimization Patterns

| Symptom | Diagnosis | Action |
|---------|-----------|--------|
| High lead time, normal cycle time | Queue buildup | Lower WIP limit on upstream columns |
| High WIP, low throughput | Context switching | Lower WIP limits globally |
| One column always full | Bottleneck | Add capacity or split column |
| Cards bouncing back | Unclear DoD | Strengthen exit criteria |
| Large variance in cycle time | Inconsistent sizing | Enforce card splitting for L/XL |

## Governance

- Changes are experiments, not permanent — measure impact before committing
- One change at a time — isolate variables

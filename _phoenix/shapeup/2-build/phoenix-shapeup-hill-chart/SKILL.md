---
name: phoenix-shapeup-hill-chart
description: Update the hill chart — the primary progress tracking tool in Shape Up. Each scope moves from "unknown" (uphill) to "known" (downhill) to "done". No percentage estimates, no burndown charts.
---

# Hill Chart

## How It Works

The hill chart has two sides:

```
        ╱╲
       ╱  ╲
      ╱    ╲
     ╱      ╲
    ╱        ╲
───╱──────────╲───
 Uphill    Downhill
(figuring   (executing
 it out)    known work)
```

- **Uphill (left)**: Uncertainty — "I'm still figuring out how to do this"
- **Top of the hill**: "I know how to do this now"
- **Downhill (right)**: Execution — "I just need to finish building it"

## Workflow

1. **Place scopes** — Each scope is a dot on the hill chart
2. **Move scopes** — As understanding grows, move dots uphill → over the hill → downhill
3. **Communicate** — The hill chart is the only progress report needed
4. **Watch for stuck** — A scope that doesn't move for long is a warning sign
5. **Update regularly** — At least twice per week
6. **Save** — Write to `{{planning_artifacts}}/cycles/cycle-{{n}}/hill-chart.md`

## Hill Chart Format

```markdown
# Hill Chart — Cycle {{n}}, Week {{w}}

## {{pitch_title}}

Uphill (unknown)                    Top                    Downhill (done)
|----|----|----|----|----|----|----|----|----|----|----|----|----|----|
                   ● Scope A                    ● Scope B
     ● Scope C                                              ● Scope D ✓

## Movement Since Last Update
- Scope A: moved from mid-uphill to near-top (approach figured out)
- Scope C: stuck (investigating rabbit hole — may need scope cut)
- Scope D: completed ✓
```

## Reading the Hill Chart

| Signal | Meaning | Action |
|---|---|---|
| Dots moving right | Healthy progress | Continue |
| Dot stuck uphill | Team is struggling with unknowns | Consider scope cut or re-approach |
| All dots downhill | Execution mode — on track | Continue |
| Dot stuck at top | Transition uncertainty | May need to split the scope |

## Rules

- Hill charts replace status meetings, burndown charts, and % complete
- Teams update their own hill chart — no one else moves their dots
- A stuck scope is a signal, not a failure — it's information
- Hill charts are visible to everyone but controlled by the team

## Governance

- CONST-004: Teams control their own hill chart — autonomy
- CONST-001: If scopes are stuck late, cut scope to fit the time

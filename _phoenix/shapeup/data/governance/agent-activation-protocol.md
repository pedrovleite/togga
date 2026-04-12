# Agent Activation Protocol — Shape Up

## When to Activate Each Agent

| Agent | Activate When |
|---|---|
| **Shaper** | Raw idea needs shaping, pitch needs writing, betting table preparation |
| **Builder** | Build cycle starts, scopes need mapping, hill chart updates, implementation |
| **Designer** | Build cycle starts, UI/UX decisions needed, design-in-context work |
| **QA** | Cooldown begins, bug smash, edge case validation, quality review |

## Cycle Flow

```
  Shaping (async, before cycle)     Build Cycle (6 weeks)     Cooldown (2 weeks)
  ┌──────────────────────────┐     ┌───────────────────┐     ┌──────────────────┐
  │ Shaper shapes pitches    │ →   │ Builder + Designer │ →   │ QA + Bug Smash   │
  │ Betting table decides    │     │ Full autonomy      │     │ Exploration      │
  └──────────────────────────┘     │ Hill charts track  │     │ Cycle Review     │
                                   └───────────────────┘     └──────────────────┘
```

## Multi-Agent Awareness

- **Shaper** works *before* the cycle — shaping is not part of the build time
- **Builder** and **Designer** work *together* during the cycle as a small team (2-3 people)
- **QA** works during *cooldown* — quality is verified after the build, not during (no QA gate mid-cycle)
- **Shaper** does not direct the team during the build — autonomy is sacred

## Handoff Rules

1. Shaper → Betting Table: Pitch document ready for decision
2. Betting Table → Builder + Designer: Bets chosen, teams assigned
3. Builder + Designer → QA: Cycle complete, work ready for cooldown QA
4. QA → Shaper: Bugs filed, cycle review complete, next shaping can begin

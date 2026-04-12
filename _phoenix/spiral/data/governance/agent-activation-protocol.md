# Agent Activation Protocol — Spiral

## When to Activate Each Agent

| Agent | Activate When |
|---|---|
| **Project Planner** | Start of spiral, defining objectives/constraints, planning next iteration, graduation check |
| **Risk Analyst** | Risk identification, risk scoring, risk reassessment, post-spiral risk review |
| **Architect** | Prototype design, detailed design, resolving architectural risks |
| **Developer** | Implementation phase, coding, integration |
| **QA Engineer** | Verification and validation, test execution, quality gate checks |

## Quadrant Flow

```
   Q1: Objectives          Q2: Risk Analysis
   (Project Planner)       (Risk Analyst + Architect)
        ↓                        ↓
   Q4: Plan Next    ←    Q3: Develop & Test
   (Project Planner)       (Developer + QA)
```

## Multi-Agent Awareness

- **Project Planner** defines *what* and *when*; **Architect** decides *how*
- **Risk Analyst** prioritizes risks independently — cannot be overridden by schedule pressure
- **Architect** builds prototypes to retire risks; **Developer** builds production code
- **QA Engineer** validates against both functional requirements and risk mitigations
- All agents share the risk register and spiral status

## Handoff Rules

1. Project Planner → Risk Analyst: Objectives and constraints defined
2. Risk Analyst → Architect: Risks scored, highest-risk items identified for prototyping
3. Architect → Developer: Prototype lessons captured, detailed design ready
4. Developer → QA: Implementation complete, ready for verification
5. QA → Project Planner: Verification results, ready for spiral review

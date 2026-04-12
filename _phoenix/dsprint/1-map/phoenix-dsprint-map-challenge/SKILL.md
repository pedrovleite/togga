---
name: phoenix-dsprint-map-challenge
description: Map the challenge — create a simple user journey map showing how customers encounter and interact with the product. The map becomes the shared understanding for the entire sprint.
---

# Map the Challenge

## Workflow

1. **List actors** — Who are the key people involved? (customer, support, admin, etc.)
2. **Identify the end goal** — What is the customer trying to achieve?
3. **Map the journey** — Steps from discovery to the end goal (5-15 steps)
4. **Add context** — Expert insights, data points, "How Might We" notes
5. **Keep it simple** — The map should fit on one whiteboard/page
6. **Save** — Write to `{{planning_artifacts}}/dsprint/map.md`

## Map Format

```markdown
# Sprint Map

## Actors
[Customer] → [Support Agent] → [System]

## Journey
[Discover] → [Learn] → [Sign Up] → [First Use] → [Achieve Goal]

## Detailed Steps
1. Customer hears about the product from [channel]
2. Customer visits the landing page
3. Customer explores features
4. Customer signs up
5. Customer completes onboarding
6. Customer uses core feature
7. Customer achieves [goal]

## How Might We (HMW) Notes
- HMW make step 3 easier?
- HMW reduce drop-off at step 5?
- HMW ensure step 7 delivers real value?
```

## Rules

- The map is intentionally simple — not a detailed process diagram
- Everyone on the team contributes to the map
- "How Might We" notes capture opportunities without solving them yet
- The map will be used to pick the target area on Day 1

## Governance

- CONST-002: The map connects to the sprint goal and questions
- CONST-001: Map is created on Day 1 — no deferral

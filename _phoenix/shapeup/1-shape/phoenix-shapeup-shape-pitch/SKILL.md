---
name: phoenix-shapeup-shape-pitch
description: Shape a raw idea into a pitch — define the problem, sketch the solution at fat-marker level, identify rabbit holes, and set clear boundaries. This is the core shaping activity.
---

# Shape Pitch

## Workflow

1. **Start with the problem** — Not the solution. What pain exists?
2. **Narrow the problem** — Find the specific, bounded version of the problem
3. **Sketch the solution** — Fat-marker sketch:
   - For UI: breadboarding (boxes and arrows showing flow, not layout)
   - For backend: system diagram showing key components and interactions
   - Level of abstraction: "a form here with these fields" not "a 16px rounded input"
4. **Find rabbit holes** — What could blow up the timeline?
   - Technical unknowns
   - Edge cases that could explode scope
   - Dependencies on other teams
5. **Declare no-gos** — What are we explicitly NOT doing?
6. **Check fit** — Does this fit the appetite? If not, cut more

## Shaping Levels

| Too abstract | Just right | Too concrete |
|---|---|---|
| "Improve notifications" | "Add a notification center with unread count and mark-all-read" | "16px bell icon, dropdown with cards showing timestamp, avatar..." |

## Fat-Marker Sketch Example

```
[Dashboard] → [Click notification bell] → [Notification list]
  - Shows unread count badge
  - List of recent notifications (last 20)
  - Mark all as read button
  NO-GO: email notifications, push notifications, notification preferences
```

## Rules

- Shape at the right level — leave room for the builder to make decisions
- If you can't sketch the solution, the idea isn't ready to shape
- Every rabbit hole must be addressed: solved in advance, declared out of scope, or acknowledged as a risk
- The pitch is the complete output — no supplementary docs needed

## Governance

- CONST-002: Work must be shaped before building
- CONST-001: Solution must fit within the appetite

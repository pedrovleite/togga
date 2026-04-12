---
name: phoenix-shapeup-write-pitch
description: Write a formal pitch document — the complete artifact that goes to the betting table. Includes problem, appetite, solution sketch, rabbit holes, and no-gos.
---

# Write Pitch

## Pitch Template

```markdown
# Pitch: {{title}}

## Problem
[What pain exists? Who feels it? Why does it matter now?]

## Appetite
**[Small Batch: 2 weeks | Big Batch: 6 weeks]**

## Solution
[Fat-marker sketch — breadboard or system diagram]

### Key elements
1. [Element 1] — [what it does]
2. [Element 2] — [what it does]
3. [Element 3] — [what it does]

## Rabbit Holes
- [Rabbit hole 1] — **Addressed**: [how we pre-solved or bounded it]
- [Rabbit hole 2] — **Out of scope**: [declared a no-go]

## No-Gos
- [Thing we are explicitly NOT doing]
- [Another thing we're NOT doing]
```

## Workflow

1. **Gather shaping work** — Problem, solution sketch, rabbit holes from the shape-pitch skill
2. **Write the pitch** — Use the template above
3. **Review** — Does it stand on its own? Could a builder pick this up and start working?
4. **Save** — Write to `{{planning_artifacts}}/pitches/pitch-{{id}}.md`

## Quality Checks

- [ ] Problem is clearly stated (not a solution disguised as a problem)
- [ ] Appetite is explicitly declared
- [ ] Solution is at fat-marker level (not too abstract, not too concrete)
- [ ] At least 2 rabbit holes identified and addressed
- [ ] No-gos are listed (at least 1)
- [ ] A builder can start working from this pitch without further explanation

## Rules

- One pitch per idea — don't combine multiple ideas
- The pitch replaces all other spec documents — it IS the spec
- Pitches must be self-contained; no external references needed

## Governance

- CONST-002: Pitch is the gate between shaping and building
- CONST-003: Only pitched work goes to the betting table

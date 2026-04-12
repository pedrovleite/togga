---
name: phoenix-dsprint-build-prototype
description: Build the prototype — a realistic-looking artifact that follows the storyboard frame by frame. It must be real enough that users react naturally but disposable enough to throw away after testing.
---

# Build Prototype

## Workflow

1. **Set up tooling** — Choose the right prototype tool for the concept
2. **Build frame by frame** — Follow the storyboard exactly
3. **Add realistic content** — Real-looking text, images, data (not lorem ipsum)
4. **Create transitions** — Link frames so the user can "click through" naturally
5. **Polish the surface** — Make it look real on the outside (Goldilocks quality)
6. **Save** — Document at `{{implementation_artifacts}}/dsprint/prototype-notes.md`

## Goldilocks Quality

Not too low, not too high — just right:

| Too Low | Just Right | Too High |
|---|---|---|
| Wireframe with boxes | Realistic-looking mockup | Production code |
| "Button goes here" | Real button with real label | Animated micro-interactions |
| Lorem ipsum | Real-sounding content | Actual backend integration |

## Prototype Checklist

```markdown
# Prototype — Day 4

**Tool**: [Figma / Keynote / HTML / etc.]
**Frames**: {{count}}

## Frame Status
| # | Frame | Status | Notes |
|---|---|---|---|
| 1 | [Entry] | Done | — |
| 2 | [Step 2] | Done | — |
| 3 | [Core interaction] | Done | Used static data |
| 4 | [Result] | Done | — |

## Realistic Content
- [ ] Real-looking text (no lorem ipsum)
- [ ] Realistic images/data
- [ ] Consistent visual style
- [ ] Clickable interactions work

## Status
- [ ] All frames built
- [ ] Transitions connected
- [ ] Trial run passed
```

## Rules

- Follow the storyboard — don't improvise or add features
- Use realistic content — users react differently to "lorem ipsum" vs. real text
- One linear path — no branching (users follow the storyboard path)
- Done in one day — if it's taking too long, simplify

## Governance

- CONST-005: Prototype is disposable — just real enough to test
- CONST-001: Built in one day — Day 4 only

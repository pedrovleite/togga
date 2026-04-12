---
name: phoenix-spiral-build-prototype
description: Build a prototype to resolve a high-priority risk. Prototypes are quick, disposable experiments — their purpose is to answer a specific question about a risk, not to deliver production code.
---

# Build Prototype

## Workflow

1. **Identify the risk** — Which high-priority risk does this prototype address?
2. **Define the question** — What specific question will this prototype answer?
3. **Choose prototype type**:
   - **Proof of Concept** — Can this technology do X?
   - **Architectural Spike** — Does this design approach work under load?
   - **UI Mockup** — Do users understand this interaction?
   - **Integration Test** — Can systems A and B communicate?
   - **Paper Prototype** — Is the workflow logical? (early spirals)
4. **Set scope** — Minimum effort to answer the question
5. **Build** — Create the prototype
6. **Evaluate** — Did it answer the question? Is the risk resolved?
7. **Document** — Save to `{{planning_artifacts}}/spiral-{{n}}/prototypes/prototype-{{id}}.md`

## Prototype Template

```markdown
# Prototype {{id}} — Spiral {{n}}

**Risk**: R-{{risk_id}} — [risk description]
**Question**: [What are we trying to answer?]
**Type**: PoC | Spike | Mockup | Integration | Paper

## Scope
**In**: [what's included]
**Out**: [what's excluded]

## Results
**Answer**: [What did we learn?]
**Risk Status**: Resolved | Reduced | Unchanged
**Residual Risk**: [if any]

## Recommendation
[Proceed with this approach | Try alternative | Escalate]
```

## Rules

- Prototypes are disposable — never carry prototype code into production
- One prototype per risk question; don't combine
- If the prototype doesn't resolve the risk, try an alternative approach
- Document both positive and negative results

## Governance

- CONST-002: High-risk items require prototyping before commitment
- CONST-004: Prototype results advance the project's understanding

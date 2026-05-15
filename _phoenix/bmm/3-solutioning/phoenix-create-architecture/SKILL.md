---
name: phoenix-create-architecture
description: Create architecture documentation including system design, component diagrams, and ADRs. Required before implementation. Use when you have a PRD and need technical architecture.
agent_owner: architect
phase: 3-solutioning
---

# Create Architecture

Transforms PRD requirements into technical architecture documentation.

## Prerequisites
- PRD must exist at `{planning_artifacts}/prd.md`

## When to use
- PRD is complete and validated; ready to translate into technical design
- Onboarding a new project that has scope but no formal architecture
- Significant architectural change (new bounded context, major refactor)

## When NOT to use
- No PRD yet → run `phoenix-create-prd` first
- Tiny feature that fits within existing architecture → skip; ADR alone may suffice (`phoenix-create-adr`)
- Implementation details (algorithm choice, code structure) — those live in stories, not architecture

## Workflow
1. Analyze PRD requirements (FR, NFR, CON)
2. Propose technology stack with trade-off analysis
3. Design system architecture (components, boundaries, data flow)
4. Create Architecture Decision Records (ADRs)
5. Define API contracts
6. Design data model
7. Plan for scalability, security, and observability
8. Generate architecture document

## Output
Save to `{planning_artifacts}/architecture.md`

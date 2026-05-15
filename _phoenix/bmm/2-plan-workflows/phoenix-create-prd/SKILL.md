---
name: phoenix-create-prd
description: Create a Product Requirements Document from a product brief. Required before architecture and implementation. Use when you have a product brief and need to define requirements.
agent_owner: pm
phase: 2-plan-workflows
---

# Create PRD

Transforms a product brief into a detailed Product Requirements Document.

## Prerequisites
- Product brief must exist at `{planning_artifacts}/product-brief.md`

## When to use
- A validated product brief exists and you need to formalise requirements
- Project is moving from discovery into planning
- Stakeholders need a shared, written reference for scope

## When NOT to use
- No product brief yet → run `phoenix-create-product-brief` first
- Editing an existing PRD → use `phoenix-edit-prd`
- Validating an existing PRD → use `phoenix-validate-prd`
- For a tiny scope where a story file suffices

## Workflow
1. Load and analyze the product brief
2. Extract functional requirements (FR)
3. Extract non-functional requirements (NFR)
4. Define constraints (CON)
5. Create user personas
6. Define user stories at a high level
7. Generate the PRD document

## Output
Save to `{planning_artifacts}/prd.md`

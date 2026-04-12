---
name: phoenix-scrum-estimate
description: Estimate stories using the configured method — story points, t-shirt sizes, or hours. Use during backlog refinement or sprint planning.
---

# Estimate Stories

## Workflow

1. **Load config** — Read `estimation_unit` from config (story-points / t-shirt-sizes / hours)
2. **Load stories** — Read unestimated stories from backlog
3. **Present each story** — Show title, description, acceptance criteria
4. **Estimate** — Based on configured method:
   - **Story Points**: Fibonacci (1, 2, 3, 5, 8, 13, 21) — relative complexity
   - **T-Shirt Sizes**: XS, S, M, L, XL — quick rough estimate
   - **Hours**: Absolute time — least recommended but sometimes required
5. **Record estimate** — Update story in backlog
6. **Flag outliers** — Stories estimated > 13 points or XL should be split
7. **Present summary** — Show all estimates with total capacity view

## Estimation Guide — Story Points

| Points | Meaning |
|--------|---------|
| 1 | Trivial — simple change, well-understood |
| 2 | Small — straightforward, minimal risk |
| 3 | Medium — moderate complexity, some unknowns |
| 5 | Large — complex, multiple components |
| 8 | Very large — significant complexity, consider splitting |
| 13 | Huge — split strongly recommended |
| 21 | Epic-sized — MUST split before sprint |

## Estimation Guide — T-Shirt Sizes

| Size | Equivalent Points | Guideline |
|------|-------------------|-----------|
| XS | 1 | Trivial change |
| S | 2-3 | Small, well-understood |
| M | 5 | Moderate complexity |
| L | 8 | Complex, multiple parts |
| XL | 13+ | Split before sprint |

## Governance

- Estimates belong to the team — Product Owner does not estimate
- Scrum Master facilitates, does not influence estimates

---
name: phoenix-qa-generate-e2e-tests
description: Generate end-to-end tests from user stories and acceptance criteria. Use when you need E2E test coverage for implemented features.
agent_owner: qa
phase: 4-implementation
---

# QA Generate E2E Tests

Generates end-to-end tests from acceptance criteria.

## Workflow
1. Load story acceptance criteria
2. Map criteria to test scenarios
3. Generate test code (Playwright/Cypress)
4. Include happy path + error cases + edge cases

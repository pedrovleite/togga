---
id: ship-saas-mvp
name: "Ship a SaaS MVP"
description: "From product brief to first production release of a secure-by-design SaaS."
bmm_phases:
  - 1-analysis
  - 2-plan-workflows
  - 3-solutioning
  - 4-implementation
estimated_duration: "3-6 weeks"
recommended_bundle: secure-saas
---

# Workflow: Ship a SaaS MVP

A 7-step recipe from idea to production. Each step names the Phoenix skills to invoke and the agent that drives them.

Pair with the [`secure-saas`](../bundles/secure-saas.yaml) bundle for the curated skill set.

---

## Step 1 — Define the product (Analyst → PM)

**Goal:** Produce a validated product brief and PRD.

**Skills:**
- `phoenix-create-product-brief` (Analyst) — guided brief creation
- `phoenix-create-prd` (Grace, PM) — transform brief into PRD with FR/NFR/CON
- `phoenix-validate-prd` (Grace) — completeness and consistency check

**Exit criteria:** PRD passes validation with no failing checks.

---

## Step 2 — Architect the system (Alan)

**Goal:** Lock technical decisions, threat model, and contracts before code.

**Skills (run in order):**
- `phoenix-create-architecture` — top-level system design + ADRs
- `phoenix-api-design` — REST/GraphQL contracts
- `phoenix-database-design` — engine, ORM, schema, indexing
- `phoenix-auth-patterns` — JWT/OAuth2/OIDC + RBAC/ABAC choices
- `phoenix-threat-modeling` — STRIDE + asset analysis
- `phoenix-attack-tree` — for the 2–3 most critical assets

**Exit criteria:** Architecture document complete, threat model produced, at least 3 ADRs recorded.

---

## Step 3 — Break down into stories (PM + SM)

**Goal:** Sprint-ready stories with acceptance criteria.

**Skills:**
- `phoenix-create-epics-and-stories` (Grace) — decompose PRD + architecture
- `phoenix-check-implementation-readiness` (Alan) — gate before sprint planning
- `phoenix-sprint-planning` (Jeff, SM) — Sprint 1 plan

**Exit criteria:** Sprint 1 plan exists with ordered stories and capacity matched.

---

## Step 4 — Build (Dev + QA, per story)

**Goal:** Implement each story with quality gates.

**Per-story loop:**
1. `phoenix-create-story` (Jeff) — prepare story for implementation
2. `phoenix-dev-story` (Linus, Dev) — implement against acceptance criteria
3. `phoenix-code-review` (Linus) — internal review
4. `phoenix-qa-loop` (Margaret, QA) — iterative review-fix-review

**Exit criteria per story:** all AC met, QA loop closed, no CRITICAL findings.

---

## Step 5 — End-to-end testing (Margaret)

**Goal:** Confidence to ship.

**Skills (run after first sprint of stories is integrated):**
- `phoenix-e2e-testing-patterns` — establish suite conventions (one-shot)
- `phoenix-qa-generate-e2e-tests` — produce tests from acceptance criteria

**Exit criteria:** Smoke suite passes in CI under 3 minutes; critical user journeys covered.

---

## Step 6 — Ship (DevOps / Kent)

**Goal:** Get changes from branch to production safely.

**Skills (Kent exclusive authority):**
- `phoenix-git-push` — push with quality gate validation
- `phoenix-pull-request` — open PR with description, labels, reviewers
- `phoenix-release` — semver tag, changelog, production deploy

**Exit criteria:** Production deploy verified by smoke; rollback path identified.

---

## Step 7 — Reflect (SM)

**Goal:** Capture learnings before the next sprint.

**Skills:**
- `phoenix-sprint-status` (Jeff) — final status snapshot
- `phoenix-retrospective` (Jeff) — what worked / what didn't / action items
- `phoenix-correct-course` (Jeff, optional) — if significant changes needed

**Exit criteria:** Retro action items captured; next sprint focus decided.

---

## When NOT to use this workflow

- Solo dev quick experiments → use the `quick-startup` bundle and `phoenix-quick-dev` workflow instead
- Pure infrastructure work → use the `harden-production-app` workflow
- Existing app being modernised → use `enterprise-migration` workflow

## Tips for first-time users

- Don't skip Step 2's threat model. Adding security later costs 10× more.
- Run lint (`scripts/lint-skills.mjs`) before any skill invocation if you've customised the catalogue.
- The exit criteria are the gate. Don't advance with open exit criteria — that's how MVPs become legacy.

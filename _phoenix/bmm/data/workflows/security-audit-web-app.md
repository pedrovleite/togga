---
id: security-audit-web-app
name: "Security Audit — Web App"
description: "Structured 6-step security audit for an existing web application: inventory, threat model, attack surface review, observability gap, remediation plan, and verification."
bmm_phases:
  - 1-analysis
  - 3-solutioning
  - 4-implementation
estimated_duration: "1-2 weeks"
recommended_bundle: secure-saas
---

# Workflow: Security Audit — Web App

A 6-step recipe to audit the security posture of an existing web application and produce a defensible remediation plan. Pairs with the [`secure-saas`](../bundles/secure-saas.yaml) bundle.

Use when you inherit an undocumented app, before a major release, after an incident, or as part of a yearly review. **Not** a substitute for an external pen-test — this is the internal pass that surfaces and prioritises issues you can fix yourself.

---

## Step 1 — Inventory the system (Analyst → Architect)

**Goal:** Produce a single artifact that lists every component, data store, third-party dependency, and trust boundary.

**Skills:**
- `phoenix-document-project` (Analyst) — generate baseline documentation if none exists
- `phoenix-generate-project-context` (Analyst) — LLM-readable project context

**Exit criteria:** A written component map exists, with every external dependency and data store named, and trust boundaries identified.

---

## Step 2 — Threat-model the critical assets (Alan)

**Goal:** Identify the assets worth protecting and the threats that target them.

**Skills (run in order):**
- `phoenix-threat-modeling` — STRIDE / PASTA against the inventory from Step 1
- `phoenix-attack-tree` — build trees for the 2–3 highest-value assets

**Exit criteria:** Threat model document lists at least 5 prioritised threats with severity + likelihood; attack trees exist for the top assets.

---

## Step 3 — Review attack surface (Alan)

**Goal:** Confirm each external interface is hardened and intentional.

**Skills (run in parallel, one per surface):**
- `phoenix-auth-patterns` — review auth/authz: token lifetimes, scopes, RBAC/ABAC enforcement points, MFA coverage
- `phoenix-api-design` — review API surface: input validation, rate limits, error leakage, versioning hygiene
- `phoenix-database-design` — review data layer: PII handling, encryption-at-rest, query injection paths, backup access

**Exit criteria:** Each surface has a written finding list (`PASS` / `FAIL` per check) with concrete next actions.

---

## Step 4 — Observability gap analysis (Kent)

**Goal:** Confirm you can detect an attack in progress and reconstruct it after the fact.

**Skills:**
- `phoenix-observability` — review logs/metrics/traces coverage, SLI/SLO targets, alert routing, runbook completeness

**Exit criteria:** Gap list produced — every threat from Step 2 either maps to an existing alert/runbook, or is added to the remediation backlog with a target detection method.

---

## Step 5 — Remediation plan (Alan + PM)

**Goal:** Turn findings into a prioritised, scoped backlog with explicit decisions.

**Skills:**
- `phoenix-create-adr` — record significant security decisions (e.g. "we accept risk X because Y") as ADRs
- `phoenix-create-epics-and-stories` (Grace) — decompose remediation work into actionable stories with acceptance criteria

**Exit criteria:** Remediation epics + stories exist, each tied to a threat ID from Step 2 and prioritised by severity × exposure.

---

## Step 6 — Verify with tests (Margaret)

**Goal:** Lock in the fixes with regression tests so the audit findings don't return.

**Skills:**
- `phoenix-e2e-testing-patterns` — establish suite conventions for security-critical journeys (auth, authz, secret handling)
- `phoenix-qa-generate-e2e-tests` — generate E2E tests covering the threats from Step 2 (especially: privilege escalation, IDOR, replayability)
- `phoenix-qa-loop` — iterative review-fix-review until findings close
- `phoenix-code-review` — ensure remediation patches pass internal review before merge

**Exit criteria:** E2E security suite runs in CI; every CRITICAL/HIGH finding from Steps 2–4 has at least one regression test guarding it.

---

## When NOT to use this workflow

- Greenfield project still in design → use `ship-saas-mvp` with security baked into Step 2 from the start
- Compliance audit against a specific framework (SOC2, ISO27001) → run that framework's checklist alongside; this workflow won't satisfy auditors by itself
- Active incident response → stop, follow your incident runbook, run this workflow after the post-mortem
- Pure infrastructure hardening → use `harden-production-app` workflow (Sprint 3 backlog)

## Tips for first-time auditors

- **Time-box Step 1.** Inventory can swallow a week — declare done when you have 80% coverage of components handling user data.
- **Severity beats novelty.** A boring missing rate-limit on `/login` outranks a clever crypto critique. Fix the boring ones first.
- **Write ADRs for accepted risks.** Risks you knowingly accept must be documented; risks you didn't know about become incidents. The ADR is the difference.
- **Tests are the only audit artifact that doesn't decay.** A document gets stale. A passing CI test keeps proving the fix every commit.

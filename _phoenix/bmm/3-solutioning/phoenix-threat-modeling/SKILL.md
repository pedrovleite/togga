---
name: phoenix-threat-modeling
description: Threat modelling with STRIDE/PASTA and security requirement extraction. Invoked by the Architect (Alan) during Solutioning to build secure-by-design architectures.
agent_owner: architect
phase: 3-solutioning
source:
  origin: awesome-skills
  upstream_name: threat-modeling-expert
  upstream_date: 2026-02-27
---

# Phoenix Threat Modeling

Systematic identification of threats and mitigations against the proposed architecture. Output ties back to `architecture.md` and generates non-functional security requirements for the PRD.

## Prerequisites
- `architecture.md` in `{planning_artifacts}/` (or initial draft)
- Knowledge of actors, sensitive data, and trust boundaries

## When to use
- Design of new system or feature touching sensitive data, auth, or external integrations
- Architecture review before implementation (readiness gate)
- Preparation for security audit
- Risk triage before investing in controls

## When NOT to use
- No scope/authorisation for security analysis → escalate to Alan
- Formal legal/compliance need → out of scope
- Automated scanning only → use SAST/DAST tooling

## Workflow
1. Define scope, assets, and trust boundaries
2. Draw Data Flow Diagram (DFD) with components and flows
3. Apply STRIDE to each component:
   - **S**poofing — authentication
   - **T**ampering — integrity
   - **R**epudiation — non-repudiation/audit
   - **I**nformation disclosure — confidentiality
   - **D**enial of service — availability
   - **E**levation of privilege — authorisation
4. Build attack trees for critical paths (delegate to [[phoenix-attack-tree]])
5. Prioritise threats (likelihood × impact)
6. Design mitigations per threat and map to concrete controls
7. Document accepted residual risk

## Output
Save to `{planning_artifacts}/threat-model.md`:
- DFD diagram + trust boundaries
- STRIDE × component matrix
- Prioritised threat ranking
- Proposed mitigations with owner and deadline
- Residual risk

## Handoff
- → Architect (Alan): incorporate mitigations into `architecture.md`
- → PM (Grace): register security NFRs in the PRD
- → QA (Margaret): derive test scenarios for mitigations

## Principles
- Focus on data flows, not just components
- Consider insider threats and supply chain
- Link every threat to a concrete requirement or control
- Threat model is a living artifact — revisit on every architectural change
- Never store credentials or detailed exploits without access control

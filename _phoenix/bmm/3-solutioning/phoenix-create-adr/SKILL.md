---
name: phoenix-create-adr
description: Create an Architecture Decision Record (ADR) using MADR / Y-statement / RFC formats. Use when capturing a significant technical decision that future-you needs to understand.
agent_owner: architect
phase: 3-solutioning
source:
  origin: awesome-skills
  upstream_name: architecture-decision-records
  upstream_date: 2026-02-27
---

# Create ADR

Records *why* a technical decision was made — not just *what*. ADRs are short, evergreen documents that capture context, options considered, the choice, and the consequences. Future-you (or a new team member) reads them to understand the reasoning that the code alone can't reveal.

## Prerequisites
- A decision exists that meets the "significant" bar (see When to use)
- Access to `{planning_artifacts}/adrs/` (or equivalent)

## When to use
- Adopting a new framework / library / runtime / language
- Choosing a database engine, ORM, or persistence strategy
- Picking an API style (REST vs GraphQL vs RPC) or auth strategy
- Defining a deprecation or migration plan
- Resolving a contested team debate where the rationale must outlive the meeting

## When NOT to use
- Minor patches, bug fixes, or routine maintenance
- Decisions reversible in < 1 day with no migration cost
- Implementation details that belong in code comments
- Decisions the [[phoenix-create-architecture]] document already covers in full

## Workflow
1. **Title** — "ADR-NNNN: <decision>". Use a short, declarative title. Number incrementally.
2. **Context** — what triggered the decision? Constraints, drivers, forces in tension. 3-5 sentences.
3. **Options considered** — list 2-5 alternatives. For each: 1-line summary + key trade-offs (pros/cons).
4. **Decision** — state it crisply. One sentence.
5. **Rationale** — *why* this option over the others. Tie back to the forces in §Context.
6. **Consequences** — what now changes? Both positive (capabilities unlocked) and negative (debt incurred, options closed).
7. **Status** — Proposed | Accepted | Deprecated | Superseded by ADR-NNNN.
8. **Links** — related ADRs, PRD sections, spike notes.

## Output
Save to `{planning_artifacts}/adrs/<NNNN>-<slug>.md`. Increment NNNN from the highest existing number.

## Templates

### MADR (default — concise, opinionated)
```markdown
# ADR-0042: Use PostgreSQL for primary OLTP

## Context
We need a relational store with strong consistency, mature ecosystem,
and EU-hosting options.

## Decision
Use PostgreSQL 16 on Neon (serverless EU region).

## Consequences
+ Mature ORM ecosystem (Drizzle/Prisma); SQL-fluent team
+ EU residency without infra ops overhead
− Cold starts (~200ms p95) on free tier
− Lock-in to Neon-specific extensions if used

## Status
Accepted (2026-05-13). Supersedes ADR-0031 (SQLite).

## Links
- PRD §NFR-2 (GDPR)
- ADR-0031 (superseded)
```

### Y-statement (one-liner)
> In the context of **<situation>**, facing **<concern>**, we decided for **<option>** and against **<alternatives>**, to achieve **<benefit>**, accepting **<downside>**.

### RFC (longer, for cross-team decisions)
Use when the decision affects > 1 team or external stakeholders. Structure: Abstract → Motivation → Detailed design → Drawbacks → Alternatives → Unresolved questions.

## Handoff
- → [[phoenix-create-architecture]]: incorporate accepted ADR into the architecture document
- → [[phoenix-validate-prd]] (rare): if the decision reshapes a PRD requirement, propagate back
- → [[phoenix-edit-prd]]: when the ADR adds a constraint the PRD must reflect

## Principles
- Short: target 200-400 words per ADR. Long ADRs don't get re-read.
- Evergreen: write so the document still makes sense in 2 years
- One decision per ADR; don't bundle
- Don't delete ADRs — supersede them. The history of decisions is itself valuable
- Status must change as the world changes (Deprecated, Superseded)
- Numbering is permanent; never reuse a number

## Anti-patterns
- Writing the ADR after the migration is complete and the rationale is forgotten
- Generic templates filled with project boilerplate ("we considered the tradeoffs")
- ADRs with no Consequences section — the most read part of any ADR
- Confusing ADR with design doc — design docs explain *how*; ADRs explain *why*
- Pretending a decision was "obvious" — record the alternatives even when the choice was clear

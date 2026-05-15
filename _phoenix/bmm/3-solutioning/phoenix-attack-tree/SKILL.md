---
name: phoenix-attack-tree
description: Build attack trees to visualise attack paths and prioritise defences. Invoked by the Architect (Alan), typically as a sub-step of phoenix-threat-modeling.
agent_owner: architect
phase: 3-solutioning
source:
  origin: awesome-skills
  upstream_name: attack-tree-construction
  upstream_date: 2026-02-27
---

# Phoenix Attack Tree

Visual modelling of attack paths with AND/OR decomposition, cost/skill/detectability annotations, and per-branch mitigation mapping.

## AUTHORISED USE ONLY
Applies to defensive analysis on systems where scope and authorisation exist. Do not use for reconnaissance or pen-testing without written mandate.

## When to use
- Visualise complex attack scenarios on a critical component
- Identify defensive gaps before release
- Communicate risk to non-technical stakeholders
- Support [[phoenix-threat-modeling]] in specific STRIDE branches

## When NOT to use
- Generic risk review without attack-path focus → use [[phoenix-threat-modeling]] directly
- No defined scope/asset → stop and clarify with Alan

## Workflow
1. Confirm scope, critical asset, and attacker archetype
2. Define the **root goal** (e.g. "exfiltrate customer data")
3. Decompose into sub-goals with AND (all required) / OR (any suffices)
4. Iterate until leaves are executable (concrete attacker action)
5. Annotate each leaf with:
   - **Cost** (€/resources)
   - **Skill** (low/medium/high)
   - **Time** (hours/days)
   - **Detectability** (existing logs/alerts)
6. Identify paths of least resistance (low cost + low detectability)
7. Map mitigations per branch and quantify impact
8. Prioritise defensive investment

## Suggested format (Markdown + Mermaid)
```mermaid
graph TD
    Root["Exfiltrate customer data"] --> A["Compromise admin credentials"]
    Root --> B["Exploit SQLi in /search"]
    A --> A1["Phishing<br/>€500 / medium / 2d / log alert"]
    A --> A2["Token leak in Git<br/>€0 / low / 1h / no alert"]
    B --> B1["..."]
```

## Output
Save to `{planning_artifacts}/attack-trees/{asset}.md`. Link from `threat-model.md`.

## Handoff
- → [[phoenix-threat-modeling]]: fold prioritised leaves into the STRIDE matrix
- → DevOps (Kent): cover observability gaps surfaced (missing alerts)
- → QA (Margaret): test scenarios for critical attack paths

## Principles
- Think like an attacker, measure like a defender
- Trees are living artifacts: revisit when auth, infra, or external deps change
- Share only with authorised stakeholders; redact specific exploits

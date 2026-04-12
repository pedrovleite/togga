---
name: phoenix-scrum-impediment
description: Log and resolve a sprint impediment — identify root cause, find resolution, track progress. Use when something blocks sprint progress.
---

# Impediment Management

## Workflow

1. **Log impediment**:
   - Description — What is blocked?
   - Affected stories — Which stories are impacted?
   - Root cause — Why is it blocked?
   - Category: Technical / External / Resource / Clarity / Environment
2. **Assess impact** — How many stories affected? Is sprint goal at risk?
3. **Resolution strategy**:
   - **Technical** → Debug, investigate, propose fix
   - **External** → Identify contact, escalate, suggest workaround
   - **Resource** → Suggest reallocation or scope adjustment
   - **Clarity** → Surface specific questions to Product Owner
   - **Environment** → Fix setup, config, or tooling issue
4. **Execute resolution** — Apply strategy
5. **Update impediment log** — Record resolution or escalation
6. **Update standup** — Report in next daily standup

## Impediment Log Format

```
IMP-NNN: [Title]
Status: Open / In Progress / Resolved
Category: [Technical/External/Resource/Clarity/Environment]
Affected Stories: [US-XXX, US-YYY]
Root Cause: ...
Resolution: ...
Date Raised: ...
Date Resolved: ...
```

## Governance

- SURF-003: Impediments are escalated to Scrum Master immediately
- STUCK-002: 5+ errors on a story → auto-log as impediment
- Scrum Master owns impediment resolution — exclusive responsibility

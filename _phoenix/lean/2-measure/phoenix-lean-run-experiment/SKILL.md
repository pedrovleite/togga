---
name: phoenix-lean-run-experiment
description: Execute an experiment — deploy the treatment, collect raw data, monitor for issues, and ensure clean data collection. Do not analyze during this phase.
---

# Run Experiment

## Workflow

1. **Pre-flight check** — Experiment design approved? Tracking instrumented? Sample size set?
2. **Deploy treatment** — Activate the A/B test, publish the landing page, start interviews
3. **Monitor** — Check for technical issues (broken tracking, sampling bias)
4. **Collect data** — Raw data flows into the measurement system
5. **Respect duration** — Do not stop early, even if results look clear
6. **Close collection** — Mark the experiment as "data collected"
7. **Save raw data** — Write to `{{implementation_artifacts}}/experiments/experiment-{{id}}-raw.md`

## Experiment Execution Checklist

```markdown
# Experiment {{id}} — Execution Log

- [ ] Tracking verified (test events firing correctly)
- [ ] Treatment deployed to target audience
- [ ] Control group unchanged
- [ ] No other changes deployed during experiment
- [ ] Data collection running for full duration
- [ ] Sample size reached
- [ ] Raw data exported and saved

**Start Date**: {{date}}
**End Date**: {{date}}
**Actual Sample Size**: Control: {{n1}} | Treatment: {{n2}}
```

## Rules

- No peeking — do not analyze results until the experiment is complete
- No other changes to the product during the experiment (confounding variables)
- If a technical issue corrupts data, restart the experiment
- Document any anomalies (outages, marketing campaigns, holidays)

## Governance

- CONST-002: Experiment must be linked to a hypothesis
- CONST-001: Do not make decisions based on partial data

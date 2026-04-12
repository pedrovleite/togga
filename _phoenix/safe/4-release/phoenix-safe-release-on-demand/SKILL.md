---
name: phoenix-safe-release-on-demand
description: Plan and execute a release on demand — decouple deployment from release using feature toggles, dark launches, and canary releases to deliver value when the market or business needs it.
---

# Release on Demand

## Workflow

1. **Assess readiness** — Are the features tested, documented, and stakeholder-approved?
2. **Choose release strategy**:
   - **Feature toggle** — Deploy dark, enable with a flag
   - **Canary release** — Roll out to a small percentage of users first
   - **Blue-green** — Switch traffic between two identical environments
   - **Big bang** — Deploy everything at once (least preferred)
3. **Prepare release notes** — Summarize what's new, known issues, migration steps
4. **Execute release** — Run pipeline, verify smoke tests, enable features
5. **Monitor** — Watch dashboards for errors, latency, user impact
6. **Communicate** — Notify stakeholders and users
7. **Save** — Write to `{{implementation_artifacts}}/releases/release-{{version}}.md`

## Release Checklist

```markdown
# Release {{version}}

- [ ] All features accepted at System Demo
- [ ] Regression tests passing
- [ ] Release notes written
- [ ] Rollback plan documented
- [ ] Monitoring dashboards configured
- [ ] Stakeholder notification sent
- [ ] Post-release smoke test executed
```

## Governance

- CONST-003: Only release tested and accepted increments
- CONST-005: Release status must be visible to all stakeholders

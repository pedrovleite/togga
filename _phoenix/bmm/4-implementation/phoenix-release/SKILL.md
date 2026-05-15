---
name: phoenix-release
description: Create a release with semantic versioning, changelog, and the 5-phase safe-deploy procedure. DevOps exclusive (Kent). Use when code is ready to leave staging and reach production.
agent_owner: devops
phase: 4-implementation
---

# Release

DevOps-exclusive release workflow. Wraps semantic versioning + changelog + the 5-phase deploy procedure (pre-deploy verify → deploy → smoke → soak → rollback-ready) that prevents the most common deploy-time incidents.

## Prerequisites
- Branch is merged to main (or release branch)
- All [[phoenix-qa-loop]] checks pass
- No CRITICAL issues from [[phoenix-code-review]]
- For services: [[phoenix-observability]] dashboards exist; SLO budget is healthy

## When to use
- Cutting a new version (patch / minor / major)
- Promoting from staging → production
- Re-releasing after a rollback once the fix is verified

## When NOT to use
- Hotfixing a non-prod environment (use [[phoenix-git-push]] directly)
- Reverting a release (use rollback path described below, not a new release)
- Pre-release work that hasn't passed QA — fix QA first

## The 5-phase deploy procedure

### Phase 1 — Pre-deploy verify (~10 min)
- Branch protection green (all CI checks pass)
- Migration plan reviewed; backward-compatible OR migration window scheduled
- Feature flags default to *off* if behaviour is new (de-risk by progressive rollout)
- Rollback plan written: command to run + indicator that says "yes, rolled back successfully"
- On-call notified

### Phase 2 — Deploy (~variable)
- Bump version: `vX.Y.Z` (semver: BREAKING → major, FEATURE → minor, FIX → patch)
- Update `CHANGELOG.md` (Keep-a-Changelog format: Added / Changed / Deprecated / Removed / Fixed / Security)
- Tag release: `git tag vX.Y.Z -m "release: X.Y.Z"`
- Push tag → CI pipeline builds + deploys
- Watch the deploy logs; abort on first sign of failure

### Phase 3 — Smoke (~5 min)
- 5-10 deterministic checks against prod that prove core flows work
- Examples: GET `/health` returns 200; POST a known test payload; verify a known record is readable
- Run from outside the cluster (your laptop / a CI runner in a different region) to catch network/DNS issues
- Smoke FAIL → immediately to Phase 5 (Rollback)

### Phase 4 — Soak (~30-120 min depending on traffic)
- Watch dashboards: latency p95, error rate, saturation metrics, SLO error budget burn
- If any SLI degrades > 2× baseline → rollback (Phase 5) without debate
- If only one geography degrades → consider partial rollback
- Notify on-call: deploy soaked clean

### Phase 5 — Rollback (always-available)
- Single command to revert. Document it BEFORE deploying.
- Examples: `kubectl rollout undo deployment/api` / `git revert <merge-commit> && git push` / cloud provider's deploy-revert button
- Verify rollback completed (the indicator from Phase 1) before declaring "rolled back"
- Open incident, run post-mortem in [[phoenix-retrospective]]

## Workflow (commands)
1. Determine version bump (BREAKING / FEATURE / FIX) per semver
2. Update `CHANGELOG.md` with the dated section
3. `git tag vX.Y.Z -m "release: X.Y.Z — <one-liner>"`
4. `git push origin vX.Y.Z` (triggers deploy pipeline)
5. Follow phases 1-5 above; document each in the release notes
6. Hand off to [[phoenix-retrospective]] if anything notable happened

## Output
- Git tag + GitHub Release with notes
- `CHANGELOG.md` updated and committed
- Release-notes thread in the team channel (link the dashboards, smoke results, soak window)

## Handoff
- ← [[phoenix-pull-request]]: merge to main precedes release
- → [[phoenix-retrospective]] (Bob): post-release reflection
- → [[phoenix-observability]] (Kent): soak metrics live there; SLO budget is the gate

## Principles (Kent's discipline)
- **Every gate exists because of a past fire.** Don't skip a phase because "it's a small change."
- **Rollback is part of the deploy, not a fallback.** Practise rollbacks; if you can't roll back, you can't deploy.
- **Migrate then deploy, never both.** Forward-compatible migrations first; revertible app deploy second.
- **Soak before declaring success.** Smoke catches obvious failures; soak catches the subtle ones.
- **DevOps exclusive authority.** Other agents propose; Kent decides.

## Anti-patterns
- Friday releases (low-staffing recovery if anything breaks)
- Skipping smoke "because the staging tests passed" — staging is not prod
- Coupling app deploy + DB migration in one step (no rollback path)
- "Deploy and run" — leaving before the soak window finishes
- Release notes that just list PR titles — they should tell users what changed
- Skipping changelog "because no one reads it" — release tags without notes are forensic landmines

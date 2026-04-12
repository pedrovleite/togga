---
name: phoenix-xp-small-release
description: Create a small, frequent release — ship working software as often as possible. Use when the iteration produces a shippable increment.
---

# Small Release

## Philosophy

Release early, release often. Every release delivers real value. Small releases reduce risk and accelerate feedback.

## Workflow

1. **Verify quality gates**:
   - [ ] All tests passing (unit + acceptance)
   - [ ] CI build green
   - [ ] Code review approved
   - [ ] Customer accepted stories
2. **Determine version** — Semantic versioning:
   - MAJOR — Breaking API changes
   - MINOR — New features
   - PATCH — Bug fixes
3. **Generate changelog** — From completed stories
4. **Create release** — Tag, notes, changelog
5. **Deploy** — Push to production/staging
6. **Collect feedback** — Feed into next iteration planning

## Release Checklist

```
Release v{{version}} — {{date}}
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Stories: {{list}}
Tests:   ✅ All passing
Build:   ✅ Green
Review:  ✅ Approved
Customer: ✅ Accepted
```

## Release Cadence

- XP recommends releasing as frequently as possible
- Ideal: every iteration (weekly or bi-weekly)
- Some teams release daily or even multiple times per day
- The more frequent, the smaller the risk

## Governance

- CONST-003: Only release from a green build
- DevOps has exclusive authority over releases

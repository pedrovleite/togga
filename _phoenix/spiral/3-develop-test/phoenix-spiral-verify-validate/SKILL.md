---
name: phoenix-spiral-verify-validate
description: Verify the increment against requirements and validate that risk mitigations are effective. This is the quality gate before the spiral advances to planning the next iteration.
---

# Verify & Validate

## Workflow

1. **Verification** — Does the increment meet the specified requirements?
   - Functional testing against acceptance criteria
   - NFR testing (performance, security, reliability)
   - Regression testing against prior spiral work
2. **Validation** — Does the increment solve the right problem?
   - User acceptance testing (if applicable at this spiral stage)
   - Risk-mitigation validation — are mitigations effective?
3. **Report** — Compile results for stakeholder review
4. **Save** — Write to `{{planning_artifacts}}/spiral-{{n}}/verification-report.md`

## Verification Report Template

```markdown
# Verification Report — Spiral {{n}}

## Functional Tests
| Area | Tests | Passed | Failed | Blocked |
|---|---|---|---|---|
| [Component A] | 15 | 14 | 1 | 0 |
| [Component B] | 10 | 10 | 0 | 0 |

## NFR Tests
| NFR | Target | Actual | Status |
|---|---|---|---|
| Response time | < 200ms | 150ms | Pass |
| Uptime | 99.9% | — | Deferred |

## Risk Mitigation Validation
| Risk ID | Mitigation | Effective? | Evidence |
|---|---|---|---|
| R-001 | [approach] | Yes | [test result] |
| R-002 | [approach] | Partial | [details] |

## Regression
- Prior spiral features: {{pass}} / {{total}} passing

## Defects
| ID | Severity | Description | Status |
|---|---|---|---|
| D-001 | High | [desc] | Open |

## Overall Verdict
**[PASS / CONDITIONAL PASS / FAIL]**
```

## Rules

- Verification is mandatory before the spiral can advance
- Both functional and risk-mitigation tests are required
- Conditional pass must list the conditions and timeline
- Failed verification blocks the spiral from advancing

## Governance

- CONST-001: Risk mitigations must be verified, not assumed
- CONST-004: Verification evidence demonstrates spiral advancement
- CONST-003: Verification report is an input to stakeholder review

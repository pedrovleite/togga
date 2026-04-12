---
name: phoenix-lean-analyze-results
description: Analyze experiment results — compare treatment vs. control, determine statistical significance, and produce a clear pass/fail verdict against the hypothesis threshold.
---

# Analyze Results

## Workflow

1. **Load raw data** — Import from experiment execution artifact
2. **Clean data** — Remove outliers, bot traffic, incomplete sessions
3. **Calculate metrics** — Primary and guardrail metrics for both groups
4. **Statistical test** — Determine if the difference is significant
5. **Compare to threshold** — Does the primary metric meet the success threshold?
6. **Verdict** — Validated, invalidated, or inconclusive
7. **Save** — Write to `{{planning_artifacts}}/experiments/experiment-{{id}}-analysis.md`

## Analysis Template

```markdown
# Experiment {{id}} — Analysis

**Hypothesis**: {{hypothesis_id}}
**Primary Metric**: {{metric}}
**Threshold**: ≥ {{value}}

## Results
| Group | Sample Size | Metric Value | CI (95%) |
|---|---|---|---|
| Control | {{n1}} | {{v1}} | [{{lo1}}, {{hi1}}] |
| Treatment | {{n2}} | {{v2}} | [{{lo2}}, {{hi2}}] |

**Difference**: {{delta}} ({{pct_change}}%)
**p-value**: {{p}}
**Significant**: Yes / No (α = 0.05)

## Guardrail Metrics
| Metric | Control | Treatment | Status |
|---|---|---|---|
| [metric] | [value] | [value] | OK / Degraded |

## Verdict
**[VALIDATED / INVALIDATED / INCONCLUSIVE]**

## Recommendation
[What should we do next? Persevere, pivot, or re-test?]
```

## Rules

- Use a consistent significance level (α = 0.05 unless justified otherwise)
- Report confidence intervals, not just p-values
- If inconclusive, recommend re-test with larger sample — do not guess
- Guardrail degradation can override a positive primary result

## Governance

- CONST-001: Verdict must be based on data, not opinion
- CONST-004: Only actionable metrics in the analysis

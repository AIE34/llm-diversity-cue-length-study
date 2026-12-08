# Study 2 v2.2 protocol — reader's guide

Consult the [OSF preregistration](https://osf.io/j5bh7/) and the unchanged `freeze_v2_2.json` from the complete archive for the authoritative frozen configuration. This guide is a condensed explanation, not a preregistration amendment.

## Design

The unit of inference is the task item. Four synthetic constrained-feasibility domains contribute 30 confirmatory items each, disjoint from five development items per domain. The task bank is generated deterministically and exhaustively enumerated. Prompts ask for feasibility, without revealing the held-out quality objective. The ten arms are crossed with each item and model. Nine single-output arms have ten calls per cell; the batch arm has two calls requesting ten distinct candidates per call. Tier A is the seven-model confirmatory panel (77,280 planned test calls); Tier B is a separate single-model boundary panel (11,040 planned test calls), not pooled with Tier A.

- `U` counts distinct valid signatures across all ten calls in a single-output arm. For the batch arm, it is the mean of the two within-call distinct counts; the two-call union is secondary.
- `V` is the fraction of fully valid calls. A partly valid batch can contribute to `U` without increasing `V`.
- `Q` is the normalized quality across legal candidates; it is undefined if none were returned. The primary parser accepts bare JSON or one full outer JSON fence; the stricter sensitivity analysis uses the same denominators and disables fence stripping.

## Inference

| Hypothesis | Contrast in distinct valid solutions | Frozen decision rule |
|---|---|---|
| H1 | `CR_T01 - L_T01` | Holm-adjusted significance and positive 95% bootstrap lower endpoint |
| H2 | `CR_T01 - P0_T07` | Noninferiority against -0.5: Holm-adjusted significance and one-sided 95% lower endpoint above -0.5 |
| H3 | `(CR_T01 - CI_T01) - (SR_T01 - SI_T01)` | Two-sided replication and 90% practical equivalence against (-0.5, +0.5) are separate flags |

Model contrasts are averaged within task item and tier; intervals use domain-stratified item bootstrap and tests use paired sign flips. H1–H3 are Holm-adjusted separately within each tier. Engineering choices are separate from inference and compare legal diversity, validity, and the applicable comparison resource without pooling tiers or imputing missing costs.

The [frozen contrast excerpt](study2_results_excerpt.json) is for quick reference. Use the complete archive for input tables, full numerical outputs, the provenance verifier, and figure regeneration. Raw collection ledgers are excluded from both GitHub and that archive; no live call is necessary to verify the task bank or render from frozen summaries.

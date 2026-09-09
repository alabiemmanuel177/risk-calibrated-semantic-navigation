# Reporting amendment 3.0, 8 September 2026

Status: local reporting revision and post-hoc supplementary work, authorized by the
researcher after review. This is not a retroactive preregistration or a replacement
of the completed confirmatory experiment. The existing DOI and packaged release
identify the earlier archived version; this revision has not been published there.

The original confirmatory manifest, analysis 14/15, hypothesis JSON, raw data, and
preregistration remain unchanged. `make analyse` reproduces those historical artifacts,
including the original BH fields. Their continued reproducibility is not endorsement
of the withdrawn interpretation. `make supplementary` creates a separate reporting
view with valid JSON nulls, non-estimable GEE status, and explicit multiplicity withdrawal.

Corrections:

- All 834 collisions were in novelty. No collisions were recorded in the other five
  shift families. Only three independent protected layouts were evaluated.
- The 84.18% pilot power estimate concerns a proxy t test and omits the point-estimate
  threshold in H2. It is not the probability of satisfying the final H2 decision.
- BH was applied to quantities not established as valid p-values. The secondary
  frequentist FDR claim and adjusted-p interpretation are withdrawn. H3 retains its
  original unadjusted interval criterion, not a replacement multiplicity claim.
- The Bayesian estimator is mean-field variational inference. Optimizer convergence
  alone is not evidence of approximate-posterior accuracy. Supplementary diagnostics
  record prior sensitivity, replicated counts, and a failed Laplace alternative.
- S2/S3 does not isolate disagreement; ensemble size and temperature also differ.
- The small raw validation MI is not evidence of negligible deployed influence.
  Its mean scaled additive risk was 0.0498, with p95 0.25 before final clipping/fusion.
- H3 is the ratio of median clean SPL, not the median of individual ratios. S1 uses
  expected hazard from raw class probabilities, not a max-softmax-only cost.

New work is governed by [the supplementary plan](review/supplementary-analysis-plan.md).
The live comparison uses only a development route with separate arm IDs/configuration
hashes and immutable new attempts. The original test maps and campaign are not retuned.
The opt-in audit plugin adds instrumentation to both arms without changing the original
risk fusion implementation. This small development study cannot establish safety.

This amendment does not claim independent human statistical review. External review,
any new protected experiment, and publication of the revised archive remain separate.

## Additional posterior and clock validation

A separate post-hoc validation plan and outputs were added under
`docs/review/posterior-clock-validation-plan.md` and
`results/derived/validation_2026_09_08/`. Four-chain NUTS checks the original
variational approximation, with explicit failure criteria and retained traces;
high-order quadrature checks numerical integration separately. The prospective
clock wrapper includes both costmap child nodes and checks parameter readback
before goals. Its fresh development bags are separate from the eight original
mechanism episodes. No original confirmatory code, data or preregistration was
modified. See `paper/posterior-clock-validation.md` for completed findings.

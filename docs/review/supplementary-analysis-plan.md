# Post-hoc revision and mechanism study, 8 September 2026

This work follows review of unblinded Research 1 data. It is not a new preregistration
of the original results. Original H1-H4 code, manifests, raw records, and derived
confirmatory output remain archived. New outputs go to
`results/derived/supplementary_2026_09_08/`.

1. Report collision and success denominators by family, severity, system, and map.
2. Withdraw the interpretation of 0.8418 as power for the final H2 decision. Simulate
   the actual frozen estimator and both decision requirements with pilot-only inputs:
   true reductions 0, 0.025, 0.05, and 0.075; 50 replicates each; 10,000 posterior draws;
   seed 20260908. Report every fit failure as nonpass in the primary simulation summary,
   plus conditional results and Wilson Monte Carlo intervals. This finite design check
   is approximate; the original five-seed selection remains historical.
3. Withdraw BH/FDR interpretation for H3/H4. Report intervals and explicitly defined
   tail probabilities separately, without calling them adjusted p-values or claiming
   frequentist FDR control. Do not select a replacement test to retain significance.
4. Fit the original model with fixed-effect prior SDs 1, 2, 4 and log-random-SD prior
   SDs 0.5, 1, 1.5, changing one prior at a time. Run the original priors with Laplace
   estimation as an additional approximation, not exact posterior sampling. Record
   failures. Check replicated collision counts conditional on observed map/route
   effects by family/severity, system/family, and map. These are in-sample predictive
   diagnostics, not goodness-of-fit hypothesis tests or proof of interval coverage.
5. Add a separately scoped five-member calibrated ensemble arm with lambda_u=0,
   retaining S3's temperature, checkpoint, smoothing, age term, and Nav2 configuration.
   Preserve S3 as the schema system ID; use distinct arm metadata and configuration
   hashes in separate follow-up directories. Never pool these into confirmatory.csv.
6. Instrument pre/post semantic fusion in an opt-in audit plugin, record all follow-up
   bags, and compare matched development episodes. Measure cost increases, path-cell
   exposure, plans, motion commands, duration, path length, and clearance. Costs before
   the inflation layer are a stage measurement, not the final planner cost. A paired
   run measures a system contrast; a single visual example is not a safety benefit.

The first mechanism check uses dev_00_r0 clean and novelty severity 1, seeds 1200 and
1201, both arms (8 episodes). Alternate arm order by seed. Run each key once, retain
invalids, and stop on infrastructure failure. This is a development feasibility study,
not a powered safety experiment. Record source and build identities before execution.
If the host cannot run the extension, preserve the actual failure evidence and keep
the commands runnable; do not manufacture a completed live result from offline data.

A future protected experiment should use at least 12 new independent layouts, with
sample size finalized by an actual-rule pilot simulation. Generate separate development
scenarios first; seek 10-60% baseline failure across multiple informative families,
including semantically identifiable low obstacles and feasible safe detours. Scenario
admission is development-only and must apply equally to all arms. Include a generic
added-cost control and frozen near-path risk, speed, clearance, and collision endpoints.
New protected outcomes cannot be used to tune weights or choose scenarios.

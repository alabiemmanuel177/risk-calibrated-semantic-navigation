# Full-posterior and clock validation

Post-hoc local supplement, 8 September 2026. Original data, preregistration and
confirmatory estimator remain preserved. These analyses assess the reporting
revision; they do not retrospectively make a new confirmatory test.

## Full-posterior estimation

The same logistic likelihood and Normal priors were fit using four-chain
noncentered NumPyro NUTS. Identical repeated-design rows were aggregated to
Binomial counts; a numerical joint-density test checks equivalence to the original
Bernoulli model, including normalization and the noncentered Jacobian. Each first
attempt used 1,500 warmup and 2,000 retained draws per chain. A prespecified failed
fit receives one attempt with 3,000 warmup and 4,000 retained draws at target acceptance 0.99; all attempts and
traces are retained. After failures, one documented full-mass-matrix fallback uses
3,000 warmup and 4,000 retained draws at acceptance 0.99, retaining the same target distribution.
Successful fallbacks are selected by diagnostics alone. Initial runs used vectorized
chains; later runs use parallel CPU devices. Acceptance requires rank R-hat below 1.01, bulk/tail ESS at
least 400, no divergences and no maximum-tree-depth hits. These diagnostics assess
sampling, not model correctness or frequentist coverage.

Intervals below are 2.5th, 50th and 97.5th posterior percentiles, in percentage
points, standardized over the same 18 shift conditions and new map/route effects.
The displayed NUTS intervals use 160 quadrature nodes. The original VB H2 interval
was [-1.006, -0.079, 0.948].

| Fixed-effect prior SD | Sampling status | H2 interval (pp) | H4 slope interval (pp/severity) |
|---|---|---|---|
| 2 | fit (diagonal) | [-2.352, 0.060, 2.562] | [-2.122, 0.704, 3.852] |
| 1 | fit (diagonal) | [-2.496, 0.041, 2.587] | [-2.208, 0.566, 3.667] |
| 4 | diagnostics_failed (diagonal) | Not interpreted | Not interpreted |

Prior SD 2, attempt 1: maximum rank R-hat 1.0025, minimum bulk ESS 2681, minimum tail ESS 2572, 0 divergences, 0 tree-depth hits.

Prior SD 1, attempt 1: maximum rank R-hat 1.0020, minimum bulk ESS 2711, minimum tail ESS 3724, 0 divergences, 0 tree-depth hits.

Prior SD 4, attempt 1: maximum rank R-hat 1.3132, minimum bulk ESS 10, minimum tail ESS 12, 1065 divergences, 0 tree-depth hits.

Prior SD 4, attempt 2: maximum rank R-hat 1.0023, minimum bulk ESS 3011, minimum tail ESS 2660, 65 divergences, 0 tree-depth hits.

original_fe4, initial attempt 1: R-hat 1.3132, minimum bulk/tail ESS 10/12, divergences 1065, tree-depth hits 0; accepted=False.

original_fe4, initial attempt 2: R-hat 1.0023, minimum bulk/tail ESS 3011/2660, divergences 65, tree-depth hits 0; accepted=False.

original_fe4, dense attempt 1: R-hat 1.0017, minimum bulk/tail ESS 2570/1783, divergences 154, tree-depth hits 0; accepted=False.

simulation_02, initial attempt 1: R-hat 1.0018, minimum bulk/tail ESS 1514/2299, divergences 3, tree-depth hits 0; accepted=False.

simulation_02, initial attempt 2: R-hat 1.0013, minimum bulk/tail ESS 2546/4306, divergences 0, tree-depth hits 2; accepted=False.

simulation_02, dense attempt 1: R-hat 1.0016, minimum bulk/tail ESS 2180/2427, divergences 3, tree-depth hits 0; accepted=False.

simulation_03, initial attempt 1: R-hat 1.0017, minimum bulk/tail ESS 1352/3410, divergences 46, tree-depth hits 0; accepted=False.

simulation_03, initial attempt 2: R-hat 1.0024, minimum bulk/tail ESS 2656/5911, divergences 0, tree-depth hits 141; accepted=False.

simulation_03, dense attempt 1: R-hat 1.0011, minimum bulk/tail ESS 2315/4041, divergences 14, tree-depth hits 0; accepted=False.

simulation_04, initial attempt 1: R-hat 1.0031, minimum bulk/tail ESS 1549/817, divergences 263, tree-depth hits 0; accepted=False.

simulation_04, initial attempt 2: R-hat 1.0007, minimum bulk/tail ESS 3801/6710, divergences 1, tree-depth hits 0; accepted=False.

simulation_04, dense attempt 1: R-hat 1.0012, minimum bulk/tail ESS 2444/2488, divergences 87, tree-depth hits 0; accepted=False.

simulation_05, initial attempt 1: R-hat 1.0027, minimum bulk/tail ESS 1381/2674, divergences 40, tree-depth hits 0; accepted=False.

simulation_05, initial attempt 2: R-hat 1.0015, minimum bulk/tail ESS 2845/6891, divergences 1, tree-depth hits 0; accepted=False.

simulation_05, dense attempt 1: R-hat 1.0026, minimum bulk/tail ESS 2334/5591, divergences 34, tree-depth hits 0; accepted=False.

simulation_06, initial attempt 1: R-hat 1.0031, minimum bulk/tail ESS 1457/1713, divergences 121, tree-depth hits 0; accepted=False.

simulation_06, initial attempt 2: R-hat 1.0013, minimum bulk/tail ESS 3468/6958, divergences 2, tree-depth hits 0; accepted=False.

simulation_06, dense attempt 1: R-hat 1.3558, minimum bulk/tail ESS 9/13, divergences 2672, tree-depth hits 0; accepted=False.

simulation_08, initial attempt 1: R-hat 1.0060, minimum bulk/tail ESS 704/149, divergences 294, tree-depth hits 0; accepted=False.

simulation_08, initial attempt 2: R-hat 1.0019, minimum bulk/tail ESS 3496/6649, divergences 6, tree-depth hits 0; accepted=False.

simulation_08, dense attempt 1: R-hat 1.0014, minimum bulk/tail ESS 2699/3451, divergences 88, tree-depth hits 0; accepted=False.

simulation_09, initial attempt 1: R-hat 1.0029, minimum bulk/tail ESS 1575/2478, divergences 124, tree-depth hits 0; accepted=False.

simulation_09, initial attempt 2: R-hat 1.0013, minimum bulk/tail ESS 3487/6861, divergences 5, tree-depth hits 0; accepted=False.

simulation_09, dense attempt 1: R-hat 1.0020, minimum bulk/tail ESS 2641/5806, divergences 43, tree-depth hits 0; accepted=False.

The broad-prior diagonal and dense attempts did not meet the acceptance criteria.
The original-prior full posterior is appreciably wider than the variational
approximation and still does not support H2 or H4. This shows that the approximate
uncertainty matters; optimizer convergence was insufficient evidence. Neither a
failed sensitivity fit nor an interval crossing zero establishes equivalence.

## Numerical integration and predictive checks

Prior SD 1: at 1,280 nodes H2 is [-2.496, 0.040, 2.587] pp; the largest draw-level difference from 640 nodes is 0.0202 pp. 0/45 observed group counts fall outside conditional predictive 95% intervals. These checks reuse the observed maps/routes and are not external validation.

Prior SD 2: at 1,280 nodes H2 is [-2.349, 0.060, 2.562] pp; the largest draw-level difference from 640 nodes is 0.0282 pp. 0/45 observed group counts fall outside conditional predictive 95% intervals. These checks reuse the observed maps/routes and are not external validation.

High-order integration tests separate numerical approximation from posterior
approximation. Draw-level tail discrepancies need not imply a changed aggregate
interval, and stable quadrature does not repair a biased estimator.

## Paired simulation diagnostic

The first ten already specified pilot simulations at a five-percentage-point true
reduction were refit with NUTS and compared with their retained VB results. The
sampling target, priors, generating parameters and datasets match between methods;
the original five-percentage-point and upper-bound decision thresholds are retained.
Decision counts use 20-node integration; NUTS coverage and bias below use 160 nodes.
Failed sampling diagnostics are counted as nonpasses and excluded from conditional
coverage/bias. Conditional coverage among accepted fits can differ from all-run
performance, especially if difficult datasets fail sampling. This is a small
diagnostic, not a revised power claim.

| Method | Usable fits | Covers nominal -5 pp | Coverage 95% Wilson interval | Mean RD (pp) | Bias (pp) | Threshold passes |
|---|---|---|---|---|---|---|
| NUTS | 3/10 | 3/3 | 43.9% to 100.0% | -7.659 | -2.659 | 3/10 |
| VB | 10/10 | 7/10 | 39.7% to 89.2% | -6.557 | -1.557 | 10/10 |

Restricting both methods to the same usable dataset IDs [0, 1, 7], mean RD is -7.659 pp for NUTS and -5.564 pp for VB. The mean paired interval-width ratio (NUTS/VB) is 4.28. This matched subset is small and selected by sampling diagnostics.

The generating map SD is 0.329; usable-fit posterior medians range from 1.297 to 4.001. This is an estimation diagnostic, not an isolated causal explanation of bias.

The generating route SD is 2.573; usable-fit posterior medians range from 1.565 to 1.969. This is an estimation diagnostic, not an isolated causal explanation of bias.

Reintegrating the same VB posterior approximation at 160 nodes covers nominal truth in 7/10 cases. High-order integration gives the generating RD as -4.999998 pp, checking the original 50-node target calibration.

At a true effect exactly on the five-point cutoff, passing the point-estimate
requirement is itself uncertain; a high pass rate can reflect bias. Ten replicates
cannot establish nominal 95% coverage. Fixed pilot parameters omit
parameter-estimation uncertainty; three maps and eighteen routes limit variance
estimation. This comparison can reveal approximation sensitivity but cannot assign
all residual bias to one cause. The earlier 50-replicate VB coverage of 68% at the
five-point reduction remains a caution against quoting its 90% pass rate as reliable
prospective power. A future design needs independent layouts and fresh simulations
of its finalized estimator and decision rule.

## Prospective clock repair

The original post-activation clock switch omitted the global and local costmap
child nodes. The follow-up wrapper now sets and reads back use_sim_time on all 16
Nav2 nodes before any goal and records /clock. Both fresh clean seed-1302 episodes
succeeded. In each arm, all 12 global audit maps, 62 local audit maps and 9 plans
were within 0.003 seconds of their nearest received simulation-clock sample. This
supports the local clock repair, not safety efficacy or broader clock performance.

The original eight mechanism episodes remain unchanged and retain their explicitly
approximate receipt-clock alignment. One earlier seed-1300 infrastructure attempt
was interrupted because its temporary audit overlay was absent; its journal and
source bundle are retained. The extension was rebuilt before the fresh pair.

## Reproduction and provenance

Install requirements-posterior.txt in an isolated environment that also has the
project's analysis dependencies. Run analysis/22_posterior_validation.py, then
analysis/26_dense_posterior_fallback.py for failed fits, then
analysis/24_numerical_validation.py. Source scripts/env.sh for
analysis/23_validate_clock_bags.py. Generate this report with
analysis/25_make_validation_report.py. Saved NPZ traces retain chain boundaries,
parameters, energy, divergence flags and trajectory lengths. JSON reports, source
snapshots, bag inventories and failed attempts are retained separately under
results/derived/validation_2026_09_08 and results/raw/clock_validation_2026_09_08*.

Sampling implementation: [NumPyro MCMC documentation](https://num.pyro.ai/en/stable/mcmc.html).
Approximation under comparison: [statsmodels fit_vb documentation](https://www.statsmodels.org/stable/generated/statsmodels.genmod.bayes_mixed_glm.BinomialBayesMixedGLM.fit_vb.html).
Human review remains deferred at the author's request.

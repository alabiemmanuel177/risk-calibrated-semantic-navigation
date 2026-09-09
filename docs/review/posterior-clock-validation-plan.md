# Post-hoc posterior and clock validation — 2026-09-08

This extension follows the completed supplementary review. It does not amend the
frozen preregistration or replace original results. Human review is deferred.

Fit the original collision model with four-chain, noncentered NUTS using the same
fixed-effect Normal(0, 2) and log-standard-deviation Normal(0, 1) priors. Repeat
with fixed-effect prior SD 1 and 4. Use 1,500 warmup and 2,000 retained draws per
chain, target acceptance 0.95. Check rank-normalized R-hat < 1.01, bulk and tail
ESS >= 400, divergences, and maximum tree-depth hits. Retain unsuccessful fits;
allow one longer 3,000/4,000 attempt at acceptance 0.99 if necessary.

Compare 20, 80 and 160 Gaussian-Hermite nodes. Validate the likelihood against
the frozen Bernoulli model before fitting. Compare full-posterior and frozen VB
intervals on the first ten pilot-generated five-percentage-point simulations,
using the already specified seeds. This small paired diagnostic is not a precise
coverage estimate or prospective power claim. Report Monte Carlo uncertainty.
No simulations or priors will be selected based on favorable conclusions.

Correct the prospective runner to set and read back use_sim_time on both costmap
child nodes, after lifecycle activation and before any navigation goal. Preserve
the original runner and the eight completed mechanism episodes. Run two fresh
clean development episodes, seed 1300, one per uncertainty arm, from a clean
source snapshot. Record clock plus raw audit maps and navigation topics. Require
parameter readback and simulated header timestamps in both global/local audit
streams. Retain all attempts; stop on infrastructure failure. These two episodes
validate the repair, not collision efficacy or independent-map generalization.

Infrastructure amendment: the first seed-1300 launch was interrupted before a
recorded episode because the prior temporary audit build was absent. Its journal
is retained in clock_validation_2026_09_08. Rebuild the same extension, require
successful shell setup, then use fresh seed 1302 in clock_validation_2026_09_08_v2.
This is an infrastructure replacement, not an outcome-selected rerun.

Sampling-geometry amendment (after the broad-prior two-attempt failure, before any
usable paired simulation result): for a dataset that fails both diagonal-metric
attempts, allow one additional full-mass-matrix NUTS attempt, 3,000 warmup and
4,000 draws per chain, target acceptance 0.99. The likelihood, priors, datasets,
standardization and decision thresholds do not change. Selection is by the same
sampling diagnostics, never by direction or significance. Retain the diagonal
attempts and label the dense fallback separately; a further failure remains
uninterpretable. This addresses posterior parameter correlation explicitly.

Compute scheduling: initial fits used vectorized chains on one CPU device. Later
runs use four CPU devices with parallel chains to avoid serializing all work on
one core. Retained traces and their original methods remain unchanged; the seed,
number of chains, draw counts and acceptance checks do not change. This is a
computational change, not a data or inferential-threshold change.

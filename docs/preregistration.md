# Confirmatory preregistration — protocol v2.0

Status: **FROZEN AT G6.** No protected confirmatory
episode may start before this file, the manifest, analysis code, and freeze evidence are
committed together.

## Design

- Held-out maps: `test_00`, `test_01`, `test_02`.
- Six frozen eligible route slots per map. The balanced primary set uses the single
  approved test replacement in its original stratified slot. A sensitivity analysis
  drops every replacement and uses only originally eligible routes.
- Systems: S0, S1, S2, S3. H5 and S4 are withdrawn because no distinct recovery
  controller was implemented and admitted before G6.
- Conditions: one clean condition plus six single-family shifts (`lighting`, `texture`,
  `camera`, `novelty`, `dynamic`, `layout`) at severities 1, 2, and 3.
- Five seeds (`0..4`) per system-route-condition cell.
- Total: `3 maps x 6 routes x 4 systems x 19 conditions x 5 seeds = 6,840` rows.
- No outcome-dependent stopping, route replacement, tuning, or seed addition is
  permitted. Invalid attempts remain immutable and are not replaced.
- Every failure bag is retained. Successful bags are retained for the prospectively
  fixed `test_00_r0`, seed 0 subset (4 systems x 19 conditions = 76 candidates).

## Hypotheses and frozen success criteria

| ID | Hypothesis and population | Primary estimand/test | Success criterion |
| --- | --- | --- | --- |
| H1 (primary) | Temperature scaling improves S2 calibration on all held-out frames. | Pixel-pooled paired raw-minus-calibrated ECE (15 bins) and NLL; 10,000 hierarchical bootstrap replicates, map then route then episode, RNG seed 20260827. | Both 95% intervals have lower bounds above the frozen practical floors: 0.01 ECE and 0.02 NLL. |
| H2 (primary) | S3 reduces collision risk versus S1 under all shifted conditions. | Standardized marginal risk difference from a Bayesian logistic mixed model with fixed system, family, severity, and system-by-severity terms; map and route random intercepts. | Posterior 95% credible interval is below zero and the point estimate is at most -0.05 (the MPICRD). |
| H3 (secondary) | S3 is not unacceptably less efficient than S0 when clean. | Hierarchical bootstrap interval for the ratio of median SPL, S3/S0, over paired clean cells. | 95% lower bound is at least 0.90. |
| H4 (secondary) | S3's collision benefit relative to S2 increases with severity. | Linear contrast across standardized S3-minus-S2 marginal risk differences at severities 1, 2, 3. | The 95% interval for the severity slope is below zero. |

H1 and H2 are co-primary and are reported independently; the study-wide claim requires
both to pass. Benjamini-Hochberg at `q=0.05` is applied across H3 and H4. Exact effect
sizes and uncertainty intervals are reported even when a criterion fails. Failure to
reject is not equivalence.

## Calibration measurement (H1)

Measurement contract 3.0 records S2's published calibrated probability `q` and
reconstructs its same-frame raw probability as `normalize(q ** T)`, using the frozen S2
temperature. It stores raw and calibrated NLL/Brier totals and sufficient statistics
(`count`, `confidence_sum`, `correct_sum`) for 10, 15, and 20 equal-width confidence
bins. The primary ECE uses 15 bins; 10 and 20 bins are mandatory sensitivity analyses.
NLL is pixel-weighted, not an unweighted mean of episode means. S0 has no perception
metrics; S1 and S3 do not claim invertible raw ensemble probabilities.

## H2 model and checks

The primary Bayesian model uses Normal(0, 2) priors for fixed log-odds coefficients and
Normal(0, 1) priors for the log map and route random-effect standard deviations. Marginal
risks standardize over the observed balanced manifest distribution. Report posterior
diagnostics, posterior risk difference, odds ratio, and absolute collision rates.
A population-averaged GEE clustered by route is the prespecified sensitivity model.
If the mixed model does not converge or fails diagnostics, report that failure and the
GEE result; do not silently promote the sensitivity model to primary.

## H3/H4 and descriptive reporting

The hierarchical bootstrap samples maps, routes within sampled maps, then complete
paired rows; 10,000 replicates use RNG seed 20260827. Continuous minimum clearance is
reported with its zero-floor censoring rate and is not fitted as uncensored continuous
data. Results are reported by system, family, severity, terminal state, success,
collision, SPL, duration, calibration, latency, and exclusions.

## Power and fixed sample size

Only the completed development/validation pilot supplied power inputs. The S1 shifted
baseline was 0.101288 and the target was 0.051288 (5 percentage-point MPICRD). The
fitted random-intercept standard deviations were 0.3289 for map and 2.573 for route.
With 5,000 simulations per candidate and seed 20260827, estimated powers for 1..5 seeds
were 0.5226, 0.6920, 0.7760, 0.8194, and 0.8418. No candidate reached 90%; the finite
rule selects the predeclared cap of five seeds. Protected outcomes were not inspected.

## Invalid episodes and exclusions

An attempt is invalid only for: simulator crash; missing mandatory topic before goal;
manifest mismatch; logging failure preventing primary-outcome reconstruction; spawn in
collision; spawn outside tolerance; or external interruption unrelated to navigation.
Planner timeout, perception failure, localisation divergence, and resource exhaustion
caused by the tested system are outcomes, not exclusions. Every invalid row must have
one append-only ledger entry. Primary analyses use all non-invalid rows and report the
manifest denominator plus invalids separately; there is no replacement or imputation.

## Integrity, teardown, and sensitivity sets

- Every result carries the exact manifest hash, source commit, configuration hashes,
  model hashes, measurement version, and immutable UUID.
- Scheduling claims and finishes carry the full six-field episode key and a session UUID.
- Measurement snapshot completion is logged before teardown. Bridge disappearance after
  a signal is recorded as disappearance, never mislabeled as a known clean exit.
- The primary route analysis uses the balanced replacement set. The mandatory
  sensitivity analysis excludes all replacement routes and uses only originally
  eligible routes. Original eligibility failures remain preserved and are never rerun.
- No protected outcomes may be read by development-only analysis commands.

## Frozen artefacts

- Confirmatory manifest: `manifests/confirmatory.csv`
- Manifest SHA-256: `6de6fb3a4538a57ab05e6dc1eeb63f2bd2e6e21e3660f1a4aa1fed205dec5dc5`
- Map/route/config/model hash inventory: `results/derived/g6_freeze_evidence.json`
- Analysis code: committed `analysis/` tree at the G6 commit
- S2 temperature: `1.6464415767995646`
- S3 five-member temperature: `1.6011450212498115`
- S3 uncertainty scale: `0.008082988671958447`

## Timestamp

Frozen at: **2026-08-27T22:11:34.470429+00:00**

Frozen source/config/analysis commit: `0b570eca46227a58a3dc27d6b6fda892163a4f22`

The immediately following G6 metadata commit adds only this timestamp, the lock, and
status/evidence records; its locked `src`, `configs`, `analysis`, model and manifest
hashes are those recorded in `manifests/confirmatory.lock.json`.

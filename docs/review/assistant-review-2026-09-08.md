# Research review - 8 September 2026

This is an assistant review, not independent human or supervisor review. It examines
the manuscript, preregistration, analysis implementation, selected runtime code,
configurations, and released derived episode data. It does not reproduce the live
Gazebo campaign, audit every raw record, or verify the entire literature and archive.

The study has a defensible narrow contribution: a reproducible closed-loop evaluation
with a transparently reported negative safety result. Its principal weaknesses concern
experimental informativeness, causal attribution, and statistical interpretation.
Preserve the frozen results; publish any revised inference as an explicitly identified
correction or post-hoc sensitivity, with the original output retained.

## 1. High priority: the collision endpoint is informative in only one shift family

Direct aggregation of `results/derived/confirmatory/episodes.parquet` confirms 6,820
analyzed episodes, three maps, 18 routes, and 834 collisions. Every collision is in
novelty. Camera, lighting, texture, dynamic, layout, and clean have zero collisions.
The manuscript's description of collisions as merely "concentrated" in novelty
understates this limitation.

| System | Novelty collisions / valid episodes | Rate |
| --- | --- | --- |
| S0 | 220 / 270 | 81.48% |
| S1 | 206 / 270 | 76.30% |
| S2 | 206 / 270 | 76.30% |
| S3 | 202 / 266 | 75.94% |

The pooled safety estimand mixes five observed zero-collision families with one very
difficult family. Under this observed pattern, reducing the equally weighted six-family
average by five percentage points would require roughly a 30-point novelty reduction
if the other families remain collision-free. This is an explanatory calculation, not
a replacement hypothesis or a prospective power estimate.

**Now:** state the exact concentration, include family-by-severity event denominators,
and label any novelty-specific comparison exploratory. Explain that repeated episodes
cannot compensate for only three independent map layouts.

**Next study:** use development-only scenarios to establish a range of intermediate
hazard difficulty and meaningful semantic information beyond LiDAR. Allocate effort
to more independent maps, not just more seeds. Freeze fresh protected scenarios.

## 2. High priority: the reported power is for a different decision rule

`analysis/11_simulate_power.py:95` uses a map-level t reference with two degrees of
freedom and counts an interval excluding zero as a rejection. At line 103 it does not
require the estimated reduction to reach 0.05. The final analysis instead uses a
Bayesian mixed model and requires both an interval below zero and a point estimate
at or below -0.05 (`analysis/15_confirmatory_navigation.py`).

Consequently, the reported 84.18% is power for the simulation's proxy test, not the
probability of passing the actual H2 rule. This is not evidence that the sample-size
selection used protected outcomes; the mismatch exists in the declared implementation.

**Now:** disclose the distinction. A supplementary design simulation should run the
actual estimator and complete decision rule, report fitting failures, and evaluate
multiple true effects, including effects larger than the practical threshold. Do not
reinterpret a new calculation as the original prospective power calculation.

## 3. High priority: multiplicity claims need statistical justification

`analysis/15_confirmatory_navigation.py:290` sends two different quantities into BH:
the fraction of ordinary bootstrap H3 draws below the noninferiority margin, and the
posterior H4 probability of a nonnegative slope. It stores the outputs as
`bh_adjusted_p` and uses them to decide secondary multiplicity success.

These quantities are not automatically valid frequentist p-values. Applying the BH
arithmetic does not, by itself, establish its claimed frequentist FDR control. The
[statsmodels multiple-testing documentation](https://www.statsmodels.org/stable/generated/statsmodels.stats.multitest.multipletests.html)
describes correction of p-values. The code's own probability definitions make the
distinction visible.

**Now:** seek statistical review of a coherent frequentist or Bayesian decision
framework and disclose the original procedure. Preserve the H3 effect estimate and
bootstrap interval, but qualify the adjusted-p/FDR interpretation. This review has
not established that a corrected analysis would reverse H3's substantive conclusion.

## 4. High priority: optimizer convergence is insufficient model validation

The H2/H4 fit uses `fit_vb()` and independent normal draws from its approximate
marginals. This is a mean-field variational approximation, as the
[official documentation](https://www.statsmodels.org/stable/generated/statsmodels.genmod.bayes_mixed_glm.BinomialBayesMixedGLM.fit_vb.html)
states. Ten thousand draws from that approximation do not validate the approximation.
The primary code checks optimizer success but does not implement posterior predictive
checks or an assessment of interval calibration.

Five shift families have no events, and the released novelty log-odds coefficient is
about 11.27. These make prior and approximation sensitivity especially relevant. The
GEE results are non-finite, leaving the prespecified sensitivity without usable estimates.
The paper correctly discloses this, but the JSON still says `status: "fit"` and contains
NaN values. That machine-readable status needs correction in a versioned release.

**Now:** explicitly name variational inference; add family/severity posterior predictive
checks, prior sensitivity, and a full-posterior comparison for the same model if feasible.
Consider an exploratory paired analysis preserving route-condition-seed strata; the
current random intercepts capture map and route but not the full matching structure.
No claim that the existing intervals are necessarily too narrow is established here.

## 5. High priority: S2 versus S3 does not isolate disagreement

S2 uses one member and temperature 1.64644. S3 uses five members, temperature 1.60115,
and an additive disagreement term. The comparison changes the predictive mean,
calibration, and uncertainty penalty together. It is a legitimate comparison of
systems, but it cannot identify the independent causal effect of disagreement.
H1 also establishes same-frame raw/calibrated improvement for S2, whereas H2 compares
S3 against S1. This is not a direct mediation test of calibration causing safety.

**Now:** describe these as system comparisons and narrow causal wording.

**Next study:** add the identical calibrated five-member ensemble with the uncertainty
weight set to zero, keeping its probabilities and all other settings unchanged. Include
a generic added-cost control to distinguish uncertainty-specific information from
simply making navigation more conservative. Report the S1/S2 navigation contrast.

## 6. Medium priority: the proposed explanation for weak disagreement is unsupported

The discussion cites mean MI 0.00192 and its small size before scaling. That value is
the validation statistic in `results/derived/uncertainty_scale_v2_0.json`. The same
file reports mean normalized MI 0.1992, mean additive risk 0.0498, and p95 additive
risk 0.25. Small raw MI therefore does not show that the deployed penalty was negligible.

**Now:** identify the statistic's validation provenance and remove the implication
that it demonstrates weak runtime influence. Quantify normalized penalty, clipping,
projection coverage, and how often semantic cost exceeds the base cost on relevant
trajectory cells. Validation additive cost is not itself evidence of a changed action.

**Next study:** measure the chain from prediction through costmap changes to planner
choices, speed, clearance, and outcome. If retained bags support reconstruction,
existing-data analysis is useful but must be labeled post-hoc and disclose that failure
bags and a fixed success subset were preferentially retained.

## 7. Medium priority: correct two descriptions of the implemented method

The abstract's "median S3/S0 SPL ratio" is ambiguous. The frozen code computes
`median(S3 SPL) / median(S0 SPL)` on complete pairs, consistent with preregistration.
Direct recomputation gives 0.99062883; the median of individual paired ratios is
0.99707672. Say "ratio of median clean SPL" consistently. Report that 84 of 90 planned
clean pairs remain and describe this as median path-efficiency noninferiority, not
proof of unchanged success, duration, or tail behavior.

S1 is repeatedly called "raw max-softmax confidence." In the live implementation,
`pixel_risk()` receives the entire class-probability vector and computes expected
class hazard. Max-softmax confidence is separately published as telemetry. Say
"uncalibrated class-probability-weighted semantic risk" unless a distinct confidence
cost path is demonstrated. See `src/semantic_perception/semantic_perception/live_risk_node.py:224`
and `projection.py:35`.

## 8. Medium priority: connect calibration evaluation to navigation relevance

H1 pixel-pools every evaluated S2 frame. That weights longer episodes and repeated
views more heavily, and measures calibration under the observation distribution of
the S2 policy. The hierarchical bootstrap recognizes map/route dependence; the issue
is the scope of the estimand, not simply treating billions of pixels as independent.

**Now:** make that observation distribution explicit. Where retained statistics allow,
add family-specific and episode-balanced calibration sensitivities. Report absolute
calibration alongside improvements. Class-specific or near-path calibration may need
bags or new logging rather than the existing pooled sufficient statistics.

**Next study:** evaluate raw and calibrated models on a common fixed observation corpus,
alongside their own closed-loop observations; include hazard-class and distance-aware
metrics. A stronger segmentation model would improve relevance, but should be a fresh
experiment rather than retrofitted into this frozen result.

## Recommended order

First address power, multiplicity, inference diagnostics, and inaccurate method wording.
Then strengthen the existing paper with exact collision concentration, per-map and
per-family summaries, and a better account of what can explain the negative result.
Finally design a separately preregistered follow-up with more maps, cleaner ablations,
and scenarios where semantic information can change a feasible action.

The frozen negative result should remain visible. The review does not establish that
uncertainty-aware navigation is ineffective generally, or that additional analysis
will produce a positive safety result.

## Verification performed

Read and recomputed descriptive totals from the released derived parquet; checked
the H3 point estimate against the implemented estimand and inspected H1-H4 JSON.
Ran the existing targeted tests:

```text
python3 -m pytest -q tests/test_confirmatory_h1.py tests/test_confirmatory_navigation.py tests/test_confirmatory_table.py tests/test_power_design.py tests/test_live_risk_projection.py
23 passed in 0.80s
```

Passing these tests establishes the tested implementation behavior, not scientific
validity. No confirmatory model refit, live experiment, or full release regeneration
was performed. Existing manuscript, data, frozen analysis, and unrelated working-tree
edits were not changed by this review.

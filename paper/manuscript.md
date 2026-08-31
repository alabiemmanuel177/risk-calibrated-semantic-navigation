---
title: "Better Calibration Without Demonstrated Safety Gains: Risk-Calibrated Semantic Navigation Under Distribution Shift"
author: "Emmanuel Alabi Olasubomi"
date: "30 August 2026"
---

# Abstract

Reliable perception does not automatically imply safe closed-loop robot behavior. We
study whether calibrated semantic probabilities and ensemble disagreement improve a
standard ROS 2 Nav2 stack under controlled visual and geometric distribution shifts.
Four systems share maps, routes, localization, planner, controller, and motion limits:
LiDAR-only Nav2 (S0), raw semantic confidence (S1), temperature-scaled semantic confidence
(S2), and a five-member calibrated ensemble whose disagreement adds navigation cost (S3).
The preregistered confirmatory manifest contains 6,840 paired simulation episodes across
three protected test maps, 18 routes, 19 conditions, and five seeds. Twenty prespecified
infrastructure-invalid rows leave 6,820 analyzed episodes. Calibration improved: raw-minus-
calibrated ECE was 0.0636 (95% bootstrap interval 0.0608–0.0661), and raw-minus-calibrated
NLL was 0.846 (0.752–0.966). S3 preserved clean navigation efficiency, with a median
S3/S0 SPL ratio of 0.991 (0.982–1.003), exceeding the 0.90 noninferiority margin. However,
the standardized shifted S3−S1 collision-risk difference was −0.00079 (−0.0101–0.00948),
far from the preregistered five-point improvement, and the S3−S2 severity slope was
+0.00332 (−0.00677–0.0139). Thus H1 and H3 were supported; H2 and H4 were not. The result
demonstrates a component-to-system gap: substantially better calibration did not establish
safer navigation. We release the protocol, manifest-scoped analysis, integrity audit,
simulation stack, and tiered dataset inventory to make this negative result reproducible.

# 1. Introduction

Semantic perception can tell a mobile robot that visually similar regions have different
navigation consequences. Yet a planner also needs to know when that perception is
unreliable. A natural design is to calibrate class probabilities, estimate disagreement,
and convert both into cost. The difficult question is empirical: does this improve
closed-loop outcomes when the test environment shifts?

The literature gives strong component methods, including temperature scaling [1], predictive
ensembles [2], and semantic or learned traversability costs [5–8], but component quality and
robot safety are different endpoints. Under dataset shift, uncertainty estimates can
degrade precisely when they matter most [3]. In navigation, shared planning constraints,
LiDAR geometry, ceiling effects, and catastrophic scenario difficulty can suppress or
dominate a perception intervention.

We evaluate that link in a frozen ROS 2/Gazebo benchmark. The study separates four
treatment variants while holding the rest of Nav2 fixed, applies six shift families at
three severities, pairs route and random seed across systems, and tests four preregistered
hypotheses. The contribution is methodological and empirical:

1. a manifest-scoped benchmark linking pixel calibration to closed-loop navigation;
2. a controlled Nav2 ablation of raw confidence, temperature scaling, and ensemble
   disagreement;
3. a confirmatory result showing improved calibration and clean-condition noninferiority,
   but no established collision benefit or positive severity interaction; and
4. release-integrity machinery covering provenance, exclusions, process health, recovery,
   data inventory, and clean-clone reproduction.

We do not claim that uncertainty-aware navigation or semantic costmaps are new, and we do
not claim a safety improvement.

![System architecture. Ground truth is evaluation-only.](figures/fig1_architecture.png)

# 2. Related work

## 2.1 Calibration and predictive uncertainty

Guo et al. [1] showed that modern classifiers can be systematically overconfident and that
a single temperature fitted on held-out data is a strong calibration baseline. Deep
ensembles [2] estimate predictive diversity through independently trained members. Ovadia
et al. [3] demonstrated that uncertainty and calibration must be evaluated under increasing
dataset shift; in-distribution calibration is insufficient. Pixel-level segmentation adds
spatial dependence and severe class imbalance, complicating summary metrics [4].

Our calibration and disagreement formulas are standard. The model is a lightweight
diagonal-Gaussian pixel ensemble, not a deep neural network. This choice reduces dependency
and deployment complexity, but bounds perceptual capacity. The novelty lies in the frozen
closed-loop evaluation rather than in the estimator.

## 2.2 Semantic traversability and risk-aware planning

Prior systems learn risk-aware traversability costmaps [5], speed distributions [6],
terrain representations [7], and visual-semantic local plans [8]. Weber et al. [9] are
particularly adjacent: they project RGB-D safety classes into semantic occupancy grids and
merge them with a conventional 2D costmap for real-world navigation. These works establish
a broad line of semantic and risk-aware navigation. Direct numerical comparison is
inappropriate because sensors, environments, learning models, controllers, and outcome
definitions differ. We instead use a within-stack ablation and contribute the frozen paired
component-to-outcome evaluation, not the concept of semantic costmap fusion.

# 3. Methods

## 3.1 Systems

S0 uses classical Nav2 with LiDAR occupancy only. S1 adds semantic risk from raw max-softmax
confidence. S2 uses temperature-scaled probabilities from one model member. S3 averages
five independently bootstrap-fitted members, temperature-scales member probabilities, and
adds normalized mutual information with frozen weight 0.25. Simulator ground truth never
enters the planner.

The six classes are traversable floor, fixed obstacle, dynamic obstacle, passage, glass or
uncertain surface, and unknown, with hazard weights 0, 1, 1, 0.2, 0.8, and 0.5. RGB-D
predictions are projected into rolling `map` and `odom` risk grids and fused by maximum into
the global and local costmaps. LiDAR hard obstacles remain authoritative. All variants use
the same planner, controller, routes, localization, velocity limits, and stopping rules.

![RGB, evaluation labels, ensemble prediction, disagreement, and planner-facing risk for a held-out Gazebo frame.](figures/fig2_qualitative_pipeline.png)

## 3.2 Perception and calibration

The dependency-light model is a diagonal-Gaussian pixel classifier over RGB, chromaticity,
and normalized image coordinates. Five members are fitted on bootstrap samples of 60
development scenes. Temperature is fitted only on 15 validation scenes and evaluated on 15
untouched validation scenes. The five-member engineering model reached mIoU 0.778 versus
0.0658 for the majority-class baseline. Its held-out ECE changed from 0.0572 to 0.0450 and
NLL from 0.355 to 0.313.

For class probability vector p(c), hazard weights w, and mutual information U, S3 computes
`clip(sum_k w_k p_k(c) + 0.25 U_norm(c), 0, 1)`. U is divided by a validation-only p95 scale
and clipped to [0,1].

## 3.3 Experimental design

The protected confirmatory manifest contains three test maps with six eligible routes each.
For every system, routes are crossed with clean conditions and six shift families (camera,
lighting, texture, dynamic, layout, and novelty) at three severities, using five seeds:
18 routes × (1 + 6×3 conditions) × 5 seeds × 4 systems = 6,840 episodes.

Route eligibility used clean S0 only. A precommitted amendment allowed one deterministic
replacement for each of three failed candidates, each receiving exactly one clean-S0
attempt. All replacements passed. The main analysis uses the balanced 18-route test set;
an originally eligible 17-route set is a required sensitivity analysis.

## 3.4 Outcomes and hypotheses

H1 tests whether temperature scaling improves pooled ECE and NLL using paired cluster
bootstrap intervals with frozen minimum improvements. H2 tests whether S3 reduces
standardized shifted collision risk versus S1 by at least five percentage points, using a
hierarchical Bayesian logistic model. H3 tests whether clean S3 SPL is noninferior to S0
with margin 0.90. H4 tests whether the S3−S2 collision-risk difference improves linearly
with severity. Multiplicity follows the preregistered procedure. Terminal outcomes use
simulator ground truth; SPL uses frozen shortest paths.

## 3.5 Integrity and analysis scope

Every row carries the commit, manifest, container/dependency, model, calibration, and risk
configuration identity. `make analyse` is hard-scoped to the confirmatory manifest and
first validates coverage, schema, exclusions, journal events, teardown order, and bag
policy. Analysis code and dependencies were frozen before protected execution. The clean
clone G7 run regenerated hypothesis JSON and key tables byte-for-byte.

# 4. Results

The campaign wrote all 6,840 unique manifest rows. Twenty prespecified infrastructure-
invalid episodes were excluded, leaving 6,820 analyzed rows: 5,711 successes, 834
collisions, 129 planner failures, 121 false arrivals, and 25 timeouts.

## 4.1 Calibration improved (H1 supported)

Across 17,702,246,400 S2 pixels, raw-minus-calibrated ECE was 0.06356 with a 95% bootstrap
interval of 0.06082–0.06612. Raw-minus-calibrated NLL was 0.84594 (0.75155–0.96596).
Both exceeded their frozen improvement floors. Absolute pooled 15-bin ECE remained high:
approximately 0.269 raw and 0.206 calibrated. The result is relative improvement, not good
absolute calibration.

![Confirmatory reliability diagram.](figures/fig3_reliability_publication.png)

## 4.2 No preregistered collision benefit (H2 unsupported)

The standardized shifted risk was approximately 0.1467 for S1 and 0.1460 for S3. Their
difference was −0.00079 with a 95% interval from −0.01006 to 0.00948. The upper bound was
not below zero, and the center was far from the minimum practically important reduction of
−0.05. H2 therefore failed.

## 4.3 Clean efficiency was noninferior (H3 supported)

Across 84 paired clean cells, the median S3/S0 SPL ratio was 0.99063 with a bootstrap
interval of 0.98233–1.00340. The interval remained above the 0.90 noninferiority margin;
the BH-adjusted directional probability was 0.000200. S3 preserved clean efficiency.

## 4.4 No increasing S3 advantage with severity (H4 unsupported)

The S3−S2 collision-risk slope was +0.00332 per severity level, with interval
−0.00677–0.01388. This was neither credibly below zero nor centered in the predicted
direction. H4 failed. The GEE sensitivity produced non-finite estimates and is treated as
non-estimable rather than supportive evidence.

![All four confirmatory decisions.](figures/fig4_hypotheses_publication.png)

Descriptively, raw collision frequency was concentrated in the novelty family. Across all
shifted episodes the unadjusted collision proportions were 13.6% (S0), 12.7% (S1), 12.7%
(S2), and 12.5% (S3); these are not substitutes for the confirmatory model.

![Descriptive collision frequency by shift family.](figures/fig5_collision_by_family_publication.png)

## 4.5 Sensitivity and matched cases

The balanced replacement, originally eligible, and execution-integrity sensitivity sets
agree on every hypothesis decision. Selected matched cases show why aggregate inference is
necessary: one novelty cell has S3 succeed while all comparators collide, another has S3
collide while S1 and S2 succeed, and a routine camera-shift cell has all systems succeed.

![Three post-hoc matched cases, including a counterexample.](figures/fig6_matched_case_studies.png)

# 5. Discussion

The study finds a clear component-to-system gap. Temperature scaling substantially improved
ECE and NLL, and S3 did not materially degrade clean SPL, but neither fact established a
collision benefit. Several mechanisms may explain this.

First, the ensemble's mean mutual information was only 0.00192, so disagreement contributed
little before validation scaling. Second, LiDAR already captures most geometric hazards;
semantic cost can influence a route only when appearance adds useful information. Third,
the novelty family was extremely difficult for all systems, while clean navigation was near
ceiling. Fourth, a lightweight pixel model can validate the wiring without providing the
representational capacity of a modern segmentation network. Finally, terminal collision is
a coarse endpoint: calibration changes may affect local caution without changing whether a
trajectory ultimately contacts an obstacle.

The negative H2/H4 result should not be reframed as “promising safety evidence.” The point
estimate is small, intervals include no difference, and the practical threshold was missed.
The result instead narrows future work: stronger perception, richer LiDAR-invisible hazards,
physical validation, and intermediate causal measurements are required before claiming
safety benefit.

# 6. Limitations, ethics, and transparency

This is a simulation-only, single-workstation study using staged semantic props and a
lightweight Gaussian pixel ensemble. It is not safety certification. The base map generator
does not provide a broad naturalistic set of transparent or below-scan-plane hazards. S4 was
withdrawn before G6. Absolute calibration remained poor under shift. The GEE sensitivity was
non-estimable. Three journal-proven automatic reexecutions occurred after earlier writes
were lost during reboot; a mandatory matched-stratum sensitivity leaves all decisions
unchanged. There were 442 post-snapshot process exits and no valid pre-snapshot process
death.

No human participants, personal data, or field deployment were involved. AI assisted with
code review, orchestration, drafting, and asset generation; the human author approved
protocol changes and is responsible for claims and release. Full disclosures are provided
in `paper/disclosures.md`.

# 7. Data and code availability

Source code, protocol, manifests, and analysis are available at
<https://github.com/alabiemmanuel177/risk-calibrated-semantic-navigation>. The confirmatory
core dataset is archived at <https://doi.org/10.5281/zenodo.22181941>; its archive SHA-256
is `59c7205afb5b4919b711a7d30e8a08dadb5983271bf7e61a966490199efea6e0`.

# 8. Conclusion

In 6,820 analyzed closed-loop episodes, calibrated semantic probabilities improved
pixel-level ECE and NLL and preserved clean Nav2 efficiency, but did not establish the
preregistered collision reduction or an increasing advantage with shift severity. The main
contribution is a reproducible way to test whether better component uncertainty becomes
better robot behavior, alongside evidence that, in this system, it did not.

# References

[1] Guo et al. “On Calibration of Modern Neural Networks.” ICML, 2017.  
[2] Lakshminarayanan et al. “Simple and Scalable Predictive Uncertainty Estimation using
Deep Ensembles.” NeurIPS, 2017.  
[3] Ovadia et al. “Can You Trust Your Model's Uncertainty?” NeurIPS, 2019.  
[4] de Jorge et al. “Reliability in Semantic Segmentation.” CVPR, 2023.  
[5] Fan et al. “Learning Risk-aware Costmaps for Traversability.” 2021.  
[6] Cai et al. “Risk-Aware Off-Road Navigation via a Learned Speed Distribution Map.” 2022.  
[7] “TerrainNet.” RSS, 2023.  
[8] Roth et al. “ViPlanner.” 2023.  
[9] Weber et al. “Safety Classes Semantic Costmaps from RGBD Sensors for Risk-Aware Robot
Navigation.” CoDIT, 2024.

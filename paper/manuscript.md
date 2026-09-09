---
title: "Better Calibration Without Demonstrated Safety Gains: Risk-Calibrated Semantic Navigation Under Distribution Shift"
author: "Emmanuel Alabi Olasubomi"
date: "9 September 2026, reviewer-response revision"
---

# Abstract

Reliable perception does not automatically imply safe closed-loop robot behavior. We
study whether calibrated semantic probabilities and ensemble disagreement improve a
standard ROS 2 Nav2 stack under controlled visual and geometric distribution shifts.
Four systems share maps, routes, localization, planner, controller, and motion limits:
LiDAR-only Nav2 (S0), uncalibrated semantic risk (S1), temperature-scaled semantic risk
(S2), and a five-member calibrated ensemble whose disagreement adds navigation cost (S3).
The preregistered confirmatory manifest contains 6,840 paired simulation episodes across
three protected test maps, 18 routes, 19 conditions, and five seeds. Twenty prespecified
infrastructure-invalid rows leave 6,820 analyzed episodes. Calibration improved: raw-minus-
calibrated ECE was 0.0636 (95% bootstrap interval [+0.0608, +0.0661]), and raw-minus-calibrated
NLL was 0.846 [+0.752, +0.966]. The ratio of median clean SPL, S3/S0, was
0.991 [0.982, 1.003], exceeding the 0.90 noninferiority margin. The original secondary
FDR claim is withdrawn because its inputs were not validated p-values. However,
the original variational estimate of the standardized shifted S3−S1 collision-risk difference was −0.00079 [-0.0101, +0.00948],
far from the preregistered five-point improvement, and the S3−S2 severity slope was
+0.00332 [-0.00677, +0.0139]. H1 was supported and H3 met its unadjusted interval criterion;
H2 and H4 were unsupported. A post-hoc full-posterior fit widened the H2 interval to
approximately [-0.0235, +0.0256] without supporting a safety benefit. All 834 collisions occurred in novelty conditions, with
none in the other five shifted families. A separately frozen follow-up on 48 new maps
completed 2,592 episodes with the same calibrated ensemble and controlled uncertainty
penalty. Disagreement produced 194/864 collisions versus 179/864 without the penalty:
an equal-map difference of +1.736 percentage points (95% working interval [+0.002, +3.470]), failing the prospective benefit criterion. A post-review map sign-flip
sensitivity gives p=0.0667, reinforcing restraint about the near-zero boundary.
Costs and behavior changed, but
those changes did not establish improved safety. The result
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
2. a within-stack comparison of uncalibrated semantic risk, temperature scaling, and
   a calibrated ensemble with disagreement cost;
3. a confirmatory result showing improved calibration and an unadjusted clean-median-SPL interval meeting its margin,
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
dataset shift; in-distribution calibration is insufficient. De Jorge et al. [4] show
that stronger semantic-segmentation robustness does not necessarily improve uncertainty
reliability.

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

S0 uses classical Nav2 with LiDAR occupancy only. S1 adds expected class hazard from the
full uncalibrated class-probability vector; max-softmax confidence is separate telemetry. S2 uses temperature-scaled probabilities from one model member. S3 averages
five independently bootstrap-fitted members, temperature-scales member probabilities, and
adds normalized mutual information with frozen weight 0.25. Simulator ground truth never
enters the planner.

S2 versus S3 changes ensemble size, temperature, and disagreement cost together. It
compares systems and does not isolate the causal effect of disagreement. H1 evaluates
temperature scaling for S2, whereas H2 compares S3 against S1; the two hypotheses are
not a mediation analysis of calibration causing safety.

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
with severity. Terminal outcomes use simulator ground truth; SPL uses frozen shortest paths.

The original H3/H4 procedure applied Benjamini-Hochberg to a bootstrap tail fraction
and a posterior tail probability. These were not established as null-calibrated
frequentist p-values. This revision withdraws the FDR-controlled secondary claim,
retains the original intervals, and distinguishes interval criteria from adjusted
inference. Frozen artifacts remain unchanged; corrected reporting is separate.

The original pilot-based 0.8418 power estimate used a map-level t test for a nonzero
reduction. It used neither the final estimator nor the additional requirement that
the point estimate reach a five-percentage-point reduction. It is power for a proxy
test, not the probability of satisfying H2. The five-seed selection remains a historical
design decision. The supplementary actual-rule simulation was conducted after unblinding.

H1 pools pixels from S2's own trajectories. Longer episodes and repeated views receive
more weight; it evaluates calibration under the S2 observation distribution. Map/route
bootstrap resampling acknowledges clustering, but only three independent maps were
available. Pixel count does not constitute independent environmental replication.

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
interval of [+0.06082, +0.06612]. Raw-minus-calibrated NLL was 0.84594 [+0.75155, +0.96596].
Both exceeded their frozen improvement floors. Absolute pooled 15-bin ECE remained high:
approximately 0.269 raw and 0.206 calibrated. The result is relative improvement, not good
absolute calibration.

![Confirmatory reliability diagram.](figures/fig3_reliability_publication.png)

## 4.2 No preregistered collision benefit (H2 unsupported)

Under the original variational approximation, standardized shifted risk was approximately 0.1467 for S1 and 0.1460 for S3. Their
difference was −0.00079 with a 95% credible interval [-0.01006, +0.00948]. The upper bound was
not below zero, and the center was far from the minimum practically important reduction of
−0.05. H2 therefore failed. These are approximate posterior intervals; section 4.7
reports wider full-posterior uncertainty.

## 4.3 Clean median efficiency met the unadjusted H3 interval criterion

Across 84 complete pairs from 90 planned clean cells, the ratio of median SPL,
median(S3)/median(S0), was 0.99063 with a bootstrap interval of [0.98233, 1.00340].
The interval remained above the 0.90 noninferiority margin. This is an unadjusted
interval result; the previously reported BH-adjusted value is withdrawn as a p-value.
The result concerns median path efficiency, not unchanged duration, success probability,
or tail performance. The median of individual paired ratios is a different estimand.

## 4.4 No increasing S3 advantage with severity (H4 unsupported)

The S3−S2 collision-risk slope was +0.00332 per severity level, with credible interval
[-0.00677, +0.01388]. This was neither credibly below zero nor centered in the predicted
direction. H4 failed. The GEE sensitivity produced non-finite estimates and is treated as
non-estimable rather than supportive evidence.

![Original estimates with corrected interpretation: H2/H4 intervals use the variational approximation; H3 meets its unadjusted interval criterion and the secondary FDR claim is withdrawn.](figures/fig4_hypotheses_publication.png)

Descriptively, all 834 collisions occurred in the novelty family; camera, lighting,
texture, dynamic, and layout shifts had zero recorded collisions. Novelty collision
counts were 220/270 (S0), 206/270 (S1), 206/270 (S2), and 202/266 (S3).
The equally weighted six-family estimand mixes five observed zero-event families
with one very difficult family. Under that observed pattern, a five-point pooled
reduction would require roughly a 30-point novelty reduction if the other families
remained collision-free. Across all
shifted episodes the unadjusted collision proportions were 13.6% (S0), 12.7% (S1), 12.7%
(S2), and 12.5% (S3); these are not substitutes for the confirmatory model.

![Descriptive collision frequency by shift family.](figures/fig5_collision_by_family_publication.png)

## 4.5 Sensitivity and matched cases

The balanced replacement, originally eligible, and execution-integrity sensitivity sets
agree on the original interval/decision outputs; none validates the withdrawn FDR claim.
Selected matched cases show why aggregate inference is
necessary: one novelty cell has S3 succeed while all comparators collide, another has S3
collide while S1 and S2 succeed, and a routine camera-shift cell has all systems succeed.

![Three post-hoc matched cases, including a counterexample.](figures/fig6_matched_case_studies.png)

## 4.6 Post-hoc diagnostic and mechanism supplement

A separately labeled supplement reproduces the original estimates and tests prior
sensitivity. Fixed-effect prior SDs 1, 2, and 4 produce H2 intervals of approximately
[-0.0221, +0.0231], [-0.0101, +0.0095], and [-0.0081, +0.0070]; none supports H2. The
Laplace alternative failed its covariance check. Conditional replicated counts showed
no group outside its 95% interval, but this does not establish posterior accuracy.
In 50 pilot-based simulations at a true five-point reduction, the actual H2 rule passed
45 times; the mean estimated reduction was 5.91 points and nominal 95% interval
coverage was 68%. This reveals a design stress-test concern, not validated 90% power.

Eight new development-only episodes compare the identical S3 ensemble with disagreement
weight zero versus 0.25, holding other settings fixed. Pre/post semantic-stage costmaps
show active fusion. All four clean episodes succeeded and all four novelty episodes
collided. Paired clean path differences were -0.0202 and +0.0298 m, too limited to establish
robust behavioral benefit. These episodes do not enter the confirmatory campaign.
The appended supplement documents all diagnostics, clock-alignment limitations, and
reproduction commands.

## 4.7 Full-posterior and prospective clock validation

A further post-hoc check fit the same collision model with four-chain NUTS. Under
the original priors, the H2 95% credible interval widened to approximately [-0.0235, +0.0256],
with median 0.0006; H4 also crossed zero. Rank R-hat was below 1.003, minimum
bulk and tail ESS exceeded 2,500, and there were no divergences. A tighter
fixed-effect prior passed the same diagnostics with a similar interval. The broader
prior failed the no-divergence requirement in both diagonal-metric attempts and
a documented full-mass-matrix fallback; those failed fits are not interpreted. Section 4.8 reports the subsequent independent sampler. Increasing quadrature to 1,280 nodes left the original-prior H2 interval
essentially unchanged. The variational interval should therefore not be treated as
validated uncertainty, even though the lack of support for H2 and H4 persists.

The prospective runner now explicitly enables and reads back simulation time on
both costmap child nodes as well as the other Nav2 nodes before navigation. Two
fresh clean development episodes passed parameter and recorded-clock checks:
audit-map and plan timestamps were within 0.003 seconds of the nearest received
simulation-clock sample. This validates a local infrastructure correction; the
original eight mechanism episodes and their clock limitation remain preserved.
The appended full-posterior and clock report includes the paired simulation results,
retained failed attempts, numerical checks and reproduction details.

## 4.8 Independent estimation and simulation coverage

An independent Pólya–Gamma sampler subsequently resolved the sampling-convergence failures
without changing the likelihood, priors or standardized estimands. All three original-data
prior settings and all ten simulated datasets passed the unchanged rank R-hat (<1.01)
and bulk/tail ESS (at least 400) checks. Four chains retained 32,000 draws each, except
the original-data SD-4 fit, which required 128,000. Earlier failed attempts remain archived.
The original-prior coefficient and log-SD means agreed with converged NUTS within
2.19 combined Monte Carlo standard errors across all 40 coordinates.

For fixed-effect prior SDs 1, 2 and 4, the H2 95% credible intervals were respectively
[-0.0250, +0.0261], [-0.0235, +0.0257] and [-0.00985, +0.01045]. All include zero;
the wider fixed-effect prior changes random-effect variance allocation and narrows
the marginal interval. Computational convergence therefore does not remove prior
sensitivity. Conditional predictive checks contained all 45 observed group counts
at every prior setting, but these in-sample checks do not validate generalization.

The five zero-collision families create quasi-complete separation in a conventional
family-indicator logistic representation: they contain only non-events, while novelty
contains events and non-events. This leaves some likelihood directions weakly bounded
and helps explain unstable conventional estimates and sensitivity to prior scale.
The non-finite GEE result is consistent with this problem, although it does not identify
separation as its sole numerical cause. Passing sampler diagnostics resolves a
computational problem; it does not add information to separated cells or establish
statistical calibration. See the [statsmodels discussion of separation and convergence](https://www.statsmodels.org/stable/pitfalls.html).

Only seven of ten simulated true-five-point-reduction datasets had intervals covering
the true effect (Wilson 95% interval [39.7%, 89.2%]), although all ten passed the original
point-and-interval rule. Bias persists. Ten datasets are insufficient for a reliable
power estimate, and these results do not restore the original 84.18% power claim.
This small diagnostic experiment flags possible coverage and bias problems; it does
not precisely characterize the estimator's repeated-sampling coverage.
The following prospective comparison addresses the original design's limited map
coverage and confounded system comparison separately from these model diagnostics.

## 4.9 Prospective matched-ensemble follow-up

After development-only admission, a new manifest fixed 48 independently seeded maps,
three routes per map, three visual conditions and two fresh scenario seeds per condition.
All visual conditions, including clean, contain low unmapped physical hazards. The
three arms use the identical calibrated five-member ensemble: no uncertainty penalty,
the original 0.25 disagreement penalty, and a spatially uniform generic penalty with
the same frame-mean nominal image-space budget. Calibration, ensemble membership,
scaling and navigation settings are held fixed. Scenario geometry is shared across
arms and arm order is randomized within scenario. All 2,592 attempts have valid
recordings, with no replacements or exclusions.

The primary estimator averages paired collision differences within each map and then
equally across 48 maps. Its frozen rule requires the upper two-sided 95% Student-t
interval bound below zero and an estimated reduction of at least five percentage points.
Design simulations and an independent development recheck evaluated this exact rule;
their conditional power results do not assert 80% power at the exact five-point boundary.
The generic-cost contrast and behavioral summaries are descriptive secondary analyses.

| Ensemble arm | Episodes | Collisions | Successes | Other terminal outcomes |
|---|---:|---:|---:|---:|
| No uncertainty penalty | 864 | 179 | 629 | 56 |
| Disagreement penalty | 864 | 194 | 617 | 53 |
| Uniform generic penalty | 864 | 215 | 597 | 52 |

Other outcomes comprise planner failure, false arrival and timeout; they remain in
the denominator. Across 864 primary scenario pairs, 14 improved and 29 worsened on
collision. The equal-map difference was +1.736 percentage points, with a 95% working
interval of [+0.002, +3.470]. The practical-benefit criterion was not met. The interval
is on the adverse side but barely excludes zero; it does not justify a broad or robust
claim of harm across environments. Nor does the result establish equivalence.

The added cost remained observable downstream. Relative to no penalty, mean projected
map-frame risk increased by 0.0381, global final soft cost by 0.1800 native units,
and global cost along recent plans by 1.4787 units (831 measured pairs). Mean recorded
commanded speed decreased by 0.0039 m/s. The mean pairwise symmetric trajectory-distance
95th percentile was 0.4001 m, with median 0.1014 m across pairs. These are descriptive
closed-loop contrasts; stochastic execution and different observed trajectories also
affect recorded exposures. Among 590 pairs where both arms succeeded, path length
increased by only 0.0079 m on average. Conditioning on success and truncation at failure
limit interpretation of path length and duration.

All 16 simulation-time parameter checks passed in every episode. In-window header
clock-alignment p95 gaps were zero; 5,392 old latched headers outside the recorded
clock window were counted separately. The appended prospective supplement includes
Figure 7, complete terminal counts, fusion-stage and clearance summaries, design
checks, retained development failures, and reproduction details.

## 4.10 Reviewer-requested inferential and terminal-failure sensitivities

These post-review checks use the same 48 maps and 864 scenario pairs without changing
the frozen primary analysis. Twenty-five maps have zero net collision difference;
23 have nonzero differences. An exact map-wise sign-flip test gives two-sided
p=0.0667. It swaps all paired arm labels together within a map and requires map-wise
arm exchangeability or symmetric null differences. It is not an assumption-free test,
and the maps were not assigned to different arms.

A separate exact within-scenario label-swap check gives p=0.0315. Conditional on the
generic arm's position, the frozen uniform arm-order randomization permits swapping
the other two labels under a sharp no-arm-effect null and no between-run interference
or carryover. Its 43 discordant pairs comprise 29 worsenings and 14 improvements.
This conditional sharp-null check differs from population inference about a mean
effect across maps; random arm order alone does not establish stochastic independence.

The map-cluster percentile bootstrap samples 48 entire maps with replacement, keeping
all 18 scenarios and paired arms together within each selected map. Integer convolution
computes the complete empirical resampling distribution, with no Monte Carlo error.
Its inverse-CDF 2.5% and 97.5% limits are [+0.116, +3.472] percentage points. Exact
resampling computation does not guarantee exact nominal population coverage.

| Collision analysis | Estimate, pp | 95% interval, pp | Two-sided p |
|---|---:|---|---:|
| Frozen paired-map Student-t | +1.736 | [+0.002, +3.470] | Not the prespecified decision rule |
| Post-review map percentile bootstrap | +1.736 | [+0.116, +3.472] | Not calculated |
| Post-review map sign-flip | +1.736 | Not inverted | 0.0667 |
| Post-review within-scenario label swap | +1.736 | Not inverted | 0.0315 |

The nonparametric checks do not provide a uniform significance verdict at 0.05.
Their different nulls, exchangeability assumptions and discrete resampling distributions
matter. All p-values are unadjusted secondary sensitivities, not tests of the five-point
benefit or a new multiplicity-controlled claim. The primary benefit criterion remains
unmet; the supported description is adverse observed direction without a robust general
harm claim. No bootstrap tail fraction has been repurposed as a p-value.

An aggregate system-failure sensitivity counts collision, planner failure, false arrival
and timeout equally as unsuccessful terminal outcomes. Failures were 235/864 (27.20%)
without the penalty, 247/864 (28.59%) with disagreement and 267/864 (30.90%) with generic
cost. The paired disagreement-minus-zero difference is +1.389 pp, with map-bootstrap
95% interval [-0.463, +3.356], map sign-flip p=0.2043 and scenario label-swap p=0.1753.
There are 39 worsenings and 27 improvements. Thus the descriptive ordering does not
depend on treating other terminal failures as non-collisions, although this composite
does not equate the severity of different failures or establish statistically significant
worsening. It remains secondary and does not replace the collision endpoint.

# 5. Discussion

The study finds a component-to-system gap within this limited benchmark. Temperature scaling improved
ECE and NLL, and the clean median-SPL interval met its margin, but neither fact established a
collision benefit. Several mechanisms may explain this.

The validation mean mutual information of 0.00192 does not show that the deployed
penalty was negligible. After validation scaling, mean normalized disagreement was
0.1992, producing mean additive risk 0.0498 and p95 additive risk 0.25 before final
hazard clipping and costmap fusion. These are validation statistics, not measured
closed-loop causal effects. The matched-ensemble follow-up now supplies stage measurements
and an otherwise identical zero-penalty control. It shows that the intervention changes
projected risk, final costs, speeds and trajectories, while failing to improve collision
outcomes. Final costs equal to post-semantic costs do not independently prove causal
penalty survival because inflation can impose the same costs.

The recorded stack uses NavFn in Dijkstra mode for global planning and MPPI for local
control. The uncertainty penalty is applied in the perception risk grid before its
projection and quantization; the costmap plugin's separate lambda_u is zero to avoid
adding it twice. The semantic layer converts the received grid to soft costs capped at
252 and fuses them by maximum with existing costs, preserving reserved values 253-255.
It precedes inflation in both costmaps; the configured inflation radius is 0.7 m.
Inflation spreads costs from geometric obstacle seeds. Raising ordinary semantic soft
costs is not the same operation and does not guarantee a distance-to-hazard gradient.

NavFn routes through a potential derived from the traversability costs. MPPI scores
sampled candidate trajectories using cost, path-following/alignment, goal, motion
constraint and forward-preference critics, then updates the control sequence using
cost-weighted samples. In the recorded configuration, CostCritic and PathAlignCritic
weights are 3.81 and 14.0; the weights alone cannot establish which term dominated,
since critic scales differ. The same settings and per-episode configuration files are
retained in the frozen evidence. These roles follow the Nav2
[NavFn implementation](https://github.com/ros-navigation/navigation2/blob/jazzy/nav2_navfn_planner/src/navfn.cpp),
[MPPI documentation](https://github.com/ros-navigation/navigation2/blob/jazzy/nav2_mppi_controller/README.md)
and [inflation implementation](https://github.com/ros-navigation/navigation2/blob/jazzy/nav2_costmap_2d/plugins/inflation_layer.cpp).

The measured mean hazard-circle clearance proxy decreased by 0.0090 m with disagreement
(0.0106 m among both-successful pairs), while mean LiDAR clearance increased by only
0.0008 m across all pairs. These are different measurements: the first uses the staged
hazard box and configured radius, while LiDAR can miss low hazards. The proxy is not
full-body physical clearance. Slightly slower commanded motion therefore did not
coincide with greater measured clearance from these hazards.

The generic control's 215 collisions and 267 total failures, compared with 179 and
235 without added uncertainty cost, make it especially informative. An equal nominal
image-space budget does not imply equal projected or final costs. Nevertheless, these
descriptive outcomes show why adding traversable-space cost should not be identified
with useful risk information or simply "more caution." The proposed mechanism is that
spatially uneven costs change relative route and trajectory scores, sometimes favoring
less useful clearance. The telemetry is compatible with that hypothesis but does not
identify the causal sequence behind each contact. Controller oscillation, trajectory
twitching and corner-hugging were not directly quantified and are not reported findings.

LiDAR already captures most geometric hazards;
semantic cost can influence a route only when appearance adds useful information. The novelty family was extremely difficult for all systems, while clean navigation was near
ceiling. A lightweight pixel model can validate the wiring without providing the
representational capacity of a modern segmentation network. Finally, terminal collision is
a coarse endpoint: calibration changes may affect local caution without changing whether a
trajectory ultimately contacts an obstacle.

The negative H2/H4 result should not be reframed as “promising safety evidence.” The point
estimate is small, intervals include no difference, and the practical threshold was missed.
The additional maps and mechanism measurements address specific weaknesses of the
original design; they do not supply the missing safety benefit. Stronger perception,
broader hazards and physical validation remain directions beyond this study's scope.

This conclusion concerns the tested diagonal-Gaussian pixel ensemble and perception-
planning architecture. Modern segmentation backbones, spatially regularized uncertainty,
conformal sets and other structured representations can produce different spatial cost
fields and may interact differently with planning. They were not tested here. The result
does not establish that calibrated uncertainty or uncertainty-aware planning is broadly
ineffective; upstream uncertainty metrics remain insufficient evidence of downstream
safety without closed-loop evaluation.

# 6. Limitations, ethics, and transparency

This is a simulation-only, single-workstation study using staged semantic props and a
lightweight Gaussian pixel ensemble. It is not safety certification. The base map generator
does not provide a broad naturalistic set of transparent or below-scan-plane hazards. S4 was
withdrawn before G6. Absolute calibration remained poor under shift. The GEE sensitivity was
non-estimable. Three journal-proven automatic reexecutions occurred after earlier writes
were lost during reboot; a mandatory matched-stratum sensitivity leaves all decisions
unchanged. There were 442 post-snapshot process exits and no valid pre-snapshot process
death.

The 48-map follow-up increases independent-layout evidence within a targeted low-hazard
setting. It does not broaden the original result to all six shift families, replace the
original preregistration, or establish physical transfer. Converged posterior computation
still leaves prior sensitivity and poor coverage in the small simulation stress check.

No human participants, personal data, or field deployment were involved. AI assisted with
code review, orchestration, drafting, and asset generation; the human author approved
protocol changes and is responsible for claims and release. Full disclosures are provided
in `paper/disclosures.md`.

# 7. Data and code availability

Source code, protocol, manifests, and analysis are available at
<https://github.com/alabiemmanuel177/risk-calibrated-semantic-navigation>. The confirmatory
core dataset is archived at <https://doi.org/10.5281/zenodo.22181941>; its archive SHA-256
is `59c7205afb5b4919b711a7d30e8a08dadb5983271bf7e61a966490199efea6e0`.

The September reporting corrections, posterior diagnostics and prospective follow-up
are local, unpublished additions; the existing DOI identifies the original core release.
The follow-up source bundle, immutable manifest, raw recordings, failed development
attempts and independent sampler traces are separately inventoried. See
`docs/review/limitations-resolution-completion.md` for the evidence and reproduction map.

# 8. Conclusion

In 6,820 analyzed closed-loop episodes, calibrated semantic probabilities improved
pixel-level ECE and NLL, and the ratio of median clean SPL met its unadjusted margin.
The original secondary FDR claim is withdrawn. The study did not establish the
preregistered collision reduction or an increasing advantage with shift severity. The
separate 2,592-episode matched-ensemble follow-up also failed its safety-benefit criterion
despite measurable downstream effects of the uncertainty penalty. The main
contribution is a reproducible way to test whether better component uncertainty becomes
better robot behavior, alongside evidence that, in this system, it did not.

# References

[1] Guo, Pleiss, Sun, and Weinberger. [On Calibration of Modern Neural Networks](https://proceedings.mlr.press/v70/guo17a.html). ICML, PMLR 70:1321–1330, 2017.

[2] Lakshminarayanan, Pritzel, and Blundell. [Simple and Scalable Predictive Uncertainty Estimation using Deep Ensembles](https://papers.nips.cc/paper_files/paper/2017/hash/9ef2ed4b7fd2c810847ffa5fa85bce38-Abstract.html). NeurIPS, 2017.

[3] Ovadia et al. [Can You Trust Your Model's Uncertainty? Evaluating Predictive Uncertainty Under Dataset Shift](https://proceedings.neurips.cc/paper_files/paper/2019/hash/8558cb408c1d76621371888657d2eb1d-Abstract.html). NeurIPS, 2019.

[4] de Jorge, Volpi, Torr, and Rogez. [Reliability in Semantic Segmentation: Are We on the Right Track?](https://openaccess.thecvf.com/content/CVPR2023/html/de_Jorge_Reliability_in_Semantic_Segmentation_Are_We_on_the_Right_Track_CVPR_2023_paper.html). CVPR, pp. 7173–7182, 2023.

[5] Fan, Dey, Agha-mohammadi, and Theodorou. [Learning Risk-aware Costmaps for Traversability in Challenging Environments](https://arxiv.org/abs/2107.11722). arXiv preprint, 2021 (revised 2022).

[6] Cai, Everett, Fink, and How. [Risk-Aware Off-Road Navigation via a Learned Speed Distribution Map](https://arxiv.org/abs/2203.13429). arXiv preprint, 2022.

[7] Meng et al. [TerrainNet: Visual Modeling of Complex Terrain for High-speed, Off-road Navigation](https://roboticsproceedings.org/rss19/p103.html). RSS, 2023. DOI: 10.15607/RSS.2023.XIX.103.

[8] Roth et al. [ViPlanner: Visual Semantic Imperative Learning for Local Navigation](https://arxiv.org/abs/2310.00982). arXiv preprint, 2023 (revised 2024).

[9] Weber et al. [Safety Classes Semantic Costmaps from RGBD Sensors for Risk-Aware Robot Navigation](https://doi.org/10.1109/CoDIT62066.2024.10708523). CoDIT, pp. 2449–2453, 2024.

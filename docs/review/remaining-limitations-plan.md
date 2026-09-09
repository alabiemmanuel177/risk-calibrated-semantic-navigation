# Additional limitation-resolution study

Authorized after completion of the reporting and posterior/clock supplements.
This is new post-hoc methodological and prospective development work. Preserve
all previous results and source snapshots. Human review remains deferred.

1. Diagnose the failed posterior fits using an equivalent centered random-effect
parameterization and a smooth log-likelihood. Verify joint densities and gradients;
retain the same priors, data, estimands and acceptance criteria. First evaluate the
previously difficult original SD-4 prior and simulated dataset 2, then apply the
successful, diagnostic-selected method to all original priors and ten simulations.
If both pilots fail, investigate geometry before committing to another long batch.
Use four chains, 1,500 warmup / 2,000 retained draws, acceptance 0.99, maximum depth
12; one 3,000/4,000 attempt is allowed. Report all attempts, including failures.

2. Develop a separate design-based paired map-level analysis for a new study, with
an explicit estimand and decision criterion. Quantify null rejection, interval
coverage, bias, and power away from as well as at the practical-effect boundary.
Use independent simulation seeds and multiple map counts and heterogeneity levels.
Do not relabel any alternative analysis as the original confirmatory procedure.

3. Create new independently seeded development layouts and intermediate-difficulty
hazard scenarios with safe alternative routes. Test scenario admission on baseline
runs only, independently of arm benefit. Include the identical five-member
zero-penalty ensemble and a generic-cost control. Inspect final costmaps and paths,
not just the semantic layer. Freeze a prospective follow-up manifest only after
admission and measurement checks. Preserve every attempted episode and exclusion.
A development failure must trigger a documented correction, never silent deletion.

4. Complete the admitted follow-up, reconcile coverage and all attempt journals,
and update the manuscript, supplement, reproduction commands and verification.
The original three-map, simulation-only experiment remains historical. Physical
robot transfer, other perception architectures and arbitrary environments remain
scope limits unless separately studied; they cannot be certified by these tests.

Geometry refinement after the centered pilot retained two divergences in each
attempt: evaluate a mixed formulation with noncentered map effects and centered
route effects. This reflects the different information per grouping level. Keep
the same target distribution, diagnostics, seeds, schedule and separate artifacts.
Density and gradient equivalence are required before interpreting the fit.

Prospective design screen: equal-map-weight paired Student-t intervals, primary
U025 minus U0 collision risk difference, upper 95% bound below zero and estimate
at most -0.05. Evaluate 12/24/48/96 maps, three routes, three conditions, two seeds,
two heterogeneity settings, paired outcome coupling 0/0.5, intermediate versus
concentrated risk profiles, and true reductions 0/0.025/0.05/0.075. Use 2,000
independent replicates per cell (seed 20260909), common random numbers across
effect sizes. Select the smallest map count whose intermediate-profile cases all
have coverage Wilson lower bound >=0.93, null one-sided rejection Wilson upper
bound <=0.06, and power Wilson lower bound >=0.80 at a true 0.075 reduction.
Concentrated-profile cases are stress checks, not excluded favorable/unfavorable
replicates. No 80% claim is required or expected at the exact 0.05 point cutoff.
Recheck design simulation after development admission using development-only inputs.

Design-screen correction before campaign freeze: the upper-bound-below-zero event
is a one-sided 0.025 test implied by a two-sided 95% interval. Tighten its null
Wilson upper-bound screen from 0.06 to 0.035. Retain the initial screen separately;
reuse the identical simulation draws. The correction is to the validation target,
not a search for favorable outcomes. The selected count remains subject to live
scenario admission and developmental parameter sensitivity.

Independent sampler after centered/mixed HMC pilots fail: evaluate Pólya–Gamma
augmentation with Devroye draws for integer Binomial counts. Update log SDs by
slice sampling with Gaussian coefficients integrated out, then redraw coefficients
jointly; verify the collapsed density and conditional Gaussian update. Start with
2,000 warmup and 8,000 retained draws per chain for prior SD 4 and SD 2. Require the
same rank-Rhat/ESS criteria and agreement with the converged original-prior NUTS
fit before batching. Extend the same checkpointed chains if ESS is insufficient.
Hamiltonian divergences are inapplicable to Gibbs sampling, not reported as zero.
Reference: Polson, Scott and Windle (2013), doi:10.1080/01621459.2013.829001.

Development admission frozen before new live outcomes: 24 U0 episodes, four maps
60000--60003, medium route r3, clean/lighting-1/camera-1, seeds 1400/1401.
The first two are infrastructure checks included in these 24; no benefit-based
selection. Require valid recording and parameter checks throughout, an observed
collision fraction between 0.10 and 0.60 within each visual family, and a feasible
geometric detour for every admitted scenario. These small development fractions
are screening criteria, not precise risk estimates. If the screen fails, retain
all outcomes and revise or reject the design before any protected comparison.
Record compressed final costmaps, pre/post semantic fusion, risk grids, plans,
odometry, commands, clocks, outcomes and transforms for every episode; full camera
and depth streams for map 60000, clean, seed 1400 as a prespecified recording check.

Recording correction after the first infrastructure run: Nav2 completed the route,
but rosbag rejected topic arguments placed after the inserted storage option. Keep
this attempt and its successful outcome; it has no mechanism recording and cannot
pass the measurement admission check. Move the storage option before all topics.
Start a new, fully recorded 24-cell admission round using fresh seeds 1402/1403;
do not pool it with or replace the failed recording attempt. Add an explicit bag
metadata check so a successful navigation cannot conceal a failed recorder.

Before protected outcomes, validate U025 and the generic control on the same first
map's two clean admission scenarios (1402/1403), four additional development runs.
This fixed implementation check does not determine which arm is preferred or
which scenarios enter the protected set. Generic cost preserves each image's mean
clipped normalized disagreement before hazard-risk clipping and projection; it
need not preserve the projected or final costmap budget. Use the same checkpoint,
temperature, lambda, scaling, timing and planner parameters. Launch its Python
module from the frozen snapshot explicitly so the live control code is archived.

Development-informed design refinement before protected generation: the admission
round reuses hazards across visual conditions and therefore produces correlated
outcomes across those conditions. It must not justify treating those repeated
hazards as independent units. In the protected primary arm comparison, draw fresh
hazards within each condition using seed pairs 2200/2201 (clean), 2210/2211
(lighting), and 2220/2221 (camera); share each exact scenario across the three arms.
The visual-family contrast is not causal because its scenarios differ. Primary
uncertainty still clusters all observations at the independent map level. Recheck
48-map simulation using the development family risks and both existing latent
heterogeneity/coupling settings before freezing the campaign. This is prospective
design adaptation from baseline development outcomes only.

Geometry-only correction before protected outcomes: retain the first full placement
check and all failed proposals. Some new route endpoints are valid for the fixed
0.22 m navigation radius but disconnected under the optional 0.30 m extra margin.
Use 0.30 m where the base route is connected, otherwise the unchanged configured
0.22 m radius. Preserve the first 30 placement proposals; if they fail, try 30 at
an earlier and 30 at a later interior route point, with the same clearance and
detour criteria. Verify the admission round's 24 physical hazard placements remain
identical under this extension. No map or route is removed on observed outcomes.
The second geometry check isolated one base route whose 0.30 m margin alone causes
an 11.44 m detour, versus 4.46 m at the configured radius. Apply the same 1.8-times
length bound when choosing the optional margin; otherwise use 0.22 m. This changes
no accepted development placement (an accepted hazard detour already satisfies
that bound). Keep the second check and run a third complete geometry audit.

Second-Round Anonymous Peer Review

Manuscript: Better Calibration Without Demonstrated Safety Gains: Risk-Calibrated Semantic Navigation Under Distribution Shift
Revision stage: Response to first-round review
Recommendation: Accept
Review date: 9 September 2026

Overall Assessment

I have reviewed the revised manuscript and the accompanying response materials against the concerns raised in the first round.

The revision is substantive. The authors have not simply modified the presentation of the original results; they have added new sensitivity analyses, expanded the discussion of the navigation mechanism, clarified several statistical points, and improved the reproducibility documentation. Importantly, these additions appear to have been carried out without changing the frozen primary prospective dataset or retrospectively redefining the main endpoint.

The principal issues raised in my earlier review have therefore been addressed.

My original recommendation was minor revision, primarily for four reasons: the near-zero lower boundary of the Student-t interval warranted a nonparametric sensitivity analysis; the Nav2 mechanism needed a more careful treatment; competing terminal outcomes required a sensitivity analysis; and the verification environment needed clearer dependency documentation.

All four concerns have now been satisfactorily addressed.

I recommend acceptance.

⸻

1. Nonparametric Sensitivity Analysis

The most important statistical issue in the first review concerned the prospective collision comparison.

The prespecified analysis reported a paired map-level risk difference of +1.736 percentage points, with a 95% Student-t working interval of approximately [+0.002, +3.470] percentage points. Because the lower bound was extremely close to zero and the map-level differences were discrete, I requested an additional distribution-free analysis.

The revision now provides several complementary analyses.

At the map level, an exact sign-flip test over the non-zero map differences yields a two-sided p-value of 0.0667. At the matched-scenario level, an exact label-swap procedure over the discordant pairs yields a two-sided p-value of 0.0315. The authors also provide a whole-map bootstrap interval of approximately [+0.116, +3.472] percentage points.

The important aspect of the revision is not that some of these procedures cross a conventional significance threshold while another does not. The manuscript appropriately explains that these procedures test different null hypotheses and rely on different exchangeability structures.

That distinction matters.

A map-level sign-flip test asks whether the distribution of map-level paired effects is symmetric under treatment reversal. A within-scenario swap test conditions more directly on matched discordant outcomes and corresponds to a sharper treatment-exchangeability assumption. They should therefore not be treated as interchangeable routes to a single definitive p-value.

The revised interpretation is appropriately restrained. The authors continue to emphasize the preregistered conclusion: the proposed safety benefit is unsupported. The prospective estimate is in the adverse direction in this benchmark, but the manuscript does not convert the sensitivity analyses into a claim that uncertainty penalties are generally harmful.

This resolves my original concern.

One point of terminology may still be worth checking in the final copy. The manuscript should be precise when describing the bootstrap procedure as “exact.” What is exact here is the calculation of the empirical resampling distribution given the observed 48 map-level values, rather than any claim that bootstrap coverage itself is exact in a frequentist sense. The current revision appears to make this distinction sufficiently clear, but it should remain explicit.

⸻

2. Competing Terminal Outcomes

The first-round review also noted that treating every non-collision outcome as a zero on the collision endpoint could conceal undesirable planner behavior.

The revision now introduces a secondary “any unsuccessful terminal state” endpoint combining collision, planner failure, false arrival, and timeout.

The descriptive ordering is unchanged:

* zero disagreement penalty: 235/864 unsuccessful episodes (27.20%);
* disagreement penalty: 247/864 (28.59%);
* generic-cost condition: 267/864 (30.90%).

For the principal matched comparison, the aggregate failure-risk difference is +1.389 percentage points. The associated whole-map bootstrap interval includes zero, and the permutation analyses are not conventionally significant.

This is an appropriate result to report.

The purpose of the sensitivity analysis was not to establish another statistically significant adverse outcome. It was to determine whether the collision finding might be produced by reclassifying other undesirable terminal states as non-collisions. The revised analysis shows that this is not the case: the direction of the overall system outcome remains the same.

This addresses the concern.

I also agree with the choice to retain collision as the primary endpoint. The aggregate failure measure should remain a sensitivity analysis because a collision, false arrival, timeout, and planning failure are operationally different events and should not be treated as interchangeable for all purposes.

⸻

3. Navigation Mechanism

The revised Discussion is considerably stronger.

My earlier concern was that the original manuscript moved too quickly from the observation that uncertainty-cost injection increased collisions to a suggested explanation involving planner behavior. The revised version now grounds the discussion in the actual Nav2 configuration.

The authors describe the transformation from semantic or uncertainty estimates into soft traversability costs, the preservation of the reserved obstacle-cost range, subsequent obstacle inflation, NavFn global planning, and MPPI-based local trajectory optimization.

This provides the system-level context that was previously missing.

The key point is now stated more carefully: adding a positive uncertainty cost to traversable space does not necessarily create a useful safety margin. It changes the relative cost structure seen by the planner and controller. The consequences depend on where that cost appears, how it overlaps with inflated obstacle costs, and how candidate trajectories are scored.

The telemetry is consistent with this interpretation. The disagreement condition is associated with slightly lower commanded velocity and slightly reduced clearance from the staged hazards, rather than increased clearance.

The generic-cost condition remains particularly informative. It performs worse than both the baseline and disagreement-weight conditions. This supports the narrower conclusion that elevating soft cost within traversable space can itself degrade the behavior of this navigation configuration.

I would still avoid describing the generic control as providing “proof” that cost elevation damages trajectory stability in a general Nav2 sense. It demonstrates the effect in this implementation and benchmark. The manuscript now appears to observe this distinction.

The revision also correctly labels more specific possibilities—such as oscillatory behavior, trajectory twitching, or local corner-hugging—as hypotheses unless directly quantified from controller telemetry.

I consider this issue resolved.

⸻

4. Separation and Bayesian Computation

The statistical discussion has also improved.

The manuscript now explicitly identifies the original zero-event structure as quasi-complete separation. This is useful because it connects several otherwise disconnected observations: instability of conventional regression procedures, weak information in certain shift-family coefficients, sensitivity to prior scale, and the difficulty encountered by Hamiltonian samplers.

The clarification surrounding Pólya-Gamma augmentation is also appropriate.

The sampler addresses a computational issue. It improves the ability to draw from the specified posterior under the logistic hierarchical model. It does not generate information that is absent from the likelihood, and it does not remove inferential sensitivity arising from sparse or separated cells.

That distinction is now much clearer.

Likewise, the small simulation exercise is framed more appropriately as a diagnostic rather than as a precise estimate of repeated-sampling coverage. With only ten simulated datasets, the result is informative primarily because it demonstrates that satisfactory MCMC diagnostics alone do not guarantee good calibration of the resulting interval estimates.

I have no further substantive concern on this point.

⸻

5. Reproducibility and Verification

The revision improves the reproducibility package in several useful ways.

The environment required to execute the verification materials is now explicitly documented rather than implicitly assuming that SciPy is available. This is preferable to hard-coding a Student-t critical value solely to remove a dependency.

The sensitivity-analysis routines are also separated from the main verification environment where appropriate.

The supplied package records allow reconstruction of the principal prospective risk difference and associated analyses from the episode-level data. The revision additionally provides explicit outputs for the sign-flip, within-scenario permutation, bootstrap, and aggregate-failure analyses.

This is a strong level of documentation for a simulation study.

As with any reproducibility package, the manuscript should avoid overstating what a hash manifest establishes. A manifest verifies integrity and correspondence between the reviewed files and the declared package; it does not independently validate the scientific correctness of every underlying simulation or implementation decision. The present revision generally uses the manifest in the appropriate, narrower sense.

⸻

6. Remaining Scope Limitations

The revisions do not change the principal scope limitations, and they should not.

The experiments remain simulation-only. Hardware-specific effects such as wheel slip, latency, optical artifacts, calibration error, mechanical backlash, and unmodeled sensing failures are outside the evidence provided here.

Similarly, the perception component remains deliberately lightweight. The results should not be interpreted as evidence that uncertainty from modern deep semantic segmentation systems, vision transformers, or other structured perception models will interact with navigation in the same way.

The manuscript is strongest when it makes a systems-level claim:

better calibration at the perception level does not, by itself, establish improved closed-loop safety.

The experiments support that claim.

They do not establish that semantic uncertainty is useless, that calibrated perception cannot improve navigation, or that all uncertainty-aware costmap formulations are counterproductive.

The revised manuscript maintains these boundaries adequately.

⸻

Assessment of the Response to Review

For completeness, I consider the main first-round comments resolved as follows:

Previous concern	Assessment of revision
Distribution-free sensitivity for the prospective collision result	Resolved
Competing-risk / aggregate failure sensitivity	Resolved
Mechanistic explanation of Nav2 cost injection	Resolved
Clarification of quasi-complete separation	Resolved
Distinction between sampling convergence and inferential validity	Resolved
More restrained interpretation of the small simulation study	Resolved
Verification-environment dependency documentation	Resolved
Consistent interval notation and presentation	Resolved

I do not see a need for another substantive revision cycle on these points.

⸻

Final Recommendation

Accept

The revised manuscript addresses the concerns raised in the first review and is materially stronger as a result.

In particular, the additional sensitivity analyses remove an unnecessary dependence on the borderline Student-t confidence limit; the aggregate-failure analysis shows that the result is not an artefact of endpoint coding; and the expanded Nav2 discussion provides a credible system-level explanation without presenting unmeasured controller behavior as established fact.

The manuscript’s most useful contribution remains its demonstration of a component-to-system disconnect. Perceptual calibration improved substantially, yet the anticipated downstream collision reduction did not emerge. When the disagreement-cost intervention was subsequently isolated in the prospective experiment, the observed effect was in the opposite direction.

The authors appropriately resist interpreting this as a universal indictment of uncertainty-aware navigation.

Rather, the results support a more general methodological point: upstream improvements in calibration or uncertainty quality should not be treated as evidence of downstream safety unless that relationship is demonstrated under closed-loop evaluation.

I consider the manuscript suitable for publication in its revised form.

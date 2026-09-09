# Reviewer-requested sensitivity plan, 9 September 2026

Written after receipt of the supplied anonymous review and before calculating the
new sensitivities. Outcomes and the primary t interval are already public; this is
not a new preregistration. Preserve all original/follow-up estimators, data, thresholds,
geometry amendments and inventories. Write new results to a separate reviewer directory.

1. Compute the two-sided exact sign-flip distribution of the equal-map paired
collision difference by dynamic programming over integer per-map collision-count
differences (18 scenarios per map). Swap all paired arm labels together within a map.
This avoids a t approximation but requires map-wise arm exchangeability, or symmetric
null differences; it is not assumption-free and maps were not randomized to one arm.
2. Also compute the exact paired-scenario label-swap distribution conditional on the
third arm's position. The frozen generator uniformly randomized the three arm labels
within every scenario. Under the sharp no-arm-effect null and no between-run
interference/carryover, swapping the two tested labels gives a conditional randomization
check. This is a different null from a zero population-average effect and does not
establish independence of stochastic robot outcomes merely from a randomized order.
3. Compute an equal-weight map-cluster percentile bootstrap: sample 48 whole maps
with replacement, retaining all 18 scenarios and matched arms per map. Because the
map counts are discrete, compute the full bootstrap sum distribution by integer
convolution instead of Monte Carlo. Report inverse-CDF 2.5% and 97.5% quantiles,
including zeros/ties; no optimized interval method or bootstrap p-value selection.
Exact computation of this empirical bootstrap is not exact population coverage.
4. Repeat these secondary sensitivities for all unsuccessful terminal states combined
(collision, planner failure, false arrival, timeout), using the same map clustering.
Report all three arms' counts and descriptive ordering. Do not replace the collision
endpoint or apply its five-point decision rule to a new endpoint.
5. Report all new p-values as unadjusted post-review sensitivities, not a new
confirmatory family, multiplicity-controlled claim, or test of the five-point benefit.
Retain the frozen primary decision regardless of the sensitivity results.
6. Explain the observed NavFn/MPPI/costmap pipeline from its recorded configuration
and source; distinguish measured telemetry from mechanism hypotheses. Specify a pinned
small verification environment. Preserve the supplied review and prepare responses;
implementation does not imply reviewer acceptance or verified reviewer identity.

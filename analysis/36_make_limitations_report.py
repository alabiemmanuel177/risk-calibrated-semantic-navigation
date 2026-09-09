#!/usr/bin/env python3
"""Render the final evidence supplement only when the campaign is complete."""
import json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import numpy as np
from rcn.supplementary import write_json
D=ROOT/'results/derived/limitations_resolution_2026_09_08'

def interval(values):return f'{100*values[1]:.3f} [{100*values[0]:.3f}, {100*values[2]:.3f}]'

def main():
    posterior=json.loads((D/'polya_gamma/validation_summary.json').read_text());outcomes=json.loads((D/'prospective_outcomes.json').read_text())
    if outcomes['status']!='complete':raise SystemExit('Do not publish an incomplete campaign as completed')
    fits={fe:json.loads((D/f'polya_gamma/original_fe{fe}.json').read_text()) for fe in [1,2,4]};simulation=posterior['simulation']
    if simulation['usable']!=10:raise SystemExit('Independent sampler validation incomplete')
    primary=outcomes['comparisons'][0];decision=primary['primary_interval'];ci=decision['interval']
    decision_text=('met' if decision['threshold_pass'] else 'did not meet') if ci else 'could not establish (zero between-map variance; the prespecified t interval is nonestimable)'
    lines=['# Independent estimation and prospective mechanism follow-up','',
    'This supplement records additional post-hoc statistical diagnostics and a separately frozen prospective simulation study. It does not replace the original preregistration or label new analyses as original confirmatory results. Human review remains deferred.','',
    '## Independent posterior estimation','',
    'The original model was refit using Pólya–Gamma augmentation for integer Binomial counts. Log random-effect standard deviations were updated by slice sampling with Gaussian coefficients integrated out, followed immediately by a joint Gaussian coefficient draw. The fixed-effect and log-SD priors, likelihood, data and standardized estimands were retained. Tests check the integrated density, Gaussian linear algebra, and exact interrupted-versus-uninterrupted checkpoint continuation.','',
    'Centered and mixed Hamiltonian parameterizations were checked against the original joint density and gradients, but their wider-prior pilot fits still had divergences. The independent sampler initially failed its convergence checks at 8,000 retained draws. Those attempts remain archived. The same chains were extended; criteria were not relaxed. All 13 final fits have rank R-hat below 1.01 and bulk/tail effective sample sizes of at least 400. Hamiltonian divergences are inapplicable to this sampler, rather than recorded as zero.','',
    '| Fixed-effect prior SD | Draws per chain | Maximum R-hat | Minimum bulk ESS | Minimum tail ESS | H2 RD, pp | H4 slope, pp |','|---|---:|---:|---:|---:|---|---|']
    for fe,r in fits.items():
        diag=r['diagnostics'];lines.append(f"| {fe} | {r['draws_per_chain']:,} | {diag['max_rank_rhat']:.4f} | {diag['min_bulk_ess']:.0f} | {diag['min_tail_ess']:.0f} | {interval(r['h2_interval'])} | {interval(r['h4_interval'])} |")
    lines+=['','Four chains and 2,000 warmup iterations per chain were used. Intervals are posterior medians and central 95% intervals, with 160-node integration; numerical checks also used 640 and 1,280 nodes on a fixed, evenly spaced selection from every chain. In the original-prior comparison against converged NUTS, the largest coefficient/log-SD mean discrepancy was 2.19 combined Monte Carlo standard errors across 40 coordinates. This is an agreement diagnostic, not a hypothesis test.','',
    'The wider fixed-effect prior produces a substantially narrower H2 interval and changes random-effect variance allocation. All three H2 intervals include zero. Converged computation therefore does not remove prior sensitivity. Conditional posterior predictive checks placed all 45 observed aggregate collision counts inside their replicated 95% intervals at each prior setting; these are in-sample checks conditional on the observed maps and routes, not proof of generalization or calibrated uncertainty.','',
    f"All ten simulated five-point-reduction datasets now have usable independent posterior fits. Their interval coverage is {simulation['coverage_among_usable']:.0%} (Wilson 95% interval {simulation['coverage_wilson95'][0]:.1%} to {simulation['coverage_wilson95'][1]:.1%}); all ten pass the original point-and-interval rule. The mean of their posterior-median RDs is {100*np.mean([r['h2_interval'][1] for r in simulation['results']]):.3f} pp, against a true -5 pp. Wider intervals have not eliminated bias or established nominal coverage. Ten datasets cannot provide a reliable power estimate. These results do not rehabilitate either the original 84.18% proxy calculation or the later high VB pass rate.",'',
    '## Prospective design and controls','',
    'The new study uses 48 independently seeded maps, three routes per map, clean/lighting-1/camera-1 conditions, two fresh scenario seeds per condition, and three arms: 2,592 episodes. All three visual conditions contain new low unmapped physical hazards: clean denotes visual inputs, not the original hazard-free control. This adds independent layouts and intermediate difficulty within a targeted low-hazard setting, not comprehensive coverage of every original shift family. The primary contrast is the calibrated five-member ensemble with lambda_U=0.25 minus the identical ensemble with lambda_U=0. The additional generic-cost arm spreads the same frame-mean clipped normalized disagreement uniformly over the image. All arms retain the checkpoint, ensemble size, temperature, scaling and navigation parameters.','',
    'The generic control matches the average additive image-space budget before hazard-risk clipping and projection. Exact counterfactuals on the prespecified development recording gave a mean nominal penalty of 0.0650; after clipping, the mean increments were 0.0631 for disagreement and 0.0628 for the uniform control. Thus small raw disagreement did not imply a negligible pixel-risk contribution. These same-prediction calculations do not reconstruct counterfactual projection, fusion or navigation. It does not guarantee equal projected or final costmap cost. Final costmaps and behavior must therefore be examined alongside it. Evaluation hazard labels and ground-truth poses are recorded only for analysis and never enter the planner.','',
    'Twenty-four baseline-only development episodes on four other maps produced two collisions and six successes per visual condition. These passed the predeclared 10–60% intermediate-difficulty screen; each eight-episode Wilson interval is approximately 7.1–59.1%, so the rate estimates are imprecise. Four additional fixed development episodes verified the disagreement and generic controls. One earlier successful navigation had a recorder argument failure; its evidence and outcome remain preserved separately.','',
    'The first protected geometry audit found 12 infeasible placements under an optional 0.30 m clearance margin. A second found six on one route where that margin itself forced an excessive detour. Before protected outcomes, the algorithm was amended to retain 0.30 m where the base route meets the detour criterion and otherwise use the unchanged configured 0.22 m radius; later interior route locations are tried after the original 30 proposals fail. All 864 protected scenarios then had feasible detours, and all 24 observed development placements were verified unchanged. No map or route was removed based on navigation benefit.','',
    'Development reused hazards across visual conditions. The protected primary study instead uses condition-specific fresh seeds, while sharing each exact scenario across arms. Consequently, visual-family differences are descriptive and do not isolate a causal visual-shift effect. Arm order was randomized within each scenario before execution.','',
    'The primary estimator is the mean of paired collision differences within each map, then the equal-weight mean across maps. Its decision rule requires the upper two-sided 95% Student-t interval bound below zero and the mean at most -0.05. Zero between-map variance is declared nonestimable. There is one primary contrast; secondary mechanism summaries do not claim false-discovery control. All attempts are retained, and logical best/worst bounds are defined for missing binary outcomes.','',
    'The design simulation covered 12/24/48/96 maps, two risk profiles, two heterogeneity settings, two within-pair couplings and four effect sizes (256,000 simulated datasets). The null screen was corrected from 0.06 to 0.035 before campaign freeze to reflect the one-sided 0.025 rejection event implicit in the two-sided interval. The initial screen is retained. Forty-eight maps passed the corrected coverage, null-rejection and 7.5-point-effect power screens. Finite Monte Carlo screen variation is not evidence that 48 maps is intrinsically better calibrated than 96.','',
    'An additional 80,000 simulations used development baseline rates with both heterogeneity/coupling settings. At a true 7.5-point reduction, pass probabilities ranged from 90.06% to 96.50%. These are conditional design simulations, not guarantees for the observed experiment or for physical robots. No 80% power claim is made at the exact five-point point-estimate cutoff.','',
    '## Completed prospective results','',
    '| Arm | Episodes | Collisions | Successes |','|---|---:|---:|---:|']
    for r in outcomes['arm_outcomes']:lines.append(f"| {r['arm']} | {r['episodes']} | {r['collisions']} | {r['successes']} |")
    lines+=['','All 2,592 attempts have valid recorded outcomes; this does not mean every navigation succeeded. Other terminal outcomes are retained in the collision denominator and are shown below. No protected attempt was replaced or excluded.','',
        '| Arm | Planner failure | False arrival | Timeout |','|---|---:|---:|---:|']
    terminal={(row['arm'],row['terminal_state']):row['episodes'] for row in outcomes['terminal_outcomes']}
    for row in outcomes['arm_outcomes']:
        arm=row['arm'];lines.append(f"| {arm} | {terminal.get((arm,'planner_failure'),0)} | {terminal.get((arm,'false_arrival'),0)} | {terminal.get((arm,'timeout'),0)} |")
    lines+=['',f"The primary comparison has {primary['complete_pairs']} complete scenario pairs across {primary['maps']} maps. The equal-map collision RD is {100*primary['mean_map_collision_difference']:.3f} pp. "+(f"Its 95% working interval is [{100*ci[0]:.3f}, {100*ci[2]:.3f}] pp. " if ci else '')+f"The study {decision_text} the prespecified practical-benefit criterion.",'',
    '| Comparison | Collision improvements | Collision worsenings | Mean symmetric path-distance p95, m |','|---|---:|---:|---:|']
    for r in outcomes['comparisons']:lines.append(f"| {r['contrast']} | {r['collision_improvements']} | {r['collision_worsenings']} | {r['trajectory_symmetric_p95_distance_m']['mean']:.4f} |")
    if ci and ci[0]>0:
        lines+=['','The interval lies on the side of increased collision risk, with its lower bound very close to zero. This is an adverse direction under the prespecified working analysis, not evidence of equivalence or a robust general harm claim. The prespecified benefit criterion was not met.']
    lines+=['','![Figure 7. Prospective collision rates across 48 maps and paired map differences between the three fixed ensemble arms.](figures/fig7_followup_publication.png)','',
    'The following descriptive differences are disagreement minus the identical ensemble without its penalty. Counts show how many pairs have each measurement; an unavailable measurement is not treated as zero. Costs use native costmap units, projected risk uses the unit interval, and speed covers the full recorded window.','',
    '| Measurement | All pairs: mean difference (n) | Both successful: mean difference (n) |',
    '|---|---:|---:|']
    metric_labels={
        'risk_grid_mean_known_risk':'Projected map-frame risk',
        'risk_grid_odom_mean_known_risk':'Projected odometry-frame risk',
        'global_costmap_final_mean_soft_cost':'Global final soft cost',
        'local_costmap_final_mean_soft_cost':'Local final soft cost',
        'global_costmap_plan_mean_soft_cost':'Global soft cost along recent plan',
        'mean_recorded_commanded_speed':'Commanded speed, m/s',
        'mean_recorded_odom_speed':'Odometry speed, m/s',
        'path_length_m':'Travelled path length, m',
        'duration_s':'Duration, s',
        'spl':'SPL',
        'minimum_clearance_m':'LiDAR clearance, m',
        'hazard_circle_clearance_m':'Hazard-circle clearance proxy, m'}
    def metric_cell(value):
        return f"{value['mean']:.4f} ({value['n']})" if value['mean'] is not None else f"Unavailable ({value['n']})"
    for key,label in metric_labels.items():
        value=primary['behavior'][key]
        lines.append(f"| {label} | {metric_cell(value['all_complete_pairs'])} | {metric_cell(value['both_successful'])} |")
    lines+=['','The fusion audit records repeated cell-frame observations where the complete semantic layer raised the incoming cost. It includes the baseline semantic contribution, so the table does not attribute every raise to disagreement. Only observations with a matched final map enter the last column.','',
        '| Arm | Costmap | Matched raised cell-frame observations | Final cost at least semantic cost |',
        '|---|---|---:|---:|']
    for row in outcomes['fusion_by_arm']:
        fraction=row['matched_at_or_above_semantic_fraction']
        rendered=f'{100*fraction:.2f}%' if fraction is not None else 'Unavailable'
        lines.append(f"| {row['arm']} | {row['costmap']} | {row['matched_semantic_raised_cell_observations']:,} | {rendered} |")
    lines+=['','Path-distance summaries use nearest distances between recorded ground-truth trajectories sampled after at least 2 cm of motion. Individual trajectory differences can also reflect stochastic execution; they do not by themselves establish a causal or practically meaningful safety benefit. The machine-readable report includes projected-risk means, final soft costs, costs along recent plans, speed, duration, SPL, LiDAR clearance and hazard-circle clearance, both for all complete pairs and for pairs where both arms succeeded. Failed-route lengths are truncated, while both-successful summaries condition on an outcome.','',
    'Final-map comparisons use simulation headers matched within 100 ms to semantic audit frames; plan exposure uses a recent plan within one second. A final cost equal to the post-semantic value does not isolate the penalty: inflation may already impose that cost. The hazard-circle clearance subtracts the configured 0.22 m navigation radius from distance to the inserted axis-aligned box and is explicitly a geometric proxy, not a full physical-body clearance measurement.','',
    '## Scope and reproduction','',
    'This work resolves computational failures, adds independent-layout evidence and isolates the deployed uncertainty term from ensemble size and calibration. It does not erase the original concentration of all 834 collisions in novelty, establish universal posterior calibration, or demonstrate physical-robot transfer. Other architectures, planners, real sensors and arbitrary environments remain external-validity limits. Conclusions must follow the recorded criterion and effect sizes, whether favorable or unfavorable.','',
    'Install requirements-followup.txt in the isolated analysis environment. Reproduce sampling with analysis/27_centered_posterior.py and analysis/29_polya_gamma_validation.py, preserving failed attempts; use analysis/30_sampler_agreement.py and analysis/31_polya_gamma_report.py for diagnostics. The final accepted independent sampler uses 32,000 draws per chain except the SD-4 original-data fit, which uses 128,000.','',
    'Design and admission code are analysis/28_followup_design_power.py and analysis/33_development_admission.py through analysis/34_development_design_check.py. The immutable prospective manifest, all three geometry audits, source bundle and per-attempt records are retained. Source scripts/env.sh and the audited extension overlay to execute the frozen snapshot with scripts/run_followup_campaign.py. Analyze with analysis/35_followup_outcomes.py and verify with scripts/verify_limitations_resolution.py. The runner refuses to overwrite attempted cells or silently resume an unreconciled failure.','',
    'Sampler reference: [Polson, Scott and Windle (2013)](https://arxiv.org/abs/1205.0310). The earlier approximate method is documented by [statsmodels](https://www.statsmodels.org/stable/generated/statsmodels.genmod.bayes_mixed_glm.BinomialBayesMixedGLM.fit_vb.html).','']
    (ROOT/'paper/limitations-resolution.md').write_text('\n'.join(lines));print('Completed evidence supplement written')
if __name__=='__main__':main()

#!/usr/bin/env python3
"""Render the separate reviewer sensitivity report from computed results."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    r = json.loads((ROOT/'results/derived/reviewer_revision_2026_09_09/sensitivity.json').read_text())
    lines = ['# Reviewer-requested sensitivity analyses', '',
        'These analyses respond to the anonymous review supplied on 9 September 2026. They were specified after the original outcomes and primary interval were known. They do not replace the frozen primary analysis or its practical-benefit rule. The review recommendation was Minor Revision; implementation is not reviewer acceptance.', '',
        '## Paired collision and system-failure checks', '',
        '| Endpoint | Difference, pp | Map-bootstrap 95% interval, pp | Map sign-flip p | Scenario label-swap p |',
        '|---|---:|---|---:|---:|']
    for name, label in [('collision','Collision'), ('any_failure','Any unsuccessful terminal state')]:
        v = r['results'][name]; ci = v['map_bootstrap']['interval']
        lines.append(f"| {label} | {100*v['mean_difference']:+.3f} | [{100*ci[0]:+.3f}, {100*ci[1]:+.3f}] | {v['map_sign_flip']['p_two_sided']:.4f} | {v['scenario_label_swap']['p_two_sided']:.4f} |")
    lines += ['',
        'For comparison, the frozen collision Student-t working interval remains [+0.002, +3.470] pp around +1.736 pp. It did not meet the five-point benefit criterion. Twenty-five of 48 maps have zero net collision difference. The remaining 23 maps determine the exact map sign-flip distribution; 43 discordant scenario pairs comprise 29 worsenings and 14 improvements.', '',
        'The map sign-flip test reverses all paired differences together within each map. Its two-sided p-value includes all absolute sums at least as large as observed. Exact dynamic programming counts the full distribution, including ties, without floating-point comparisons of the statistic. This requires map-wise exchangeability of the two arm outcomes, or symmetric null differences; maps themselves were not assigned to one arm. It is a nonparametric sensitivity, not an assumption-free randomization guarantee.', '',
        'The scenario test instead swaps the two tested arm labels within each matched scenario, conditional on the generic arm position. The frozen generator used independent uniform three-arm permutations. Its sharp-null interpretation requires no arm effect on the execution-slot outcomes and no between-run interference/carryover. The conditional test does not assert that 864 stochastic outcomes are independent observations for population inference. It tests a different null from a zero map-population mean effect.', '',
        'The cluster bootstrap draws 48 whole maps with replacement and retains all 18 scenarios and matched arms within every drawn map. Because every map has equal size, each resample mean is an integer count sum divided by 864. Convolution computes the entire empirical bootstrap distribution exactly; the confidence limits are inverse-CDF 2.5% and 97.5% quantiles. This eliminates Monte Carlo error, not bootstrap coverage error or the requirement that maps represent the targeted generator.', '',
        'The map sign-flip p-value exceeds 0.05 whereas the scenario-label test does not; the percentile bootstrap interval remains slightly positive. The procedures differ in null, exchangeability assumptions and discrete distributions. They do not establish a uniform significance verdict or robust general harm. All new p-values are unadjusted secondary sensitivities, not a new confirmatory family or tests of the five-point benefit. No bootstrap tail fraction is presented as a p-value.', '',
        '## Aggregate terminal failures', '',
        '| Arm | Any failure / episodes | Failure rate |', '|---|---:|---:|']
    for row in r['arm_outcomes']:
        lines.append(f"| {row['arm']} | {row['failures']}/{row['episodes']} | {100*row['failures']/row['episodes']:.2f}% |")
    lines += ['',
        'The endpoint combines collision, planner failure, false arrival and timeout, assigning each the same unsuccessful-outcome indicator. Disagreement has 39 matched worsenings and 27 improvements. The descriptive ordering remains zero penalty, disagreement, then generic cost; it is not created by counting other failed terminations as non-collisions. The aggregate endpoint does not equate the consequences of different failure types, and its interval includes zero. The original collision endpoint and decision remain primary.', '',
        '## Mechanism interpretation and reproduction', '',
        'Section 5 now explains the recorded NavFn-Dijkstra and MPPI pipeline, bounded semantic soft costs, maximum fusion and subsequent inflation. The uncertainty weight is applied before projection; the separate costmap lambda_u is zero to prevent double application. Positive soft cost is not necessarily a hazard-distance field. Observed reductions in speed and the hazard-circle clearance proxy, and the generic arm outcomes, are distinguished from an unverified hypothesis about changed relative trajectory scores. Oscillation, twitching and corner-hugging were not quantified and are not findings.', '',
        'Section 4.8 identifies quasi-complete separation and distinguishes sampling convergence from statistical calibration. The seven-of-ten coverage result remains a small diagnostic, not a precise repeated-sampling characterization. Modern segmentation and structured uncertainty representations remain untested.', '',
        'Install the pinned requirements-review.txt in Python 3.12 and run analysis/39_reviewer_sensitivity.py, then analysis/40_make_reviewer_report.py. The sensitivity calculation itself uses the Python standard library; the compact package verifier uses pinned NumPy/SciPy for the original Student-t calculation. Tests compare both exact distributions with exhaustive small-case enumeration. Source/input hashes and full integer assignment counts are in results/derived/reviewer_revision_2026_09_09/sensitivity.json. The frozen primary outcomes, episode table, prospective chronology and raw evidence are unchanged.', '',
        'Paired-label convention: [SciPy permutation-test documentation](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.permutation_test.html). All inference assumptions are stated above; software documentation alone does not justify them.', '']
    (ROOT/'paper/reviewer-revision.md').write_text('\n'.join(lines))
    print('Reviewer sensitivity supplement written')


if __name__ == '__main__':
    main()

#!/usr/bin/env python3
"""Generate the human-readable reporting supplement from separate machine evidence."""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import pandas as pd
from rcn.supplementary import digest, write_json


def main():
    out = ROOT/'results/derived/supplementary_2026_09_08'
    diagnostics = json.loads((out/'diagnostics.json').read_text())
    power = json.loads((out/'actual_rule_power.json').read_text())
    mechanism = json.loads((out/'mechanism.json').read_text())
    prior_rows = []
    for fit in diagnostics['prior_and_estimation_sensitivity']:
        prior_rows.append({'Estimator': fit['method'], 'Fixed prior SD': fit['fixed_prior_sd'],
                           'Log-SD prior SD': fit['log_random_sd_prior_sd'],
                           'H2 95% interval': ', '.join(f'{v:.5f}' for v in fit.get('h2_interval', [])) or 'non-estimable',
                           'H2 rule': 'not met' if fit.get('status') == 'fit' else 'fit failed'})
    power_rows = []
    for effect, result in power['effects'].items():
        s = result['summary']
        lo, hi = s['monte_carlo_95_wilson_interval']
        power_rows.append({'True reduction': float(effect), 'Passes / trials': f"{s['passes']}/{s['attempts']}",
                           'Pass probability (95% MC interval)': f"{s['pass_probability_failures_count_as_nonpass']:.2f} ({lo:.2f}, {hi:.2f})",
                           'Mean estimated RD': s['mean_estimated_risk_difference'],
                           '95% interval coverage': s['empirical_95_interval_coverage']})
    mech_rows = []
    for a in mechanism['attempts']:
        m = a.get('measurements', {})
        if m.get('status') != 'measured':
            raise ValueError('Do not present incomplete mechanism measurements as complete')
        f = m['fusion']['map']
        mech_rows.append({'Arm': a['arm'], 'Condition': a['shift_family'], 'Seed': a['seed'],
                          'Outcome': a['summary']['terminal_state'],
                          'Global mean added cost / cell': f['delta_sum']/f['cells'],
                          'Raised recent plan cells / samples': f"{f['raised_plan_cells']}/{f['plan_cells']}",
                          'Path (m)': a['summary']['path_length_m']})
    text = '''# Supplement: reporting correction and mechanism measurements

This supplement was produced after the original outcomes were unblinded. It is a local
8 September 2026 reporting revision, not a new preregistration, independent human
review, or a replacement confirmatory campaign. Original analysis and results remain
unchanged. All supplementary conclusions below are exploratory or reporting corrections.

## Collision concentration and scope

All 834 collisions in 6,820 analyzed episodes occurred in novelty. Camera, lighting,
texture, dynamic, and layout shifts had no recorded collisions. Novelty counts were
220/270, 206/270, 206/270, and 202/266 for S0-S3. Three maps and 18 routes, rather than
billions of pixels or thousands of repeat episodes, describe environmental breadth.
Generated CSVs report every family/severity/system denominator and per-map outcomes.
Paired descriptive S2-S1, S3-S2, and S3-S1 contrasts include duration, path length,
success, SPL, near collisions, and zero-floor-censored clearance. These contrasts do
not identify disagreement independently of the other system differences.

## Power correction and actual-rule stress test

The historical 84.18% estimate used a proxy map-level t test for a nonzero effect. It
was not power for the final estimator and five-point point-estimate requirement.
The new simulation uses only archived development/validation pilot parameters, all
four systems, three maps, six routes/map, five seeds, and the original VB estimator
with its exact H2 rule and 10,000 posterior draws. S0/S2 are assumed to have S1 risk;
systems are independent conditional on shared map/route effects. Pilot parameters
are treated as fixed and infrastructure exclusions are not simulated. Fifty replicates
per effect provide a finite design check; every failed fit counts as nonpass. No fit
failed in the 200 simulations. Common random numbers couple effect-size scenarios.

'''+pd.DataFrame(power_rows).to_markdown(index=False, floatfmt='.4f')+'''

At a true five-point reduction, 45/50 simulations passed, but the mean estimated
reduction was 5.91 points and nominal 95% intervals covered the true effect in only
68% of trials. At a true 7.5-point reduction, coverage was 52%. These coarse frequentist
coverage checks are not a universal validation criterion for Bayesian intervals, but
they expose sensitivity/bias under this pilot-based data-generating process. The 90%
pass fraction must not be advertised as a repaired, reliable prospective power claim.
More simulation precision and alternative estimators are needed for a new study.

## Multiplicity correction

The original BH calculation combined an ordinary bootstrap tail fraction and a posterior
tail probability, neither validated as a frequentist p-value. The FDR-control claim is
withdrawn. H3's original ratio of median clean SPL is 0.99063 (0.98233-1.00340), on 84
complete pairs of 90 planned. It meets its unadjusted interval margin of 0.90. This
revision introduces no replacement significance test. H4 retains an interval including
zero; its posterior directional probability is descriptive. The separate corrected
JSON removes adjusted-p and multiplicity-success fields, explicitly withdraws FDR,
and labels non-finite GEE results non-estimable using valid JSON nulls.

## Prior and estimation sensitivity

Intervals below list lower bound, median, and upper bound. Priors are varied one at a
time. The original VB fit reproduces the archived H2/H4 intervals exactly.

'''+pd.DataFrame(prior_rows).to_markdown(index=False)+'''

No tested VB prior supports H2. Fixed-effect prior changes materially alter interval
width. H4 remains unsupported in each fit. Conditional posterior replicated counts
were checked across family/severity, system/family, and map groups (2,000 replicates
per fit); no observed group count fell outside its central 95% replicated interval.
These checks reuse observed maps and routes and do not establish generalization or
interval calibration. Overflow warnings during VB optimization are retained in JSON.
The same-prior Laplace alternative failed its covariance validity check and contributes
no usable sensitivity estimate. Full-posterior MCMC validation was not performed.

The estimator is a mean-field approximation; 10,000 independent approximate-posterior
draws do not make it exact. See the official [VB documentation](https://www.statsmodels.org/stable/generated/statsmodels.genmod.bayes_mixed_glm.BinomialBayesMixedGLM.fit_vb.html)
and [Laplace documentation](https://www.statsmodels.org/stable/generated/statsmodels.genmod.bayes_mixed_glm.BinomialBayesMixedGLM.fit_map.html).
The [multiple-testing documentation](https://www.statsmodels.org/stable/generated/statsmodels.stats.multitest.multipletests.html)
specifies p-values as inputs; the original tail quantities did not establish that property.

## Controlled development mechanism check

Both arms use the identical five-member checkpoint, S3 temperature 1.6011450212498115,
smoothing, staleness, and Nav2 settings. Only the disagreement weight is 0 or 0.25.
The new audit plugin executes the original fusion once and records raw costmaps before
and after it. Eight distinct development episodes used dev_00_r0, clean and novelty
severity 1, seeds 1200/1201, with arm order alternating by seed. All eight completed;
all bags, including successes, were retained. This is a one-route feasibility study.

'''+pd.DataFrame(mech_rows).to_markdown(index=False, floatfmt='.4f')+'''

"Added cost" is the semantic stage's post-minus-pre difference, averaged across all
global grid cells and recorded updates, including untouched cells. It includes semantic
hazard and age, not just uncertainty. It precedes inflation and is not the final planner
cost difference. Plan-cell counts aggregate repeated exposures, not independent cells.
The U0.25 arm increased mean global added cost relative to its matched U0 run in all
four pairs; changed observations and timing prevent attributing each individual cell
difference solely to uncertainty. This does demonstrate that semantic cost is active.

Clean path differences (U0.25 minus U0) were -0.0202 m and +0.0298 m; novelty differences
were +0.0007 m and -0.0006 m. Success/collision outcomes were identical within every
pair: both clean seeds succeeded and both novelty seeds collided. Duration differences
ranged from -0.111 to +0.108 seconds. Small motion differences cannot be distinguished
from execution variability by two seeds; no robust behavioral or safety benefit is
established. Machine output also reports commands, odometry, clearance, and plan exposure.

Costmap audit headers use wall time whereas plan headers use simulator time. The
analysis aligns plans by the common bag receipt clock (latest plan within one second),
explicitly allowing transport latency. Header clocks are never subtracted across these
domains. Speed summaries cover the whole recorded bag, including pre-goal/teardown;
episode path/duration/SPL use the original monitor. Correcting costmap-child clock
configuration should be a separately validated prospective change, not a silent
modification of this recorded study. These measurements do not verify all historical
process-clock claims.

## Interpreting disagreement

The validation mean raw MI of 0.00192 becomes mean normalized MI 0.1992 and mean
additive risk 0.0498 after the fixed p95 normalization; p95 additive risk is 0.25 before
final hazard clipping. Small raw MI does not imply negligible cost. In the new bags,
the counterfactual U0.25 pixel penalty is computed from each arm's recorded uncertainty,
separately from costmap fusion. Recorded RGB, depth, intrinsics, probabilities, and TF
also support future same-observation reconstruction. This supplement does not claim an
exact cellwise counterfactual of the final inflated planner costmap.

## Next experiment and reproduction

Use at least 12 new independent layouts, then finalize counts with development-only
power simulations of the actual estimator and decision. Establish intermediate hazard
difficulty across several families, safe alternative paths, and information semantics
can add beyond LiDAR. Keep the zero-penalty ensemble and add a generic-cost control.
Freeze a new observation corpus for calibration comparisons and near-path risk metrics.
No new protected campaign has been run as part of this reporting revision.

Commands: `make supplementary`, `make supplementary-power`, `make mechanism-analysis`,
and `python3 analysis/21_make_supplement.py`. Live setup and the eight-attempt stopping
rule are documented in `extensions/research1_mechanism_audit/README.md`.
The original `make analyse` remains an archival reproduction command. The new outputs
live under `results/derived/supplementary_2026_09_08/`; source/input hashes and the live
snapshot inventory distinguish these from the earlier DOI archive. Install optional
PDF dependencies from `requirements-publication.txt`, then run `make manuscript`.
'''
    (ROOT/'paper/supplementary-review.md').write_text(text)
    sources = [ROOT/'rcn/supplementary.py', *(ROOT/'analysis').glob('1[89]_*.py'),
               ROOT/'analysis/20_mechanism_bags.py', ROOT/'analysis/21_make_supplement.py',
               *(out.glob('*.json'))]
    write_json(out/'supplement_inventory.json', {
        'status': 'local_unpublished_revision',
        'files': {str(p.relative_to(ROOT)): digest(p) for p in sources
                  if p.name != 'supplement_inventory.json'},
    })


if __name__ == '__main__':
    main()

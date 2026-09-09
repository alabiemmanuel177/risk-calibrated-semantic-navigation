#!/usr/bin/env python3
"""Post-hoc design simulation using pilot inputs and the actual frozen H2 rule."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import numpy as np
import pandas as pd
from scipy.special import expit
from statsmodels.stats.proportion import proportion_confint
from rcn.supplementary import SEED, digest, fit_model, load_analysis, write_json

power = load_analysis('11_simulate_power.py')


def simulate_frame(params, reduction, replicate, maps=3, routes=6, seeds=5):
    # Common random numbers across effect sizes; systems independent conditional on
    # their shared map and route effects, matching the original pilot simulation.
    rng = np.random.default_rng(np.random.SeedSequence([SEED, replicate]))
    logits = np.asarray(params['condition_fixed_logits'])
    map_sd, route_sd = (params['random_intercept_sd'][k] for k in ['map', 'route'])
    shift = 0. if reduction == 0 else power.calibrate_log_odds_shift(
        logits, np.hypot(map_sd, route_sd), reduction)
    map_effect = rng.normal(0, map_sd, maps)
    route_effect = rng.normal(0, route_sd, (maps, routes))
    records = []
    for m in range(maps):
        for r in range(routes):
            for c, condition in enumerate(params['condition_order']):
                for seed in range(seeds):
                    for system in ['S0', 'S1', 'S2', 'S3']:
                        probability = expit(logits[c] + map_effect[m] + route_effect[m, r]
                                            + (shift if system == 'S3' else 0))
                        records.append(dict(condition, map_id=f'sim_{m}', route_id=f'sim_{m}_r{r}',
                                            seed=seed, system_id=system,
                                            collision=int(rng.random() < probability)))
    return pd.DataFrame(records)


def summarize(attempts, true_reduction=None):
    total = len(attempts)
    passed = sum(a.get('h2_original_rule_pass', False) for a in attempts)
    fitted = sum(a.get('status') == 'fit' for a in attempts)
    result = {'attempts': total, 'estimable': fitted, 'fit_failures': total-fitted,
            'passes': passed, 'pass_probability_failures_count_as_nonpass': passed / total,
            'monte_carlo_95_wilson_interval': list(proportion_confint(passed, total, method='wilson')),
            'conditional_on_estimable_probability': passed / fitted if fitted else None}
    if true_reduction is not None and fitted:
        intervals = np.array([a['h2_interval'] for a in attempts if a['status'] == 'fit'])
        truth = -true_reduction
        result['mean_estimated_risk_difference'] = float(intervals[:, 1].mean())
        result['risk_difference_bias'] = float(intervals[:, 1].mean()-truth)
        result['empirical_95_interval_coverage'] = float(np.mean(
            (intervals[:, 0] <= truth) & (truth <= intervals[:, 2])))
    return result


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--replicates', type=int, default=50)
    ap.add_argument('--effects', type=float, nargs='+', default=[0., .025, .05, .075])
    ap.add_argument('--out', type=Path, default=ROOT / 'results/derived/supplementary_2026_09_08/actual_rule_power.json')
    args = ap.parse_args()
    if args.replicates < 1:
        raise SystemExit('replicates must be positive')
    if args.out.resolve().is_relative_to((ROOT / 'results/derived/confirmatory').resolve()):
        raise SystemExit('Refusing to overwrite frozen artifacts')
    path = ROOT / 'results/derived/pilot_v1_25/power_parameters.json'
    params = json.loads(path.read_text())
    if params['protected_data_used'] or params['status'] != 'estimable':
        raise ValueError('Power must use estimable pilot-only parameters')
    report = {'status': 'post_hoc_design_sensitivity', 'protected_outcomes_used_as_inputs': False,
              'pilot_parameters_sha256': digest(path), 'simulation_seed': SEED,
              'replicates_per_effect': args.replicates,
              'posterior_draws_per_fit': 10000, 'maps': 3, 'routes_per_map': 6, 'seeds': 5,
              'decision': 'Frozen VB model, upper 95% RD bound < 0 AND median RD <= -0.05',
              'assumptions': ['S0 and S2 have S1 baseline risk',
                              'Shared map/route intercepts; conditionally independent system/seed outcomes',
                              'Pilot point parameters treated as fixed; no infrastructure exclusions'],
              'precision_note': 'Finite Monte Carlo design check, not replacement preregistration or precise prospective power.',
              'effects': {}}
    for effect in args.effects:
        attempts = []
        for i in range(args.replicates):
            try:
                fit, _ = fit_model(simulate_frame(params, effect, i), draws=10000)
                fit.pop('warnings', None)
            except Exception as exc:
                fit = {'status': 'failed', 'reason': str(exc)}
            attempts.append({'replicate': i, **fit})
            report['effects'][str(effect)] = {'summary': summarize(attempts, effect), 'attempts': attempts}
            write_json(args.out, report)
            if (i+1) % 10 == 0:
                print(f'effect={effect}: {i+1}/{args.replicates}, {summarize(attempts)}', flush=True)


if __name__ == '__main__':
    main()

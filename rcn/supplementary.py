"""Post-publication diagnostics; never changes the frozen confirmatory procedure."""
from __future__ import annotations

import hashlib
import importlib.util
import json
from pathlib import Path
import warnings

import numpy as np
import pandas as pd
from scipy.special import expit
from statsmodels.genmod.bayes_mixed_glm import BinomialBayesMixedGLM

ROOT = Path(__file__).resolve().parents[1]
SEED = 20260908


def load_analysis(filename):
    spec = importlib.util.spec_from_file_location(filename.replace('.py', ''), ROOT / 'analysis' / filename)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


nav = load_analysis('15_confirmatory_navigation.py')


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def finite_json(value):
    if isinstance(value, dict):
        return {str(k): finite_json(v) for k, v in value.items()}
    if isinstance(value, (list, tuple, np.ndarray)):
        return [finite_json(v) for v in value]
    if isinstance(value, (float, np.floating)):
        return float(value) if np.isfinite(value) else None
    if isinstance(value, np.integer):
        return int(value)
    if isinstance(value, np.bool_):
        return bool(value)
    return value


def write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(finite_json(value), indent=2, sort_keys=True, allow_nan=False) + '\n')


def corrected_reporting(original):
    """Withdraw unsupported FDR interpretation without inventing replacement p-values."""
    result = json.loads(json.dumps(original))
    result['reporting_version'] = 'posthoc-2026-09-08'
    result['frozen_estimates_preserved'] = True
    for item in result['analysis_sets'].values():
        for h in (item['h3'], item['model']['h4']):
            h.pop('bh_adjusted_p', None)
            h.pop('multiplicity_success', None)
            h['interval_criterion_met'] = h.pop('success')
            h['confirmatory_fdr_control_established'] = False
        item['secondary_multiplicity'] = {
            'status': 'withdrawn',
            'reason': 'Bootstrap tail fractions and posterior probabilities were not validated as null-calibrated p-values; no frequentist FDR claim.',
        }
        gee = item['model']['gee_sensitivity']
        estimates = [gee.get('risk_s1'), gee.get('risk_s3'), gee.get('s3_minus_s1')]
        if any(v is None or not np.isfinite(v) for v in estimates):
            gee['status'] = 'non_estimable'
            gee['reason'] = 'Non-finite estimates; not usable sensitivity evidence.'
    return finite_json(result)


def fit_model(frame, fe_prior=2., re_prior=1., method='vb', draws=10000):
    data = nav.categorical(frame[frame.severity.astype(int) > 0]).reset_index(drop=True)
    model = BinomialBayesMixedGLM.from_formula(
        nav.FORMULA, nav.RANDOM_FORMULAS, data, vcp_p=re_prior, fe_p=fe_prior)
    state = np.random.get_state()
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter('always')
        try:
            np.random.seed(nav.RNG_SEED)
            fit = model.fit_vb() if method == 'vb' else model.fit_map()
        finally:
            np.random.set_state(state)
    info = {'method': method, 'fixed_prior_sd': fe_prior, 'log_random_sd_prior_sd': re_prior,
            'optimizer_success': bool(fit.optim_retvals['success']),
            'optimizer_message': str(fit.optim_retvals['message']),
            'warnings': sorted({str(w.message) for w in caught})}
    if not info['optimizer_success']:
        info['status'] = 'non_estimable'
        return info, None
    rng = np.random.default_rng(nav.RNG_SEED)
    k, q = model.k_fep, model.k_vcp
    if method == 'vb':
        beta = rng.normal(fit.fe_mean, fit.fe_sd, (draws, k))
        log_sd = rng.normal(fit.vcp_mean, fit.vcp_sd, (draws, q))
        vc = rng.normal(fit.vc_mean, fit.vc_sd, (draws, model.k_vc))
    else:
        covariance = np.asarray(fit.cov_params())
        eigmin = np.linalg.eigvalsh(covariance).min()
        info['covariance_min_eigenvalue'] = float(eigmin)
        if not np.isfinite(covariance).all() or eigmin <= 0:
            info['status'] = 'non_estimable'
            return info, None
        joint = rng.multivariate_normal(fit.params, covariance, draws, check_valid='raise')
        beta, log_sd, vc = joint[:, :k], joint[:, k:k+q], joint[:, k+q:]
    sd = np.sqrt(np.exp(2 * log_sd).sum(axis=1))
    probs = {s: nav.marginal_draws(nav.design_for(s, list(model.exog_names)), beta, sd)
             for s in nav.SYSTEM_LEVELS}
    h2 = probs['S3'].mean(axis=1) - probs['S1'].mean(axis=1)
    differences = (probs['S3'] - probs['S2']).reshape(draws, 3, 6).mean(axis=2)
    h4 = (differences[:, 2] - differences[:, 0]) / 2
    ci = nav.interval(h2)
    info.update(status='fit', h2_interval=ci, h4_interval=nav.interval(h4),
                h2_original_rule_pass=bool(ci[2] < 0 and ci[1] <= -.05),
                h4_posterior_probability_negative=float(np.mean(h4 < 0)),
                posterior_draws=draws)
    return info, (data, model, beta, vc)


def predictive_checks(payload, replicates=2000):
    """Conditional replicated counts, retaining shared posterior draws across rows."""
    data, model, beta, vc = payload
    rng = np.random.default_rng(SEED)
    n = min(replicates, len(beta))
    # Group rows with identical fixed/random designs (seeds are Bernoulli repeats).
    keys = ['system_id', 'map_id', 'route_id', 'shift_family', 'severity']
    grouped = data.groupby(keys, observed=True, sort=True)
    indices = np.asarray([g.index[0] for _, g in grouped])
    counts = grouped.size().to_numpy()
    cells = data.loc[indices].reset_index(drop=True)
    eta = beta[:n] @ model.exog[indices].T + (model.exog_vc[indices] @ vc[:n].T).T
    replicated = rng.binomial(counts, expit(eta))
    output = []
    for keys in (['shift_family', 'severity'], ['system_id', 'shift_family'], ['map_id']):
        for name, group in cells.groupby(keys, observed=True):
            name = name if isinstance(name, tuple) else (name,)
            mask = np.ones(len(data), dtype=bool)
            for key, val in zip(keys, name):
                mask &= data[key].to_numpy() == val
            observed = int(data.loc[mask, 'collision'].sum())
            total = replicated[:, group.index].sum(axis=1)
            lo, median, hi = nav.interval(total)
            output.append(dict(zip(keys, map(str, name))) | {
                'observed_collisions': observed, 'episodes': int(mask.sum()),
                'replicated_count_95_interval': [lo, median, hi],
                'observed_outside_95_interval': bool(observed < lo or observed > hi),
                'replicated_probability_zero': float(np.mean(total == 0)),
            })
    return {'scope': 'conditional on the observed maps/routes; in-sample diagnostic, not a calibrated test',
            'replicates': n, 'groups': output}


def paired_outcomes(frame):
    """Descriptive matched effects; no independent uncertainty-term interpretation."""
    keys = ['map_id', 'route_id', 'shift_family', 'severity', 'seed']
    records = []
    for a, b in [('S2', 'S1'), ('S3', 'S2'), ('S3', 'S1')]:
        left, right = frame[frame.system_id == a], frame[frame.system_id == b]
        pairs = left.merge(right, on=keys, suffixes=('_a', '_b'), validate='one_to_one')
        for family, group in pairs.groupby('shift_family'):
            row = {'contrast': f'{a} minus {b}', 'family': family, 'complete_pairs': len(group)}
            for metric in ['collision', 'success', 'spl', 'path_length_m', 'duration_s',
                           'minimum_clearance_m', 'near_collision_count', 'replans']:
                delta = group[f'{metric}_a'].astype(float) - group[f'{metric}_b'].astype(float)
                row[f'{metric}_mean_difference'] = float(delta.mean())
            row['clearance_scope'] = 'zero-floor censored values included; not latent physical clearance'
            records.append(row)
    return records

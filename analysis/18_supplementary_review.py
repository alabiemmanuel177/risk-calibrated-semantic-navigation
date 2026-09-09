#!/usr/bin/env python3
"""Versioned reporting corrections and exploratory diagnostics on the archived data."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import pandas as pd
from rcn.supplementary import (corrected_reporting, digest, fit_model, paired_outcomes,
                               predictive_checks, write_json)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out', type=Path, default=ROOT / 'results/derived/supplementary_2026_09_08')
    ap.add_argument('--draws', type=int, default=10000)
    args = ap.parse_args()
    source = ROOT / 'results/derived/confirmatory'
    if args.out.resolve().is_relative_to(source.resolve()):
        raise SystemExit('Refusing to overwrite frozen confirmatory artifacts')
    files = [source / 'episodes.parquet', source / 'confirmatory_navigation.json',
             source / 'confirmatory_h1.json', ROOT / 'manifests/confirmatory.csv',
             ROOT / 'analysis/15_confirmatory_navigation.py']
    hashes = {str(p.relative_to(ROOT)): digest(p) for p in files}
    frame = pd.read_parquet(files[0])
    manifest = pd.read_csv(ROOT / 'manifests/confirmatory.csv')
    keys = ['system_id', 'map_id', 'route_id', 'shift_family', 'severity', 'seed']
    if frame.duplicated(keys).any() or frame.terminal_state.eq('invalid').any():
        raise ValueError('Supplement requires unique analyzed valid episodes')
    if len(frame.merge(manifest[keys], on=keys, validate='one_to_one')) != len(frame):
        raise ValueError('Episode keys outside confirmatory manifest')
    if not frame.manifest_hash.eq(digest(ROOT / 'manifests/confirmatory.csv')).all():
        raise ValueError('Wrong manifest hash')
    args.out.mkdir(parents=True, exist_ok=True)
    original = json.loads(files[1].read_text())
    write_json(args.out / 'corrected_navigation_reporting.json', corrected_reporting(original))
    for name, groups in [('family_severity', ['shift_family', 'severity', 'system_id']),
                         ('map', ['map_id', 'system_id'])]:
        table = frame.groupby(groups).agg(episodes=('collision', 'size'),
                   collisions=('collision', 'sum'), collision_rate=('collision', 'mean'),
                   success_rate=('success', 'mean'), mean_spl=('spl', 'mean'))
        table.to_csv(args.out / f'{name}_outcomes.csv')
    pd.DataFrame(paired_outcomes(frame)).to_csv(args.out / 'paired_outcomes.csv', index=False)
    report = {'status': 'post_hoc_supplement', 'source_sha256': hashes,
              'rows': len(frame), 'maps': frame.map_id.nunique(), 'routes': frame.route_id.nunique(),
              'collisions': int(frame.collision.sum()),
              'collisions_outside_novelty': int(frame.loc[frame.shift_family != 'novelty', 'collision'].sum()),
              'prior_and_estimation_sensitivity': []}
    specifications = [('vb', 2., 1.), ('vb', 1., 1.), ('vb', 4., 1.),
                      ('vb', 2., .5), ('vb', 2., 1.5), ('map', 2., 1.)]
    for method, fe, re in specifications:
        print(f'Fitting {method}, fixed prior {fe}, log-SD prior {re}', flush=True)
        try:
            info, payload = fit_model(frame, fe, re, method, args.draws)
            if payload is not None:
                info['predictive_checks'] = predictive_checks(payload)
        except Exception as exc:
            info = {'method': method, 'fixed_prior_sd': fe, 'log_random_sd_prior_sd': re,
                    'status': 'failed', 'reason': str(exc)}
        report['prior_and_estimation_sensitivity'].append(info)
        write_json(args.out / 'diagnostics.json', report)
    for path, checksum in hashes.items():
        if digest(ROOT / path) != checksum:
            raise RuntimeError(f'Frozen input changed during analysis: {path}')
    write_json(args.out / 'diagnostics.json', report)
    print(f'Wrote {args.out}', flush=True)


if __name__ == '__main__':
    main()

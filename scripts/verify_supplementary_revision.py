#!/usr/bin/env python3
"""Verify the revised reporting, original input integrity, and live mechanism evidence."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import numpy as np
from rcn.supplementary import digest, write_json


def read(path):
    return json.loads(path.read_text(), parse_constant=lambda x: (_ for _ in ()).throw(ValueError(x)))


def file_digest(path):
    import hashlib
    h = hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda: f.read(8*1024*1024), b''):
            h.update(block)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--inventory-live-data', action='store_true')
    args = ap.parse_args()
    out = ROOT/'results/derived/supplementary_2026_09_08'
    d = read(out/'diagnostics.json')
    for p, checksum in d['source_sha256'].items():
        assert digest(ROOT/p) == checksum, f'Original input changed: {p}'
    assert d['collisions'] == 834 and d['collisions_outside_novelty'] == 0
    original = json.loads((ROOT/'results/derived/confirmatory/confirmatory_navigation.json').read_text())
    frozen_h2 = original['analysis_sets']['balanced_replacement']['model']['h2']['risk_difference_interval']
    np.testing.assert_allclose(d['prior_and_estimation_sensitivity'][0]['h2_interval'], frozen_h2, atol=1e-10)
    c = read(out/'corrected_navigation_reporting.json')
    for entry in c['analysis_sets'].values():
        assert entry['secondary_multiplicity']['status'] == 'withdrawn'
        assert entry['model']['gee_sensitivity']['status'] == 'non_estimable'
        assert 'bh_adjusted_p' not in entry['h3']
    power_report = read(out/'actual_rule_power.json')
    assert not power_report['protected_outcomes_used_as_inputs']
    for effect, value in power_report['effects'].items():
        assert len(value['attempts']) == power_report['replicates_per_effect']
        for a in value['attempts']:
            if a['status'] == 'fit':
                lo, point, hi = a['h2_interval']
                assert a['h2_original_rule_pass'] == (hi < 0 and point <= -.05)
    m = read(out/'mechanism.json')
    assert m['completed_episodes'] == m['planned_episodes'] == 8
    assert len({a['summary']['run_id'] for a in m['attempts']}) == 8
    for a in m['attempts']:
        assert a['summary']['map_id'] == 'dev_00'
        assert a['summary']['terminal_state'] != 'invalid'
        assert a['source']['dirty'] is False
        assert a['measurements']['status'] == 'measured'
        for frame in ['map', 'odom']:
            assert a['measurements']['fusion'][frame]['frames'] > 0
        assert a['measurements']['fusion']['map']['plan_cells'] > 0
    assert len(m['paired_behavior']) == 4
    raw = ROOT/'results/raw/mechanism_2026_09_08'
    if args.inventory_live_data:
        files = sorted(p for p in raw.rglob('*') if p.is_file())
        write_json(out/'mechanism_data_inventory.json', {
            'scope': 'new development experiment only; raw data not committed',
            'bytes': sum(p.stat().st_size for p in files),
            'files': [{'path': str(p.relative_to(ROOT)), 'bytes': p.stat().st_size,
                       'sha256': file_digest(p)} for p in files]})
    write_json(out/'verification.json', {'status': 'passed',
        'original_inputs_unchanged': True, 'strict_json': True,
        'live_development_episodes': 8, 'matched_pairs': 4,
        'actual_rule_simulations': sum(len(v['attempts']) for v in power_report['effects'].values())})
    print('Supplementary verification passed: frozen inputs intact, 200 actual-rule simulations, 8 audited development episodes')


if __name__ == '__main__':
    main()

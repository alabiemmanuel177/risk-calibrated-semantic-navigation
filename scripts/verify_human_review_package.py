#!/usr/bin/env python3
"""Verify compact attachment hashes and independently reconstruct the primary contrast."""
import csv
import hashlib
import json
import math
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path

from scipy.stats import t

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from rcn.review_sensitivity import exact_sign_flip, exact_map_bootstrap
D = ROOT / 'results/derived/limitations_resolution_2026_09_08'


def main():
    packet = ROOT / 'release/human-review'
    inventory = json.loads((packet / 'package-manifest.json').read_text())
    for name, expected in inventory['files'].items():
        path = ROOT / name
        assert path.stat().st_size == expected['bytes'], name
        assert hashlib.sha256(path.read_bytes()).hexdigest() == expected['sha256'], name
    rows = list(csv.DictReader((packet / 'followup_episodes.csv').open()))
    manifest = json.loads((D / 'prospective_manifest.json').read_text())
    report = json.loads((D / 'prospective_outcomes.json').read_text())
    assert len(rows) == len({r['run_id'] for r in rows}) == 2592
    assert {int(r['index']) for r in rows} == set(range(2592))
    counts = Counter(); terminals = Counter(); paired = {}; maps = defaultdict(list)
    for row in rows:
        cell = manifest['cells'][int(row['index'])]
        for field in ['arm', 'map_id', 'route_id', 'shift_family', 'severity', 'seed', 'hazard_sha256']:
            assert row[field] == str(cell[field]), (row['index'], field)
        assert row['collision'] in {'0', '1'} and row['success'] in {'0', '1'}
        assert row['terminal_state'] in {'success', 'collision', 'planner_failure', 'false_arrival', 'timeout'}
        assert int(row['collision']) == int(row['terminal_state'] == 'collision')
        assert int(row['success']) == int(row['terminal_state'] == 'success')
        counts[row['arm']] += 1; terminals[(row['arm'], row['terminal_state'])] += 1
        key = tuple(row[k] for k in ['map_id', 'route_id', 'shift_family', 'severity', 'seed', 'arm'])
        assert key not in paired
        paired[key] = int(row['collision'])
    assert all(value == 864 for value in counts.values()) and len(counts) == 3
    for key, outcome in paired.items():
        if key[-1] == 's3_u025':
            maps[key[0]].append(outcome - paired[(*key[:-1], 's3_u0')])
    assert len(maps) == 48 and all(len(values) == 18 for values in maps.values())
    differences = [statistics.mean(values) for values in maps.values()]
    mean = statistics.mean(differences); se = statistics.stdev(differences) / math.sqrt(48)
    margin = float(t.ppf(.975, 47)) * se
    expected = report['comparisons'][0]['primary_interval']
    for actual, target in zip([mean-margin, mean, mean+margin], expected['interval']):
        assert math.isclose(actual, target, rel_tol=0, abs_tol=1e-12)
    assert expected['threshold_pass'] == bool(mean <= -.05 and mean+margin < 0)
    assert dict(terminals) == {(r['arm'], r['terminal_state']):r['episodes'] for r in report['terminal_outcomes']}
    sensitivity=json.loads((ROOT/'results/derived/reviewer_revision_2026_09_09/sensitivity.json').read_text())
    for filename, expected_hash in {**sensitivity['inputs'], **sensitivity['source_hashes']}.items():
        assert hashlib.sha256((ROOT/filename).read_bytes()).hexdigest()==expected_hash,filename
    for endpoint in ['collision','any_failure']:
        lookup={tuple(r[k] for k in ['map_id','route_id','shift_family','severity','seed','arm']):
                int(r['collision']) if endpoint=='collision' else 1-int(r['success']) for r in rows}
        groups=defaultdict(list)
        for key,value in lookup.items():
            if key[-1]=='s3_u025':groups[key[0]].append(value-lookup[(*key[:-1],'s3_u0')])
        counts=[sum(v) for _,v in sorted(groups.items())];differences=[v for values in groups.values() for v in values]
        saved=sensitivity['results'][endpoint]
        assert saved['map_sign_flip']==exact_sign_flip(counts)
        assert saved['scenario_label_swap']==exact_sign_flip(differences)
        assert saved['map_bootstrap']==exact_map_bootstrap(counts,18)
    print(f'Compact review package verified: 2,592 rows, 48 maps, RD {100*mean:.6f} pp; 95% CI [{100*(mean-margin):.6f}, {100*(mean+margin):.6f}] pp')
    print('Both reviewer-requested endpoint sensitivities and their input/source hashes verified.')
    print('This verifies compact published data and arithmetic, not raw sensors, posterior traces, or human scientific judgment.')


if __name__ == '__main__':
    main()

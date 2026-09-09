#!/usr/bin/env python3
"""Separate post-review checks; never modifies the frozen primary results."""
import csv
import hashlib
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from rcn.review_sensitivity import exact_map_bootstrap, exact_sign_flip


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    path = ROOT / 'release/human-review/followup_episodes.csv'
    rows = list(csv.DictReader(path.open()))
    assert len(rows) == len({r['run_id'] for r in rows}) == 2592
    manifest_path = ROOT / 'results/derived/limitations_resolution_2026_09_08/prospective_manifest.json'
    manifest = json.loads(manifest_path.read_text())
    outcomes = {}
    arm_counts = defaultdict(Counter)
    for row in rows:
        cell = manifest['cells'][int(row['index'])]
        for key in ['arm', 'map_id', 'route_id', 'shift_family', 'severity', 'seed', 'hazard_sha256']:
            assert str(cell[key]) == row[key]
        assert row['terminal_state'] in {'success', 'collision', 'planner_failure', 'false_arrival', 'timeout'}
        assert int(row['collision']) == (row['terminal_state'] == 'collision')
        assert int(row['success']) == (row['terminal_state'] == 'success')
        key = tuple(row[k] for k in ['map_id', 'route_id', 'shift_family', 'severity', 'seed', 'arm'])
        assert key not in outcomes
        outcomes[key] = {'collision': int(row['collision']), 'any_failure': 1-int(row['success'])}
        arm_counts[row['arm']][row['terminal_state']] += 1
    results = {}
    for endpoint in ['collision', 'any_failure']:
        by_map = defaultdict(list)
        for key, value in outcomes.items():
            if key[-1] == 's3_u025':
                by_map[key[0]].append(value[endpoint] - outcomes[(*key[:-1], 's3_u0')][endpoint])
        assert len(by_map) == 48 and all(len(v) == 18 for v in by_map.values())
        counts = [sum(values) for _, values in sorted(by_map.items())]
        pair_differences = [v for values in by_map.values() for v in values]
        results[endpoint] = {
            'mean_difference': sum(counts)/864,
            'map_count_differences': {k: sum(v) for k, v in sorted(by_map.items())},
            'pair_improvements': sum(v < 0 for v in pair_differences),
            'pair_worsenings': sum(v > 0 for v in pair_differences),
            'map_sign_flip': exact_sign_flip(counts),
            'scenario_label_swap': exact_sign_flip(pair_differences),
            'map_bootstrap': exact_map_bootstrap(counts, 18),
        }
    original = ROOT / 'results/derived/limitations_resolution_2026_09_08/prospective_outcomes.json'
    report = {
        'stage': 'Reviewer-requested post-hoc sensitivity; frozen primary decision unchanged',
        'inputs': {str(p.relative_to(ROOT)): digest(p) for p in [path, manifest_path, original, ROOT/'docs/review/reviewer-revision-plan.md']},
        'source_hashes': {str(p.relative_to(ROOT)):digest(p) for p in [Path(__file__), ROOT/'rcn/review_sensitivity.py']},
        'arm_outcomes': [{'arm': arm, 'episodes': sum(counts.values()),
                          'failures': sum(v for k,v in counts.items() if k != 'success'),
                          'terminal_counts': dict(counts)} for arm, counts in sorted(arm_counts.items())],
        'results': results,
        'map_test_assumption': 'Map-wise arm exchangeability or symmetric null differences; not randomized map treatment allocation',
        'scenario_test_assumption': 'Sharp no-arm-effect null with paired label exchangeability, conditional on generic-arm position; no between-run interference/carryover',
        'bootstrap_assumption': 'Independent maps representative of the targeted generator; exact empirical resampling is not exact nominal population coverage',
        'multiplicity': 'Unadjusted secondary sensitivity p-values; no new confirmatory family, FDR claim, or five-point benefit test',
    }
    out = ROOT/'results/derived/reviewer_revision_2026_09_09'
    out.mkdir(parents=True, exist_ok=True)
    (out/'sensitivity.json').write_text(json.dumps(report, indent=2, sort_keys=True)+'\n')
    for endpoint, result in results.items():
        print(endpoint, json.dumps({k:v for k,v in result.items() if k != 'map_count_differences'}))


if __name__ == '__main__':
    main()

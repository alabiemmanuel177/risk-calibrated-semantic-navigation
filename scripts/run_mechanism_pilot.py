#!/usr/bin/env python3
"""Run the separately scoped, finite development mechanism study from a clean snapshot.

The extension wraps parameter generation and recording, without editing the frozen
controller. Raw schema system IDs remain S3; arm and config hashes live in the journal.
"""
import argparse
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
for package in ['experiment_controller', 'episode_logger', 'semantic_perception']:
    sys.path.insert(0, str(ROOT / 'src' / package))
import yaml
from rcn.supplementary import digest, write_json


def cells():
    return [dict(arm=arm, seed=seed, shift_family=family, severity=severity)
            for family, severity in [('clean', 0), ('novelty', 1)]
            for seed in [1200, 1201]
            for arm in (['s3_u0', 's3_u025'] if seed % 2 == 0 else ['s3_u025', 's3_u0'])]


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--dry-run', action='store_true')
    ap.add_argument('--clock-validation', action='store_true', help='Select the two fresh clean seed-1302 clock-validation cells')
    args = ap.parse_args()
    if args.out.resolve().is_relative_to((ROOT / 'results/raw/confirmatory').resolve()):
        raise SystemExit('Refusing confirmatory output directory')
    study_cells = ([dict(arm=arm, seed=1302, shift_family='clean', severity=0) for arm in ['s3_u0', 's3_u025']] if args.clock_validation else cells())
    if args.dry_run:
        print(json.dumps(study_cells, indent=2))
        return
    from experiment_controller import run_episode as episode
    from episode_logger import writer
    if episode.source_tree_dirty():
        raise SystemExit('Use a clean isolated source snapshot; do not bypass provenance.')
    args.out.mkdir(parents=True, exist_ok=True)
    journal = args.out / 'attempts.jsonl'
    if journal.exists():
        raise SystemExit('Finite study already attempted; no automatic reruns.')
    from rcn.followup_clock import install
    install(episode, args.out / 'clock_parameters.json')
    original_params = episode.write_episode_params

    def audited_params(*positional, **keywords):
        path = original_params(*positional, **keywords)
        spec = yaml.safe_load(path.read_text())
        for name in ['global_costmap', 'local_costmap']:
            spec[name][name]['ros__parameters']['semantic_risk_layer']['plugin'] = \
                'research1_mechanism_audit::AuditLayer'
        path.write_text(yaml.safe_dump(spec, sort_keys=False))
        return path

    episode.write_episode_params = audited_params
    writer.TOPICS_TO_RECORD = list(dict.fromkeys(writer.TOPICS_TO_RECORD + [
        '/clock', '/camera/image', '/camera/shifted_image', '/camera/depth_image', '/camera/camera_info',
        '/global_costmap/global_costmap/audit_before', '/global_costmap/global_costmap/audit_after',
        '/local_costmap/local_costmap/audit_before', '/local_costmap/local_costmap/audit_after',
    ]))
    # Bag roots are dedicated to this experiment; the wrapper never writes old bags.
    os.environ['RCN_BAG_ROOT'] = str(args.out / 'bags')
    completed = []
    for cell in study_cells:
        config = ROOT / f"configs/followup/{cell['arm']}.yaml"
        record = dict(cell, config_sha256=digest(config), source=episode.provenance())
        with journal.open('a') as f:
            f.write(json.dumps(dict(record, event='started')) + '\n')
            f.flush()
            os.fsync(f.fileno())
        try:
            summary = episode.run(episode.EpisodeRequest(
                system=str(config), map_dir=str(ROOT / 'data/development/dev_00'),
                route_id='dev_00_r0', shift_family=cell['shift_family'],
                severity=cell['severity'], seed=cell['seed'],
                out_dir=str(args.out / cell['arm']), record_bag=True, keep_bag_on_success=True))
            record.update(event='finished', summary=summary)
            record['clock_parameters'] = json.loads((args.out / 'clock_parameters.json').read_text())
        except BaseException as exc:
            record.update(event='failed', error=f'{type(exc).__name__}: {exc}')
        with journal.open('a') as f:
            f.write(json.dumps(record) + '\n')
        completed.append(record)
        write_json(args.out / 'pilot.json', {'status': 'development_only', 'attempts': completed})
        if record['event'] != 'finished' or record['summary']['terminal_state'] == 'invalid':
            raise SystemExit('Stopped on infrastructure failure; attempt retained.')


if __name__ == '__main__':
    main()

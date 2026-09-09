#!/usr/bin/env python3
"""Measure semantic fusion and behavior in the separate development mechanism bags."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import numpy as np
import pandas as pd
from rcn.supplementary import digest, write_json


def stamp_ns(msg):
    return msg.header.stamp.sec * 1_000_000_000 + msg.header.stamp.nanosec


def fusion_delta(before, after):
    if (before.metadata.size_x, before.metadata.size_y, before.metadata.resolution,
        before.metadata.origin, before.header.frame_id) != (
        after.metadata.size_x, after.metadata.size_y, after.metadata.resolution,
        after.metadata.origin, after.header.frame_id):
        raise ValueError('Pre/post fusion geometry mismatch')
    pre = np.asarray(before.data, dtype=np.int16)
    post = np.asarray(after.data, dtype=np.int16)
    if np.any(post < pre) or np.any(post[pre >= 253] != pre[pre >= 253]):
        raise ValueError('Fusion lowered cost or changed reserved hard-safety values')
    return post - pre


def path_indices(plan, grid):
    """Raster-sample each path segment; do not count repeated samples as extra cells."""
    if plan.header.frame_id != grid.header.frame_id:
        return np.array([], dtype=int)
    xy = np.array([[p.pose.position.x, p.pose.position.y] for p in plan.poses])
    if len(xy) < 2:
        return np.array([], dtype=int)
    meta = grid.metadata
    points = []
    for a, b in zip(xy[:-1], xy[1:]):
        steps = max(2, int(np.ceil(np.linalg.norm(b-a) / (meta.resolution/2))) + 1)
        points.extend(np.linspace(a, b, steps))
    points = np.asarray(points)
    x = np.floor((points[:, 0]-meta.origin.position.x)/meta.resolution).astype(int)
    y = np.floor((points[:, 1]-meta.origin.position.y)/meta.resolution).astype(int)
    valid = (x >= 0) & (y >= 0) & (x < meta.size_x) & (y < meta.size_y)
    return np.unique(y[valid]*meta.size_x+x[valid])


def analyze_bag(path):
    import rosbag2_py
    from rclpy.serialization import deserialize_message
    from rosidl_runtime_py.utilities import get_message
    reader = rosbag2_py.SequentialReader()
    reader.open(rosbag2_py.StorageOptions(uri=str(path), storage_id='mcap'),
                rosbag2_py.ConverterOptions('', ''))
    types = {t.name: t.type for t in reader.get_all_topics_and_types()}
    audit = {name for name in types if name.endswith(('/audit_before', '/audit_after'))}
    topics = audit | {'/plan', '/cmd_vel', '/odom', '/semantic/uncertainty'}
    reader.set_filter(rosbag2_py.StorageFilter(topics=sorted(topics & set(types))))
    classes = {t: get_message(types[t]) for t in topics if t in types}
    pending = {}
    plan = None
    plan_received_ns = None
    speeds, commanded = [], []
    stats = {'map': {'frames': 0, 'cells': 0, 'raised_cells': 0, 'delta_sum': 0,
                     'plan_cells': 0, 'raised_plan_cells': 0, 'header_clock_mismatch_frames': 0},
             'odom': {'frames': 0, 'cells': 0, 'raised_cells': 0, 'delta_sum': 0,
                      'plan_cells': 0, 'raised_plan_cells': 0, 'header_clock_mismatch_frames': 0}}
    penalty_sum = pixel_count = plans = 0
    observed_topics = set()
    while reader.has_next():
        topic, data, received_ns = reader.read_next()
        msg = deserialize_message(data, classes[topic])
        observed_topics.add(topic)
        if topic == '/plan':
            plan = msg
            plan_received_ns = received_ns
            plans += 1
        elif topic == '/cmd_vel':
            commanded.append(float(np.hypot(msg.linear.x, msg.linear.y)))
        elif topic == '/odom':
            speeds.append(float(np.hypot(msg.twist.twist.linear.x, msg.twist.twist.linear.y)))
        elif topic == '/semantic/uncertainty':
            dtype = '>f4' if msg.is_bigendian else '<f4'
            values = np.frombuffer(msg.data, dtype=dtype).reshape(msg.height, msg.step//4)[:, :msg.width]
            penalty_sum += float((.25 * np.clip(values/.008082988671958447, 0, 1)).sum())
            pixel_count += values.size
        elif topic in audit:
            stage = 'before' if topic.endswith('before') else 'after'
            key = (topic.rsplit('/', 1)[0], stamp_ns(msg))
            pair = pending.setdefault(key, {})
            pair[stage] = msg
            if len(pair) == 2:
                delta = fusion_delta(pair['before'], pair['after'])
                group = stats[msg.header.frame_id]
                group['frames'] += 1
                group['cells'] += len(delta)
                group['raised_cells'] += int((delta > 0).sum())
                group['delta_sum'] += int(delta.sum())
                # Current/recent plan exposure, not proof that this update caused a replan.
                if plan is not None and abs(stamp_ns(msg)-stamp_ns(plan)) > 60_000_000_000:
                    group['header_clock_mismatch_frames'] += 1
                # The costmap child node uses wall-clock headers while plans carry
                # simulator time. Align by the bag's common receipt clock, explicitly
                # accepting transport latency; never subtract unlike header clocks.
                if plan is not None and 0 <= received_ns-plan_received_ns <= 1_000_000_000:
                    indices = path_indices(plan, msg)
                    group['plan_cells'] += len(indices)
                    group['raised_plan_cells'] += int((delta[indices] > 0).sum())
                del pending[key]
            if len(pending) > 100:
                pending.pop(next(iter(pending)))
    return {'status': 'measured' if all(v['frames'] for v in stats.values()) else 'missing_audit_measurements',
            'metadata_sha256': digest(path / 'metadata.yaml'), 'fusion': stats,
            'observed_audit_topics': sorted(observed_topics & audit),
            'speed_scope': 'full recorded bag window, including pre-goal and teardown',
            'plan_alignment': 'latest received plan within 1 s on common bag receipt clock; transport-latency approximation',
            'odom_speed_mean_m_s': float(np.mean(speeds)) if speeds else None,
            'commanded_speed_mean_m_s': float(np.mean(commanded)) if commanded else None,
            'plan_messages': plans,
            'counterfactual_u025_mean_pixel_penalty_before_hazard_clipping': penalty_sum/pixel_count if pixel_count else None,
            'pixel_count': pixel_count}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--pilot', type=Path, default=ROOT/'results/raw/mechanism_2026_09_08')
    ap.add_argument('--out', type=Path, default=ROOT/'results/derived/supplementary_2026_09_08/mechanism.json')
    args = ap.parse_args()
    pilot = json.loads((args.pilot/'pilot.json').read_text())
    report = {'scope': 'post-hoc development feasibility only; not confirmatory safety evidence',
              'pilot_sha256': digest(args.pilot/'pilot.json'), 'attempts': []}
    rows = []
    for attempt in pilot['attempts']:
        record = dict(attempt)
        summary = attempt.get('summary')
        if summary:
            bag = args.pilot/'bags'/summary['run_id']
            try:
                record['measurements'] = analyze_bag(bag)
            except Exception as exc:
                record['measurements'] = {'status': 'failed', 'reason': str(exc)}
            rows.append({k: attempt[k] for k in ['arm', 'seed', 'shift_family', 'severity']} | summary)
        report['attempts'].append(record)
    report['completed_episodes'] = len(rows)
    report['planned_episodes'] = 8
    if rows:
        df = pd.DataFrame(rows)
        keys = ['seed', 'shift_family', 'severity']
        pairs = df[df.arm == 's3_u025'].merge(df[df.arm == 's3_u0'], on=keys, suffixes=('_u025', '_u0'))
        result = []
        for _, row in pairs.iterrows():
            item = {k: row[k] for k in keys}
            for metric in ['path_length_m', 'duration_s', 'spl', 'minimum_clearance_m', 'collision', 'success']:
                item[f'{metric}_u025_minus_u0'] = float(row[f'{metric}_u025'])-float(row[f'{metric}_u0'])
            result.append(item)
        report['paired_behavior'] = result
    write_json(args.out, report)
    print(f'Wrote {args.out}; completed {len(rows)}/8')


if __name__ == '__main__':
    main()

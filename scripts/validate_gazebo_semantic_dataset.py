#!/usr/bin/env python3
"""Validate paired Gazebo semantic data and write minimal reproducibility evidence."""
from __future__ import annotations

import hashlib
import json
import pathlib
import subprocess
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from rcn.map_freeze import map_hash  # noqa: E402

DATA = ROOT / "data" / "semantic_gazebo"
OUT = ROOT / "results" / "derived" / "semantic_gazebo_dataset.json"
EXPECTED = {
    "development": {"count": 60, "maps": {f"dev_{i:02d}" for i in range(1, 6)}},
    "validation": {"count": 30, "maps": {f"val_{i:02d}" for i in range(3)}},
}


def sha256(path: pathlib.Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    report = {"dataset": "paired_gazebo_rgb_depth_semantic", "splits": {}}
    all_seeds, all_scene_ids, commits = set(), set(), set()
    expected_provenance_hashes = {
        "capture_script_sha256": sha256(ROOT / "scripts/capture_gazebo_semantic.py"),
        "scene_generator_sha256": sha256(ROOT / "rcn/semantic_scenes.py"),
        "robot_sensor_sha256": sha256(
            ROOT / "src/robot_description/urdf/rcn_waffle.sdf.xacro"
        ),
        "bridge_config_sha256": sha256(ROOT / "src/simulation_worlds/config/bridge.yaml"),
    }
    for split, expected in EXPECTED.items():
        split_dir = DATA / split
        manifest_path = split_dir / "manifest.json"
        manifest = json.loads(manifest_path.read_text())
        if manifest["split"] != split or manifest["scene_count"] != expected["count"]:
            raise SystemExit(f"{split}: manifest identity/count mismatch")
        if manifest.get("protected_test_read") is not False:
            raise SystemExit(f"{split}: protected-test attestation missing")
        records = manifest["records"]
        if {record["map_id"] for record in records} != expected["maps"]:
            raise SystemExit(f"{split}: unexpected map coverage")
        native = sorted((split_dir / "native").glob("*.npz"))
        if len(native) != expected["count"]:
            raise SystemExit(f"{split}: expected {expected['count']} native captures, found {len(native)}")
        class_counts = np.zeros(6, dtype=np.int64)
        finite_depth = 0
        depth_pixels = 0
        max_sync = 0
        per_scene_all_classes = 0
        for record in records:
            if "/data/test/" in record["world_path"]:
                raise SystemExit(f"{record['scene_id']}: protected test path leaked")
            world = pathlib.Path(record["world_path"])
            if not world.is_absolute():
                world = ROOT / world
            if sha256(world) != record["world_sha256"]:
                raise SystemExit(f"{record['scene_id']}: world hash mismatch")
            map_dir = ROOT / "data" / split / record["map_id"]
            base_world = ROOT / "src/simulation_worlds/worlds" / f"{record['map_id']}.sdf"
            if map_hash(map_dir) != record["map_hash"]:
                raise SystemExit(f"{record['scene_id']}: frozen map hash mismatch")
            if sha256(base_world) != record["base_world_sha256"]:
                raise SystemExit(f"{record['scene_id']}: frozen base-world hash mismatch")
            path = split_dir / "native" / f"{record['scene_id']}.npz"
            with np.load(path, allow_pickle=False) as data:
                rgb, depth, labels = data["rgb"], data["depth"], data["labels"]
                metadata = json.loads(str(data["metadata"]))
            if rgb.shape != (480, 640, 3) or depth.shape != (480, 640) or labels.shape != (480, 640):
                raise SystemExit(f"{record['scene_id']}: native shape mismatch")
            if rgb.dtype != np.uint8 or labels.dtype != np.uint8 or depth.dtype != np.float32:
                raise SystemExit(f"{record['scene_id']}: native dtype mismatch")
            unique = set(int(value) for value in np.unique(labels))
            if not unique <= set(range(6)):
                raise SystemExit(f"{record['scene_id']}: invalid labels {sorted(unique)}")
            per_scene_all_classes += unique == set(range(6))
            class_counts += np.bincount(labels.reshape(-1), minlength=6)
            finite_depth += int(np.isfinite(depth).sum())
            depth_pixels += depth.size
            max_sync = max(max_sync, int(metadata["sync_delta_ns"]))
            if metadata["world_sha256"] != record["world_sha256"]:
                raise SystemExit(f"{record['scene_id']}: capture/world mismatch")
            provenance = metadata.get("capture_provenance")
            if not provenance:
                raise SystemExit(f"{record['scene_id']}: missing committed capture provenance")
            for key, expected_hash in expected_provenance_hashes.items():
                if provenance.get(key) != expected_hash:
                    raise SystemExit(f"{record['scene_id']}: provenance hash mismatch for {key}")
            commits.add(provenance["commit_sha"])
            if record["scene_id"] in all_scene_ids or record["scene_seed"] in all_seeds:
                raise SystemExit("scene ID or seed crossed split boundary")
            all_scene_ids.add(record["scene_id"])
            all_seeds.add(record["scene_seed"])
        aggregate = split_dir / "dataset.npz"
        with np.load(aggregate, allow_pickle=False) as data:
            shape = list(data["images"].shape)
            if shape != [expected["count"], 120, 160, 3]:
                raise SystemExit(f"{split}: aggregate shape mismatch {shape}")
        report["splits"][split] = {
            "scenes": expected["count"],
            "maps": sorted(expected["maps"]),
            "seed_range": [min(r["scene_seed"] for r in records), max(r["scene_seed"] for r in records)],
            "native_resolution": [480, 640],
            "training_resolution": [120, 160],
            "all_six_classes_per_scene": per_scene_all_classes,
            "class_fraction": (class_counts / class_counts.sum()).tolist(),
            "finite_depth_fraction": finite_depth / depth_pixels,
            "max_sync_delta_ns": max_sync,
            "manifest_sha256": sha256(manifest_path),
            "aggregate_sha256": sha256(aggregate),
        }
    if len(commits) != 1:
        raise SystemExit(f"captures span multiple commits: {sorted(commits)}")
    report["capture_commit_sha"] = next(iter(commits))
    subprocess.run(
        ["git", "cat-file", "-e", f"{report['capture_commit_sha']}^{{commit}}"],
        cwd=ROOT, check=True,
    )
    report["protected_test_read"] = False
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

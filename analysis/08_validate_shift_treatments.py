#!/usr/bin/env python3
"""Validate and summarize the frozen validation-only shift-treatment campaign."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import pathlib
import statistics
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict


WORLD_FAMILIES = {"clean", "lighting", "texture", "camera", "novelty", "dynamic", "layout"}
REALIZED_KEYS = {
    "clean": {"world_sha256"},
    "lighting": {"rgb_tint", "glare_poses_xy", "world_sha256"},
    "texture": {"palette_rgb", "world_sha256"},
    "camera": {"world_sha256"},
    "novelty": {"object_poses_xy", "world_sha256"},
    "dynamic": {"actor_origins_xy", "world_sha256"},
    "layout": {"obstacle_poses_xy", "obstacle_width_m", "world_sha256"},
}


def _physical_world(path: pathlib.Path) -> str:
    """Canonical world with evaluation-only label plugins removed."""
    tree = ET.parse(path)
    for model in tree.getroot().findall(".//model"):
        for plugin in list(model.findall("plugin")):
            if plugin.get("filename") == "gz-sim-label-system":
                model.remove(plugin)
    return ET.canonicalize(
        xml_data=ET.tostring(tree.getroot(), encoding="unicode"), strip_text=True,
    )


def _read_rows(results: pathlib.Path, manifest_hash: str) -> list[dict]:
    rows = []
    for path in sorted(results.rglob("*.csv")):
        with path.open() as handle:
            for row in csv.DictReader(handle):
                if row.get("manifest_hash") == manifest_hash:
                    rows.append(row)
    return rows


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--results", default="results/raw")
    parser.add_argument("--logs", default="results/logs")
    parser.add_argument("--out", default="results/derived/shift_validation.json")
    args = parser.parse_args()

    manifest_path = pathlib.Path(args.manifest)
    manifest_hash = hashlib.sha256(manifest_path.read_bytes()).hexdigest()
    manifest = list(csv.DictReader(manifest_path.open()))
    rows = _read_rows(pathlib.Path(args.results), manifest_hash)
    by_key = {
        tuple(row[key] for key in ("system_id", "map_id", "route_id", "shift_family", "severity", "seed")): row
        for row in rows
    }
    problems = []
    if len(rows) != len(manifest) or len(by_key) != len(manifest):
        problems.append(f"expected {len(manifest)} unique rows, found {len(rows)} rows/{len(by_key)} keys")

    log_root = pathlib.Path(args.logs)
    for expected in manifest:
        key = tuple(expected[field] for field in (
            "system_id", "map_id", "route_id", "shift_family", "severity", "seed"
        ))
        row = by_key.get(key)
        if row is None:
            problems.append(f"missing {key}")
            continue
        declared = json.loads(expected["shift_params_json"])
        realised = json.loads(row["shift_params_json"])
        for name, value in declared.items():
            if realised.get(name) != value:
                problems.append(f"{row['run_id']}: declared {name}={value!r}, realised {realised.get(name)!r}")
        family = row["shift_family"]
        missing = REALIZED_KEYS.get(family, set()) - set(realised)
        if missing:
            problems.append(f"{row['run_id']}: missing realised keys {sorted(missing)}")
        run_logs = log_root / row["run_id"]
        world = run_logs / "shifted_world.sdf"
        if family in WORLD_FAMILIES:
            if not world.exists():
                problems.append(f"{row['run_id']}: generated world missing")
            elif hashlib.sha256(world.read_bytes()).hexdigest() != realised.get("world_sha256"):
                problems.append(f"{row['run_id']}: generated world hash mismatch")
        if family in {"clean", "camera"} and world.exists():
            base = pathlib.Path("src/simulation_worlds/worlds") / f"{row['map_id']}.sdf"
            if not base.exists() or _physical_world(world) != _physical_world(base):
                problems.append(
                    f"{row['run_id']}: {family} changed the physical base world"
                )
        camera_log = run_logs / "camera_shift.log"
        if (family == "camera") != camera_log.exists():
            problems.append(f"{row['run_id']}: camera-process isolation mismatch")
        if family == "dynamic" and world.exists():
            actor_count = world.read_text(errors="replace").count("<actor name=")
            if actor_count != int(realised["actor_count"]):
                problems.append(f"{row['run_id']}: expected {realised['actor_count']} actors, found {actor_count}")

    groups = defaultdict(list)
    for row in rows:
        groups[(row["shift_family"], int(row["severity"]))].append(row)
    summary = []
    for (family, severity), group in sorted(groups.items()):
        terminals = Counter(row["terminal_state"] for row in group)
        summary.append({
            "shift_family": family,
            "severity": severity,
            "n": len(group),
            "success": terminals["success"],
            "false_arrival": terminals["false_arrival"],
            "collision": sum(row["collision"] == "True" for row in group),
            "invalid": terminals["invalid"],
            "median_duration_s": round(statistics.median(float(row["duration_s"]) for row in group), 3),
            "median_spl": round(statistics.median(float(row["spl"]) for row in group), 4),
        })

    report = {
        "campaign": manifest_path.stem,
        "manifest_hash": manifest_hash,
        "episode_commit_sha": sorted({row["commit_sha"] for row in rows}),
        "episodes": len(rows),
        "maps": sorted({row["map_id"] for row in rows}),
        "systems": sorted({row["system_id"] for row in rows}),
        "terminal_states": dict(sorted(Counter(row["terminal_state"] for row in rows).items())),
        "collisions": sum(row["collision"] == "True" for row in rows),
        "invalid": sum(row["terminal_state"] == "invalid" for row in rows),
        "treatment_integrity_passed": not problems,
        "problems": problems,
        "by_condition": summary,
    }
    out = pathlib.Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))
    return 0 if not problems else 1


if __name__ == "__main__":
    raise SystemExit(main())

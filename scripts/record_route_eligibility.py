#!/usr/bin/env python3
"""Record one clean-S0 eligibility attempt per route and freeze qualifying maps."""
from __future__ import annotations

import argparse
import csv
import datetime
import json
import pathlib
import subprocess
import sys

import yaml

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from rcn.map_freeze import update_freeze_fields  # noqa: E402


def as_bool(value: str) -> bool:
    if value == "True":
        return True
    if value == "False":
        return False
    raise ValueError(f"invalid boolean {value!r}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--development", type=pathlib.Path, required=True)
    parser.add_argument("--test", type=pathlib.Path, required=True)
    parser.add_argument(
        "--out", type=pathlib.Path,
        default=ROOT / "results" / "derived" / "route_eligibility.json",
    )
    args = parser.parse_args()
    head = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=ROOT, check=True,
        capture_output=True, text=True,
    ).stdout.strip()
    expected = {
        **{f"dev_{i:02d}": "development" for i in range(1, 6)},
        **{f"test_{i:02d}": "test" for i in range(3)},
    }
    rows: dict[str, dict] = {}
    for split, directory in (("development", args.development), ("test", args.test)):
        for path in sorted(directory.glob("*.csv")):
            with path.open(newline="") as handle:
                records = list(csv.DictReader(handle))
            if len(records) != 1:
                raise SystemExit(f"{path}: expected exactly one result row")
            row = records[0]
            route_id = row["route_id"]
            map_id = row["map_id"]
            if expected.get(map_id) != split:
                raise SystemExit(f"{path}: unexpected map/split {map_id}/{split}")
            if route_id in rows:
                raise SystemExit(f"duplicate eligibility attempt for {route_id}")
            if not (
                row["commit_sha"] == head
                and row["system_id"] == "S0"
                and row["shift_family"] == "clean"
                and row["severity"] == "0"
                and row["seed"] == "0"
            ):
                raise SystemExit(f"{path}: eligibility provenance/condition mismatch")
            rows[route_id] = row

    expected_routes = {
        f"{map_id}_r{route_num}"
        for map_id in expected
        for route_num in range(6)
    }
    if set(rows) != expected_routes:
        missing = sorted(expected_routes - set(rows))
        extra = sorted(set(rows) - expected_routes)
        raise SystemExit(f"eligibility coverage mismatch; missing={missing}, extra={extra}")

    evidence = []
    frozen_maps = []
    for map_id, split in expected.items():
        route_path = ROOT / "configs" / "routes" / f"{map_id}.yaml"
        spec = yaml.safe_load(route_path.read_text())
        for route in spec["routes"]:
            row = rows[route["route_id"]]
            success = as_bool(row["success"])
            collision = as_bool(row["collision"])
            eligible = success and not collision and row["terminal_state"] == "success"
            route["s0_clean_verified"] = eligible
            route["s0_clean_run_id"] = row["run_id"]
            route["s0_clean_commit_sha"] = row["commit_sha"]
            route["s0_clean_terminal_state"] = row["terminal_state"]
            evidence.append({
                "split": split,
                "map_id": map_id,
                "route_id": route["route_id"],
                "run_id": row["run_id"],
                "commit_sha": row["commit_sha"],
                "terminal_state": row["terminal_state"],
                "success": success,
                "collision": collision,
                "eligible": eligible,
            })
        spec["frozen"] = False
        route_path.write_text(yaml.safe_dump(spec, sort_keys=False))
        if all(route["s0_clean_verified"] for route in spec["routes"]):
            map_dir = ROOT / "data" / split / map_id
            update_freeze_fields(route_path, map_dir, freeze=True)
            frozen_maps.append(map_id)

    output = {
        "recorded_at_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "source_commit_sha": head,
        "procedure": "docs/test-route-eligibility.md",
        "attempt_count": len(evidence),
        "eligible_count": sum(item["eligible"] for item in evidence),
        "collision_count": sum(item["collision"] for item in evidence),
        "frozen_maps": frozen_maps,
        "attempts": sorted(evidence, key=lambda item: item["route_id"]),
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(output, indent=2) + "\n")
    print(json.dumps({key: output[key] for key in (
        "source_commit_sha", "attempt_count", "eligible_count",
        "collision_count", "frozen_maps",
    )}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

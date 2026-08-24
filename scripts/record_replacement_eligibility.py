#!/usr/bin/env python3
"""Record protocol-v1.1 replacement attempts and freeze qualifying route sets."""
from __future__ import annotations

import csv
import datetime
import json
import pathlib
import subprocess
import sys

import yaml

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from rcn.map_freeze import active_routes, update_freeze_fields  # noqa: E402

RAW = ROOT / "results" / "raw" / "replacement_eligibility_v1_1"
AMENDMENT = ROOT / "configs" / "routes" / "replacements_v1_1.yaml"
EVIDENCE = ROOT / "results" / "derived" / "replacement_eligibility_v1_1.json"
SETS = ROOT / "results" / "derived" / "route_analysis_sets_v1_1.json"


def parse_bool(value: str) -> bool:
    if value not in {"True", "False"}:
        raise ValueError(f"invalid boolean {value!r}")
    return value == "True"


def main() -> int:
    head = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=ROOT, check=True,
        capture_output=True, text=True,
    ).stdout.strip()
    amendment = yaml.safe_load(AMENDMENT.read_text())
    expected = {entry["replacement_route_id"]: entry for entry in amendment["replacements"]}
    rows = {}
    for path in sorted(RAW.glob("*.csv")):
        with path.open(newline="") as handle:
            records = list(csv.DictReader(handle))
        if len(records) != 1:
            raise SystemExit(f"{path}: expected one result row")
        row = records[0]
        route_id = row["route_id"]
        if route_id not in expected or route_id in rows:
            raise SystemExit(f"{path}: unexpected or duplicate route {route_id}")
        if not (
            row["commit_sha"] == head
            and row["system_id"] == "S0"
            and row["shift_family"] == "clean"
            and row["severity"] == "0"
            and row["seed"] == "0"
        ):
            raise SystemExit(f"{path}: replacement provenance/condition mismatch")
        rows[route_id] = row
    if set(rows) != set(expected):
        raise SystemExit(f"replacement coverage mismatch: {sorted(set(expected) - set(rows))}")

    original_evidence = json.loads(
        (ROOT / "results" / "derived" / "route_eligibility.json").read_text()
    )
    original_failures = {
        item["route_id"]: item for item in original_evidence["attempts"]
        if not item["eligible"]
    }
    if set(original_failures) != {entry["failed_route_id"] for entry in expected.values()}:
        raise SystemExit("original failure evidence changed")

    attempts = []
    for route_id, entry in expected.items():
        row = rows[route_id]
        success = parse_bool(row["success"])
        collision = parse_bool(row["collision"])
        eligible = success and not collision and row["terminal_state"] == "success"
        route_path = ROOT / "configs" / "routes" / f"{entry['map_id']}.yaml"
        spec = yaml.safe_load(route_path.read_text())
        original = next(r for r in spec["routes"] if r["route_id"] == entry["failed_route_id"])
        if original.get("s0_clean_verified") or original.get("s0_clean_terminal_state") != "false_arrival":
            raise SystemExit(f"{entry['failed_route_id']}: original failure was modified")
        replacement = next(
            r for r in spec["replacement_routes"] if r["route_id"] == route_id
        )
        replacement["s0_clean_verified"] = eligible
        replacement["s0_clean_run_id"] = row["run_id"]
        replacement["s0_clean_commit_sha"] = row["commit_sha"]
        replacement["s0_clean_terminal_state"] = row["terminal_state"]
        route_path.write_text(yaml.safe_dump(spec, sort_keys=False))
        split = entry["split"]
        if eligible:
            update_freeze_fields(route_path, ROOT / "data" / split / entry["map_id"], freeze=True)
        attempts.append({
            "split": split,
            "map_id": entry["map_id"],
            "failed_route_id": entry["failed_route_id"],
            "replacement_route_id": route_id,
            "replacement_seed": entry["replacement_seed"],
            "candidate_route_sha256": entry["candidate_route_sha256"],
            "run_id": row["run_id"],
            "commit_sha": row["commit_sha"],
            "terminal_state": row["terminal_state"],
            "success": success,
            "collision": collision,
            "eligible": eligible,
        })

    record = {
        "protocol_version": "1.1",
        "recorded_at_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "source_commit_sha": head,
        "attempt_count": len(attempts),
        "eligible_count": sum(item["eligible"] for item in attempts),
        "collision_count": sum(item["collision"] for item in attempts),
        "stopping_rule_exhausted": True,
        "original_failures_preserved": sorted(original_failures),
        "attempts": sorted(attempts, key=lambda item: item["replacement_route_id"]),
    }
    EVIDENCE.write_text(json.dumps(record, indent=2) + "\n")

    balanced = {"development": [], "test": []}
    original_only = {"development": [], "test": []}
    for split, map_ids in (
        ("development", [f"dev_{i:02d}" for i in range(1, 6)]),
        ("test", [f"test_{i:02d}" for i in range(3)]),
    ):
        for map_id in map_ids:
            spec = yaml.safe_load(
                (ROOT / "configs" / "routes" / f"{map_id}.yaml").read_text()
            )
            balanced[split].extend(
                route["route_id"] for route in active_routes(
                    (spec.get("routes") or []) + (spec.get("replacement_routes") or [])
                ) if route.get("s0_clean_verified")
            )
            original_only[split].extend(
                route["route_id"] for route in spec["routes"]
                if route.get("s0_clean_verified")
            )
    sets = {
        "protocol_version": "1.1",
        "balanced_replacement_set": balanced,
        "originally_eligible_sensitivity_set": original_only,
        "counts": {
            "balanced_development": len(balanced["development"]),
            "balanced_test": len(balanced["test"]),
            "original_only_development": len(original_only["development"]),
            "original_only_test": len(original_only["test"]),
        },
    }
    SETS.write_text(json.dumps(sets, indent=2) + "\n")
    print(json.dumps({
        "source_commit_sha": head,
        "eligible_replacements": record["eligible_count"],
        **sets["counts"],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

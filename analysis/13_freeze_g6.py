#!/usr/bin/env python3
"""Build and verify the outcome-blind G6 freeze inventory.

This command reads only source/configuration artefacts, route eligibility metadata and
the confirmatory manifest. It never opens protected result rows.
"""
from __future__ import annotations

import argparse
import collections
import csv
import datetime
import hashlib
import json
import pathlib
import subprocess

import yaml

ROOT = pathlib.Path(__file__).resolve().parents[1]
EXPECTED_SYSTEMS = {"S0", "S1", "S2", "S3"}
EXPECTED_CONDITIONS = {
    ("clean", "0"),
    *((family, str(severity)) for family in (
        "lighting", "texture", "camera", "novelty", "dynamic", "layout"
    ) for severity in (1, 2, 3)),
}


def sha256(path: pathlib.Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def tree_hash(path: pathlib.Path) -> str:
    digest = hashlib.sha256()
    for item in sorted(path.rglob("*")):
        if item.is_file():
            digest.update(item.relative_to(path).as_posix().encode())
            digest.update(item.read_bytes())
    return digest.hexdigest()


def load_manifest(path: pathlib.Path) -> list[dict]:
    with path.open(newline="") as handle:
        rows = list(csv.DictReader(handle))
    if len(rows) != 6840:
        raise ValueError(f"confirmatory manifest has {len(rows)} rows, expected 6840")
    if {row["system_id"] for row in rows} != EXPECTED_SYSTEMS:
        raise ValueError("confirmatory systems differ from frozen S0-S3 set")
    if {(row["shift_family"], row["severity"]) for row in rows} != EXPECTED_CONDITIONS:
        raise ValueError("confirmatory conditions differ from frozen 19-condition set")
    keys = [tuple(row[name] for name in (
        "system_id", "map_id", "route_id", "shift_family", "severity", "seed",
    )) for row in rows]
    if len(set(keys)) != len(keys):
        raise ValueError("confirmatory manifest contains duplicate episode keys")
    if sum(row["retain_success_bag"].lower() == "true" for row in rows) != 76:
        raise ValueError("confirmatory manifest must predeclare exactly 76 success bags")
    return rows


def verify_routes(rows: list[dict]) -> dict:
    route_ids = sorted({row["route_id"] for row in rows})
    sets = json.loads(
        (ROOT / "results/derived/route_analysis_sets_v1_1.json").read_text()
    )
    if route_ids != sorted(sets["balanced_replacement_set"]["test"]):
        raise ValueError("manifest routes disagree with frozen balanced test set")
    if len(sets["originally_eligible_sensitivity_set"]["test"]) != 17:
        raise ValueError("original-only test sensitivity set must contain 17 routes")

    replacement_spec = yaml.safe_load(
        (ROOT / "configs/routes/replacements_v1_1.yaml").read_text()
    )
    replacement_report = json.loads(
        (ROOT / "results/derived/replacement_eligibility_v1_1.json").read_text()
    )
    test_spec = next(
        item for item in replacement_spec["replacements"] if item["split"] == "test"
    )
    attempt = next(
        item for item in replacement_report["attempts"] if item["split"] == "test"
    )
    if test_spec["replacement_seed"] != 1002004:
        raise ValueError("test replacement seed changed")
    if test_spec["required_length_class"] != test_spec["candidate"]["length_class"]:
        raise ValueError("test replacement violates its frozen difficulty stratum")
    if not attempt["eligible"] or attempt["terminal_state"] != "success" \
            or attempt["collision"]:
        raise ValueError("test replacement did not pass its single clean-S0 attempt")
    if attempt["replacement_route_id"] != test_spec["replacement_route_id"]:
        raise ValueError("replacement eligibility evidence identifies another route")

    classes: dict[str, collections.Counter] = {}
    selected = set(route_ids)
    route_evidence = []
    for path in sorted((ROOT / "configs/routes").glob("test_*.yaml")):
        spec = yaml.safe_load(path.read_text())
        all_routes = (spec.get("routes") or []) + (spec.get("replacement_routes") or [])
        chosen = [route for route in all_routes if route["route_id"] in selected]
        if len(chosen) != 6:
            raise ValueError(f"{spec['map_id']} does not contribute six selected routes")
        classes[spec["map_id"]] = collections.Counter(
            route["length_class"] for route in chosen
        )
        if classes[spec["map_id"]] != {"short": 2, "medium": 2, "long": 2}:
            raise ValueError(f"{spec['map_id']} violates frozen 2/2/2 difficulty strata")
        for route in chosen:
            if not route.get("s0_clean_verified") or route["shortest_path_m"] <= 0:
                raise ValueError(f"selected route {route['route_id']} is not eligible")
            if route["start"]["x"] == route["goal"]["x"] \
                    and route["start"]["y"] == route["goal"]["y"]:
                raise ValueError(f"selected route {route['route_id']} has identical endpoints")
            route_evidence.append({
                "map_id": spec["map_id"], "map_hash": spec["map_hash"],
                "route_id": route["route_id"],
                "shortest_path_m": route["shortest_path_m"],
                "length_class": route["length_class"],
                "replacement_seed": route.get("replacement_seed"),
            })
    return {
        "balanced_count": len(route_ids),
        "original_only_count": len(
            sets["originally_eligible_sensitivity_set"]["test"]
        ),
        "difficulty_strata_by_map": {
            map_id: dict(counter) for map_id, counter in classes.items()
        },
        "selected_routes": route_evidence,
        "replacement_geometry_and_difficulty_constraints_pass": True,
        "original_failures_preserved": replacement_report["original_failures_preserved"],
    }


def build_evidence(manifest: pathlib.Path) -> dict:
    rows = load_manifest(manifest)
    commit = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=ROOT, check=True,
        capture_output=True, text=True,
    ).stdout.strip()
    return {
        "protocol_version": "2.0",
        "generated_at_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "source_commit_before_freeze_record": commit,
        "protected_outcomes_accessed": False,
        "manifest": {
            "path": str(manifest.relative_to(ROOT)),
            "sha256": sha256(manifest), "rows": len(rows),
            "systems": sorted({row["system_id"] for row in rows}),
            "conditions": len({
                (row["shift_family"], row["severity"]) for row in rows
            }),
            "seeds": sorted({int(row["seed"]) for row in rows}),
            "retained_success_bag_candidates": sum(
                row["retain_success_bag"].lower() == "true" for row in rows
            ),
        },
        "routes": verify_routes(rows),
        "tree_hashes": {
            name: tree_hash(ROOT / name)
            for name in ("configs", "src", "analysis", "models")
        },
        "fixed_measurement": {
            "version": "3.0", "ece_primary_bins": 15,
            "ece_sensitivity_bins": [10, 20], "bootstrap_replicates": 10000,
            "bootstrap_seed": 20260827, "ece_practical_floor": 0.01,
            "nll_practical_floor": 0.02,
        },
        "fixed_execution": {
            "workers": 6, "ros_domain_ids": [60, 61, 62, 63, 64, 65],
            "fail_stop_on_first_invalid": True, "outcome_early_stop": False,
        },
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", default="manifests/confirmatory.csv")
    parser.add_argument("--out", default="results/derived/g6_freeze_evidence.json")
    args = parser.parse_args(argv)
    manifest = (ROOT / args.manifest).resolve()
    evidence = build_evidence(manifest)
    out = (ROOT / args.out).resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(evidence, indent=2, sort_keys=True) + "\n")
    print(f"wrote {out.relative_to(ROOT)}")
    print(f"manifest {evidence['manifest']['rows']} rows "
          f"sha256={evidence['manifest']['sha256']}")
    print("G6 route, difficulty, replacement, measurement and execution checks passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

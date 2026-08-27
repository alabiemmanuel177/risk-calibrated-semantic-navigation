#!/usr/bin/env python3
"""Generate an immutable experiment manifest.

The manifest is the single source of truth for what runs. Nothing may be added,
removed or reordered after the confirmatory freeze (gate G6).

Pilot:        2 seeds, 3 routes per map, development and validation maps only.
Confirmatory: 5 seeds, 6 routes per map, held-out test maps.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import itertools
import pathlib
import sys

import yaml

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from rcn.shifts import canonical_params, load_shift  # noqa: E402

SYSTEMS = ["S0", "S1", "S2", "S3"]          # S4 runs as a separate extension campaign
SHIFTS = ["lighting", "texture", "camera", "novelty", "dynamic", "layout"]

# Map ids carry their split as a prefix so a test map can never be loaded for a
# pilot by a slicing accident.
SPLIT_PREFIX = {"development": "dev_", "validation": "val_", "test": "test_"}

CAMPAIGNS = {
    # Candidate severities are exercised here before they may be frozen.  This is an
    # engineering treatment check, not an outcome pilot.
    "shift_validation": dict(splits=["validation"], maps=["val_00", "val_01", "val_02"],
                             seeds=1, routes=1, systems=["S3"],
                             shifts=SHIFTS, severities=[1, 2, 3], allow_candidate=True),
    "shift_validation_v1_4": dict(
        splits=["validation"], maps=["val_00", "val_01", "val_02"],
        seeds=1, routes=1, systems=["S3"], shifts=SHIFTS,
        severities=[1, 2, 3], allow_candidate=True,
    ),
    "shift_validation_v1_5": dict(
        splits=["validation"], maps=["val_00", "val_01", "val_02"],
        seeds=1, routes=1, systems=["S3"], shifts=SHIFTS,
        severities=[1, 2, 3], allow_candidate=True,
    ),
    "shift_validation_v1_6": dict(
        splits=["validation"], maps=["val_00", "val_01", "val_02"],
        seeds=1, routes=1, systems=["S3"], shifts=SHIFTS,
        severities=[1, 2, 3], allow_candidate=True,
    ),
    "pilot":        dict(splits=["development", "validation"],
                         maps=["dev_01", "dev_02", "dev_03", "dev_04", "dev_05",
                               "val_00", "val_01", "val_02"], seeds=2, routes=3,
                         systems=SYSTEMS, shifts=SHIFTS, severities=[1, 2, 3]),
    "pilot_v1_4": dict(
        splits=["development", "validation"],
        maps=["dev_01", "dev_02", "dev_03", "dev_04", "dev_05",
              "val_00", "val_01", "val_02"],
        seeds=2, routes=3, systems=SYSTEMS, shifts=SHIFTS,
        severities=[1, 2, 3],
    ),
    "pilot_v1_5": dict(
        splits=["development", "validation"],
        maps=["dev_01", "dev_02", "dev_03", "dev_04", "dev_05",
              "val_00", "val_01", "val_02"],
        seeds=2, routes=3, systems=SYSTEMS, shifts=SHIFTS,
        severities=[1, 2, 3],
    ),
    "pilot_v1_6": dict(
        splits=["development", "validation"],
        maps=["dev_01", "dev_02", "dev_03", "dev_04", "dev_05",
              "val_00", "val_01", "val_02"],
        seeds=2, routes=3, systems=SYSTEMS, shifts=SHIFTS,
        severities=[1, 2, 3],
    ),
    "pilot_v1_9": dict(
        splits=["development", "validation"],
        maps=["dev_01", "dev_02", "dev_03", "dev_04", "dev_05",
              "val_00", "val_01", "val_02"],
        seeds=2, routes=3, systems=SYSTEMS, shifts=SHIFTS,
        severities=[1, 2, 3],
    ),
    "pilot_v1_14": dict(
        splits=["development", "validation"],
        maps=["dev_01", "dev_02", "dev_03", "dev_04", "dev_05",
              "val_00", "val_01", "val_02"],
        seeds=2, routes=3, systems=SYSTEMS, shifts=SHIFTS,
        severities=[1, 2, 3],
    ),
    "pilot_v1_15": dict(
        splits=["development", "validation"],
        maps=["dev_01", "dev_02", "dev_03", "dev_04", "dev_05",
              "val_00", "val_01", "val_02"],
        seeds=2, routes=3, systems=SYSTEMS, shifts=SHIFTS,
        severities=[1, 2, 3],
    ),
    "pilot_v1_16": dict(
        splits=["development", "validation"],
        maps=["dev_01", "dev_02", "dev_03", "dev_04", "dev_05",
              "val_00", "val_01", "val_02"],
        seeds=2, routes=3, systems=SYSTEMS, shifts=SHIFTS,
        severities=[1, 2, 3],
    ),
    "pilot_v1_17": dict(
        splits=["development", "validation"],
        maps=["dev_01", "dev_02", "dev_03", "dev_04", "dev_05",
              "val_00", "val_01", "val_02"],
        seeds=2, routes=3, systems=SYSTEMS, shifts=SHIFTS,
        severities=[1, 2, 3],
    ),
    "pilot_v1_18": dict(
        splits=["development", "validation"],
        maps=["dev_01", "dev_02", "dev_03", "dev_04", "dev_05",
              "val_00", "val_01", "val_02"],
        seeds=2, routes=3, systems=SYSTEMS, shifts=SHIFTS,
        severities=[1, 2, 3],
    ),
    "pilot_v1_19": dict(
        splits=["development", "validation"],
        maps=["dev_01", "dev_02", "dev_03", "dev_04", "dev_05",
              "val_00", "val_01", "val_02"],
        seeds=2, routes=3, systems=SYSTEMS, shifts=SHIFTS,
        severities=[1, 2, 3],
    ),
    "pilot_v1_20": dict(
        splits=["development", "validation"],
        maps=["dev_01", "dev_02", "dev_03", "dev_04", "dev_05",
              "val_00", "val_01", "val_02"],
        seeds=2, routes=3, systems=SYSTEMS, shifts=SHIFTS,
        severities=[1, 2, 3],
    ),
    "pilot_v1_21": dict(
        splits=["development", "validation"],
        maps=["dev_01", "dev_02", "dev_03", "dev_04", "dev_05",
              "val_00", "val_01", "val_02"],
        seeds=2, routes=3, systems=SYSTEMS, shifts=SHIFTS,
        severities=[1, 2, 3],
    ),
    "pilot_v1_22": dict(
        splits=["development", "validation"],
        maps=["dev_01", "dev_02", "dev_03", "dev_04", "dev_05",
              "val_00", "val_01", "val_02"],
        seeds=2, routes=3, systems=SYSTEMS, shifts=SHIFTS,
        severities=[1, 2, 3],
    ),
    "pilot_v1_23": dict(
        splits=["development", "validation"],
        maps=["dev_01", "dev_02", "dev_03", "dev_04", "dev_05",
              "val_00", "val_01", "val_02"],
        seeds=2, routes=3, systems=SYSTEMS, shifts=SHIFTS,
        severities=[1, 2, 3],
    ),
    "pilot_v1_24": dict(
        splits=["development", "validation"],
        maps=["dev_01", "dev_02", "dev_03", "dev_04", "dev_05",
              "val_00", "val_01", "val_02"],
        seeds=2, routes=3, systems=SYSTEMS, shifts=SHIFTS,
        severities=[1, 2, 3],
    ),
    "pilot_v1_25": dict(
        splits=["development", "validation"],
        maps=["dev_01", "dev_02", "dev_03", "dev_04", "dev_05",
              "val_00", "val_01", "val_02"],
        seeds=2, routes=3, systems=SYSTEMS, shifts=SHIFTS,
        severities=[1, 2, 3],
    ),
    "g6_measurement_v3_smoke": dict(
        splits=["development"], maps=["dev_01"], seeds=1, routes=1,
        systems=["S2"], shifts=[], severities=[], retain_all_success_bags=True,
    ),
    "g6_measurement_v3_parallel_smoke": dict(
        splits=["development"], maps=["dev_03"], seeds=1, routes=6,
        systems=["S2"], shifts=[], severities=[],
    ),
    "confirmatory": dict(splits=["test"], maps=["test_00", "test_01", "test_02"],
                         seeds=5, routes=6, systems=SYSTEMS,
                         shifts=SHIFTS, severities=[1, 2, 3]),
    "recovery":     dict(splits=["test"], maps=["test_00", "test_01", "test_02"],
                         seeds=5, routes=6, systems=["S3", "S4"],
                         shifts=["camera", "novelty", "dynamic"], severities=[1, 2, 3]),
}


def load_routes(split: str, n_routes: int, map_ids: set[str] | None = None):
    """Read frozen route definitions for every map in a split."""
    out = []
    for path in sorted((ROOT / "configs" / "routes").glob("*.yaml")):
        if path.name.startswith("_"):
            continue
        spec = yaml.safe_load(path.read_text()) or {}
        if not str(spec.get("map_id", "")).startswith(SPLIT_PREFIX[split]):
            continue
        if map_ids is not None and spec["map_id"] not in map_ids:
            continue
        if not spec.get("frozen"):
            raise SystemExit(f"REFUSING: {path} is not frozen. Freeze routes before a campaign.")
        replacements = {
            route["replaces_route_id"]: route
            for route in spec.get("replacement_routes", [])
        }
        # Preserve the original stratified route slots.  If a slot failed eligibility,
        # substitute its one protocol-v1.1 replacement instead of silently selecting a
        # different easy original route.
        routes = [
            route if route.get("s0_clean_verified") else replacements.get(route["route_id"], route)
            for route in spec.get("routes", [])[:n_routes]
        ]
        if len(routes) < n_routes:
            raise SystemExit(f"REFUSING: {path} has {len(routes)} routes, need {n_routes}.")
        for r in routes:
            if not r.get("s0_clean_verified"):
                raise SystemExit(f"REFUSING: route {r['route_id']} not S0-clean-verified.")
            out.append((spec["map_id"], r["route_id"], r["shortest_path_m"]))
    return out


def check_shifts_resolved(shifts):
    """A campaign cannot run while any severity parameter is still null."""
    unresolved = []
    for fam in shifts:
        spec = yaml.safe_load((ROOT / "configs" / "shifts" / f"{fam}.yaml").read_text())
        for sev, params in (spec.get("severities") or {}).items():
            for k, v in (params or {}).items():
                if v is None:
                    unresolved.append(f"{fam}.severity{sev}.{k}")
    return unresolved


def check_shifts_frozen(shifts):
    return [fam for fam in shifts if (yaml.safe_load(
        (ROOT / "configs" / "shifts" / f"{fam}.yaml").read_text()
    ) or {}).get("status") != "frozen"]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--campaign", required=True, choices=sorted(CAMPAIGNS))
    ap.add_argument("--out", required=True)
    ap.add_argument("--allow-unresolved", action="store_true",
                    help="dry run only; never use for a real campaign")
    args = ap.parse_args()

    cfg = CAMPAIGNS[args.campaign]

    unresolved = check_shifts_resolved(cfg["shifts"])
    if unresolved and not args.allow_unresolved:
        print("REFUSING: shift parameters still unresolved:", file=sys.stderr)
        for u in unresolved:
            print(f"  {u}", file=sys.stderr)
        print("\nFix these on validation maps, commit, then regenerate.", file=sys.stderr)
        return 1

    unfrozen = check_shifts_frozen(cfg["shifts"])
    if unfrozen and not cfg.get("allow_candidate") and not args.allow_unresolved:
        print("REFUSING: requested shift families are not frozen: " + ", ".join(unfrozen),
              file=sys.stderr)
        print("Run shift_validation, verify treatments, then freeze them.", file=sys.stderr)
        return 1

    routes = []
    for split in cfg["splits"]:
        routes.extend(load_routes(split, cfg["routes"], set(cfg["maps"])))
    if not routes:
        print(f"REFUSING: no frozen routes found for splits {cfg['splits']!r}.", file=sys.stderr)
        return 1

    rows = []
    def retain_success_bag(map_id, route_id, seed):
        # One prospectively fixed route/seed across all 19 conditions and four
        # systems: 76 possible successful bags. Failures are always retained by the
        # runner independently of this flag.
        return bool(cfg.get("retain_all_success_bags")) or (
            map_id == "test_00" and route_id == "test_00_r0" and seed == 0
        )

    def treatment(family, severity, seed):
        return canonical_params({"family": family, "severity": severity, "seed": seed,
                                 **load_shift(ROOT, family, severity)})
    # Clean reference condition.
    for (map_id, route_id, shortest), system, seed in itertools.product(
        routes, cfg["systems"], range(cfg["seeds"])
    ):
        rows.append(dict(campaign_id=args.campaign,
                         system_id=system, map_id=map_id, route_id=route_id,
                         shortest_path_m=shortest, shift_family="clean", severity=0, seed=seed,
                         shift_params_json=treatment("clean", 0, seed),
                         retain_success_bag=retain_success_bag(map_id, route_id, seed)))
    # Single-family shifts.
    for (map_id, route_id, shortest), system, fam, sev, seed in itertools.product(
        routes, cfg["systems"], cfg["shifts"], cfg["severities"], range(cfg["seeds"])
    ):
        rows.append(dict(campaign_id=args.campaign,
                         system_id=system, map_id=map_id, route_id=route_id,
                         shortest_path_m=shortest, shift_family=fam, severity=sev, seed=seed,
                         shift_params_json=treatment(fam, sev, seed),
                         retain_success_bag=retain_success_bag(map_id, route_id, seed)))

    out = pathlib.Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

    digest = hashlib.sha256(out.read_bytes()).hexdigest()
    (out.with_suffix(".sha256")).write_text(f"{digest}  {out.name}\n")
    print(f"wrote {out} with {len(rows)} episodes")
    print(f"manifest_hash {digest}")
    print("Every result row must carry this hash. Do not edit the manifest after freezing.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

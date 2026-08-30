#!/usr/bin/env python3
"""Frozen H1 analysis for measurement-v3 S2 confirmatory rows."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import pathlib
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from rcn.exclusions import read_exclusions  # noqa: E402
BOOTSTRAP_SEED = 20260827
PRIMARY_BINS = 15
SENSITIVITY_BINS = (10, 20)
ECE_FLOOR = 0.01
NLL_FLOOR = 0.02
STRATUM = ("map_id", "route_id", "shift_family", "severity", "seed")


def execution_integrity_strata(path: pathlib.Path, manifest_hash: str) -> set[tuple[str, ...]]:
    payload = json.loads(path.read_text())
    if payload.get("manifest_sha256") != manifest_hash:
        raise ValueError("execution deviations do not match the confirmatory manifest")
    return {
        tuple(str(item["key"][name]) for name in STRATUM)
        for item in payload.get("reexecuted_keys", [])
    }


def ece(count: np.ndarray, confidence: np.ndarray,
        correct: np.ndarray) -> float:
    occupied = count > 0
    total = count.sum()
    if total <= 0:
        return float("nan")
    accuracy = np.divide(correct, count, out=np.zeros_like(correct), where=occupied)
    mean_conf = np.divide(
        confidence, count, out=np.zeros_like(confidence), where=occupied
    )
    return float(np.sum(
        count[occupied] / total
        * np.abs(accuracy[occupied] - mean_conf[occupied])
    ))


def prepare(rows: list[dict], route_ids: set[str],
            excluded_run_ids: set[str] | None = None,
            excluded_strata: set[tuple[str, ...]] | None = None) -> list[dict]:
    prepared = []
    excluded_run_ids = excluded_run_ids or set()
    excluded_strata = excluded_strata or set()
    for row in rows:
        if row["system_id"] != "S2" or row["route_id"] not in route_ids:
            continue
        if row["terminal_state"] == "invalid" or row.get("run_id") in excluded_run_ids:
            continue
        if excluded_strata and tuple(str(row[name]) for name in STRATUM) in excluded_strata:
            continue
        if row.get("measurement_version") != "3.0":
            raise ValueError("H1 requires measurement_version 3.0 for every valid S2 row")
        pixels = int(row["perception_pixel_count"])
        if pixels < 1:
            raise ValueError("H1 encountered a valid S2 row without evaluated pixels")
        payload = json.loads(row["calibration_bins_json"])
        item = {
            "map_id": row["map_id"], "route_id": row["route_id"],
            "pixels": pixels, "nll": float(row["nll"]),
            "raw_nll": float(row["raw_nll"]), "bins": {},
        }
        for bin_count in (10, 15, 20):
            item["bins"][bin_count] = {}
            for kind in ("calibrated", "raw"):
                values = payload[str(bin_count)][kind]
                item["bins"][bin_count][kind] = tuple(
                    np.asarray(values[name], dtype=(int if name == "count" else float))
                    for name in ("count", "confidence_sum", "correct_sum")
                )
                if item["bins"][bin_count][kind][0].sum() != pixels:
                    raise ValueError("H1 bin counts disagree with row pixel count")
        prepared.append(item)
    if not prepared:
        raise ValueError("no valid S2 measurement-v3 rows for H1")
    return prepared


def estimate(rows: list[dict], bin_count: int) -> tuple[float, float]:
    pixels = sum(row["pixels"] for row in rows)
    nll_improvement = sum(
        (row["raw_nll"] - row["nll"]) * row["pixels"] for row in rows
    ) / pixels
    totals = {
        kind: [np.zeros(bin_count, dtype=dtype) for dtype in (int, float, float)]
        for kind in ("calibrated", "raw")
    }
    for row in rows:
        for kind in totals:
            for index, values in enumerate(row["bins"][bin_count][kind]):
                totals[kind][index] += values
    eces = {kind: ece(*values) for kind, values in totals.items()}
    return eces["raw"] - eces["calibrated"], float(nll_improvement)


def reliability(rows: list[dict], bin_count: int) -> dict:
    """Pool the frozen sufficient statistics for a release reliability diagram."""
    result = {}
    for kind in ("raw", "calibrated"):
        count = np.zeros(bin_count, dtype=int)
        confidence = np.zeros(bin_count, dtype=float)
        correct = np.zeros(bin_count, dtype=float)
        for row in rows:
            values = row["bins"][bin_count][kind]
            count += values[0]
            confidence += values[1]
            correct += values[2]
        occupied = count > 0
        result[kind] = {
            "count": count.tolist(),
            "mean_confidence": np.divide(
                confidence, count, out=np.zeros_like(confidence), where=occupied
            ).tolist(),
            "accuracy": np.divide(
                correct, count, out=np.zeros_like(correct), where=occupied
            ).tolist(),
        }
    return {"bin_count": bin_count, **result}


def hierarchical_bootstrap(rows: list[dict], bin_count: int,
                           replicates: int = 10_000) -> dict:
    rng = np.random.default_rng(BOOTSTRAP_SEED)
    maps = sorted({row["map_id"] for row in rows})
    routes = {
        map_id: sorted({row["route_id"] for row in rows if row["map_id"] == map_id})
        for map_id in maps
    }
    groups = {
        (map_id, route_id): [
            row for row in rows
            if row["map_id"] == map_id and row["route_id"] == route_id
        ]
        for map_id in maps for route_id in routes[map_id]
    }
    draws = np.empty((replicates, 2), dtype=float)
    for replicate in range(replicates):
        sample = []
        for map_id in rng.choice(maps, len(maps), replace=True):
            for route_id in rng.choice(routes[map_id], len(routes[map_id]), replace=True):
                group = groups[(map_id, route_id)]
                sample.extend(group[index] for index in rng.integers(0, len(group), len(group)))
        draws[replicate] = estimate(sample, bin_count)
    point = estimate(rows, bin_count)
    return {
        "bin_count": bin_count,
        "ece_raw_minus_calibrated": point[0],
        "nll_raw_minus_calibrated": point[1],
        "ece_bootstrap_95_interval": np.percentile(draws[:, 0], [2.5, 97.5]).tolist(),
        "nll_bootstrap_95_interval": np.percentile(draws[:, 1], [2.5, 97.5]).tolist(),
        "bootstrap_replicates": replicates, "bootstrap_seed": BOOTSTRAP_SEED,
    }


def analyze(rows: list[dict], route_sets: dict, replicates: int = 10_000,
            excluded_run_ids: set[str] | None = None,
            integrity_strata: set[tuple[str, ...]] | None = None) -> dict:
    report = {"hypothesis": "H1", "measurement_version": "3.0", "sets": {}}
    balanced = set(route_sets["balanced_replacement_set"]["test"])
    definitions = {
        "balanced_replacement": (balanced, set()),
        "originally_eligible": (set(
            route_sets["originally_eligible_sensitivity_set"]["test"]
        ), set()),
        "execution_integrity_sensitivity": (balanced, integrity_strata or set()),
    }
    for name, (route_ids, dropped_strata) in definitions.items():
        prepared = prepare(rows, route_ids, excluded_run_ids, dropped_strata)
        estimates = {
            str(bin_count): hierarchical_bootstrap(prepared, bin_count, replicates)
            for bin_count in (PRIMARY_BINS, *SENSITIVITY_BINS)
        }
        primary = estimates[str(PRIMARY_BINS)]
        report["sets"][name] = {
            "valid_s2_rows": len(prepared),
            "pixels": sum(row["pixels"] for row in prepared),
            "routes": len({row["route_id"] for row in prepared}),
            "matched_strata_dropped": len(dropped_strata),
            "estimates": estimates,
            "reliability_15_bins": reliability(prepared, PRIMARY_BINS),
            "success": (
                primary["ece_bootstrap_95_interval"][0] > ECE_FLOOR
                and primary["nll_bootstrap_95_interval"][0] > NLL_FLOOR
            ),
        }
    report["primary_success"] = report["sets"]["balanced_replacement"]["success"]
    report["frozen_floors"] = {"ece": ECE_FLOOR, "nll": NLL_FLOOR}
    return report


def read_rows(results_dir: pathlib.Path, manifest_hash: str) -> list[dict]:
    rows = []
    for path in sorted(results_dir.rglob("*.csv")):
        with path.open(newline="") as handle:
            for row in csv.DictReader(handle):
                if row.get("manifest_hash") == manifest_hash:
                    rows.append(row)
    return rows


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results", type=pathlib.Path, required=True)
    parser.add_argument("--manifest", type=pathlib.Path,
                        default=ROOT / "manifests/confirmatory.csv")
    parser.add_argument("--g6-lock", type=pathlib.Path,
                        default=ROOT / "manifests/confirmatory.lock.json")
    parser.add_argument("--route-sets", type=pathlib.Path,
                        default=ROOT / "results/derived/route_analysis_sets_v1_1.json")
    parser.add_argument("--exclusions", type=pathlib.Path,
                        default=ROOT / "results/exclusions.log")
    parser.add_argument(
        "--execution-deviations", type=pathlib.Path,
        default=ROOT / "manifests/confirmatory_execution_deviations_v2_2.json",
    )
    parser.add_argument("--out", type=pathlib.Path, required=True)
    parser.add_argument("--replicates", type=int, default=10_000)
    args = parser.parse_args(argv)
    if not args.g6_lock.exists():
        raise SystemExit("REFUSING: G6 lock is absent; protected outcomes remain sealed")
    lock = json.loads(args.g6_lock.read_text())
    manifest_hash = hashlib.sha256(args.manifest.read_bytes()).hexdigest()
    if lock.get("protocol_version") != "2.0" or lock.get("manifest_sha256") != manifest_hash:
        raise SystemExit("REFUSING: G6 lock does not bind protocol v2.0 to this manifest")
    rows = read_rows(args.results, manifest_hash)
    declared = read_exclusions(args.exclusions)
    relevant_run_ids = {row.get("run_id") for row in rows}
    excluded_run_ids = set(declared) & relevant_run_ids
    route_sets = json.loads(args.route_sets.read_text())
    integrity_strata = execution_integrity_strata(
        args.execution_deviations, manifest_hash
    )
    report = analyze(
        rows, route_sets, args.replicates, excluded_run_ids, integrity_strata
    )
    report["manifest_sha256"] = manifest_hash
    report["source_rows"] = len(rows)
    report["declared_exclusions_applied"] = sorted(excluded_run_ids)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    print(f"wrote {args.out}; primary H1 success={report['primary_success']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

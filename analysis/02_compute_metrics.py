#!/usr/bin/env python3
"""Aggregate raw episode summaries into the derived tables the paper reports.

Reads results/raw/*.csv, writes results/derived/episodes.parquet plus per-condition
aggregates. Every downstream table and figure reads only from derived/.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from rcn.metrics import collisions_per_100m  # noqa: E402
from rcn.exclusions import read_exclusions  # noqa: E402

GROUP = ["system_id", "shift_family", "severity"]


def apply_exclusions(df: pd.DataFrame, declared: dict) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Remove raw-invalid and declared external-interruption rows for analysis."""
    reasons = {
        run_id: record.rule for run_id, record in declared.items()
        if run_id in set(df["run_id"])
    }
    excluded = df[(df.terminal_state == "invalid") | df.run_id.isin(reasons)].copy()
    excluded["analysis_exclusion_reason"] = [
        reasons.get(run_id, invalid_reason)
        for run_id, invalid_reason in zip(excluded.run_id, excluded.invalid_reason)
    ]
    analysed = df.drop(index=excluded.index).copy()
    return analysed, excluded


def _hierarchical_bootstrap_statistics(
    frame: pd.DataFrame,
    value: str,
    n_boot: int = 2000,
    stat=np.mean,
    seed: int = 0,
) -> np.ndarray:
    """Resample maps, routes within maps, then rows within routes.

    Route is a genuine experimental cluster, not merely a label on an episode.
    Resampling directly from all rows inside a selected map would let a route with
    more surviving rows dominate the sampling distribution and would understate the
    design's map/route hierarchy.
    """
    rng = np.random.default_rng(seed)
    if frame.empty:
        return np.full(n_boot, np.nan)
    maps = frame["map_id"].drop_duplicates().to_numpy()
    by_map = {
        map_id: frame.loc[frame["map_id"] == map_id, "route_id"].drop_duplicates().to_numpy()
        for map_id in maps
    }
    by_route = {
        (map_id, route_id): frame.loc[
            (frame["map_id"] == map_id) & (frame["route_id"] == route_id), value
        ].astype(float).dropna().to_numpy()
        for map_id in maps for route_id in by_map[map_id]
    }
    boots = np.empty(n_boot)
    for b in range(n_boot):
        samples = []
        for map_id in rng.choice(maps, size=len(maps), replace=True):
            routes = by_map[map_id]
            for route_id in rng.choice(routes, size=len(routes), replace=True):
                values = by_route[(map_id, route_id)]
                if values.size:
                    samples.append(rng.choice(values, size=values.size, replace=True))
        sample = np.concatenate(samples) if samples else np.array([])
        boots[b] = stat(sample) if sample.size else np.nan
    return boots


def hierarchical_bootstrap_ci(
    frame: pd.DataFrame,
    value: str,
    n_boot: int = 2000,
    stat=np.mean,
    seed: int = 0,
) -> tuple[float, float]:
    boots = _hierarchical_bootstrap_statistics(frame, value, n_boot, stat, seed)
    return (float(np.nanpercentile(boots, 2.5)), float(np.nanpercentile(boots, 97.5)))


def nonempty_csv_files(root: pathlib.Path) -> list[pathlib.Path]:
    """Return parseable row candidates; zero-byte recovery artifacts are not rows."""
    return sorted(path for path in root.rglob("*.csv") if path.stat().st_size > 0)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", default="results/raw")
    ap.add_argument("--out", default="results/derived")
    ap.add_argument("--manifest", help="scope the shared raw archive by manifest hash")
    ap.add_argument("--exclusions", default="results/exclusions.log")
    ap.add_argument("--keep-invalid", action="store_true")
    ap.add_argument(
        "--development-only", action="store_true",
        help="hard-refuse protected test map IDs (required for pre-G6 pilot analysis)",
    )
    args = ap.parse_args()

    files = nonempty_csv_files(pathlib.Path(args.results))
    if not files:
        print(f"No results in {args.results}. Run a campaign first.", file=sys.stderr)
        return 1
    df = pd.concat([pd.read_csv(f) for f in files], ignore_index=True)

    if args.manifest:
        digest = hashlib.sha256(pathlib.Path(args.manifest).read_bytes()).hexdigest()
        df = df[df.manifest_hash == digest].copy()

    if args.development_only and df["map_id"].astype(str).str.startswith("test_").any():
        print("REFUSING: development-only analysis input contains protected test maps.",
              file=sys.stderr)
        return 1

    n_all = len(df)
    excluded = df.iloc[0:0].copy()
    if not args.keep_invalid:
        try:
            declared = read_exclusions(pathlib.Path(args.exclusions))
        except ValueError as exc:
            print(f"Invalid exclusion ledger: {exc}", file=sys.stderr)
            return 1
        df, excluded = apply_exclusions(df, declared)
    print(f"{n_all} episodes, {len(excluded)} excluded, {len(df)} analysed")

    df["collisions_per_100m"] = [
        collisions_per_100m(c, p) for c, p in zip(df.collision_count, df.path_length_m)
    ]

    out = pathlib.Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    df.to_parquet(out / "episodes.parquet", index=False)
    excluded.to_csv(out / "excluded_episodes.csv", index=False)

    # Per-condition aggregate with clustered intervals on the two primary outcomes.
    records = []
    for keys, g in df.groupby(GROUP, dropna=False):
        rec = dict(zip(GROUP, keys), n=len(g))
        for metric in ("success", "collision", "spl"):
            v = g[metric].astype(float).to_numpy()
            lo, hi = hierarchical_bootstrap_ci(g, metric)
            rec[f"{metric}_mean"] = float(np.nanmean(v))
            rec[f"{metric}_lo"] = lo
            rec[f"{metric}_hi"] = hi
        for metric in ("duration_s", "recoveries", "near_collision_count",
                       "collisions_per_100m"):
            if metric in g:
                rec[f"{metric}_median"] = float(np.nanmedian(g[metric].astype(float)))
        if "minimum_clearance_censored" in g:
            censored = g["minimum_clearance_censored"].astype(str).str.lower().isin(
                {"true", "1", "yes"}
            )
            rec["minimum_clearance_censored_fraction"] = float(censored.mean())
            uncensored = g.loc[~censored, "minimum_clearance_m"].astype(float)
            rec["minimum_clearance_m_uncensored_median"] = (
                float(np.nanmedian(uncensored)) if len(uncensored) else float("nan")
            )
        if "minimum_lidar_range_m" in g:
            rec["minimum_lidar_range_m_median"] = float(
                np.nanmedian(g["minimum_lidar_range_m"].astype(float))
            )
        for metric in ("ece", "nll", "brier", "miou", "inference_latency_ms_p95"):
            if metric in g and g[metric].notna().any():
                rec[f"{metric}_mean"] = float(np.nanmean(g[metric].astype(float)))
        records.append(rec)

    agg = pd.DataFrame(records).sort_values(GROUP)
    agg.to_csv(out / "by_condition.csv", index=False)
    scope = {
        "development_only": bool(args.development_only),
        "protected_test_maps_present": bool(
            df["map_id"].astype(str).str.startswith("test_").any()
        ),
        "manifest": args.manifest,
        "manifest_sha256": (
            hashlib.sha256(pathlib.Path(args.manifest).read_bytes()).hexdigest()
            if args.manifest else None
        ),
        "raw_rows": n_all,
        "excluded_rows": len(excluded),
        "analysed_rows": len(df),
        "maps": sorted(df["map_id"].astype(str).unique().tolist()),
        "routes": int(df[["map_id", "route_id"]].drop_duplicates().shape[0]),
        "bootstrap_hierarchy": ["map", "route", "episode"],
        "clearance_rule": (
            "censored zeros excluded from continuous median; censor fraction and raw "
            "LiDAR range reported"
        ),
    }
    (out / "analysis_scope.json").write_text(json.dumps(scope, indent=2) + "\n")
    print(
        f"wrote {out/'episodes.parquet'}, {out/'excluded_episodes.csv'} and "
        f"{out/'by_condition.csv'}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

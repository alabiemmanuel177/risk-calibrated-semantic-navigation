#!/usr/bin/env python3
"""Aggregate raw episode summaries into the derived tables the paper reports.

Reads results/raw/*.csv, writes results/derived/episodes.parquet plus per-condition
aggregates. Every downstream table and figure reads only from derived/.
"""
from __future__ import annotations

import argparse
import hashlib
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


def bootstrap_ci(values: np.ndarray, clusters: np.ndarray, n_boot: int = 2000,
                 stat=np.mean, seed: int = 0) -> tuple[float, float]:
    """Hierarchical bootstrap: resample clusters (maps), then episodes within them.

    A naive episode-level bootstrap ignores map and route clustering and produces
    intervals that are too narrow.
    """
    rng = np.random.default_rng(seed)
    uniq = np.unique(clusters)
    if uniq.size == 0 or values.size == 0:
        return (float("nan"), float("nan"))
    boots = np.empty(n_boot)
    by_cluster = {c: values[clusters == c] for c in uniq}
    for b in range(n_boot):
        picked = rng.choice(uniq, size=uniq.size, replace=True)
        sample = np.concatenate([
            rng.choice(by_cluster[c], size=by_cluster[c].size, replace=True)
            for c in picked if by_cluster[c].size
        ]) if uniq.size else np.array([])
        boots[b] = stat(sample) if sample.size else np.nan
    return (float(np.nanpercentile(boots, 2.5)), float(np.nanpercentile(boots, 97.5)))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", default="results/raw")
    ap.add_argument("--out", default="results/derived")
    ap.add_argument("--manifest", help="scope the shared raw archive by manifest hash")
    ap.add_argument("--exclusions", default="results/exclusions.log")
    ap.add_argument("--keep-invalid", action="store_true")
    args = ap.parse_args()

    files = sorted(pathlib.Path(args.results).rglob("*.csv"))
    if not files:
        print(f"No results in {args.results}. Run a campaign first.", file=sys.stderr)
        return 1
    df = pd.concat([pd.read_csv(f) for f in files], ignore_index=True)

    if args.manifest:
        digest = hashlib.sha256(pathlib.Path(args.manifest).read_bytes()).hexdigest()
        df = df[df.manifest_hash == digest].copy()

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
            lo, hi = bootstrap_ci(v, g["map_id"].to_numpy())
            rec[f"{metric}_mean"] = float(np.nanmean(v))
            rec[f"{metric}_lo"] = lo
            rec[f"{metric}_hi"] = hi
        for metric in ("duration_s", "minimum_clearance_m", "recoveries",
                       "near_collision_count", "collisions_per_100m"):
            if metric in g:
                rec[f"{metric}_median"] = float(np.nanmedian(g[metric].astype(float)))
        for metric in ("ece", "nll", "brier", "miou", "inference_latency_ms_p95"):
            if metric in g and g[metric].notna().any():
                rec[f"{metric}_mean"] = float(np.nanmean(g[metric].astype(float)))
        records.append(rec)

    agg = pd.DataFrame(records).sort_values(GROUP)
    agg.to_csv(out / "by_condition.csv", index=False)
    print(
        f"wrote {out/'episodes.parquet'}, {out/'excluded_episodes.csv'} and "
        f"{out/'by_condition.csv'}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

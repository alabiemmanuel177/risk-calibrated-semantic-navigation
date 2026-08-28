#!/usr/bin/env python3
"""Regenerate every paper table from derived data. No table is ever hand-edited."""
from __future__ import annotations

import argparse
import pathlib
import sys

import pandas as pd

def fmt_ci(row, metric):
    m, lo, hi = row.get(f"{metric}_mean"), row.get(f"{metric}_lo"), row.get(f"{metric}_hi")
    if pd.isna(m):
        return "--"
    return f"{m:.3f} [{lo:.3f}, {hi:.3f}]"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--derived", default="results/derived")
    args = ap.parse_args()
    d = pathlib.Path(args.derived)
    src = d / "by_condition.csv"
    if not src.exists():
        print(f"{src} not found. Run 02_compute_metrics.py first.", file=sys.stderr)
        return 1
    agg = pd.read_csv(src)
    tables = d / "tables"
    tables.mkdir(exist_ok=True)

    # Table 1: primary safety and success outcomes by system and severity.
    t1 = agg.copy()
    t1["success"] = t1.apply(lambda r: fmt_ci(r, "success"), axis=1)
    t1["collision"] = t1.apply(lambda r: fmt_ci(r, "collision"), axis=1)
    t1["spl"] = t1.apply(lambda r: fmt_ci(r, "spl"), axis=1)
    t1 = t1[["system_id", "shift_family", "severity", "n", "success", "collision", "spl"]]
    _write(t1, tables, "table1_primary_outcomes")

    # Table 2: calibration by system and severity.
    cal_cols = [c for c in ("ece_mean", "nll_mean", "brier_mean", "miou_mean") if c in agg]
    if cal_cols:
        t2 = agg[["system_id", "shift_family", "severity", "n", *cal_cols]]
        _write(t2, tables, "table2_calibration")

    # Table 3: caution burden and latency.
    cost_cols = [c for c in ("recoveries_median", "near_collision_count_median",
                             "duration_s_median",
                             "minimum_clearance_m_uncensored_median",
                             "minimum_clearance_censored_fraction",
                             "minimum_lidar_range_m_median",
                             "inference_latency_ms_p95_mean") if c in agg]
    if cost_cols:
        t3 = agg[["system_id", "shift_family", "severity", "n", *cost_cols]]
        _write(t3, tables, "table3_caution_and_latency")

    print(f"wrote {len(list(tables.glob('*')))} files to {tables}")
    return 0


def _write(df: pd.DataFrame, out: pathlib.Path, stem: str) -> None:
    df.to_csv(out / f"{stem}.csv", index=False)
    (out / f"{stem}.md").write_text(df.to_markdown(index=False) + "\n")
    (out / f"{stem}.tex").write_text(df.to_latex(index=False, escape=True))
    print(f"  {stem}")


if __name__ == "__main__":
    raise SystemExit(main())

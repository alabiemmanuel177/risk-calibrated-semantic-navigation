#!/usr/bin/env python3
"""Assign one outcome-blind proximal failure code to every included non-success."""
from __future__ import annotations

import argparse
import pathlib

import pandas as pd

FIELDS = (
    "run_id", "system_id", "map_id", "route_id", "shift_family", "severity",
    "terminal_state", "failure_code", "coding_rule",
)


def code(row: pd.Series) -> tuple[str, str]:
    terminal = str(row["terminal_state"])
    if terminal == "collision":
        if str(row["shift_family"]) == "dynamic":
            return "F-DYN", "dynamic-condition collision"
        return "F-CTL", "non-dynamic collision/contact-avoidance failure"
    if terminal in {"localisation_failure", "false_arrival"}:
        return "F-LOC", f"terminal_state={terminal}"
    if terminal == "planner_failure":
        return "F-PLN", "terminal_state=planner_failure"
    if terminal == "timeout":
        if int(row["planning_failures"]) > 0:
            return "F-PLN", "timeout with one or more planning failures"
        if int(row["recoveries"]) > 0:
            return "F-REC", "timeout with recovery activity"
        return "F-CTL", "timeout without planning failure or recovery activity"
    raise ValueError(f"unclassifiable non-success terminal state: {terminal}")


def classify(frame: pd.DataFrame) -> pd.DataFrame:
    if (frame["terminal_state"].astype(str) == "invalid").any():
        raise ValueError("taxonomy input must already exclude invalid attempts")
    success = frame["success"].astype(str).str.lower().isin({"true", "1", "yes"})
    failures = frame.loc[~success].copy()
    if failures.empty:
        return pd.DataFrame(columns=FIELDS)
    coded = [code(row) for _, row in failures.iterrows()]
    failures["failure_code"] = [item[0] for item in coded]
    failures["coding_rule"] = [item[1] for item in coded]
    result = failures[list(FIELDS)].sort_values("run_id").reset_index(drop=True)
    if len(result) != int((~success).sum()) or result["run_id"].duplicated().any():
        raise ValueError("failure taxonomy is not one-to-one with non-success episodes")
    return result


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--episodes", type=pathlib.Path, required=True)
    parser.add_argument("--out", type=pathlib.Path, required=True)
    args = parser.parse_args(argv)
    taxonomy = classify(pd.read_parquet(args.episodes))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    taxonomy.to_csv(args.out, index=False)
    print(f"wrote {args.out}: {len(taxonomy)} non-success episodes classified")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""Validate G5 pilot coverage and prove injected fixtures are detected."""
from __future__ import annotations

import argparse
import csv
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from rcn.pilot import validate_component_rows  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pilot", default="results/pilot/component_pilot.csv")
    ap.add_argument("--inject-self-test", action="store_true")
    args = ap.parse_args()
    with open(args.pilot) as fh:
        rows = list(csv.DictReader(fh))
    problems = validate_component_rows(rows)
    if problems:
        print("G5 PILOT VALIDATION FAILED")
        print("\n".join(f"  {p}" for p in problems))
        return 1
    if args.inject_self_test:
        duplicate = rows + [dict(rows[0])]
        unsafe = [dict(r) for r in rows]
        unsafe[0]["hard_obstacle_preserved"] = "False"
        if not validate_component_rows(duplicate, expected=180):
            print("fixture failure: duplicate was not detected", file=sys.stderr)
            return 2
        if not validate_component_rows(unsafe, expected=180):
            print("fixture failure: safety corruption was not detected", file=sys.stderr)
            return 2
        print("injected duplicate and obstacle-safety corruptions detected")
    print(f"G5 PASS: {len(rows)} unattended pilot cells valid")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

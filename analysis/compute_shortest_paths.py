#!/usr/bin/env python3
"""Fill in shortest_path_m for every route in a map's route file.

Run this whenever a route or map changes, and always before freezing a split. The value
is the SPL denominator for every system, so it is computed once, written down, and
committed rather than recomputed at runtime where it could drift between episodes.
"""
from __future__ import annotations

import argparse
import pathlib
import sys

import yaml

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from rcn.shortest_path import shortest_path_m  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--routes", required=True, help="configs/routes/<map_id>.yaml")
    ap.add_argument("--map", required=True, help="data/<split>/<map_id>/map.yaml")
    ap.add_argument("--robot-radius", type=float, default=0.22)
    ap.add_argument("--write", action="store_true", help="write values back into the file")
    a = ap.parse_args()

    rpath = pathlib.Path(a.routes)
    spec = yaml.safe_load(rpath.read_text())
    tol = float(spec.get("goal_tolerance_m", 0.25))

    changed = False
    for r in spec["routes"]:
        d = shortest_path_m(
            a.map,
            (r["start"]["x"], r["start"]["y"]),
            (r["goal"]["x"], r["goal"]["y"]),
            robot_radius_m=a.robot_radius,
            goal_tolerance_m=tol,
        )
        old = r.get("shortest_path_m")
        r["shortest_path_m"] = round(d, 3)
        mark = "" if old is None else f"  (was {old})"
        print(f"  {r['route_id']:<14} {d:7.3f} m{mark}")
        changed = changed or old != r["shortest_path_m"]

    if a.write:
        rpath.write_text(yaml.safe_dump(spec, sort_keys=False))
        print(f"\nwrote {rpath}")
    elif changed:
        print("\n(dry run; pass --write to update the route file)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

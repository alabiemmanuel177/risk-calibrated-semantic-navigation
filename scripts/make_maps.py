#!/usr/bin/env python3
"""Generate a split of maps: world, occupancy grid and stratified routes.

Seeds are separated by split so that no validation or test layout can coincide with a
development layout by accident. Geometry, obstacle placement and route selection all
derive from the map seed, so a split is reproducible from this file alone.
"""
from __future__ import annotations

import argparse
import math
import pathlib
import sys

import numpy as np
import yaml

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from rcn.layout import generate  # noqa: E402
from rcn.shortest_path import (  # noqa: E402
    cell_to_world, dijkstra_field, inflate, load_map, world_to_cell,
)
from rcn.world_writer import write_map, write_world  # noqa: E402

# Disjoint seed ranges. A test map can never be generated from a development seed.
SEED_BASE = {"development": 0, "validation": 1000, "test": 2000}
# Deliberately different geometry per split, not merely a different seed.
SHAPE = {
    "development": dict(width_m=12.0, height_m=10.0, max_depth=4, n_obstacles=6),
    "validation":  dict(width_m=14.0, height_m=11.0, max_depth=5, n_obstacles=9),
    "test":        dict(width_m=16.0, height_m=12.0, max_depth=5, n_obstacles=12),
}
ROBOT_RADIUS_M = 0.22
# Route endpoints must clear Nav2's inflation radius, not merely the robot body.
# Chosen at 0.22 m, a goal is physically free but sits in costmap space the planner
# treats as unusable, and every long route fails with 'Failed to create plan'.
ENDPOINT_CLEARANCE_M = 0.60
# Reachability is judged with margin over the inscribed radius, so a route is never
# proposed through a gap the planner treats as lethal. The SPL denominator is still
# measured on the true inscribed-radius grid, since that is what the robot can
# physically traverse.
PLANNING_RADIUS_M = 0.30
GOAL_TOL_M = 0.25


def propose_routes(map_yaml: pathlib.Path, n_routes: int, seed: int) -> list[dict]:
    """Stratified start/goal pairs: short, medium and long, all verified reachable."""
    blocked, meta = load_map(map_yaml)
    h, w = blocked.shape
    res = float(meta["resolution"])
    # Two grids, deliberately different.
    #   `grid`     : inscribed radius. Defines what the robot can physically traverse,
    #                and is therefore the correct grid for the SPL denominator.
    #   `endpoints`: inflation radius. Defines where a start or goal may be placed so
    #                the planner will accept it.
    grid = inflate(blocked, math.ceil(ROBOT_RADIUS_M / res))
    plan_grid = inflate(blocked, math.ceil(PLANNING_RADIUS_M / res))
    endpoints = inflate(blocked, math.ceil(ENDPOINT_CLEARANCE_M / res))
    free = np.argwhere(~endpoints)
    if len(free) == 0:
        raise SystemExit(
            f"{map_yaml}: no cell clears {ENDPOINT_CLEARANCE_M} m; layout is too tight"
        )

    rng = np.random.default_rng(seed)
    # A start near the middle of the free space tends to reach the most of the map.
    best = None
    for _ in range(12):
        r, c = free[rng.integers(len(free))]
        field = dijkstra_field(plan_grid, (int(r), int(c)), res)
        reach = np.isfinite(field).sum()
        if best is None or reach > best[0]:
            best = (reach, (int(r), int(c)), field)
    _, start_rc, field = best
    # Denominator on the physically-traversable grid; candidate selection on the
    # conservative one above.
    true_field = dijkstra_field(grid, start_rc, res)

    finite = field[np.isfinite(field)]
    dmax = float(finite.max())
    if dmax < 2.0:
        raise SystemExit(f"{map_yaml}: reachable area too small ({dmax:.2f} m)")

    targets = [("short", 0.30), ("short", 0.38), ("medium", 0.55),
               ("medium", 0.66), ("long", 0.82), ("long", 0.95)][:n_routes]
    start_xy = cell_to_world(*start_rc, meta, h)

    routes, used = [], set()
    for i, (cls, frac) in enumerate(targets):
        want = dmax * frac
        ok = np.isfinite(field) & ~endpoints
        cand = np.argwhere(ok & (np.abs(field - want) < max(0.5, res * 6)))
        if len(cand) == 0:
            cand = np.argwhere(ok)
            if len(cand) == 0:
                raise SystemExit(f"{map_yaml}: no reachable endpoint-safe cell")
            cand = cand[np.argsort(np.abs(field[cand[:, 0], cand[:, 1]] - want))][:50]
        pick = None
        for _ in range(200):
            r, c = cand[rng.integers(len(cand))]
            key = (int(r) // 8, int(c) // 8)     # spread goals apart
            if key not in used:
                used.add(key)
                pick = (int(r), int(c))
                break
        if pick is None:
            pick = tuple(cand[0])
        gx, gy = cell_to_world(*pick, meta, h)
        # Face the goal at spawn. A fixed yaw of 0 leaves the robot pointed at whatever
        # happens to be in front of it, often a wall a few tens of centimetres away.
        # The controller then has to rotate out of a corner before it can make progress,
        # and the default progress checker aborts the episode first. That is an artefact
        # of route generation, not a property of the navigation system under test.
        # Six decimals, not four: rounding atan2 to four can produce 3.1416, which
        # is outside [-pi, pi] and trips any downstream range check.
        start_yaw = round(math.atan2(gy - start_xy[1], gx - start_xy[0]), 6)
        routes.append({
            "route_id": f"{map_yaml.parent.name}_r{i}",
            "start": {"x": start_xy[0], "y": start_xy[1], "yaw": start_yaw},
            "goal": {"x": gx, "y": gy},
            "shortest_path_m": round(float(true_field[pick]), 3),
            "length_class": cls,
            "tags": [],
            "s0_clean_verified": False,
        })
    return routes


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--split", required=True, choices=sorted(SEED_BASE))
    ap.add_argument("--count", type=int, required=True)
    ap.add_argument("--routes", type=int, default=6)
    ap.add_argument("--start-index", type=int, default=0)
    a = ap.parse_args()

    prefix = {"development": "dev", "validation": "val", "test": "test"}[a.split]
    shape = SHAPE[a.split]

    for i in range(a.start_index, a.start_index + a.count):
        map_id = f"{prefix}_{i:02d}"
        seed = SEED_BASE[a.split] + i
        layout = generate(map_id, seed=seed, **shape)

        world = write_world(layout, ROOT / "src" / "simulation_worlds" / "worlds"
                            / f"{map_id}.sdf")
        map_yaml = write_map(layout, ROOT / "data" / a.split / map_id)
        routes = propose_routes(map_yaml, a.routes, seed)

        spec = {
            "map_id": map_id,
            "seed": seed,
            "generated_by": "scripts/make_maps.py",
            "map_hash": None,
            "frozen": False,
            "goal_tolerance_m": GOAL_TOL_M,
            "goal_tolerance_rad": 0.5,
            "episode_timeout_s": 240,
            "routes": routes,
        }
        rpath = ROOT / "configs" / "routes" / f"{map_id}.yaml"
        rpath.write_text(yaml.safe_dump(spec, sort_keys=False))

        occ = layout.occupancy()
        print(f"{map_id}: seed={seed} boxes={len(layout.boxes)} "
              f"grid={occ.shape} occupied={100*(occ==0).mean():.1f}% "
              f"routes={len(routes)} "
              f"span={min(r['shortest_path_m'] for r in routes):.1f}"
              f"-{max(r['shortest_path_m'] for r in routes):.1f} m")
        print(f"    world {world.relative_to(ROOT)}")
        print(f"    map   {map_yaml.relative_to(ROOT)}")
        print(f"    routes{rpath.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

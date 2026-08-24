"""Validation and immutable fingerprints for generated map/route specifications."""
from __future__ import annotations

import hashlib
import math
import pathlib
import re
import xml.etree.ElementTree as ET

import numpy as np
import yaml

from rcn.shortest_path import dijkstra_field, inflate, load_map, world_to_cell

ROBOT_RADIUS_M = 0.22
EXPECTED_LENGTH_CLASSES = {"short": 2, "medium": 2, "long": 2}


def active_routes(routes: list[dict]) -> list[dict]:
    """Return the campaign routes after finite replacements substitute failures."""
    replaced = {
        route["replaces_route_id"]
        for route in routes
        if route.get("replaces_route_id")
    }
    return [route for route in routes if route.get("route_id") not in replaced]


def map_hash(map_dir: pathlib.Path) -> str:
    """Hash the two files that define a ROS occupancy map, including their names."""
    digest = hashlib.sha256()
    for name in ("map.yaml", "map.pgm"):
        path = map_dir / name
        digest.update(name.encode("utf-8") + b"\0")
        digest.update(path.read_bytes())
    return digest.hexdigest()


def validate_world_matches_map(world_path: pathlib.Path, map_dir: pathlib.Path) -> list[str]:
    """Rasterise box collisions from a generated SDF and compare every map cell."""
    blocked, meta = load_map(map_dir / "map.yaml")
    raster = np.zeros_like(blocked, dtype=bool)
    resolution = float(meta["resolution"])
    origin_x, origin_y = (float(v) for v in meta["origin"][:2])
    height, width = blocked.shape
    try:
        root = ET.parse(world_path).getroot()
    except ET.ParseError as exc:
        return [f"world SDF is not valid XML: {exc}"]

    box_count = 0
    for model in root.findall(".//world/model"):
        if model.get("name") == "ground_plane":
            continue
        pose = (model.findtext("pose") or "").split()
        size = model.findtext("./link/collision/geometry/box/size")
        if len(pose) < 2 or size is None:
            return [f"world model {model.get('name')!r} has no box pose/size"]
        dimensions = size.split()
        if len(dimensions) < 2:
            return [f"world model {model.get('name')!r} has malformed box size"]
        cx, cy = float(pose[0]), float(pose[1])
        dx, dy = float(dimensions[0]), float(dimensions[1])
        x0, x1 = cx - dx / 2, cx + dx / 2
        y0, y1 = cy - dy / 2, cy + dy / 2
        c0 = max(0, int(math.floor((x0 - origin_x) / resolution)))
        c1 = min(width, int(math.ceil((x1 - origin_x) / resolution)))
        r_lo = max(0, int(math.floor((y0 - origin_y) / resolution)))
        r_hi = min(height, int(math.ceil((y1 - origin_y) / resolution)))
        raster[height - r_hi:height - r_lo, c0:c1] = True
        box_count += 1
    if box_count == 0:
        return ["world contains no box collision models"]
    differing = int(np.count_nonzero(raster != blocked))
    if differing:
        return [f"world/map raster differs in {differing} cells"]
    return []


def validate_route_spec(route_path: pathlib.Path, map_dir: pathlib.Path) -> list[str]:
    """Return every static eligibility error without running a navigation outcome."""
    errors: list[str] = []
    spec = yaml.safe_load(route_path.read_text())
    map_id = map_dir.name
    if spec.get("map_id") != map_id:
        errors.append(f"map_id is {spec.get('map_id')!r}, expected {map_id!r}")

    expected_hash = map_hash(map_dir)
    recorded_hash = spec.get("map_hash")
    if recorded_hash is not None and recorded_hash != expected_hash:
        errors.append("recorded map_hash does not match map.yaml + map.pgm")

    routes = (spec.get("routes") or []) + (spec.get("replacement_routes") or [])
    campaign_routes = active_routes(routes)
    ids = [route.get("route_id") for route in routes]
    if len(ids) != len(set(ids)):
        errors.append("route IDs are not unique")
    if len(campaign_routes) == 6:
        counts = {name: 0 for name in EXPECTED_LENGTH_CLASSES}
        for route in campaign_routes:
            cls = route.get("length_class")
            if cls in counts:
                counts[cls] += 1
        if counts != EXPECTED_LENGTH_CLASSES:
            errors.append(f"length classes are {counts}, expected {EXPECTED_LENGTH_CLASSES}")

    blocked, meta = load_map(map_dir / "map.yaml")
    resolution = float(meta["resolution"])
    grid = inflate(blocked, math.ceil(ROBOT_RADIUS_M / resolution))
    original_index = 0
    for index, route in enumerate(routes):
        label = route.get("route_id", f"route[{index}]")
        replaced_id = route.get("replaces_route_id")
        if replaced_id:
            if replaced_id not in ids or not label.endswith("_repl1"):
                errors.append(f"{label}: malformed finite replacement linkage")
        else:
            if label != f"{map_id}_r{original_index}":
                errors.append(f"{label}: unexpected original route ID/order")
            original_index += 1
        try:
            start = world_to_cell(
                float(route["start"]["x"]), float(route["start"]["y"]), meta,
                grid.shape[0],
            )
            goal = world_to_cell(
                float(route["goal"]["x"]), float(route["goal"]["y"]), meta,
                grid.shape[0],
            )
        except (KeyError, TypeError, ValueError) as exc:
            errors.append(f"{label}: malformed endpoint ({exc})")
            continue
        if grid[start]:
            errors.append(f"{label}: start is inside the inflated obstacle grid")
            continue
        if grid[goal]:
            errors.append(f"{label}: goal is inside the inflated obstacle grid")
            continue
        distance = float(dijkstra_field(grid, start, resolution)[goal])
        if not np.isfinite(distance):
            errors.append(f"{label}: goal is unreachable")
            continue
        recorded = float(route.get("shortest_path_m", -1.0))
        if not math.isclose(distance, recorded, abs_tol=0.0011):
            errors.append(
                f"{label}: shortest_path_m {recorded:.3f} != recomputed {distance:.3f}"
            )

    if spec.get("frozen"):
        if recorded_hash is None:
            errors.append("frozen spec has no map_hash")
        unverified = [
            r.get("route_id") for r in campaign_routes if not r.get("s0_clean_verified")
        ]
        if unverified:
            errors.append(f"frozen spec has S0-unverified routes: {', '.join(unverified)}")
    return errors


def update_freeze_fields(
    route_path: pathlib.Path,
    map_dir: pathlib.Path,
    *,
    freeze: bool = False,
) -> None:
    """Record the current map hash and optionally freeze an eligible route spec."""
    text = route_path.read_text()
    if freeze:
        spec = yaml.safe_load(text)
        unverified = [
            route.get("route_id")
            for route in active_routes(
                (spec.get("routes") or []) + (spec.get("replacement_routes") or [])
            )
            if not route.get("s0_clean_verified")
        ]
        if unverified:
            raise ValueError("cannot freeze S0-unverified routes: " + ", ".join(unverified))
    text, hash_count = re.subn(
        r"(?m)^map_hash:.*$", f"map_hash: {map_hash(map_dir)}", text, count=1
    )
    if hash_count != 1:
        raise ValueError(f"{route_path}: expected exactly one map_hash field")
    if freeze:
        text, frozen_count = re.subn(r"(?m)^frozen:.*$", "frozen: true", text, count=1)
        if frozen_count != 1:
            raise ValueError(f"{route_path}: expected exactly one frozen field")
    route_path.write_text(text)

#!/usr/bin/env python3
"""Build non-protected Research 3 landmark and route catalogues deterministically."""
from __future__ import annotations

import argparse
import hashlib
import math
from pathlib import Path
import sys
from typing import Any

import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from rcn.landmark_bridge import load_landmark_scene, validate_scene_against_repository  # noqa: E402
from rcn.map_freeze import map_hash  # noqa: E402
from rcn.shortest_path import (  # noqa: E402
    NEIGHBOURS, cell_to_world, dijkstra_field, inflate, load_map, world_to_cell,
)


CHAIR_RGB = {
    "red": [220, 40, 40],
    "blue": [40, 70, 220],
    "green": [40, 180, 70],
    "yellow": [230, 200, 40],
}
CATEGORY_RGB = {
    "door": [135, 75, 35],
    "doorway": [150, 55, 190],
    "glass_doors": [45, 190, 215],
    "sign": [245, 135, 25],
    "laboratory_entrance": [215, 45, 145],
    "office_entrance": [40, 205, 155],
}
FRACTIONS = {
    "sign": 0.20,
    "door": 0.30,
    "glass-doors": 0.38,
    "chair": 0.48,
    "doorway-1": 0.62,
    "doorway-2": 0.74,
    "terminal": 0.94,
}


def _active_routes(root: Path, map_id: str) -> dict[str, dict[str, Any]]:
    payload = yaml.safe_load((root / "configs" / "routes" / f"{map_id}.yaml").read_text())
    routes = list(payload.get("routes") or []) + list(payload.get("replacement_routes") or [])
    replaced = {str(item["replaces_route_id"]) for item in routes if item.get("replaces_route_id")}
    return {
        str(item["route_id"]): item
        for item in routes
        if item.get("s0_clean_verified") and str(item["route_id"]) not in replaced
    }


def _trace_route(
    root: Path, partition: str, map_id: str, route: dict[str, Any]
) -> tuple[list[tuple[float, float]], np.ndarray, dict[str, Any]]:
    blocked, meta = load_map(root / "data" / partition / map_id / "map.yaml")
    height = blocked.shape[0]
    resolution = float(meta["resolution"])
    grid = inflate(blocked, int(math.ceil(0.22 / resolution)))
    start = world_to_cell(float(route["start"]["x"]), float(route["start"]["y"]), meta, height)
    goal = world_to_cell(float(route["goal"]["x"]), float(route["goal"]["y"]), meta, height)
    field = dijkstra_field(grid, start, resolution)
    if not np.isfinite(field[goal]):
        raise ValueError(f"{route['route_id']}: route is unreachable")
    cells = [goal]
    current = goal
    while current != start:
        row, col = current
        neighbors = []
        for drow, dcol, _ in NEIGHBOURS:
            candidate = row + drow, col + dcol
            if not (0 <= candidate[0] < grid.shape[0] and 0 <= candidate[1] < grid.shape[1]):
                continue
            if grid[candidate] or not np.isfinite(field[candidate]):
                continue
            neighbors.append(candidate)
        lower = [candidate for candidate in neighbors if field[candidate] < field[current] - 1e-9]
        if not lower:
            raise ValueError(f"{route['route_id']}: could not reconstruct shortest route")
        current = min(lower, key=lambda candidate: (field[candidate], candidate))
        cells.append(current)
    path = [cell_to_world(row, col, meta, height) for row, col in reversed(cells)]
    return path, blocked, meta


def _sample(
    path: list[tuple[float, float]],
    fraction: float,
    side: str,
    blocked: np.ndarray,
    metadata: dict[str, Any],
) -> tuple[float, float, float]:
    index = min(len(path) - 2, max(0, int(round(fraction * (len(path) - 1)))))
    x, y = path[index]
    after_x, after_y = path[index + 1]
    tangent = math.atan2(after_y - y, after_x - x)
    direction = 1.0 if side == "left" else -1.0
    for offset in (0.52, 0.42, 0.32, -0.32, -0.42, 0.0):
        signed = direction * offset
        prop_x = x - signed * math.sin(tangent)
        prop_y = y + signed * math.cos(tangent)
        row, col = world_to_cell(prop_x, prop_y, metadata, blocked.shape[0])
        if not (0 <= row < blocked.shape[0] and 0 <= col < blocked.shape[1]):
            continue
        if blocked[row, col]:
            continue
        # Face the route centreline so the marker plane is visible during approach.
        yaw = math.atan2(y - prop_y, x - prop_x) if offset else tangent + math.pi
        return round(prop_x, 4), round(prop_y, 4), round(yaw, 6)
    raise ValueError(f"could not place landmark near path fraction {fraction}")


def _entity(
    entity_id: str,
    region_id: str,
    category: str,
    pose: tuple[float, float, float],
    marker_rgb: list[int],
    route_id: str,
    *,
    attributes: dict[str, str] | None = None,
) -> dict[str, Any]:
    return {
        "entity_id": entity_id,
        "region_id": region_id,
        "category": category,
        "attributes": attributes or {},
        "pose": {"x": pose[0], "y": pose[1], "yaw": pose[2]},
        "covariance": [0.04, 0.0, 0.0, 0.04],
        "marker_rgb": marker_rgb,
        "route_ids": [route_id],
    }


def build(root: Path, plan_path: Path, scene_dir: Path, route_dir: Path) -> tuple[Path, ...]:
    source = plan_path.read_bytes()
    plan = yaml.safe_load(source)
    if plan.get("schema_version") != "landmark-bridge-route-plan/v1":
        raise ValueError("unsupported landmark route plan")
    if plan.get("protected_test_routes_used") is not False:
        raise ValueError("landmark bridge generation must explicitly deny protected test routes")
    rows = list(plan.get("routes") or [])
    if not rows or any(item.get("partition") not in {"development", "validation"} for item in rows):
        raise ValueError("route plan must contain only development/validation rows")
    grouped: dict[str, list[dict[str, Any]]] = {}
    for row in rows:
        grouped.setdefault(str(row["map_id"]), []).append(row)

    made: list[Path] = []
    source_id = "research3-route-plan:" + hashlib.sha256(source).hexdigest()
    for map_id, map_rows in sorted(grouped.items()):
        partition = str(map_rows[0]["partition"])
        if any(str(item["partition"]) != partition for item in map_rows):
            raise ValueError(f"{map_id}: mixed partitions")
        active = _active_routes(root, map_id)
        entities: list[dict[str, Any]] = []
        semantic_routes: list[dict[str, Any]] = []
        for row in sorted(map_rows, key=lambda item: str(item["base_instruction_id"])):
            route_id = str(row["platform_route_id"])
            if route_id not in active:
                raise ValueError(f"{route_id}: not an active clean-S0 Research 1 route")
            path, blocked, metadata = _trace_route(root, partition, map_id, active[route_id])
            short_id = str(row["base_instruction_id"]).removeprefix("base-")
            side = str(row["side"])
            anchor_region = f"{map_id}-{short_id}-anchor-region"
            definitions = (
                ("sign", "sign", {}, CATEGORY_RGB["sign"]),
                ("door", "door", {}, CATEGORY_RGB["door"]),
                ("glass-doors", "glass_doors", {"material": "glass"}, CATEGORY_RGB["glass_doors"]),
                ("chair", "chair", {"color": str(row["chair_color"])}, CHAIR_RGB[str(row["chair_color"])]),
                ("doorway-1", "doorway", {}, CATEGORY_RGB["doorway"]),
                ("doorway-2", "doorway", {}, CATEGORY_RGB["doorway"]),
            )
            for suffix, category, attributes, marker_rgb in definitions:
                entity_id = (
                    str(row["anchor_entity_id"])
                    if suffix == "chair"
                    else f"{map_id}-{short_id}-{suffix}"
                )
                region_id = anchor_region if suffix == "chair" else f"{entity_id}-region"
                entities.append(_entity(
                    entity_id, region_id, category,
                    _sample(path, FRACTIONS[suffix], side, blocked, metadata),
                    marker_rgb, route_id,
                    attributes=attributes,
                ))
            terminal_category = str(row["terminal_category"])
            terminal_region = str(row["terminal_region_id"])
            entities.append(_entity(
                f"{terminal_region}-entity", terminal_region, terminal_category,
                _sample(path, FRACTIONS["terminal"], side, blocked, metadata),
                CATEGORY_RGB[terminal_category], route_id,
            ))
            semantic_routes.append({
                "base_instruction_id": str(row["base_instruction_id"]),
                "platform_route_id": route_id,
                "anchor_region_id": anchor_region,
                "terminal_region_id": terminal_region,
                "prior_risk": 0.0,
                "observation_coverage": 1.0,
                "traversability_observed": True,
                "branch_index": 2,
                "side": side,
                "relation": "past",
            })
        scene_payload = {
            "schema_version": "landmark-scene/v1",
            "map_id": map_id,
            "partition": partition,
            "map_hash": map_hash(root / "data" / partition / map_id),
            "source": source_id,
            "entities": entities,
        }
        scene_path = scene_dir / f"{map_id}.yaml"
        scene_path.parent.mkdir(parents=True, exist_ok=True)
        scene_path.write_text(yaml.safe_dump(scene_payload, sort_keys=False))
        scene = load_landmark_scene(scene_path)
        problems = validate_scene_against_repository(scene, root)
        if problems:
            raise ValueError(f"{scene_path}: " + "; ".join(problems))
        route_payload = {
            "schema_version": "semantic-route-catalog/v1",
            "map_id": map_id,
            "partition": partition,
            "routes": semantic_routes,
        }
        route_path = route_dir / f"{map_id}.yaml"
        route_path.parent.mkdir(parents=True, exist_ok=True)
        route_path.write_text(yaml.safe_dump(route_payload, sort_keys=False))
        made.extend((scene_path, route_path))
    return tuple(made)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--plan", type=Path,
        default=ROOT / "configs" / "landmark_bridge" / "research3_route_plan.yaml",
    )
    parser.add_argument(
        "--scene-dir", type=Path,
        default=ROOT / "configs" / "landmark_bridge" / "scenes",
    )
    parser.add_argument(
        "--route-dir", type=Path,
        default=ROOT / "configs" / "landmark_bridge" / "semantic_routes",
    )
    args = parser.parse_args()
    made = build(ROOT, args.plan, args.scene_dir, args.route_dir)
    for path in made:
        print(path.relative_to(ROOT))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

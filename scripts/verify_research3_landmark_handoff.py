#!/usr/bin/env python3
"""Verify the non-protected Research 3 landmark bridge handoff."""
from __future__ import annotations

import json
from pathlib import Path
import sys

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from rcn.landmark_bridge import (  # noqa: E402
    REQUIRED_CATEGORIES, load_landmark_scene, validate_scene_against_repository,
)


def main() -> int:
    scene_dir = ROOT / "configs" / "landmark_bridge" / "scenes"
    route_dir = ROOT / "configs" / "landmark_bridge" / "semantic_routes"
    scenes = [load_landmark_scene(path) for path in sorted(scene_dir.glob("*.yaml"))]
    problems = [
        f"{scene.map_id}: {problem}"
        for scene in scenes
        for problem in validate_scene_against_repository(scene, ROOT)
    ]
    categories = {entity.category for scene in scenes for entity in scene.entities}
    route_ids = {route for scene in scenes for entity in scene.entities for route in entity.route_ids}
    catalog_route_ids: set[str] = set()
    for path in sorted(route_dir.glob("*.yaml")):
        payload = yaml.safe_load(path.read_text())
        if payload.get("schema_version") != "semantic-route-catalog/v1":
            problems.append(f"{path.name}: invalid semantic route schema")
        if payload.get("partition") not in {"development", "validation"}:
            problems.append(f"{path.name}: protected or invalid partition")
        catalog_route_ids.update(str(item["platform_route_id"]) for item in payload.get("routes") or [])
    if len(scenes) != 9:
        problems.append(f"expected 9 non-protected scene catalogues, found {len(scenes)}")
    if len(route_ids) != 14 or route_ids != catalog_route_ids:
        problems.append("scene and semantic route catalogues do not cover the same 14 routes")
    if categories != REQUIRED_CATEGORIES:
        problems.append("deployed category coverage differs from the Research 3 ontology")
    node = (
        ROOT / "extensions" / "research3_landmark_bridge" /
        "research3_landmark_bridge" / "node.py"
    )
    core = (
        ROOT / "extensions" / "research3_landmark_bridge" /
        "research3_landmark_bridge" / "core.py"
    )
    if "semantic-observation/v1" not in core.read_text() or "/semantic_observations" not in node.read_text():
        problems.append("versioned ROS producer boundary is missing")
    report = {
        "schema_version": "research3-landmark-handoff-report/v1",
        "producer_implemented": not problems,
        "protected_test_routes_used": False,
        "scene_catalogues": len(scenes),
        "semantic_route_catalogues": len(list(route_dir.glob("*.yaml"))),
        "routes": len(route_ids),
        "entities": sum(len(scene.entities) for scene in scenes),
        "categories": sorted(categories),
        "human_calibration_status": "pending_real_capture_and_human_review",
        "problems": problems,
    }
    print(json.dumps(report, indent=2, sort_keys=True))
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())

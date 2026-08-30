from __future__ import annotations

import hashlib
import json
from pathlib import Path
import xml.etree.ElementTree as ET

import numpy as np
import pytest
import yaml

from rcn.landmark_bridge import (
    REQUIRED_CATEGORIES,
    associate_detections,
    detect_color_markers,
    finalize_human_calibration_rows,
    inject_landmark_models,
    load_landmark_scene,
    project_pixel_to_frame,
    validate_scene_against_repository,
)
from scripts.build_research3_landmark_catalogs import build


ROOT = Path(__file__).resolve().parents[1]
SCENES = ROOT / "configs" / "landmark_bridge" / "scenes"
SEMANTIC_ROUTES = ROOT / "configs" / "landmark_bridge" / "semantic_routes"
PLAN = ROOT / "configs" / "landmark_bridge" / "research3_route_plan.yaml"


def test_catalogues_cover_every_non_protected_research3_route_and_category() -> None:
    plan = yaml.safe_load(PLAN.read_text())
    expected_routes = {row["platform_route_id"] for row in plan["routes"]}
    seen_routes: set[str] = set()
    seen_categories: set[str] = set()
    scene_maps: set[str] = set()
    for path in sorted(SCENES.glob("*.yaml")):
        scene = load_landmark_scene(path)
        assert not validate_scene_against_repository(scene, ROOT)
        assert scene.partition in {"development", "validation"}
        assert not scene.map_id.startswith("test_")
        scene_maps.add(scene.map_id)
        seen_categories.update(entity.category for entity in scene.entities)
        seen_routes.update(route for entity in scene.entities for route in entity.route_ids)
    assert seen_routes == expected_routes
    assert seen_categories == REQUIRED_CATEGORIES
    assert scene_maps == {"dev_00", "dev_01", "dev_02", "dev_03", "dev_04", "dev_05",
                          "val_00", "val_01", "val_02"}


def test_semantic_route_catalogues_match_plan_without_evaluator_fields() -> None:
    expected = {
        row["platform_route_id"]: row
        for row in yaml.safe_load(PLAN.read_text())["routes"]
    }
    seen: set[str] = set()
    for path in sorted(SEMANTIC_ROUTES.glob("*.yaml")):
        payload = yaml.safe_load(path.read_text())
        assert payload["schema_version"] == "semantic-route-catalog/v1"
        assert payload["partition"] in {"development", "validation"}
        assert not ({"oracle_goal_pose", "correct_grounding", "future_observations"} & set(payload))
        for route in payload["routes"]:
            plan = expected[route["platform_route_id"]]
            assert route["base_instruction_id"] == plan["base_instruction_id"]
            assert route["terminal_region_id"] == plan["terminal_region_id"]
            assert route["branch_index"] == 2
            assert route["side"] == plan["side"]
            seen.add(route["platform_route_id"])
    assert seen == set(expected)


def test_catalog_generation_is_byte_deterministic(tmp_path: Path) -> None:
    scenes = tmp_path / "scenes"
    routes = tmp_path / "routes"
    build(ROOT, PLAN, scenes, routes)
    for tracked in sorted((*SCENES.glob("*.yaml"), *SEMANTIC_ROUTES.glob("*.yaml"))):
        generated_root = scenes if tracked.parent == SCENES else routes
        assert (generated_root / tracked.name).read_bytes() == tracked.read_bytes()


def test_detector_projects_and_associates_a_catalogued_chair() -> None:
    scene = load_landmark_scene(SCENES / "dev_01.yaml")
    chair = next(entity for entity in scene.entities if entity.category == "chair")
    rgb = np.zeros((30, 30, 3), dtype=np.uint8)
    depth = np.full((30, 30), np.nan, dtype=np.float64)
    rgb[8:22, 9:23] = chair.marker_rgb
    depth[8:22, 9:23] = 2.0
    detections = detect_color_markers(rgb, depth, scene, color_tolerance=5.0, min_pixels=20)
    chair_detection = next(item for item in detections if item.category == "chair")
    camera = np.asarray([[100.0, 0.0, 15.5], [0.0, 100.0, 14.5], [0.0, 0.0, 1.0]])
    point = project_pixel_to_frame(
        chair_detection, camera, np.eye(3), np.asarray([chair.x, chair.y, -2.0])
    )
    observations = associate_detections(
        [chair_detection], [point], scene, maximum_distance_m=0.9
    )
    assert len(observations) == 1
    assert observations[0].entity.entity_id == chair.entity_id
    assert observations[0].entity.region_id.endswith("anchor-region")
    assert 0.0 < observations[0].confidence < 1.0


def test_derivative_world_is_visual_only_and_preserves_base(tmp_path: Path) -> None:
    base = ROOT / "src" / "simulation_worlds" / "worlds" / "dev_01.sdf"
    before = hashlib.sha256(base.read_bytes()).hexdigest()
    output = tmp_path / "dev_01-landmarks.sdf"
    scene = load_landmark_scene(SCENES / "dev_01.yaml")
    inject_landmark_models(base, scene, output)
    assert hashlib.sha256(base.read_bytes()).hexdigest() == before
    tree = ET.parse(output)
    models = [
        model for model in tree.getroot().findall(".//world/model")
        if (model.get("name") or "").startswith("r3_")
    ]
    assert len(models) == len(scene.entities)
    assert all(model.find(".//collision") is None for model in models)
    assert all(model.find(".//plugin[@filename='gz-sim-label-system']") is None for model in models)


def test_calibration_export_requires_real_human_review() -> None:
    row = {
        "schema_version": "landmark-review-task/v1",
        "observation_id": "obs-1",
        "partition": "validation",
        "category": "chair",
        "probability": 0.72,
        "review_status": "pending_human_review",
        "reviewer_id": "",
        "correct": None,
    }
    with pytest.raises(ValueError, match="human verification"):
        finalize_human_calibration_rows([row])
    with pytest.raises(ValueError, match="protected"):
        finalize_human_calibration_rows([{**row, "partition": "test",
                                           "review_status": "human_verified",
                                           "reviewer_id": "reviewer", "correct": 1}])
    output = finalize_human_calibration_rows([
        {**row, "review_status": "human_verified", "reviewer_id": "reviewer", "correct": 1}
    ])
    assert output == ({
        "schema_version": "landmark-calibration-sample/v1",
        "observation_id": "obs-1",
        "partition": "validation",
        "category": "chair",
        "probability": 0.72,
        "correct": 1,
    },)


def test_bridge_is_opt_in_and_never_consumes_segmentation_truth() -> None:
    node = (
        ROOT / "extensions" / "research3_landmark_bridge" /
        "research3_landmark_bridge" / "node.py"
    ).read_text()
    assert "language_nav_interfaces.msg" in node
    assert "/semantic_observations" in node
    assert "/camera/segmentation" not in node
    assert not (ROOT / "src" / "research3_landmark_bridge").exists()
    assert (
        ROOT / "extensions" / "research3_landmark_bridge" /
        "test" / "test_core_import.py"
    ).is_file()
    schema = json.loads(
        (ROOT / "configs" / "landmark_bridge" / "landmark_scene.schema.json").read_text()
    )
    assert schema["properties"]["partition"]["enum"] == ["development", "validation"]

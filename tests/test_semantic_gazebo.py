"""Guards for provenance-safe Gazebo RGB/depth/semantic dataset authoring."""
from __future__ import annotations

import hashlib
import json
import pathlib
import sys
import xml.etree.ElementTree as ET

import yaml

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from rcn.semantic_scenes import MAPS, SPLIT_SEED_BASE, generate_scene  # noqa: E402


def _sensor(root: ET.Element, name: str) -> ET.Element:
    result = root.find(f".//sensor[@name='{name}']")
    assert result is not None
    return result


def test_semantic_camera_is_pixel_aligned_with_rgbd():
    root = ET.parse(ROOT / "src/robot_description/urdf/rcn_waffle.sdf.xacro").getroot()
    rgbd = _sensor(root, "rcn_rgbd")
    labels = _sensor(root, "rcn_semantic_labels")
    assert labels.attrib["type"] == "segmentation"
    assert labels.findtext("camera/segmentation_type") == "semantic"
    for field in ("update_rate", "pose", "gz_frame_id"):
        assert labels.findtext(field) == rgbd.findtext(field)
    for field in ("horizontal_fov", "image/width", "image/height", "clip/near", "clip/far"):
        assert labels.findtext(f"camera/{field}") == rgbd.findtext(f"camera/{field}")


def test_semantic_labels_bridge_is_one_way_and_explicit():
    bridge = yaml.safe_load((ROOT / "src/simulation_worlds/config/bridge.yaml").read_text())
    item = next(entry for entry in bridge if entry.get("ros_topic_name") == "camera/segmentation")
    assert item == {
        "ros_topic_name": "camera/segmentation",
        "gz_topic_name": "camera/segmentation/labels_map",
        "ros_type_name": "sensor_msgs/msg/Image",
        "gz_type_name": "gz.msgs.Image",
        "direction": "GZ_TO_ROS",
    }


def test_semantic_scenes_are_deterministic_and_split_isolated(tmp_path):
    assert set(MAPS["development"]).isdisjoint(MAPS["validation"])
    assert SPLIT_SEED_BASE["development"] != SPLIT_SEED_BASE["validation"]
    first = generate_scene(ROOT, "development", 0, tmp_path / "one")
    second = generate_scene(ROOT, "development", 0, tmp_path / "two")
    for key in ("scene_seed", "map_id", "map_hash", "base_world_sha256", "robot_pose", "props"):
        assert first[key] == second[key]
    assert pathlib.Path(first["world_path"]).read_bytes() == pathlib.Path(second["world_path"]).read_bytes()
    assert first["evaluation_only"] is True
    assert first["map_id"].startswith("dev_")


def test_committed_manifests_exclude_protected_test_and_cover_frozen_maps():
    for split, expected_count in (("development", 60), ("validation", 30)):
        path = ROOT / "data/semantic_gazebo" / split / "manifest.json"
        manifest = json.loads(path.read_text())
        assert manifest["protected_test_read"] is False
        assert manifest["scene_count"] == expected_count
        assert {item["map_id"] for item in manifest["records"]} == set(MAPS[split])
        assert all("/test/" not in item["world_path"] for item in manifest["records"])
        assert all(not pathlib.Path(item["world_path"]).is_absolute() for item in manifest["records"])


def test_evaluator_targets_gazebo_dataset_and_new_checkpoint():
    evaluator = (ROOT / "analysis/06_evaluate_perception.py").read_text()
    assert '"data" / "semantic_gazebo"' in evaluator
    assert '"models" / "semantic" / "g3_gazebo_ensemble"' in evaluator
    assert '"perception_g3_gazebo.json"' in evaluator


def test_systems_use_validated_gazebo_checkpoint_and_temperature():
    calibration = yaml.safe_load(
        (ROOT / "models/semantic/g3_gazebo_ensemble/calibration.yaml").read_text()
    )
    assert calibration["capture_commit_sha"] == "7d709cf6f946e2a1a9b16ea3c34775e2a03d5053"
    assert calibration["protected_data_used"] is False
    assert len(calibration["member_sha256"]) == 5
    assert calibration["member_sha256"] == [
        hashlib.sha256(
            (ROOT / f"models/semantic/g3_gazebo_ensemble/member_{index}.npz").read_bytes()
        ).hexdigest()
        for index in range(5)
    ]
    for stem in ("s1", "s2", "s3"):
        system = yaml.safe_load((ROOT / f"configs/systems/{stem}.yaml").read_text())
        assert system["perception"]["checkpoint"] == "models/semantic/g3_gazebo_ensemble"
        if stem == "s2":
            assert system["calibration"]["temperature"] == calibration["s2"]["temperature"]
        if stem == "s3":
            assert system["calibration"]["temperature"] == calibration["s3"]["temperature"]
            assert system["uncertainty"]["members"] == calibration["s3"]["members"] == 5


def test_navigation_code_does_not_consume_semantic_ground_truth():
    allowed = {
        ROOT / "src/robot_description/urdf/rcn_waffle.sdf.xacro",
        ROOT / "src/robot_description/config/limits.yaml",
        ROOT / "src/simulation_worlds/config/bridge.yaml",
        ROOT / "src/episode_logger/episode_logger/writer.py",
        # Evaluation-only monitor computes outcomes; no navigation node imports it.
        ROOT / "src/episode_logger/episode_logger/monitor.py",
        # Preflight checks label availability but never exposes message contents.
        ROOT / "src/experiment_controller/experiment_controller/preflight.py",
    }
    offenders = []
    for path in (ROOT / "src").rglob("*"):
        if path.is_file() and path.suffix in {".py", ".yaml", ".xml", ".xacro", ".cpp", ".hpp"}:
            if "/camera/segmentation" in path.read_text(errors="ignore") and path not in allowed:
                offenders.append(path.relative_to(ROOT))
    assert not offenders

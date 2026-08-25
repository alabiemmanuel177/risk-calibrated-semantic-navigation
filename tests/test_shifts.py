import json
import pathlib
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src" / "semantic_perception"))

from rcn.shifts import canonical_params, load_shift, prepare_shifted_world
from semantic_perception.camera_shift_node import box_blur, corrupt


ROUTE = {"start": {"x": -3.925, "y": 2.825}, "goal": {"x": -0.575, "y": -0.575}}


def test_all_candidate_parameters_are_concrete():
    for family in ("lighting", "texture", "camera", "novelty", "dynamic", "layout"):
        for severity in (1, 2, 3):
            assert load_shift(ROOT, family, severity)


def test_world_shift_is_byte_deterministic(tmp_path):
    first = tmp_path / "first.sdf"
    second = tmp_path / "second.sdf"
    _, a = prepare_shifted_world(ROOT, "val_00", ROUTE, "novelty", 3, 17, first)
    _, b = prepare_shifted_world(ROOT, "val_00", ROUTE, "novelty", 3, 17, second)
    assert first.read_bytes() == second.read_bytes()
    assert a["object_poses_xy"] == b["object_poses_xy"]
    assert a["world_sha256"] == b["world_sha256"]


def test_clean_and_camera_materialise_evaluation_labels_without_geometry_shift(tmp_path):
    clean, clean_params = prepare_shifted_world(
        ROOT, "val_00", ROUTE, "clean", 0, 2, tmp_path / "clean.sdf"
    )
    camera, camera_params = prepare_shifted_world(
        ROOT, "val_00", ROUTE, "camera", 2, 2, tmp_path / "camera.sdf"
    )
    assert clean is not None and camera is not None
    assert "gz-sim-label-system" in clean.read_text()
    assert "gz-sim-label-system" in camera.read_text()
    assert clean_params["family"] == "clean"
    assert camera_params["motion_blur_px"] == 9


def test_novelty_adds_deterministic_rgbd_visible_lidar_invisible_hazards(tmp_path):
    world, realised = prepare_shifted_world(
        ROOT, "val_00", ROUTE, "novelty", 3, 17, tmp_path / "novelty.sdf"
    )
    root = __import__("xml.etree.ElementTree", fromlist=["ElementTree"]).parse(world)
    models = [m for m in root.findall(".//model") if m.get("name", "").startswith("novelty_low_")]
    assert len(models) == 3
    assert realised["object_size_xyz_m"][2] < realised["lidar_scan_height_m"]
    assert realised["lidar_invisible_by_geometry"] is True
    assert all(model.findtext(".//label") == "5" for model in models)


def test_camera_corruption_is_deterministic_and_shape_preserving():
    image = np.arange(12 * 16 * 3, dtype=np.uint8).reshape(12, 16, 3)
    params = load_shift(ROOT, "camera", 3)
    a = corrupt(image, params, seed=42)
    b = corrupt(image, params, seed=42)
    assert a.shape == image.shape
    assert np.array_equal(a, b)
    assert np.all(a[:, -4:] == 0)


def test_box_blur_rejects_even_kernel():
    try:
        box_blur(np.zeros((4, 4, 3), dtype=np.uint8), 2)
    except ValueError as exc:
        assert "odd" in str(exc)
    else:
        raise AssertionError("even blur kernel was accepted")


def test_shift_params_are_canonical_json():
    encoded = canonical_params({"z": 1, "a": [2, 3]})
    assert encoded == '{"a":[2,3],"z":1}'
    assert json.loads(encoded)["z"] == 1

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


def test_clean_and_camera_do_not_rewrite_world(tmp_path):
    clean, clean_params = prepare_shifted_world(
        ROOT, "val_00", ROUTE, "clean", 0, 2, tmp_path / "clean.sdf"
    )
    camera, camera_params = prepare_shifted_world(
        ROOT, "val_00", ROUTE, "camera", 2, 2, tmp_path / "camera.sdf"
    )
    assert clean is None and camera is None
    assert clean_params["family"] == "clean"
    assert camera_params["motion_blur_px"] == 9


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

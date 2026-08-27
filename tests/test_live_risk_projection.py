"""Geometry and risk invariants for the live RGB-D projection path."""
from __future__ import annotations

import pathlib
import sys

import numpy as np
import yaml

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src" / "semantic_perception"))

from semantic_perception.projection import (  # noqa: E402
    inference_settings, pixel_risk, project_to_rolling_grid, quaternion_matrix,
)


def test_system_ablations_change_only_calibration_and_ensemble_terms():
    systems = {
        stem: yaml.safe_load((ROOT / f"configs/systems/{stem}.yaml").read_text())
        for stem in ("s1", "s2", "s3")
    }
    s1 = inference_settings(systems["s1"])
    s2 = inference_settings(systems["s2"])
    s3 = inference_settings(systems["s3"])
    assert s1 == (1, 1.0, 0.0)
    assert s2[0] == 1 and s2[1] > 1.0 and s2[2] == 0.0
    assert s3[0] == 5 and s3[1] != s2[1] and s3[2] == 0.25


def test_pixel_risk_is_monotonic_in_hazard_and_uncertainty():
    weights = np.asarray([0.0, 1.0, 1.0, 0.2, 0.8, 0.5])
    safer = np.asarray([[[0.8, 0.0, 0.0, 0.2, 0.0, 0.0]]], dtype=np.float32)
    hazardous = np.asarray([[[0.1, 0.8, 0.0, 0.1, 0.0, 0.0]]], dtype=np.float32)
    low = pixel_risk(safer, weights, np.zeros((1, 1)), 0.25)
    high_hazard = pixel_risk(hazardous, weights, np.zeros((1, 1)), 0.25)
    high_uncertainty = pixel_risk(safer, weights, np.ones((1, 1)), 0.25)
    assert high_hazard.item() > low.item()
    assert high_uncertainty.item() > low.item()
    assert 0.0 <= low.item() <= high_hazard.item() <= 1.0


def test_validation_scaled_uncertainty_has_material_frozen_weight():
    weights = np.asarray([0.0, 1.0, 1.0, 0.2, 0.8, 0.5])
    floor = np.asarray([[[1.0, 0, 0, 0, 0, 0]]], dtype=np.float32)
    report = __import__("json").loads(
        (ROOT / "results/derived/uncertainty_scale_v2_0.json").read_text()
    )
    scale = report["mi_p95"]
    system = yaml.safe_load((ROOT / "configs/systems/s3.yaml").read_text())
    assert np.isclose(scale, system["risk"]["uncertainty_scale"])
    at_p95 = pixel_risk(floor, weights, np.asarray([[scale]]), .25, scale)
    above = pixel_risk(floor, weights, np.asarray([[10 * scale]]), .25, scale)
    assert np.isclose(at_p95.item(), .25)
    assert np.isclose(above.item(), .25)


def test_projection_uses_optical_geometry_and_max_aggregation():
    # Both pixels project into the same 1 m cell; conservative aggregation keeps 90.
    risk = np.asarray([[0.2, 0.9]], dtype=np.float32)
    depth = np.asarray([[1.0, 1.0]], dtype=np.float32)
    k = np.asarray([[10.0, 0.0, 0.0], [0.0, 10.0, 0.0], [0.0, 0.0, 1.0]])
    grid, origin = project_to_rolling_grid(
        risk, depth, k, np.eye(3), np.zeros(3), resolution=1.0, width=4, height=4,
    )
    assert origin == (-2.0, -2.0)
    assert grid[2, 2] == 90
    assert np.count_nonzero(grid >= 0) == 1
    assert np.all(grid[grid < 0] == -1)


def test_projection_rejects_invalid_depth_and_quantizes_origin():
    risk = np.ones((1, 3), dtype=np.float32)
    depth = np.asarray([[np.nan, np.inf, 0.01]], dtype=np.float32)
    grid, origin = project_to_rolling_grid(
        risk, depth, np.eye(3), np.eye(3), np.asarray([0.37, -0.22, 0.1]),
        resolution=0.1, width=4, height=4,
    )
    assert np.all(grid == -1)
    assert np.allclose(origin, (0.1, -0.5))


def test_quaternion_rotation_matches_ros_convention():
    # +90 degrees about Z maps optical +X onto map +Y.
    half = np.sqrt(0.5)
    rotation = quaternion_matrix(0.0, 0.0, half, half)
    assert np.allclose(rotation @ np.asarray([1.0, 0.0, 0.0]), [0.0, 1.0, 0.0])

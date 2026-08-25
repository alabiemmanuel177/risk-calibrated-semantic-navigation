"""Pure RGB-D semantic risk projection functions shared by ROS and unit tests."""
from __future__ import annotations

import math

import numpy as np


def inference_settings(system: dict) -> tuple[int, float, float]:
    """Return member count, temperature and uncertainty weight for an ablation."""
    ensemble = system.get("uncertainty", {}).get("method") == "deep_ensemble"
    members = int(system.get("uncertainty", {}).get("members", 1)) if ensemble else 1
    calibrated = system.get("calibration", {}).get("method") == "temperature_scaling"
    temperature = (
        float(system.get("calibration", {}).get("temperature", 1.0))
        if calibrated else 1.0
    )
    lambda_u = float(system.get("risk", {}).get("lambda_u", 0.0)) if ensemble else 0.0
    return members, temperature, lambda_u


def quaternion_matrix(x: float, y: float, z: float, w: float) -> np.ndarray:
    """Return the 3x3 rotation matrix for a normalized ROS quaternion."""
    norm = math.sqrt(x * x + y * y + z * z + w * w)
    if norm < 1e-12:
        raise ValueError("zero-length transform quaternion")
    x, y, z, w = x / norm, y / norm, z / norm, w / norm
    return np.asarray([
        [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
        [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
        [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)],
    ], dtype=np.float64)


def pixel_risk(
    probabilities: np.ndarray,
    class_weights: np.ndarray,
    uncertainty: np.ndarray,
    lambda_u: float,
    uncertainty_scale: float | None = None,
) -> np.ndarray:
    """Protocol R(c) semantic and normalized ensemble-uncertainty terms."""
    probabilities = np.asarray(probabilities, dtype=np.float32)
    class_weights = np.asarray(class_weights, dtype=np.float32)
    uncertainty = np.asarray(uncertainty, dtype=np.float32)
    if probabilities.shape[:-1] != uncertainty.shape:
        raise ValueError("probability and uncertainty shapes disagree")
    if probabilities.shape[-1] != len(class_weights):
        raise ValueError("class weights do not match probability channels")
    hazard = np.sum(probabilities * class_weights, axis=-1)
    # The theoretical log(K) bound made observed ensemble disagreement contribute only
    # ~0.03 percentage points. A validation-only p95 scale makes lambda_u operational:
    # p95 disagreement receives the full frozen weight and larger values saturate.
    scale = math.log(probabilities.shape[-1]) \
        if uncertainty_scale is None else float(uncertainty_scale)
    if not math.isfinite(scale) or scale <= 0:
        raise ValueError("uncertainty_scale must be finite and positive")
    normalized_u = np.clip(uncertainty / scale, 0.0, 1.0)
    return np.clip(hazard + float(lambda_u) * normalized_u, 0.0, 1.0)


def project_to_rolling_grid(
    risk: np.ndarray,
    depth: np.ndarray,
    camera_k: np.ndarray,
    rotation: np.ndarray,
    translation: np.ndarray,
    resolution: float = 0.10,
    width: int = 120,
    height: int = 120,
    min_depth: float = 0.05,
    max_depth: float = 10.0,
) -> tuple[np.ndarray, tuple[float, float]]:
    """Project optical-frame pixels into a conservative map-frame rolling grid.

    Unobserved cells are -1 and repeated observations use maximum risk. The rolling
    origin is snapped to whole cells, preventing temporal smoothing from mixing cell
    indices whenever the robot moves by a sub-cell amount.
    """
    risk = np.asarray(risk, dtype=np.float32)
    depth = np.asarray(depth, dtype=np.float32)
    camera_k = np.asarray(camera_k, dtype=np.float64).reshape(3, 3)
    rotation = np.asarray(rotation, dtype=np.float64).reshape(3, 3)
    translation = np.asarray(translation, dtype=np.float64).reshape(3)
    if risk.shape != depth.shape:
        raise ValueError("risk and depth shapes disagree")
    if resolution <= 0 or width <= 0 or height <= 0:
        raise ValueError("rolling grid dimensions and resolution must be positive")

    valid = np.isfinite(depth) & (depth >= min_depth) & (depth <= max_depth)
    grid = np.full((height, width), -1, dtype=np.int8)
    if not valid.any():
        origin_x = math.floor((translation[0] - width * resolution / 2) / resolution) * resolution
        origin_y = math.floor((translation[1] - height * resolution / 2) / resolution) * resolution
        return grid, (origin_x, origin_y)

    vv, uu = np.nonzero(valid)
    z = depth[vv, uu].astype(np.float64)
    x = (uu - camera_k[0, 2]) * z / camera_k[0, 0]
    y = (vv - camera_k[1, 2]) * z / camera_k[1, 1]
    optical = np.stack((x, y, z), axis=1)
    mapped = optical @ rotation.T + translation

    origin_x = math.floor((translation[0] - width * resolution / 2) / resolution) * resolution
    origin_y = math.floor((translation[1] - height * resolution / 2) / resolution) * resolution
    gx = np.floor((mapped[:, 0] - origin_x) / resolution).astype(np.int64)
    gy = np.floor((mapped[:, 1] - origin_y) / resolution).astype(np.int64)
    inside = (gx >= 0) & (gx < width) & (gy >= 0) & (gy < height)
    if inside.any():
        flat = grid.reshape(-1)
        indices = gy[inside] * width + gx[inside]
        values = np.rint(np.clip(risk[vv, uu][inside], 0.0, 1.0) * 100).astype(np.int8)
        np.maximum.at(flat, indices, values)
    return grid, (origin_x, origin_y)

"""Research 3 landmark bridge primitives.

This module is deliberately independent of ROS so catalogue, detector, projection,
calibration, and derivative-world behavior can be tested without a running graph. The
ROS publisher lives in ``extensions/research3_landmark_bridge`` and adapts these values
to Research 3's ``language_nav_interfaces/msg/SemanticObservation`` message.
"""
from __future__ import annotations

from dataclasses import dataclass
import json
import math
from pathlib import Path
from typing import Any, Iterable
import xml.etree.ElementTree as ET

import numpy as np
import yaml


SCHEMA_VERSION = "landmark-scene/v1"
OBSERVATION_SCHEMA_VERSION = "semantic-observation/v1"
CALIBRATION_SAMPLE_SCHEMA_VERSION = "landmark-calibration-sample/v1"
ALLOWED_PARTITIONS = frozenset({"development", "validation"})
REQUIRED_CATEGORIES = frozenset({
    "chair", "door", "doorway", "glass_doors", "sign",
    "laboratory_entrance", "office_entrance",
})


@dataclass(frozen=True)
class LandmarkEntity:
    entity_id: str
    region_id: str
    category: str
    attributes: dict[str, str]
    x: float
    y: float
    yaw: float
    covariance: tuple[float, float, float, float]
    marker_rgb: tuple[int, int, int]
    route_ids: tuple[str, ...]


@dataclass(frozen=True)
class LandmarkScene:
    schema_version: str
    map_id: str
    partition: str
    map_hash: str
    source: str
    entities: tuple[LandmarkEntity, ...]


@dataclass(frozen=True)
class MarkerDetection:
    category: str
    attributes: dict[str, str]
    marker_rgb: tuple[int, int, int]
    u: float
    v: float
    depth_m: float
    pixels: int
    raw_confidence: float


@dataclass(frozen=True)
class AssociatedObservation:
    entity: LandmarkEntity
    x: float
    y: float
    confidence: float
    pixels: int
    detection: MarkerDetection


def load_landmark_scene(path: str | Path) -> LandmarkScene:
    scene_path = Path(path)
    payload = yaml.safe_load(scene_path.read_text())
    if not isinstance(payload, dict) or payload.get("schema_version") != SCHEMA_VERSION:
        raise ValueError(f"{scene_path}: unsupported landmark scene schema")
    partition = str(payload.get("partition", ""))
    if partition not in ALLOWED_PARTITIONS:
        raise ValueError("landmark scenes are limited to development/validation")
    map_id = str(payload.get("map_id", ""))
    map_hash = str(payload.get("map_hash", ""))
    source = str(payload.get("source", ""))
    if not map_id or not map_hash or not source:
        raise ValueError("map_id, map_hash, and source are required")

    entities: list[LandmarkEntity] = []
    identifiers: set[str] = set()
    palettes: dict[tuple[int, int, int], tuple[str, tuple[tuple[str, str], ...]]] = {}
    for index, item in enumerate(payload.get("entities") or []):
        if not isinstance(item, dict):
            raise ValueError(f"entity[{index}] must be a mapping")
        entity_id = str(item.get("entity_id", ""))
        region_id = str(item.get("region_id", ""))
        category = str(item.get("category", ""))
        attributes = {str(key): str(value) for key, value in (item.get("attributes") or {}).items()}
        if not entity_id or not region_id or category not in REQUIRED_CATEGORIES:
            raise ValueError(f"entity[{index}] has invalid identity/category")
        if entity_id in identifiers:
            raise ValueError(f"duplicate landmark entity_id: {entity_id}")
        identifiers.add(entity_id)
        if category == "chair" and attributes.get("color") not in {"red", "blue", "green", "yellow"}:
            raise ValueError(f"chair {entity_id} requires a supported color attribute")
        pose = item.get("pose") or {}
        covariance = tuple(float(value) for value in item.get("covariance", ()))
        marker_rgb = tuple(int(value) for value in item.get("marker_rgb", ()))
        route_ids = tuple(str(value) for value in item.get("route_ids", ()))
        if len(covariance) != 4 or any(value < 0 or not math.isfinite(value) for value in covariance):
            raise ValueError(f"entity {entity_id} covariance must contain four finite non-negative values")
        if len(marker_rgb) != 3 or any(value < 0 or value > 255 for value in marker_rgb):
            raise ValueError(f"entity {entity_id} marker_rgb must contain three bytes")
        if not route_ids:
            raise ValueError(f"entity {entity_id} must map to at least one route")
        signature = (category, tuple(sorted(attributes.items())))
        if marker_rgb in palettes and palettes[marker_rgb] != signature:
            raise ValueError(f"marker RGB {marker_rgb} maps to multiple semantic signatures")
        palettes[marker_rgb] = signature
        entities.append(LandmarkEntity(
            entity_id=entity_id,
            region_id=region_id,
            category=category,
            attributes=attributes,
            x=float(pose["x"]),
            y=float(pose["y"]),
            yaw=float(pose.get("yaw", 0.0)),
            covariance=covariance,
            marker_rgb=marker_rgb,
            route_ids=route_ids,
        ))
    if not entities:
        raise ValueError("landmark scene must contain entities")
    return LandmarkScene(SCHEMA_VERSION, map_id, partition, map_hash, source, tuple(entities))


def validate_scene_against_repository(scene: LandmarkScene, root: str | Path) -> list[str]:
    """Return cross-artifact problems without reading protected test material."""
    from rcn.map_freeze import map_hash
    from rcn.shortest_path import load_map, world_to_cell

    root = Path(root)
    problems: list[str] = []
    map_dir = root / "data" / scene.partition / scene.map_id
    if not map_dir.is_dir():
        return [f"map directory is missing: {map_dir}"]
    if map_hash(map_dir) != scene.map_hash:
        problems.append("scene map_hash does not match immutable Research 1 map")
    blocked, metadata = load_map(map_dir / "map.yaml")
    for entity in scene.entities:
        row, col = world_to_cell(entity.x, entity.y, metadata, blocked.shape[0])
        if not (0 <= row < blocked.shape[0] and 0 <= col < blocked.shape[1]):
            problems.append(f"entity {entity.entity_id} lies outside the map")
        elif blocked[row, col]:
            problems.append(f"entity {entity.entity_id} lies in occupied map space")
    route_path = root / "configs" / "routes" / f"{scene.map_id}.yaml"
    if not route_path.is_file():
        return problems + [f"route manifest is missing: {route_path}"]
    route_payload = yaml.safe_load(route_path.read_text()) or {}
    routes = list(route_payload.get("routes") or []) + list(route_payload.get("replacement_routes") or [])
    replaced = {str(item.get("replaces_route_id")) for item in routes if item.get("replaces_route_id")}
    active = {
        str(item.get("route_id"))
        for item in routes
        if item.get("s0_clean_verified") and str(item.get("route_id")) not in replaced
    }
    referenced = {route_id for entity in scene.entities for route_id in entity.route_ids}
    missing = sorted(referenced - active)
    if missing:
        problems.append("scene references unavailable active routes: " + ", ".join(missing))
    return problems


def detect_color_markers(
    rgb: np.ndarray,
    depth: np.ndarray,
    scene: LandmarkScene,
    *,
    color_tolerance: float = 38.0,
    min_pixels: int = 18,
) -> tuple[MarkerDetection, ...]:
    """Detect catalogue marker blobs without consuming Gazebo segmentation truth."""
    image = np.asarray(rgb)
    depth_image = np.asarray(depth, dtype=np.float64)
    if image.ndim != 3 or image.shape[2] != 3 or depth_image.shape != image.shape[:2]:
        raise ValueError("RGB and depth shapes must be HxWx3 and HxW")
    if color_tolerance <= 0 or min_pixels < 1:
        raise ValueError("color_tolerance and min_pixels must be positive")

    marker_signatures: dict[tuple[int, int, int], tuple[str, dict[str, str]]] = {}
    for entity in scene.entities:
        marker_signatures[entity.marker_rgb] = (entity.category, entity.attributes)
    detections: list[MarkerDetection] = []
    rgb_float = image.astype(np.float64)
    for marker_rgb, (category, attributes) in sorted(marker_signatures.items()):
        target = np.asarray(marker_rgb, dtype=np.float64)
        distance = np.linalg.norm(rgb_float - target, axis=2)
        mask = distance <= color_tolerance
        for rows, cols in _components(mask, min_pixels):
            valid_depth = depth_image[rows, cols]
            valid_depth = valid_depth[np.isfinite(valid_depth) & (valid_depth > 0.05)]
            if valid_depth.size == 0:
                continue
            mean_distance = float(distance[rows, cols].mean())
            color_score = max(0.0, 1.0 - mean_distance / color_tolerance)
            support_score = min(1.0, len(rows) / float(min_pixels * 4))
            confidence = min(1.0 - 1e-6, max(1e-6, 0.55 * color_score + 0.45 * support_score))
            detections.append(MarkerDetection(
                category=category,
                attributes=dict(attributes),
                marker_rgb=marker_rgb,
                u=float(cols.mean()),
                v=float(rows.mean()),
                depth_m=float(np.median(valid_depth)),
                pixels=len(rows),
                raw_confidence=confidence,
            ))
    return tuple(sorted(detections, key=lambda item: (item.category, item.u, item.v)))


def _components(mask: np.ndarray, minimum: int) -> Iterable[tuple[np.ndarray, np.ndarray]]:
    try:
        from scipy.ndimage import label

        labels, count = label(mask)
        for index in range(1, count + 1):
            rows, cols = np.nonzero(labels == index)
            if len(rows) >= minimum:
                yield rows, cols
        return
    except ImportError:  # pragma: no cover - scipy is locked for this project
        pass
    pending = set(zip(*np.nonzero(mask), strict=True))
    while pending:
        seed = pending.pop()
        stack = [seed]
        component = [seed]
        while stack:
            row, col = stack.pop()
            for candidate in ((row - 1, col), (row + 1, col), (row, col - 1), (row, col + 1)):
                if candidate in pending:
                    pending.remove(candidate)
                    stack.append(candidate)
                    component.append(candidate)
        if len(component) >= minimum:
            rows, cols = zip(*component, strict=True)
            yield np.asarray(rows), np.asarray(cols)


def project_pixel_to_frame(
    detection: MarkerDetection,
    camera_matrix: np.ndarray,
    rotation: np.ndarray,
    translation: np.ndarray,
) -> tuple[float, float, float]:
    """Project an optical-frame RGB-D point through a target-frame transform."""
    matrix = np.asarray(camera_matrix, dtype=np.float64)
    rotation = np.asarray(rotation, dtype=np.float64)
    translation = np.asarray(translation, dtype=np.float64)
    if matrix.shape != (3, 3) or rotation.shape != (3, 3) or translation.shape != (3,):
        raise ValueError("camera/transform matrices have invalid shapes")
    fx, fy = matrix[0, 0], matrix[1, 1]
    cx, cy = matrix[0, 2], matrix[1, 2]
    if fx <= 0 or fy <= 0:
        raise ValueError("camera focal lengths must be positive")
    z = detection.depth_m
    optical = np.asarray(((detection.u - cx) * z / fx, (detection.v - cy) * z / fy, z))
    target = rotation @ optical + translation
    return tuple(float(value) for value in target)


def associate_detections(
    detections: Iterable[MarkerDetection],
    points: Iterable[tuple[float, float, float]],
    scene: LandmarkScene,
    *,
    maximum_distance_m: float = 0.9,
    temperature: float = 1.0,
) -> tuple[AssociatedObservation, ...]:
    if maximum_distance_m <= 0 or temperature <= 0:
        raise ValueError("association radius and temperature must be positive")
    candidates = list(zip(detections, points, strict=True))
    used: set[str] = set()
    observations: list[AssociatedObservation] = []
    for detection, point in sorted(candidates, key=lambda item: -item[0].raw_confidence):
        eligible = [
            entity for entity in scene.entities
            if entity.entity_id not in used
            and entity.category == detection.category
            and entity.attributes == detection.attributes
        ]
        if not eligible:
            continue
        entity = min(eligible, key=lambda item: math.hypot(item.x - point[0], item.y - point[1]))
        error = math.hypot(entity.x - point[0], entity.y - point[1])
        if error > maximum_distance_m:
            continue
        spatial = max(0.0, 1.0 - error / maximum_distance_m)
        raw = min(1.0 - 1e-9, max(1e-9, detection.raw_confidence * (0.7 + 0.3 * spatial)))
        logit = math.log(raw / (1.0 - raw)) / temperature
        confidence = 1.0 / (1.0 + math.exp(-logit))
        used.add(entity.entity_id)
        observations.append(AssociatedObservation(
            entity, point[0], point[1], confidence, detection.pixels, detection
        ))
    return tuple(sorted(observations, key=lambda item: item.entity.entity_id))


def calibration_temperature(path: str | Path | None) -> float:
    if path is None or not str(path):
        return 1.0
    payload = json.loads(Path(path).read_text())
    if payload.get("schema_version") != "landmark-calibration/v1":
        raise ValueError("unsupported landmark calibration artifact")
    if payload.get("deployment_default") != "temperature":
        raise ValueError("bridge currently requires temperature deployment calibration")
    value = float((payload.get("temperature") or {})["temperature"])
    if not math.isfinite(value) or value <= 0:
        raise ValueError("calibration temperature must be finite and positive")
    return value


def inject_landmark_models(base_world: str | Path, scene: LandmarkScene, destination: str | Path) -> Path:
    """Create a derivative visual-only world; never edit a frozen base world."""
    source = Path(base_world)
    target = Path(destination)
    if source.resolve() == target.resolve():
        raise ValueError("landmark overlay destination must differ from the base world")
    tree = ET.parse(source)
    world = tree.getroot().find("world")
    if world is None:
        raise ValueError(f"{source}: missing SDF world")
    world.insert(0, ET.Comment(
        " RESEARCH 3 LANDMARK EXTENSION: visual-only props; frozen Research 1 geometry is unchanged. "
    ))
    for entity in scene.entities:
        world.append(_landmark_model(entity))
    target.parent.mkdir(parents=True, exist_ok=True)
    tree.write(target, encoding="unicode", xml_declaration=True)
    return target


def _landmark_model(entity: LandmarkEntity) -> ET.Element:
    color = " ".join(f"{value / 255.0:.6f}" for value in entity.marker_rgb)
    material = (
        f"<material><ambient>{color} 1</ambient><diffuse>{color} 1</diffuse>"
        "<specular>0 0 0 1</specular></material>"
    )
    neutral = (
        "<material><ambient>0.30 0.30 0.32 1</ambient>"
        "<diffuse>0.30 0.30 0.32 1</diffuse></material>"
    )
    # A single front marker gives the detector one connected component. The neutral
    # silhouette communicates the semantic category without being used as a label.
    if entity.category == "chair":
        shape = (
            f"<visual name='marker'><pose>0 0 0.72 0 0 0</pose><geometry><box>"
            f"<size>0.035 0.48 0.42</size></box></geometry>{material}</visual>"
            f"<visual name='seat'><pose>0.18 0 0.40 0 0 0</pose><geometry><box>"
            f"<size>0.38 0.48 0.08</size></box></geometry>{neutral}</visual>"
        )
    elif entity.category in {"door", "glass_doors"}:
        transparency = "<transparency>0.35</transparency>" if entity.category == "glass_doors" else ""
        shape = (
            f"<visual name='marker'><pose>0 0 1.0 0 0 0</pose><geometry><box>"
            f"<size>0.035 0.64 1.7</size></box></geometry>{material}{transparency}</visual>"
        )
    elif entity.category in {"doorway", "laboratory_entrance", "office_entrance"}:
        shape = "".join((
            f"<visual name='left'><pose>0 0.43 0.85 0 0 0</pose><geometry><box><size>0.035 0.12 1.7</size></box></geometry>{material}</visual>",
            f"<visual name='right'><pose>0 -0.43 0.85 0 0 0</pose><geometry><box><size>0.035 0.12 1.7</size></box></geometry>{material}</visual>",
            f"<visual name='marker'><pose>0 0 1.68 0 0 0</pose><geometry><box><size>0.035 0.98 0.18</size></box></geometry>{material}</visual>",
        ))
    else:
        shape = (
            f"<visual name='marker'><pose>0 0 1.15 0 0 0</pose><geometry><box>"
            f"<size>0.035 0.62 0.42</size></box></geometry>{material}</visual>"
            f"<visual name='post'><pose>0 0 0.55 0 0 0</pose><geometry><cylinder>"
            f"<radius>0.035</radius><length>1.1</length></cylinder></geometry>{neutral}</visual>"
        )
    xml = (
        f"<model name='r3_{entity.entity_id}'><static>true</static>"
        f"<pose>{entity.x:.4f} {entity.y:.4f} 0 0 0 {entity.yaw:.6f}</pose>"
        f"<link name='link'>{shape}</link></model>"
    )
    return ET.fromstring(xml)


def finalize_human_calibration_rows(rows: Iterable[dict[str, Any]]) -> tuple[dict[str, Any], ...]:
    """Normalize reviewed detections while refusing synthetic or incomplete labels."""
    output: list[dict[str, Any]] = []
    identifiers: set[str] = set()
    for index, row in enumerate(rows):
        partition = str(row.get("partition", ""))
        observation_id = str(row.get("observation_id", ""))
        if row.get("schema_version") != "landmark-review-task/v1":
            raise ValueError(f"row[{index}] uses an unsupported review schema")
        if partition not in ALLOWED_PARTITIONS:
            raise ValueError(f"row[{index}] uses a protected/invalid partition")
        if row.get("review_status") != "human_verified" or not str(row.get("reviewer_id", "")):
            raise ValueError(f"row[{index}] lacks human verification provenance")
        if row.get("correct") not in {0, 1, False, True}:
            raise ValueError(f"row[{index}] correct must be binary")
        if not observation_id or observation_id in identifiers:
            raise ValueError("reviewed observation IDs must be non-empty and unique")
        identifiers.add(observation_id)
        probability = float(row["probability"])
        if not 0.0 <= probability <= 1.0:
            raise ValueError(f"row[{index}] probability must be in [0, 1]")
        output.append({
            "schema_version": CALIBRATION_SAMPLE_SCHEMA_VERSION,
            "observation_id": observation_id,
            "partition": partition,
            "category": str(row["category"]),
            "probability": probability,
            "correct": int(row["correct"]),
        })
    if not output:
        raise ValueError("no human-verified calibration rows")
    return tuple(output)

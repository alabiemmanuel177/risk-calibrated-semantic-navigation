"""Deterministic Gazebo-only semantic data scenes built on frozen map geometry."""
from __future__ import annotations

import hashlib
import json
import math
import pathlib
import xml.etree.ElementTree as ET

import numpy as np

from rcn.map_freeze import map_hash
from rcn.shortest_path import inflate, load_map, world_to_cell

SPLIT_SEED_BASE = {"development": 61000, "validation": 71000}
MAPS = {
    "development": [f"dev_{i:02d}" for i in range(1, 6)],
    "validation": [f"val_{i:02d}" for i in range(3)],
}
WIDTH = 640
HEIGHT = 480
HFOV = 1.047


def _sha256(path: pathlib.Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _manifest_path(path: pathlib.Path, root: pathlib.Path) -> str:
    """Use portable repo-relative paths for production, absolute paths for temp tests."""
    resolved = path.resolve()
    try:
        return str(resolved.relative_to(root.resolve()))
    except ValueError:
        return str(resolved)


def _world_xy(x: float, y: float, yaw: float, forward: float, left: float) -> tuple[float, float]:
    return (
        x + forward * math.cos(yaw) - left * math.sin(yaw),
        y + forward * math.sin(yaw) + left * math.cos(yaw),
    )


def choose_stage_pose(map_yaml: pathlib.Path, seed: int) -> tuple[dict, list[dict]]:
    """Choose a free camera wedge and five visible props without changing the map."""
    blocked, meta = load_map(map_yaml)
    h, w = blocked.shape
    resolution = float(meta["resolution"])
    robot_safe = inflate(blocked, math.ceil(0.60 / resolution))
    prop_safe = inflate(blocked, math.ceil(0.48 / resolution))
    ray_safe = inflate(blocked, math.ceil(0.18 / resolution))
    free = np.argwhere(~robot_safe)
    rng = np.random.default_rng(seed)
    order = rng.permutation(len(free))
    layouts = [
        # class, forward, left. Every class occurs in every staged scene.
        (5, 1.35, -0.42),
        (2, 1.75, -0.12),
        (4, 2.05, 0.38),
        (3, 2.45, 0.72),
        (1, 2.85, 0.02),
    ]
    origin_x, origin_y = float(meta["origin"][0]), float(meta["origin"][1])
    for candidate_index in order[: min(len(order), 2500)]:
        row, col = (int(v) for v in free[candidate_index])
        x = origin_x + (col + 0.5) * resolution
        y = origin_y + (h - 1 - row + 0.5) * resolution
        for yaw_index in rng.permutation(24):
            yaw = -math.pi + 2 * math.pi * int(yaw_index) / 24
            props = []
            valid = True
            for class_id, forward, left in layouts:
                px, py = _world_xy(x, y, yaw, forward, left)
                pr, pc = world_to_cell(px, py, meta, h)
                if not (0 <= pr < h and 0 <= pc < w) or prop_safe[pr, pc]:
                    valid = False
                    break
                samples = np.linspace(0.15, 1.0, 18)
                for fraction in samples:
                    sx = x + fraction * (px - x)
                    sy = y + fraction * (py - y)
                    sr, sc = world_to_cell(sx, sy, meta, h)
                    if not (0 <= sr < h and 0 <= sc < w) or ray_safe[sr, sc]:
                        valid = False
                        break
                if not valid:
                    break
                props.append({
                    "class_id": class_id,
                    "x": round(px, 4),
                    "y": round(py, 4),
                    "yaw": round(yaw, 6),
                })
            if valid:
                return ({"x": round(x, 4), "y": round(y, 4), "yaw": round(yaw, 6)}, props)
    raise ValueError(f"{map_yaml}: could not place a clear semantic capture stage")


def _material(ambient: str, transparency: float | None = None) -> str:
    transparent = "" if transparency is None else f"<transparency>{transparency:.2f}</transparency>"
    return f"<material><ambient>{ambient} 1</ambient><diffuse>{ambient} 1</diffuse></material>{transparent}"


def _prop_model(scene_id: str, prop: dict, rng: np.random.Generator) -> ET.Element:
    class_id = int(prop["class_id"])
    name = {1: "fixed", 2: "person", 3: "passage", 4: "glass", 5: "unknown"}[class_id]
    x, y, yaw = prop["x"], prop["y"], prop["yaw"]
    colour_jitter = rng.uniform(0.8, 1.15)
    colours = {
        1: (0.35, 0.42, 0.55), 2: (0.75, 0.22, 0.18),
        3: (0.18, 0.62, 0.32), 4: (0.35, 0.72, 0.82), 5: (0.58, 0.28, 0.68),
    }
    rgb = " ".join(f"{min(1.0, v * colour_jitter):.3f}" for v in colours[class_id])
    if class_id in {1, 5}:
        shape = "box" if class_id == 1 else "sphere"
        geometry = (
            f"<box><size>{rng.uniform(0.42, 0.60):.3f} {rng.uniform(0.42, 0.60):.3f} "
            f"{rng.uniform(0.70, 1.00):.3f}</size></box>"
            if shape == "box" else f"<sphere><radius>{rng.uniform(0.30, 0.43):.3f}</radius></sphere>"
        )
        z = 0.45 if class_id == 1 else 0.38
        visuals = f"<visual name='body'><geometry>{geometry}</geometry>{_material(rgb)}</visual>"
    elif class_id == 2:
        z = 0.0
        visuals = (
            f"<visual name='body'><pose>0 0 0.72 0 0 0</pose><geometry><cylinder><radius>0.19</radius>"
            f"<length>1.15</length></cylinder></geometry>{_material(rgb)}</visual>"
            f"<visual name='head'><pose>0 0 1.43 0 0 0</pose><geometry><sphere><radius>0.22</radius>"
            f"</sphere></geometry>{_material(rgb)}</visual>"
        )
    elif class_id == 3:
        z = 0.0
        visuals = "".join((
            f"<visual name='left'><pose>0 0.43 0.75 0 0 0</pose><geometry><box><size>0.13 0.13 1.5</size></box></geometry>{_material(rgb)}</visual>",
            f"<visual name='right'><pose>0 -0.43 0.75 0 0 0</pose><geometry><box><size>0.13 0.13 1.5</size></box></geometry>{_material(rgb)}</visual>",
            f"<visual name='top'><pose>0 0 1.48 0 0 0</pose><geometry><box><size>0.13 0.99 0.13</size></box></geometry>{_material(rgb)}</visual>",
        ))
    else:
        z = 0.72
        visuals = (
            f"<visual name='panel'><geometry><box><size>0.06 0.72 1.35</size></box></geometry>"
            f"{_material(rgb, 0.55)}</visual>"
        )
    text = (
        f"<model name='dataset_{scene_id}_{name}'><static>true</static>"
        f"<pose>{x} {y} {z} 0 0 {yaw}</pose><link name='link'>{visuals}</link>"
        f"<plugin filename='gz-sim-label-system' name='gz::sim::systems::Label'><label>{class_id}</label></plugin>"
        f"</model>"
    )
    return ET.fromstring(text)


def generate_scene(
    root: pathlib.Path,
    split: str,
    scene_index: int,
    out_dir: pathlib.Path,
) -> dict:
    if split not in SPLIT_SEED_BASE:
        raise ValueError(f"unsupported semantic split {split!r}")
    map_id = MAPS[split][scene_index % len(MAPS[split])]
    seed = SPLIT_SEED_BASE[split] + scene_index
    rng = np.random.default_rng(seed)
    map_dir = root / "data" / split / map_id
    base_world = root / "src" / "simulation_worlds" / "worlds" / f"{map_id}.sdf"
    pose, props = choose_stage_pose(map_dir / "map.yaml", seed)
    tree = ET.parse(base_world)
    world = tree.getroot().find("world")
    if world is None:
        raise ValueError(f"{base_world}: no world element")
    for model in world.findall("model"):
        if model.get("name") == "ground_plane":
            continue
        plugin = ET.fromstring(
            "<plugin filename='gz-sim-label-system' name='gz::sim::systems::Label'><label>1</label></plugin>"
        )
        model.append(plugin)
    for light in world.findall("light"):
        diffuse = light.find("diffuse")
        if diffuse is not None:
            base = rng.uniform(0.45, 1.05) if light.get("name") == "sun" else rng.uniform(0.15, 0.45)
            tint = np.clip(base * rng.uniform(0.88, 1.12, 3), 0, 1)
            diffuse.text = " ".join(f"{value:.3f}" for value in tint) + " 1"
    scene_id = f"{split}_{scene_index:04d}"
    for prop in props:
        world.append(_prop_model(scene_id, prop, rng))
    world.insert(0, ET.Comment(
        " DATASET AUTHORING ONLY: evaluation labels and staged props never enter navigation worlds. "
    ))
    out_dir.mkdir(parents=True, exist_ok=True)
    world_path = out_dir / f"{scene_id}.sdf"
    tree.write(world_path, encoding="unicode", xml_declaration=True)
    return {
        "scene_id": scene_id,
        "split": split,
        "scene_index": scene_index,
        "scene_seed": seed,
        "map_id": map_id,
        "map_hash": map_hash(map_dir),
        "base_world_sha256": _sha256(base_world),
        "world_path": _manifest_path(world_path, root),
        "world_sha256": _sha256(world_path),
        "robot_pose": pose,
        "props": props,
        "camera": {"width": WIDTH, "height": HEIGHT, "horizontal_fov_rad": HFOV},
        "evaluation_only": True,
    }


def write_manifest(root: pathlib.Path, split: str, scenes: int, out_root: pathlib.Path) -> pathlib.Path:
    world_dir = out_root / split / "worlds"
    records = [generate_scene(root, split, index, world_dir) for index in range(scenes)]
    manifest = {
        "format_version": 1,
        "split": split,
        "seed_base": SPLIT_SEED_BASE[split],
        "scene_count": scenes,
        "protected_test_read": False,
        "records": records,
    }
    path = out_root / split / "manifest.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(manifest, indent=2) + "\n")
    return path

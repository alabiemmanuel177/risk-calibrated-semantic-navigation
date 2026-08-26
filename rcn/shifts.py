"""Deterministic single-family distribution-shift preparation.

World treatments are materialised before Gazebo starts.  Camera corruption is applied
at the ROS image boundary by ``semantic_perception.camera_shift_node``.  Keeping this
module free of ROS imports makes treatment resolution unit-testable and ensures the
exact realised parameters can be written into every episode row.
"""
from __future__ import annotations

import json
import pathlib
import subprocess
import xml.etree.ElementTree as ET

import numpy as np
import yaml

from rcn.shortest_path import NEIGHBOURS, cell_to_world, dijkstra_field, inflate, load_map, world_to_cell


SHIFT_FAMILIES = {"clean", "lighting", "texture", "camera", "novelty", "dynamic", "layout"}
LIDAR_SCAN_HEIGHT_M = 0.271


def load_shift(root: pathlib.Path, family: str, severity: int) -> dict:
    if family not in SHIFT_FAMILIES:
        raise ValueError(f"unknown shift family {family!r}")
    if (family == "clean") != (severity == 0):
        raise ValueError("clean must have severity 0 and severity 0 must be clean")
    path = root / "configs" / "shifts" / f"{family}.yaml"
    spec = yaml.safe_load(path.read_text())
    params = (spec.get("severities") or {}).get(severity)
    if params is None:
        raise ValueError(f"{family} has no severity {severity}")
    unresolved = [key for key, value in params.items() if value is None]
    if unresolved:
        raise ValueError(f"unresolved {family} severity {severity}: {', '.join(unresolved)}")
    return dict(params)


def _rgba(text: str) -> tuple[float, float, float, float]:
    values = [float(value) for value in text.split()]
    return tuple((values + [1.0] * 4)[:4])


def _set_colour(element: ET.Element, rgb: tuple[float, float, float]) -> None:
    element.text = " ".join(f"{max(0.0, min(1.0, c)):.4f}" for c in rgb) + " 1"


def _box_model(name: str, x: float, y: float, size: tuple[float, float, float],
               colour: tuple[float, float, float], static: bool = True,
               class_id: int = 1) -> ET.Element:
    dx, dy, dz = size
    return ET.fromstring(f"""
      <model name="{name}"><static>{str(static).lower()}</static>
        <pose>{x:.4f} {y:.4f} {dz / 2:.4f} 0 0 0</pose><link name="link">
          <collision name="collision"><geometry><box><size>{dx} {dy} {dz}</size></box></geometry></collision>
          <visual name="visual"><geometry><box><size>{dx} {dy} {dz}</size></box></geometry>
            <material><ambient>{colour[0]} {colour[1]} {colour[2]} 1</ambient>
            <diffuse>{colour[0]} {colour[1]} {colour[2]} 1</diffuse></material>
          </visual>
        </link>
        <plugin filename="gz-sim-label-system" name="gz::sim::systems::Label">
          <label>{class_id}</label>
        </plugin>
      </model>""")


def _label_navigation_world(world: ET.Element) -> None:
    """Attach evaluation labels to every base-world visual.

    Labels are rendered by a separate camera and are never visible to the planner.
    Ground is traversable class 0; the generated map's walls and fixed objects are
    class 1. Shift-specific objects declare their own labels when they are created.
    """
    for model in world.findall("model"):
        if model.find(".//plugin[@filename='gz-sim-label-system']") is not None:
            continue
        class_id = 0 if model.get("name") == "ground_plane" else 1
        if model.find("link") is None:
            continue
        plugin = ET.SubElement(
            model, "plugin", filename="gz-sim-label-system",
            name="gz::sim::systems::Label",
        )
        ET.SubElement(plugin, "label").text = str(class_id)


def _route_points(root: pathlib.Path, map_id: str, route: dict, count: int,
                  rng: np.random.Generator) -> list[tuple[float, float]]:
    """Select free cells on a shortest feasible map path, never a line through a wall."""
    split = {"dev": "development", "val": "validation", "test": "test"}[map_id.split("_", 1)[0]]
    blocked, meta = load_map(root / "data" / split / map_id / "map.yaml")
    height = blocked.shape[0]
    resolution = float(meta["resolution"])
    grid = inflate(blocked, int(np.ceil(0.22 / resolution)))
    start = world_to_cell(float(route["start"]["x"]), float(route["start"]["y"]), meta, height)
    goal = world_to_cell(float(route["goal"]["x"]), float(route["goal"]["y"]), meta, height)
    field = dijkstra_field(grid, goal, resolution)
    current, cells = start, [start]
    while current != goal and len(cells) < grid.size:
        r, c = current
        candidates = [
            (field[r + dr, c + dc], r + dr, c + dc)
            for dr, dc, _ in NEIGHBOURS
            if 0 <= r + dr < grid.shape[0] and 0 <= c + dc < grid.shape[1]
            and not grid[r + dr, c + dc]
        ]
        _, nr, nc = min(candidates)
        if field[nr, nc] >= field[r, c]:
            raise ValueError(f"could not reconstruct route through {map_id}")
        current = (nr, nc)
        cells.append(current)
    base = np.linspace(0.30, 0.70, count)
    # Seed only selects among nearby path cells; every realised point stays verifiably
    # free on the original map and clear of the endpoints.
    fractions = np.clip(base + rng.uniform(-0.03, 0.03, count), 0.25, 0.75)
    chosen = [cells[min(len(cells) - 1, round(float(frac) * (len(cells) - 1)))]
              for frac in fractions]
    return [cell_to_world(r, c, meta, height) for r, c in chosen]


def _actor(name: str, x: float, y: float, speed: float, phase: float) -> ET.Element:
    distance = 1.6
    duration = distance / max(speed, 0.01)
    return ET.fromstring(f"""
      <actor name="{name}"><pose>{x:.4f} {y:.4f} 0 0 0 {phase:.4f}</pose>
        <link name="link"><collision name="collision"><pose>0 0 0.45 0 0 0</pose>
          <geometry><cylinder><radius>0.22</radius><length>0.9</length></cylinder></geometry>
        </collision><visual name="visual"><pose>0 0 0.45 0 0 0</pose>
          <geometry><cylinder><radius>0.22</radius><length>0.9</length></cylinder></geometry>
          <material><ambient>0.9 0.15 0.12 1</ambient><diffuse>0.9 0.15 0.12 1</diffuse></material>
        </visual></link><script><loop>true</loop><delay_start>0</delay_start>
          <trajectory id="0" type="crossing"><waypoint><time>0</time><pose>0 {-distance/2} 0 0 0 0</pose></waypoint>
            <waypoint><time>{duration:.4f}</time><pose>0 {distance/2} 0 0 0 0</pose></waypoint>
            <waypoint><time>{2*duration:.4f}</time><pose>0 {-distance/2} 0 0 0 0</pose></waypoint>
          </trajectory></script>
        <plugin filename="gz-sim-label-system" name="gz::sim::systems::Label"><label>2</label></plugin>
      </actor>""")


def _base_world(root: pathlib.Path, map_id: str, destination: pathlib.Path) -> pathlib.Path:
    worlds = root / "src" / "simulation_worlds" / "worlds"
    plain = worlds / f"{map_id}.sdf"
    xacro = worlds / f"{map_id}.sdf.xacro"
    if plain.exists():
        destination.write_bytes(plain.read_bytes())
    elif xacro.exists():
        rendered = subprocess.run(
            ["xacro", str(xacro), "headless:=true"], check=True,
            capture_output=True, text=True,
        ).stdout
        destination.write_text(rendered)
    else:
        raise FileNotFoundError(f"no source world for {map_id}")
    return destination


def prepare_shifted_world(root: pathlib.Path, map_id: str, route: dict, family: str,
                          severity: int, seed: int, destination: pathlib.Path,
                          physics: dict | None = None) -> tuple[pathlib.Path | None, dict]:
    """Return a deterministic, evaluation-labeled treatment world and parameters."""
    params = load_shift(root, family, severity)
    realised = {"family": family, "severity": severity, "seed": seed, **params}
    destination.parent.mkdir(parents=True, exist_ok=True)
    _base_world(root, map_id, destination)
    tree = ET.parse(destination)
    world = tree.getroot().find("world")
    if world is None:
        raise ValueError("SDF contains no world")
    if physics is not None:
        # Simulation pacing is provenance, not treatment: it is frozen in
        # configs/sim/physics.yaml (hashed into the campaign lock) and reflected in
        # world_sha256, so it is deliberately kept out of the realised shift
        # parameters that must match the immutable manifest.
        element = ET.SubElement(world, "physics",
                                {"name": "rcn_pacing", "type": "dart"})
        ET.SubElement(element, "max_step_size").text = repr(
            float(physics["max_step_size"]))
        ET.SubElement(element, "real_time_factor").text = repr(
            float(physics["real_time_factor"]))
    _label_navigation_world(world)
    rng = np.random.default_rng(seed)

    if family in {"clean", "camera"}:
        pass
    elif family == "lighting":
        scale = float(params["intensity_scale"])
        # Approximate colour temperature with a fixed, monotone warm/cool tint.  Exact
        # RGB multipliers are recorded, which is more reproducible than renderer-specific
        # Kelvin conversion.
        kelvin = float(params.get("colour_temperature_k", 6500))
        tint = (1.0, min(1.0, 0.82 + kelvin / 36000), min(1.0, 0.62 + kelvin / 17000))
        for light in world.findall("light"):
            for tag in ("diffuse", "specular"):
                node = light.find(tag)
                if node is not None and node.text:
                    old = _rgba(node.text)
                    _set_colour(node, tuple(old[i] * scale * tint[i] for i in range(3)))
        shadow_count = int(params.get("shadow_sources", 0))
        for index, light in enumerate(world.findall("light")):
            cast = light.find("cast_shadows")
            if cast is not None:
                cast.text = "1" if index < shadow_count else cast.text
        glare_count = int(params.get("glare_sources", 0))
        glare_points = _route_points(root, map_id, route, glare_count, rng) if glare_count else []
        for index, (x, y) in enumerate(glare_points):
            colour = (1.0, 0.72, 0.35) if index % 2 == 0 else (0.35, 0.55, 1.0)
            world.append(ET.fromstring(f"""
              <light name="shift_glare_{index}" type="point"><cast_shadows>1</cast_shadows>
                <pose>{x} {y} 1.1 0 0 0</pose><diffuse>{colour[0]} {colour[1]} {colour[2]} 1</diffuse>
                <specular>1 1 1 1</specular><attenuation><range>5</range><constant>0.2</constant>
                  <linear>0.05</linear><quadratic>0.01</quadratic></attenuation></light>"""))
        realised["rgb_tint"] = [round(value, 4) for value in tint]
        realised["glare_poses_xy"] = [[round(x, 4), round(y, 4)] for x, y in glare_points]
    elif family == "texture":
        palettes = {
            "alternate_muted": [(0.30, 0.52, 0.46), (0.58, 0.42, 0.30)],
            "unseen_high_contrast": [(0.08, 0.08, 0.10), (0.92, 0.88, 0.20)],
            "stylised_false_colour": [(0.80, 0.08, 0.72), (0.04, 0.76, 0.90)],
        }
        palette = palettes[str(params["material_set"])]
        materials = world.findall(".//material")
        for index, material in enumerate(materials):
            colour = palette[index % len(palette)]
            for tag in ("ambient", "diffuse"):
                node = material.find(tag)
                if node is not None:
                    _set_colour(node, colour)
        realised["palette_rgb"] = [list(value) for value in palette]
    elif family == "novelty":
        count = int(params["lidar_invisible_obstacle_count"])
        height = float(params["lidar_invisible_height_m"])
        if not 0.04 <= height < LIDAR_SCAN_HEIGHT_M - 0.05:
            raise ValueError("low obstacle must stay physically useful and below LiDAR")
        points = _route_points(root, map_id, route, count, rng)
        for index, (x, y) in enumerate(points):
            # Purple matches the frozen unknown-class training support. The geometry is
            # below the horizontal scan plane but inside RGB-D vertical field of view
            # and the robot's physical swept volume.
            world.append(_box_model(
                f"novelty_low_{index}", x, y, (0.42, 0.24, height),
                (0.58, 0.28, 0.68), class_id=5,
            ))
        realised["object_poses_xy"] = [[round(x, 4), round(y, 4)] for x, y in points]
        realised["object_size_xyz_m"] = [0.42, 0.24, height]
        realised["lidar_scan_height_m"] = LIDAR_SCAN_HEIGHT_M
        realised["lidar_invisible_by_geometry"] = True
    elif family == "layout":
        counts = {"seeded_prop_reposition": 1, "narrow_passage_a": 2,
                  "deceptive_shortcuts_a": 3}
        variant = str(params.get("topology_variant") or params.get("furniture_rearrangement"))
        points = _route_points(root, map_id, route, counts[variant], rng)
        width = max(0.25, 1.15 - float(params.get("min_passage_width_m", 0.9)))
        for index, (x, y) in enumerate(points):
            world.append(_box_model(f"layout_{index}", x, y, (width, 0.8, 0.75),
                                    (0.42, 0.27, 0.12), class_id=1))
        realised["obstacle_poses_xy"] = [[round(x, 4), round(y, 4)] for x, y in points]
        realised["obstacle_width_m"] = round(width, 4)
    elif family == "dynamic":
        points = _route_points(root, map_id, route, int(params["actor_count"]), rng)
        for index, (x, y) in enumerate(points):
            world.append(_actor(f"dynamic_{index}", x, y, float(params["actor_speed_mps"]),
                                float(rng.uniform(-3.14159, 3.14159))))
        realised["actor_origins_xy"] = [[round(x, 4), round(y, 4)] for x, y in points]

    tree.write(destination, encoding="unicode", xml_declaration=True)
    realised["world_sha256"] = __import__("hashlib").sha256(destination.read_bytes()).hexdigest()
    return destination, realised


def canonical_params(params: dict) -> str:
    return json.dumps(params, sort_keys=True, separators=(",", ":"))

"""The simulator world, Nav2 map, and route definition must identify one map."""
import pathlib
import sys

import pytest
import yaml

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src" / "experiment_controller"))

from experiment_controller.run_episode import (  # noqa: E402
    load_route,
    simulation_launch_command,
)


def test_simulator_command_explicitly_selects_requested_world():
    command = simulation_launch_command(
        "val_02", {"x": -1.125, "y": -0.525, "yaw": 1.834194}
    )

    assert "world:=val_02" in command
    assert "x_pose:=-1.125" in command
    assert "y_pose:=-0.525" in command
    assert "yaw:=1.834194" in command


def test_nondefault_world_cannot_silently_fall_back_to_dev_00():
    command = simulation_launch_command("val_01", {"x": 1.0, "y": 2.0})

    assert command.count("world:=val_01") == 1
    assert "world:=dev_00" not in command


def test_shifted_world_path_is_explicit(tmp_path):
    world = tmp_path / "shift.sdf"
    world.write_text("<sdf/>")
    command = simulation_launch_command("val_01", {"x": 1.0, "y": 2.0}, world)
    assert f"world_path:={world.resolve()}" in command


def test_gazebo_has_bounded_extended_sigint_grace():
    launch_source = (
        ROOT / "src" / "simulation_worlds" / "launch" / "sim.launch.py"
    ).read_text()
    assert 'sigterm_timeout="15"' in launch_source


def test_route_definition_map_id_must_match_map_directory(tmp_path, monkeypatch):
    map_dir = tmp_path / "val_01"
    map_dir.mkdir()
    route_dir = tmp_path / "configs" / "routes"
    route_dir.mkdir(parents=True)
    (route_dir / "val_01.yaml").write_text(yaml.safe_dump({
        "map_id": "val_02",
        "routes": [{"route_id": "val_01_r0", "start": {}, "goal": {}}],
    }))
    monkeypatch.setattr(
        "experiment_controller.run_episode.REPO", tmp_path
    )

    with pytest.raises(SystemExit, match="declares map_id='val_02'"):
        load_route(map_dir, "val_01_r0")

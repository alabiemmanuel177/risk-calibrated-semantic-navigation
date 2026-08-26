"""Regression checks for frozen simulation pacing and steady-state scheduling."""
import json
import pathlib
import subprocess
import sys
import xml.etree.ElementTree as ET

import pytest
import yaml

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src" / "experiment_controller"))

from experiment_controller.run_campaign import episode_pacing, run_parallel  # noqa: E402
from experiment_controller.run_episode import (  # noqa: E402
    WALL_TIMEOUT_FACTOR, episode_deadline_reached, load_physics_config,
)
from rcn.shifts import prepare_shifted_world  # noqa: E402


def _route():
    spec = yaml.safe_load((ROOT / "configs" / "routes" / "dev_02.yaml").read_text())
    route = dict(spec["routes"][0])
    route["_map"] = spec
    return route


def test_pacing_injection_is_absent_by_default(tmp_path):
    world_path, realised = prepare_shifted_world(
        ROOT, "dev_02", _route(), "texture", 2, 4242, tmp_path / "plain.sdf")
    world = ET.parse(world_path).getroot().find("world")
    assert world.find("physics[@name='rcn_pacing']") is None
    assert "real_time_factor" not in realised


def test_pacing_injection_writes_the_frozen_physics_block(tmp_path):
    physics = {"max_step_size": 0.001, "real_time_factor": 3.0}
    world_path, realised = prepare_shifted_world(
        ROOT, "dev_02", _route(), "texture", 2, 4242, tmp_path / "paced.sdf",
        physics=physics)
    block = ET.parse(world_path).getroot().find("world/physics[@name='rcn_pacing']")
    assert block is not None
    assert float(block.find("max_step_size").text) == 0.001
    assert float(block.find("real_time_factor").text) == 3.0
    # Pacing is provenance, not treatment: the realised shift parameters that must
    # match the immutable manifest are identical apart from the world hash.
    _, plain = prepare_shifted_world(
        ROOT, "dev_02", _route(), "texture", 2, 4242, tmp_path / "plain.sdf")
    paced = {k: v for k, v in realised.items() if k != "world_sha256"}
    plain = {k: v for k, v in plain.items() if k != "world_sha256"}
    assert paced == plain


def test_physics_config_rejects_nonpositive_step_and_negative_factor(tmp_path, monkeypatch):
    config = tmp_path / "physics.yaml"
    monkeypatch.setattr("experiment_controller.run_episode.PHYSICS_CONFIG", config)
    assert load_physics_config() is None
    config.write_text("max_step_size: 0.001\nreal_time_factor: 3.0\n")
    assert load_physics_config() == {"max_step_size": 0.001, "real_time_factor": 3.0}
    config.write_text("max_step_size: 0\nreal_time_factor: 3.0\n")
    with pytest.raises(ValueError):
        load_physics_config()
    config.write_text("max_step_size: 0.001\nreal_time_factor: -1\n")
    with pytest.raises(ValueError):
        load_physics_config()


def test_episode_deadline_is_simulated_with_a_wall_backstop():
    assert not episode_deadline_reached(10.0, 10.0, timeout_s=240.0)
    # A fast simulator does not shorten the episode: 240 wall seconds at RTF 3 is
    # 720 simulated seconds, but the simulated deadline fires first.
    assert episode_deadline_reached(240.0, 80.0, timeout_s=240.0)
    # A stalled simulator clock cannot hold the episode open forever.
    assert episode_deadline_reached(0.0, WALL_TIMEOUT_FACTOR * 240.0, timeout_s=240.0)
    assert not episode_deadline_reached(239.9, 479.9, timeout_s=240.0)


def test_pacing_line_parses_only_the_exact_evidence_format():
    stdout = "noise\npacing sim=81.344s wall=30.100s rtf=2.702\nwrote row.csv\n"
    assert episode_pacing(stdout) == {"sim": 81.344, "wall": 30.100, "rtf": 2.702}
    assert episode_pacing("pacing sim=broken\n") is None
    assert episode_pacing("") is None


def test_live_bag_scratch_cannot_dirty_the_clean_tree_guard():
    # Steady-state claiming starts episodes while siblings are still recording to
    # results/bag_scratch; those live bags must be invisible to git or the new
    # episode's clean-tree guard refuses (v1.21 six-worker verification failure).
    probe = subprocess.run(
        ["git", "check-ignore", "results/bag_scratch/run-x/data.mcap"],
        cwd=ROOT, capture_output=True, text=True)
    assert probe.returncode == 0


def test_parallel_workers_journal_claims_finishes_and_steady_state(tmp_path, monkeypatch, capsys):
    def fake_run(command, **_kwargs):
        seed = command[command.index("--seed") + 1]
        return subprocess.CompletedProcess(
            command, 0,
            f"pacing sim=60.000s wall=20.000s rtf=3.000\nwrote {seed}.csv\n", "")

    monkeypatch.setattr("experiment_controller.run_campaign.subprocess.run", fake_run)
    monkeypatch.setenv("RCN_MANIFEST_HASH", "manifest")
    rows = [{
        "system_id": "S3", "map_id": "val_00", "route_id": "val_00_r0",
        "shift_family": "clean", "severity": "0", "seed": str(i),
        "shift_params_json": "{}",
    } for i in range(6)]
    assert run_parallel(rows, tmp_path, workers=3, domain_base=60, campaign="paced") == 0

    journal = [json.loads(line) for line in
               (tmp_path / "scheduling_paced.jsonl").read_text().splitlines()]
    claims = [j for j in journal if j["event"] == "claim"]
    finishes = [j for j in journal if j["event"] == "finish"]
    assert len(claims) == 6 and len(finishes) == 6
    assert {j["seed"] for j in finishes} == {str(i) for i in range(6)}
    assert all(j["wrote_row"] and j["pacing"]["rtf"] == 3.0 for j in finishes)
    assert "steady-state: 6 episodes" in capsys.readouterr().out

"""The per-episode Nav2 parameter file must seed AMCL and change nothing else.

Regression: seeding AMCL by publishing /initialpose after bringup deadlocks. The global
costmap blocks on activation waiting for map -> base_link, that transform requires AMCL
to publish map -> odom, and AMCL publishes nothing without an initial pose. The
lifecycle manager timed out after 60 s reporting a planner_server state-change failure,
which looks like a planner fault and is not one.
"""
import pathlib
import sys

import pytest
import yaml

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src" / "experiment_controller"))

from experiment_controller.run_episode import write_episode_params  # noqa: E402

TEMPLATE = ROOT / "configs" / "nav2" / "nav2_common.yaml"


def test_seeds_initial_pose(tmp_path):
    dest = write_episode_params(TEMPLATE, tmp_path / "p.yaml", 1.5, -2.25, 0.7854)
    spec = yaml.safe_load(dest.read_text())
    amcl = spec["amcl"]["ros__parameters"]
    assert amcl["set_initial_pose"] is True
    assert amcl["initial_pose"]["x"] == pytest.approx(1.5)
    assert amcl["initial_pose"]["y"] == pytest.approx(-2.25)
    assert amcl["initial_pose"]["yaw"] == pytest.approx(0.7854)


def test_changes_nothing_but_the_seed(tmp_path):
    """The episode must run the frozen navigation configuration, not a variant of it."""
    original = yaml.safe_load(TEMPLATE.read_text())
    dest = write_episode_params(TEMPLATE, tmp_path / "p.yaml", 0.0, 0.0, 0.0)
    produced = yaml.safe_load(dest.read_text())

    orig_amcl = dict(original["amcl"]["ros__parameters"])
    prod_amcl = dict(produced["amcl"]["ros__parameters"])
    for k in ("set_initial_pose", "initial_pose"):
        prod_amcl.pop(k, None)
        orig_amcl.pop(k, None)
    assert prod_amcl == orig_amcl

    for section in original:
        if section == "amcl":
            continue
        assert produced[section] == original[section], f"{section} was modified"


def test_frozen_velocity_limits_survive(tmp_path):
    dest = write_episode_params(TEMPLATE, tmp_path / "p.yaml", 0.0, 0.0, 0.0)
    spec = yaml.safe_load(dest.read_text())
    mppi = spec["controller_server"]["ros__parameters"]["FollowPath"]
    assert mppi["vx_max"] == pytest.approx(0.35)
    assert mppi["wz_max"] == pytest.approx(1.0)
    vs = spec["velocity_smoother"]["ros__parameters"]
    assert vs["max_velocity"][0] == pytest.approx(0.35)

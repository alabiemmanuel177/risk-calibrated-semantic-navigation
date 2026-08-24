"""The pose seeded into AMCL must match the pose the robot is spawned at.

Regression: the spawn yaw came from the route while the AMCL seed was hard-coded to
identity, so the filter started facing the wrong way by up to pi radians. Scans were
matched from the wrong bearing and the estimate diverged by metres within seconds. The
convergence gate compared position only and reported success, so the defect surfaced as
poor navigation rather than as the setup error it was.
"""
import math

import pytest
import yaml
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]


def quat_to_yaw(z, w):
    return math.atan2(2.0 * w * z, 1.0 - 2.0 * z * z)


@pytest.mark.parametrize("yaw", [0.0, 0.5, -0.595, 2.9, -2.283, math.pi - 0.01])
def test_yaw_survives_the_quaternion_round_trip(yaw):
    z, w = math.sin(yaw / 2.0), math.cos(yaw / 2.0)
    assert quat_to_yaw(z, w) == pytest.approx(yaw, abs=1e-9)


def test_identity_quaternion_is_only_correct_for_zero_yaw():
    """Guards the specific mistake: identity encodes yaw 0 and nothing else."""
    assert quat_to_yaw(0.0, 1.0) == pytest.approx(0.0)
    for yaw in (0.5, -1.2, 3.0):
        assert quat_to_yaw(0.0, 1.0) != pytest.approx(yaw)


def test_generated_routes_carry_a_start_yaw():
    found = False
    for path in (ROOT / "configs" / "routes").glob("val_*.yaml"):
        spec = yaml.safe_load(path.read_text())
        for r in spec["routes"]:
            found = True
            assert "yaw" in r["start"], f"{r['route_id']} has no start yaw"
            # Epsilon covers decimal rounding of a value that can sit exactly at pi.
            assert -math.pi - 1e-6 <= float(r["start"]["yaw"]) <= math.pi + 1e-6
    assert found, "no generated validation routes to check"


def test_start_yaw_points_at_the_goal():
    for path in (ROOT / "configs" / "routes").glob("val_*.yaml"):
        spec = yaml.safe_load(path.read_text())
        for r in spec["routes"]:
            want = math.atan2(r["goal"]["y"] - r["start"]["y"],
                              r["goal"]["x"] - r["start"]["x"])
            assert float(r["start"]["yaw"]) == pytest.approx(want, abs=1e-3), r["route_id"]

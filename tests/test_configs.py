"""Configuration guards. These fail loudly rather than letting a campaign run on
half-specified treatment parameters."""
import pathlib

import yaml

ROOT = pathlib.Path(__file__).resolve().parents[1]
SHIFTS = ROOT / "configs" / "shifts"
SYSTEMS = ROOT / "configs" / "systems"


def test_bt_action_ack_timeout_survives_concurrent_scheduler_delay():
    """Twenty milliseconds caused false follow_path failures under worker load."""
    nav2 = yaml.safe_load((ROOT / "configs" / "nav2" / "nav2_common.yaml").read_text())
    timeout_ms = nav2["bt_navigator"]["ros__parameters"]["default_server_timeout"]
    assert timeout_ms >= 500


def test_all_six_shift_families_exist():
    families = {p.stem for p in SHIFTS.glob("*.yaml")}
    assert {"clean", "lighting", "texture", "camera",
            "novelty", "dynamic", "layout"} <= families


def test_each_shift_has_three_severities():
    for p in SHIFTS.glob("*.yaml"):
        spec = yaml.safe_load(p.read_text())
        if spec["family"] == "clean":
            continue
        assert sorted(spec["severities"]) == [1, 2, 3], p.name


def test_only_amended_novelty_may_be_candidate_before_v1_4_revalidation():
    for path in SHIFTS.glob("*.yaml"):
        status = yaml.safe_load(path.read_text())["status"]
        if path.stem == "novelty" and status == "candidate_v1_4":
            assert (ROOT / "manifests/shift_validation_v1_4.csv").is_file()
        else:
            assert status == "frozen", path.name


def test_all_five_systems_exist():
    assert {p.stem for p in SYSTEMS.glob("*.yaml")} == {"s0", "s1", "s2", "s3", "s4"}


def test_s0_has_no_perception():
    s0 = yaml.safe_load((SYSTEMS / "s0.yaml").read_text())
    assert s0["perception"]["enabled"] is False
    assert s0["costmap"]["semantic_layer_enabled"] is False


def test_only_s4_uses_uncertainty_triggered_recovery():
    for stem in ("s0", "s1", "s2", "s3"):
        spec = yaml.safe_load((SYSTEMS / f"{stem}.yaml").read_text())
        assert spec["recovery"]["uncertainty_triggered"] is False, stem
    s4 = yaml.safe_load((SYSTEMS / "s4.yaml").read_text())
    assert s4["recovery"]["uncertainty_triggered"] is True


def test_s3_cost_range_respects_nav2_reserved_values():
    s3 = yaml.safe_load((SYSTEMS / "s3.yaml").read_text())
    assert s3["risk"]["cost_range"][1] <= 252, "253-255 are reserved by Nav2"


def test_ontology_classes_have_navigation_meaning():
    onto = yaml.safe_load((ROOT / "configs" / "ontology.yaml").read_text())
    for c in onto["classes"]:
        assert 0.0 <= c["hazard_weight"] <= 1.0, c["name"]
    names = [c["name"] for c in onto["classes"]]
    assert len(names) == len(set(names))


def test_traversable_floor_is_free():
    onto = yaml.safe_load((ROOT / "configs" / "ontology.yaml").read_text())
    floor = next(c for c in onto["classes"] if c["name"] == "traversable_floor")
    assert floor["hazard_weight"] == 0.0


def test_test_split_carries_a_do_not_tune_warning():
    assert (ROOT / "data" / "test" / "DO-NOT-TUNE.md").exists()


def test_orphan_patterns_cover_every_nav2_and_sim_process():
    """A named-node kill list stops covering nodes upstream adds later.

    Regression: the teardown listed twelve nav2 node names and omitted route_server,
    waypoint_follower, collision_monitor and opennav_docking. Four orphans survived each
    episode until a stale lifecycle node aborted the next bringup.
    """
    import sys
    sys.path.insert(0, str(ROOT / "src" / "experiment_controller"))
    from experiment_controller.run_episode import ORPHAN_PATTERNS

    # Every nav2 and opennav executable ships under these prefixes, so a prefix match
    # covers nodes that do not exist yet.
    assert any(p.endswith("/nav2_") for p in ORPHAN_PATTERNS)
    assert any(p.endswith("/opennav_") for p in ORPHAN_PATTERNS)
    assert any("gz sim" in p for p in ORPHAN_PATTERNS)
    # The spawner polls forever when the simulator is unreachable.
    assert any("ros_gz_sim" in p for p in ORPHAN_PATTERNS)
    assert any("semantic_perception" in p for p in ORPHAN_PATTERNS)

    nav2_lib = pathlib.Path("/opt/ros/jazzy/lib")
    if nav2_lib.exists():
        missed = [
            d.name for d in nav2_lib.iterdir()
            if d.is_dir() and (d.name.startswith("nav2_") or d.name.startswith("opennav_"))
            and not any(pat.rstrip("_") in f"/opt/ros/jazzy/lib/{d.name}"
                        for pat in ORPHAN_PATTERNS)
        ]
        assert not missed, f"packages not covered by the orphan sweep: {missed}"

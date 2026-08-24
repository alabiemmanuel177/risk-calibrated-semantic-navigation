"""Configuration guards. These fail loudly rather than letting a campaign run on
half-specified treatment parameters."""
import pathlib

import yaml

ROOT = pathlib.Path(__file__).resolve().parents[1]
SHIFTS = ROOT / "configs" / "shifts"
SYSTEMS = ROOT / "configs" / "systems"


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

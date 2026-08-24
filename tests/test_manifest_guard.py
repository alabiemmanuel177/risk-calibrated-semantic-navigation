"""The manifest generator must refuse to emit a campaign while treatment parameters
are still unspecified. This is what prevents an accidental run on placeholder values."""
import importlib.util
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]

spec = importlib.util.spec_from_file_location(
    "make_manifest", ROOT / "analysis" / "00_make_manifest.py"
)
mm = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mm)


def test_unresolved_shift_parameters_are_detected():
    unresolved = mm.check_shifts_resolved(
        ["lighting", "texture", "camera", "novelty", "dynamic", "layout"]
    )
    # At scaffold time every parameter is deliberately null.
    assert unresolved, "expected placeholder nulls to be reported"
    assert any("lighting" in u for u in unresolved)


def test_clean_family_has_nothing_to_resolve():
    assert mm.check_shifts_resolved(["clean"]) == []


def test_campaign_definitions_match_the_protocol():
    assert mm.CAMPAIGNS["pilot"]["seeds"] == 2
    assert mm.CAMPAIGNS["pilot"]["routes"] == 3
    assert mm.CAMPAIGNS["confirmatory"]["seeds"] == 5
    assert mm.CAMPAIGNS["confirmatory"]["routes"] == 6
    assert mm.CAMPAIGNS["confirmatory"]["split"] == "test"
    # S4 is a separate extension campaign, not part of the primary four.
    assert "S4" not in mm.CAMPAIGNS["confirmatory"]["systems"]


def test_confirmatory_episode_count_matches_the_protocol_budget():
    cfg = mm.CAMPAIGNS["confirmatory"]
    maps, routes, seeds = 3, cfg["routes"], cfg["seeds"]
    systems, shifts, sevs = len(cfg["systems"]), len(cfg["shifts"]), len(cfg["severities"])
    clean = systems * maps * routes * seeds
    shifted = systems * shifts * sevs * maps * routes * seeds
    assert clean == 360
    assert shifted == 6480

import json
import pathlib

import yaml

from rcn.map_freeze import active_routes


ROOT = pathlib.Path(__file__).resolve().parents[1]


def test_route_eligibility_evidence_is_complete_and_minimal():
    evidence = json.loads(
        (ROOT / "results" / "derived" / "route_eligibility.json").read_text()
    )
    attempts = evidence["attempts"]
    assert evidence["attempt_count"] == len(attempts) == 48
    assert evidence["eligible_count"] == 45
    assert evidence["collision_count"] == 0
    assert len({item["route_id"] for item in attempts}) == 48
    assert all(item["commit_sha"] == evidence["source_commit_sha"] for item in attempts)
    protected = [item for item in attempts if item["split"] == "test"]
    assert len(protected) == 18
    assert {item["route_id"] for item in protected if not item["eligible"]} == {
        "test_01_r3"
    }


def test_route_specs_match_recorded_eligibility_and_freeze_state():
    evidence = json.loads(
        (ROOT / "results" / "derived" / "route_eligibility.json").read_text()
    )
    attempts = {item["route_id"]: item for item in evidence["attempts"]}
    for map_id in [f"dev_{i:02d}" for i in range(1, 6)] + [f"test_{i:02d}" for i in range(3)]:
        spec = yaml.safe_load((ROOT / "configs" / "routes" / f"{map_id}.yaml").read_text())
        for route in spec["routes"]:
            attempt = attempts[route["route_id"]]
            assert route["s0_clean_verified"] is attempt["eligible"]
            assert route["s0_clean_run_id"] == attempt["run_id"]
            assert route["s0_clean_commit_sha"] == attempt["commit_sha"]
            assert route["s0_clean_terminal_state"] == attempt["terminal_state"]
        campaign = active_routes(
            (spec.get("routes") or []) + (spec.get("replacement_routes") or [])
        )
        assert spec["frozen"] is all(route["s0_clean_verified"] for route in campaign)


def test_replacement_evidence_preserves_failures_and_analysis_sets():
    replacement = json.loads(
        (ROOT / "results" / "derived" / "replacement_eligibility_v1_1.json").read_text()
    )
    assert replacement["attempt_count"] == replacement["eligible_count"] == 3
    assert replacement["collision_count"] == 0
    assert replacement["stopping_rule_exhausted"] is True
    assert replacement["original_failures_preserved"] == [
        "dev_02_r2", "dev_05_r2", "test_01_r3"
    ]
    assert len({item["replacement_route_id"] for item in replacement["attempts"]}) == 3
    sets = json.loads(
        (ROOT / "results" / "derived" / "route_analysis_sets_v1_1.json").read_text()
    )
    assert sets["counts"] == {
        "balanced_development": 30,
        "balanced_test": 18,
        "original_only_development": 28,
        "original_only_test": 17,
    }

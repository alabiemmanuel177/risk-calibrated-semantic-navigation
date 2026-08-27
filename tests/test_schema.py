"""Schema invariants. A malformed row must never reach results/raw."""
import dataclasses
import json

import pytest

from rcn.schema import EpisodeSummary, FIELD_NAMES


def make(**over):
    base = dict(
        run_id="r1", commit_sha="abc123", container_digest="native:test",
        timestamp="2026-08-24T00:00:00Z", system_id="S0", map_id="dev_00",
        route_id="dev_00_r0", seed=0,
        shift_family="clean", severity=0, shift_params_json="{}",
        perception_ckpt="none", calibration_ckpt="none", risk_config_hash="deadbeef",
        terminal_state="success", success=True, collision=False, timeout=False,
        invalid_reason="", duration_s=42.0, path_length_m=12.0, shortest_path_m=10.0,
        spl=10.0 / 12.0,
        minimum_clearance_m=0.4, near_collision_count=0, collision_count=0,
        minimum_lidar_range_m=0.62, minimum_clearance_censored=False, scan_count=100,
        emergency_stop_count=0,
        planning_failures=0, replans=1, recoveries=0, recovery_time_s=0.0,
        localisation_error_mean_m=0.05, localisation_error_max_m=0.2,
        goal_distance_gt_m=0.12,
        host="ws", gpu="cpu", ros_distro="jazzy", gazebo_version="harmonic",
        package_lock_hash="lock", manifest_hash="mhash",
        measurement_version="2.0",
    )
    base.update(over)
    return EpisodeSummary(**base)


def test_wellformed_row_validates():
    assert make().validate() == []


def test_success_and_collision_are_mutually_exclusive():
    p = make(collision=True, collision_count=1).validate()
    assert any("both a success and a disqualifying collision" in x for x in p)


def test_terminal_state_must_agree_with_success_flag():
    assert any("terminal_state" in x for x in make(success=False).validate())


def test_timeout_flag_must_agree():
    assert any("timeout" in x for x in make(timeout=True).validate())


def test_spl_must_match_its_definition():
    assert any("spl" in x for x in make(spl=0.99).validate())


def test_clean_implies_severity_zero():
    p = make(shift_family="clean", severity=2).validate()
    assert any("clean must have severity 0" in x for x in p)


def test_unknown_invalid_reason_rejected():
    p = make(terminal_state="invalid", success=False, invalid_reason="i_felt_like_it").validate()
    assert any("invalid_reason" in x for x in p)


def test_invalid_reason_on_valid_episode_rejected():
    assert any("invalid_reason set" in x for x in make(invalid_reason="simulator_crash").validate())


def test_s0_must_not_report_perception_metrics():
    assert any("miou" in x for x in make(miou=0.7).validate())


def test_semantic_system_requires_checkpoint():
    p = make(system_id="S3", perception_ckpt="none").validate()
    assert any("requires a perception checkpoint" in x for x in p)


def test_missing_provenance_rejected():
    assert any("commit_sha" in x for x in make(commit_sha="").validate())


def test_every_field_is_documented():
    """Gate G2: docs/data_dictionary.md must describe every schema field."""
    import pathlib
    doc = pathlib.Path(__file__).resolve().parents[1] / "docs" / "data_dictionary.md"
    text = doc.read_text()
    undocumented = [f for f in FIELD_NAMES if f"| {f} |" not in text]
    assert not undocumented, f"undocumented fields: {undocumented}"


def test_schema_field_count_is_stable():
    # Changing the schema is allowed, but it must be a deliberate, recorded act.
    assert len(dataclasses.fields(EpisodeSummary)) == 61


def test_spl_is_consistent_with_the_stored_path_length():
    """The row must be internally consistent under recomputation.

    Regression: SPL was computed from a full-precision path length while the row stored
    a rounded one, so recomputing SPL from the stored fields disagreed in the seventh
    decimal place and every otherwise-successful episode was refused at write time.
    """
    from rcn.metrics import spl as compute_spl
    executed = round(2.8000123456, 4)
    row = make(path_length_m=executed, shortest_path_m=2.75,
               spl=compute_spl(True, 2.75, executed))
    assert row.validate() == []


def test_false_arrival_cannot_be_a_success():
    """Nav2 reporting arrival while ground truth disagrees is its own outcome.

    Recording it as success would reward a system for being confidently wrong, which is
    the failure mode the whole study is built to detect.
    """
    p = make(terminal_state="false_arrival", success=True, timeout=False).validate()
    assert any("false_arrival cannot be a success" in x for x in p)


def test_false_arrival_with_success_false_is_valid():
    row = make(terminal_state="false_arrival", success=False, timeout=False,
               spl=0.0, goal_distance_gt_m=3.4)
    assert row.validate() == []


def _v3_s2_bins(pixel_count=2):
    payload = {}
    for count in (10, 15, 20):
        counts = [0] * count
        counts[-1] = pixel_count
        payload[str(count)] = {
            kind: {
                "count": counts,
                "confidence_sum": [0.0] * count,
                "correct_sum": [0.0] * count,
            }
            for kind in ("calibrated", "raw")
        }
    return json.dumps(payload)


def test_v3_s2_requires_and_accepts_h1_sufficient_statistics():
    row = make(
        system_id="S2", perception_ckpt="model", calibration_ckpt="temperature",
        miou=.7, ece=.1, nll=.3, brier=.2, mean_uncertainty=.05,
        p95_uncertainty=.1, inference_latency_ms_median=8.0,
        inference_latency_ms_p95=10.0, missed_frame_rate=0.0,
        raw_ece=.12, raw_nll=.35, raw_brier=.25,
        perception_frame_count=1, perception_pixel_count=2,
        calibration_bins_json=_v3_s2_bins(),
        measurement_snapshot_complete=True,
        teardown_diagnostics_json=json.dumps({
            "bridge_found": 1, "bridge_disappeared_after_signal": 1,
            "forced_kill_count": 0,
        }),
        measurement_version="3.0",
    )
    assert row.validate() == []
    assert any(
        "sufficient statistics" in problem
        for problem in dataclasses.replace(row, calibration_bins_json="").validate()
    )


def test_v3_valid_row_requires_snapshot_before_teardown():
    row = make(
        measurement_version="3.0",
        teardown_diagnostics_json=json.dumps({
            "bridge_found": 1, "bridge_disappeared_after_signal": 1,
            "forced_kill_count": 0,
        }),
    )
    assert any("complete measurement snapshot" in problem for problem in row.validate())

"""Gate G5: an analysis pipeline that cannot detect a corrupted run cannot certify a
clean one. Inject known-bad episodes and confirm validation fails."""
import csv
import hashlib
import importlib.util
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
VALIDATE = ROOT / "analysis" / "01_validate_logs.py"

spec = importlib.util.spec_from_file_location("validate_logs", VALIDATE)
vl = importlib.util.module_from_spec(spec)
spec.loader.exec_module(vl)

from rcn.schema import FIELD_NAMES  # noqa: E402

GOOD = dict(
    run_id="r1", commit_sha="abc", container_digest="native:t",
    timestamp="2026-08-24T00:00:00Z", system_id="S0", map_id="dev_00",
    route_id="dev_00_r0", seed=0, shift_family="clean", severity=0,
    shift_params_json="{}", perception_ckpt="none", calibration_ckpt="none",
    risk_config_hash="dead", terminal_state="success", success=True, collision=False,
    timeout=False, invalid_reason="", duration_s=42.0, path_length_m=12.0,
    shortest_path_m=10.0, spl=10.0 / 12.0, minimum_clearance_m=0.4,
    minimum_lidar_range_m=0.62, minimum_clearance_censored=False, scan_count=100,
    measurement_version="2.0",
    near_collision_count=0, collision_count=0, emergency_stop_count=0,
    planning_failures=0, replans=1, recoveries=0, recovery_time_s=0.0,
    localisation_error_mean_m=0.05, localisation_error_max_m=0.2,
    goal_distance_gt_m=0.12, host="ws",
    gpu="cpu", ros_distro="jazzy", gazebo_version="harmonic",
    package_lock_hash="lock", manifest_hash="mh",
    miou="", ece="", nll="", brier="", mean_uncertainty="", p95_uncertainty="",
    inference_latency_ms_median="", inference_latency_ms_p95="", missed_frame_rate="",
)


def write(tmp_path, rows):
    d = tmp_path / "raw"
    d.mkdir(parents=True, exist_ok=True)
    for i, r in enumerate(rows):
        with (d / f"{i}.csv").open("w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=list(FIELD_NAMES))
            w.writeheader()
            w.writerow({k: r.get(k, "") for k in FIELD_NAMES})
    return d


def write_with_fields(tmp_path, rows, fields):
    d = tmp_path / "raw"
    d.mkdir(parents=True, exist_ok=True)
    for i, row in enumerate(rows):
        with (d / f"{i}.csv").open("w", newline="") as fh:
            writer = csv.DictWriter(fh, fieldnames=list(fields))
            writer.writeheader()
            writer.writerow({key: row.get(key, "") for key in fields})
    return d


def run_validate(results_dir, *extra):
    return subprocess.run(
        [sys.executable, str(VALIDATE), "--results", str(results_dir), *extra],
        capture_output=True, text=True, cwd=ROOT,
    ).returncode


def test_clean_results_pass(tmp_path):
    d = write(tmp_path, [GOOD])
    assert run_validate(d) == 0


def test_measurement_v2_header_may_omit_only_v3_fields(tmp_path):
    legacy_fields = [
        name for name in FIELD_NAMES if name not in vl.V3_ONLY_FIELDS
    ]
    assert run_validate(write_with_fields(tmp_path, [GOOD], legacy_fields)) == 0


def test_measurement_v2_header_still_requires_v2_fields(tmp_path):
    legacy_fields = [
        name for name in FIELD_NAMES
        if name not in vl.V3_ONLY_FIELDS and name != "scan_count"
    ]
    assert run_validate(write_with_fields(tmp_path, [GOOD], legacy_fields)) != 0


def test_measurement_v3_header_requires_v3_fields(tmp_path):
    legacy_fields = [
        name for name in FIELD_NAMES if name not in vl.V3_ONLY_FIELDS
    ]
    row = dict(GOOD, measurement_version="3.0")
    assert run_validate(write_with_fields(tmp_path, [row], legacy_fields)) != 0


def test_duplicate_treatment_cell_is_rejected(tmp_path):
    d = write(tmp_path, [GOOD, dict(GOOD, run_id="r2")])
    assert run_validate(d) != 0


def test_impossible_outcome_is_rejected(tmp_path):
    bad = dict(GOOD, success=True, collision=True, collision_count=1)
    assert run_validate(write(tmp_path, [bad])) != 0


def test_tampered_spl_is_rejected(tmp_path):
    assert run_validate(write(tmp_path, [dict(GOOD, spl=1.0)])) != 0


def test_missing_provenance_is_rejected(tmp_path):
    assert run_validate(write(tmp_path, [dict(GOOD, commit_sha="")])) != 0


def test_unexpected_row_not_in_manifest_is_rejected(tmp_path):
    d = write(tmp_path, [GOOD])
    man = tmp_path / "m.csv"
    with man.open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["system_id", "map_id", "route_id",
                                           "shift_family", "severity", "seed"])
        w.writeheader()
        w.writerow(dict(system_id="S3", map_id="dev_00", route_id="dev_00_r0",
                        shift_family="clean", severity=0, seed=0))
    assert run_validate(d, "--manifest", str(man)) != 0


def test_allow_incomplete_accepts_only_a_manifest_subset(tmp_path):
    man = tmp_path / "m.csv"
    fields = ["system_id", "map_id", "route_id", "shift_family", "severity", "seed"]
    with man.open("w", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields)
        writer.writeheader()
        writer.writerow({key: GOOD[key] for key in fields})
        writer.writerow(dict(system_id="S0", map_id="dev_00", route_id="dev_00_r1",
                             shift_family="clean", severity=0, seed=0))
    digest = hashlib.sha256(man.read_bytes()).hexdigest()
    d = write(tmp_path, [dict(GOOD, manifest_hash=digest)])
    assert run_validate(d, "--manifest", str(man), "--allow-incomplete",
                        "--expect", "1") == 0


def test_expected_count_mismatch_is_rejected(tmp_path):
    assert run_validate(write(tmp_path, [GOOD]), "--expect", "2") != 0


def test_manifest_hash_scopes_a_shared_results_archive(tmp_path):
    man = tmp_path / "m.csv"
    with man.open("w", newline="") as fh:
        fields = ["system_id", "map_id", "route_id", "shift_family", "severity", "seed"]
        writer = csv.DictWriter(fh, fieldnames=fields)
        writer.writeheader()
        writer.writerow({key: GOOD[key] for key in fields})
    digest = hashlib.sha256(man.read_bytes()).hexdigest()
    matching = dict(GOOD, manifest_hash=digest)
    historical = dict(GOOD, run_id="old", seed=99, manifest_hash="another-campaign")
    assert run_validate(write(tmp_path, [matching, historical]),
                        "--manifest", str(man)) == 0


def test_external_interruption_can_exclude_an_immutable_outcome_row(tmp_path):
    d = write(tmp_path, [dict(GOOD, terminal_state="planner_failure", success=False,
                              planning_failures=1, spl=0.0)])
    ledger = tmp_path / "exclusions.log"
    ledger.write_text(
        "2026-08-26T00:00:00Z | r1 | external_interruption | test | host crash\n"
    )
    assert run_validate(d, "--exclusions", str(ledger)) == 0


def test_nonexternal_rule_cannot_exclude_an_immutable_outcome_row(tmp_path):
    d = write(tmp_path, [dict(GOOD, terminal_state="planner_failure", success=False,
                              planning_failures=1, spl=0.0)])
    ledger = tmp_path / "exclusions.log"
    ledger.write_text(
        "2026-08-26T00:00:00Z | r1 | logging_failure | test | forbidden override\n"
    )
    assert run_validate(d, "--exclusions", str(ledger)) != 0

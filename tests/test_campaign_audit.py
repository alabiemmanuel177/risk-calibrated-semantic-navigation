import csv
import hashlib
import importlib.util
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "campaign_audit", ROOT / "analysis" / "09_audit_campaign.py"
)
campaign_audit = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(campaign_audit)


def fixture(tmp_path, *, pre_shutdown_death=False, invalid=False,
            retain_success_bag=False):
    manifest = tmp_path / "m.csv"
    fields = ["campaign_id", *campaign_audit.KEY, "retain_success_bag"]
    item = {
        "campaign_id": "fixture", "system_id": "S1", "map_id": "dev_00",
        "route_id": "dev_00_r0", "shift_family": "lighting", "severity": "1",
        "seed": "0", "retain_success_bag": str(retain_success_bag),
    }
    with manifest.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerow(item)
    digest = hashlib.sha256(manifest.read_bytes()).hexdigest()
    results = tmp_path / "results"
    results.mkdir()
    row = {
        **item, "run_id": "abc", "manifest_hash": digest, "commit_sha": "deadbeef",
        "measurement_version": "2.0",
        "terminal_state": "invalid" if invalid else "success",
        "success": "False" if invalid else "True",
        "invalid_reason": "missing_mandatory_topic_before_goal" if invalid else "",
    }
    with (results / "abc.csv").open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(row))
        writer.writeheader()
        writer.writerow(row)
    common = {
        "worker": 0, "system_id": "S1", "map_id": "dev_00",
        "route_id": "dev_00_r0", "shift_family": "lighting", "severity": "1",
        "seed": "0", "session_id": "session-a",
    }
    journal = results / "scheduling_fixture.jsonl"
    journal.write_text(
        json.dumps({
            "event": "claim", "utc": "2026-08-27T00:00:00+00:00", **common,
        }) + "\n" + json.dumps({
            "event": "finish", "utc": "2026-08-27T00:00:01+00:00", **common,
            "wrote_row": True, "exit": 1 if invalid else 0,
            "wall_s": 4.0, "pacing": {"rtf": 1.4},
        }) + "\n"
    )
    log_dir = tmp_path / "logs" / "abc"
    log_dir.mkdir(parents=True)
    death = "[ERROR] [parameter_bridge-3]: process has died [pid 9, exit code -11, cmd x].\n"
    if pre_shutdown_death:
        sim = death + "[rclcpp]: signal_handler(SIGINT/SIGTERM)\n"
    else:
        sim = "[rclcpp]: signal_handler(SIGINT/SIGTERM)\n" + death
    (log_dir / "sim.log").write_text(sim)
    (log_dir / "controller.log").write_text("sim bridge shutdown found=1 clean=1\n")
    scratch = tmp_path / "scratch"
    scratch.mkdir()
    archive = tmp_path / "archive"
    archive.mkdir()
    if retain_success_bag and not invalid:
        (archive / "abc").mkdir()
    if invalid and not pre_shutdown_death:
        # This fixture's invalid is preflight, so absence of a bag is expected.
        pass
    return manifest, results, journal, tmp_path / "logs", scratch, archive


def test_exact_once_full_key_and_post_shutdown_bridge_defect_pass(tmp_path):
    manifest, results, journal, logs, scratch, archive = fixture(tmp_path)
    report, problems = campaign_audit.audit(
        manifest, results, journal, logs, 1, True, scratch, archive
    )
    assert not problems
    assert report["exact_once_pass"] is True
    assert report["journal"]["full_manifest_key_recorded"] is True
    assert report["teardown_health"]["affected_runs"] == 1


def test_pre_shutdown_death_on_valid_row_fails(tmp_path):
    manifest, results, journal, logs, scratch, archive = fixture(
        tmp_path, pre_shutdown_death=True
    )
    report, problems = campaign_audit.audit(
        manifest, results, journal, logs, 1, True, scratch, archive
    )
    assert problems
    assert report["exact_once_pass"] is False
    assert any("not invalid" in problem for problem in problems)


def test_preflight_invalid_without_started_bag_is_explicitly_accounted(tmp_path):
    manifest, results, journal, logs, scratch, archive = fixture(
        tmp_path, pre_shutdown_death=True, invalid=True
    )
    report, problems = campaign_audit.audit(
        manifest, results, journal, logs, 1, True, scratch, archive
    )
    assert not problems
    assert report["bag_retention"]["preflight_invalid_attempts_before_bag_start"] == ["abc"]


def test_duplicate_result_key_fails_exact_once(tmp_path):
    manifest, results, journal, logs, scratch, archive = fixture(tmp_path)
    duplicate = results / "duplicate.csv"
    duplicate.write_bytes((results / "abc.csv").read_bytes())
    report, problems = campaign_audit.audit(
        manifest, results, journal, logs, 1, True, scratch, archive
    )
    assert problems
    assert report["exact_once_pass"] is False
    assert any("duplicate full keys" in problem for problem in problems)


def test_prospectively_retained_success_bag_is_expected(tmp_path):
    manifest, results, journal, logs, scratch, archive = fixture(
        tmp_path, retain_success_bag=True
    )
    report, problems = campaign_audit.audit(
        manifest, results, journal, logs, 1, True, scratch, archive
    )
    assert not problems
    assert report["bag_retention"]["successful_candidate_bags_expected"] == 1
    assert report["bag_retention"]["successful_candidate_bags_retained"] == 1


def test_missing_prospectively_retained_success_bag_is_rejected(tmp_path):
    manifest, results, journal, logs, scratch, archive = fixture(
        tmp_path, retain_success_bag=True
    )
    (archive / "abc").rmdir()
    report, problems = campaign_audit.audit(
        manifest, results, journal, logs, 1, True, scratch, archive
    )
    assert problems
    assert report["bag_retention"]["unexplained_missing_required_bags"] == ["abc"]
    assert any("required retained bags are missing" in item for item in problems)


def test_unplanned_success_bag_is_rejected(tmp_path):
    manifest, results, journal, logs, scratch, archive = fixture(tmp_path)
    (archive / "abc").mkdir()
    report, problems = campaign_audit.audit(
        manifest, results, journal, logs, 1, True, scratch, archive
    )
    assert problems
    assert report["bag_retention"]["unexpected_archive_entries"] == ["abc"]


def add_declared_no_row_finish(manifest, results, journal, tmp_path):
    with (results / "abc.csv").open() as handle:
        row = next(csv.DictReader(handle))
    common = {
        "worker": 0, "system_id": row["system_id"], "map_id": row["map_id"],
        "route_id": row["route_id"], "shift_family": row["shift_family"],
        "severity": row["severity"], "seed": row["seed"],
        "session_id": "guard-session",
    }
    prefix = (
        json.dumps({
            "event": "claim", "utc": "2026-08-26T23:59:58+00:00", **common,
        }) + "\n" + json.dumps({
            "event": "finish", "utc": "2026-08-26T23:59:59+00:00", **common,
            "wrote_row": False, "exit": 1, "wall_s": .5, "pacing": None,
        }) + "\n"
    )
    journal.write_text(prefix + journal.read_text())
    interruptions = tmp_path / "interruptions.json"
    interruptions.write_text(json.dumps({
        "manifest_sha256": hashlib.sha256(manifest.read_bytes()).hexdigest(),
        "events": [{
            "session_id": "guard-session", "worker": 0,
            "key": {name: row[name] for name in campaign_audit.KEY},
            "wrote_row": False, "immutable_row_created": False,
        }],
    }))
    return interruptions


def test_declared_no_row_guard_refusal_reconciles_without_duplicate_row(tmp_path):
    manifest, results, journal, logs, scratch, archive = fixture(tmp_path)
    interruptions = add_declared_no_row_finish(
        manifest, results, journal, tmp_path
    )
    report, problems = campaign_audit.audit(
        manifest, results, journal, logs, 1, True, scratch, archive,
        interruptions,
    )
    assert not problems
    assert report["journal"]["finishes"] == 2
    assert report["journal"]["immutable_row_finishes"] == 1
    assert report["journal"]["declared_no_row_finishes"] == 1


def test_undeclared_no_row_guard_refusal_fails(tmp_path):
    manifest, results, journal, logs, scratch, archive = fixture(tmp_path)
    add_declared_no_row_finish(manifest, results, journal, tmp_path)
    report, problems = campaign_audit.audit(
        manifest, results, journal, logs, 1, True, scratch, archive
    )
    assert problems
    assert any("undeclared finish wrote no immutable row" in item for item in problems)

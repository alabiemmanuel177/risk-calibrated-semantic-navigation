#!/usr/bin/env python3
"""Audit immutable campaign completion, scheduling, teardown, and bag retention.

The result CSVs are authoritative for exact-once treatment coverage.  Scheduling
journals are audited as per-worker state machines; legacy v1.25 journals omit
system/map/session fields, so recovery boundaries are reported separately rather
than pretending their partial signatures prove full-key uniqueness.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import pathlib
import re
import statistics
from collections import Counter
from datetime import datetime

KEY = ("system_id", "map_id", "route_id", "shift_family", "severity", "seed")
LEGACY_JOURNAL_KEY = ("route_id", "shift_family", "severity", "seed")
DEATH = re.compile(
    r"\[ERROR\] \[([^\]]+)\]: process has died "
    r"\[pid \d+, exit code ([^,]+),"
)
PREFLIGHT_WITHOUT_BAG = {
    "missing_mandatory_topic_before_goal",
    "manifest_mismatch",
    "spawn_in_collision",
    "spawn_outside_tolerance",
}


def row_key(record: dict, fields: tuple[str, ...] = KEY) -> tuple[str, ...]:
    return tuple(str(record.get(name, "")) for name in fields)


def truthy(value) -> bool:
    return str(value).strip().lower() in {"1", "true", "yes"}


def read_interruption_declarations(
    path: pathlib.Path | None, manifest_hash: str,
) -> tuple[set[tuple[str, int, tuple[str, ...]]], list[str]]:
    """Load explicitly declared scheduler finishes that created no immutable row."""
    if path is None:
        return set(), []
    problems: list[str] = []
    try:
        payload = json.loads(path.read_text())
    except Exception as exc:  # noqa: BLE001
        return set(), [f"could not read interruption declarations: {exc}"]
    if payload.get("manifest_sha256") != manifest_hash:
        problems.append("interruption declarations do not match the manifest hash")
    declarations: set[tuple[str, int, tuple[str, ...]]] = set()
    for index, event in enumerate(payload.get("events", []), 1):
        try:
            signature = row_key(event["key"])
            marker = (str(event["session_id"]), int(event["worker"]), signature)
        except (KeyError, TypeError, ValueError) as exc:
            problems.append(f"interruption declaration {index} is malformed: {exc}")
            continue
        if any(not value for value in signature):
            problems.append(f"interruption declaration {index} lacks a full key")
        if event.get("wrote_row") is not False \
                or event.get("immutable_row_created") is not False:
            problems.append(
                f"interruption declaration {index} does not describe a no-row finish"
            )
        if marker in declarations:
            problems.append(f"duplicate interruption declaration {index}")
        declarations.add(marker)
    return declarations, problems


def read_single_row_csvs(
    root: pathlib.Path,
) -> tuple[list[dict], list[str], list[str]]:
    rows: list[dict] = []
    problems: list[str] = []
    empty_artifacts: list[str] = []
    for path in sorted(root.glob("*.csv")):
        if path.stat().st_size == 0:
            empty_artifacts.append(path.name)
            continue
        with path.open() as handle:
            values = list(csv.DictReader(handle))
        if len(values) != 1:
            problems.append(f"{path}: expected one immutable row, found {len(values)}")
            continue
        rows.append(dict(values[0], _file=str(path)))
    return rows, problems, empty_artifacts


def read_execution_deviations(
    path: pathlib.Path | None, manifest_hash: str,
) -> tuple[dict[tuple[str, ...], int], set[str], set[str], list[str]]:
    """Load the outcome-independent recovery deviations frozen before analysis."""
    if path is None:
        return {}, set(), set(), []
    problems: list[str] = []
    try:
        payload = json.loads(path.read_text())
    except Exception as exc:  # noqa: BLE001
        return {}, set(), set(), [f"could not read execution deviations: {exc}"]
    if payload.get("manifest_sha256") != manifest_hash:
        problems.append("execution deviations do not match the manifest hash")
    repeated: dict[tuple[str, ...], int] = {}
    for index, item in enumerate(payload.get("reexecuted_keys", []), 1):
        try:
            signature = row_key(item["key"])
            finish_count = int(item["journal_finish_count"])
        except (KeyError, TypeError, ValueError) as exc:
            problems.append(f"execution deviation {index} is malformed: {exc}")
            continue
        if any(not value for value in signature) or finish_count < 2:
            problems.append(f"execution deviation {index} has an invalid key/count")
        if signature in repeated:
            problems.append(f"duplicate execution deviation {index}")
        repeated[signature] = finish_count
    empty = {str(value) for value in payload.get("empty_csv_artifacts", [])}
    archive = {str(value) for value in payload.get("allowed_archive_entries", [])}
    return repeated, empty, archive, problems


def _parse_utc(record: dict, line_number: int, problems: list[str]) -> datetime | None:
    try:
        value = datetime.fromisoformat(str(record["utc"]))
    except (KeyError, TypeError, ValueError) as exc:
        problems.append(f"journal line {line_number}: invalid utc: {exc}")
        return None
    if value.tzinfo is None:
        problems.append(f"journal line {line_number}: utc timestamp lacks timezone")
        return None
    return value


def journal_audit(
    path: pathlib.Path,
    workers: int,
    expected_finishes: int,
    require_full_key: bool = False,
    declared_no_row: set[tuple[str, int, tuple[str, ...]]] | None = None,
    declared_reexecutions: dict[tuple[str, ...], int] | None = None,
) -> tuple[dict, list[str]]:
    """Audit claim/finish ordering without overstating a legacy journal's identity."""
    active: dict[int, tuple[str, ...]] = {}
    active_session: str | None = None
    claims = finishes = immutable_finishes = 0
    per_worker_claims: Counter = Counter()
    exits: Counter = Counter()
    claim_signatures: Counter = Counter()
    finish_signatures: Counter = Counter()
    walls: list[float] = []
    rtfs: list[float] = []
    recovery_boundaries: list[dict] = []
    interrupted_claims: list[tuple[str, ...]] = []
    previous_utc: datetime | None = None
    previous_record: dict | None = None
    problems: list[str] = []
    declared_no_row = declared_no_row or set()
    declared_reexecutions = declared_reexecutions or {}
    matched_no_row: set[tuple[str, int, tuple[str, ...]]] = set()
    recovered_torn_prefixes: list[dict] = []
    fields = KEY if require_full_key else LEGACY_JOURNAL_KEY

    for line_number, raw_line in enumerate(path.read_bytes().splitlines(), 1):
        nul_prefix_bytes = len(raw_line) - len(raw_line.lstrip(b"\0"))
        if nul_prefix_bytes:
            recovered_torn_prefixes.append({
                "line": line_number, "nul_prefix_bytes": nul_prefix_bytes,
            })
        line = raw_line.lstrip(b"\0").decode(errors="replace")
        try:
            record = json.loads(line)
        except Exception as exc:  # noqa: BLE001
            problems.append(f"journal line {line_number}: invalid JSON: {exc}")
            continue
        worker = record.get("worker")
        if not isinstance(worker, int) or not 0 <= worker < workers:
            problems.append(f"journal line {line_number}: invalid worker {worker!r}")
            continue
        utc = _parse_utc(record, line_number, problems)
        if utc is None:
            continue
        if previous_utc is not None and utc < previous_utc:
            problems.append(f"journal line {line_number}: timestamp moved backwards")
        signature = row_key(record, fields)
        if require_full_key and any(not value for value in signature):
            problems.append(f"journal line {line_number}: event lacks full manifest key")

        session = str(record.get("session_id") or "legacy")
        if active_session is None:
            active_session = session
        elif session != active_session:
            interrupted_claims.extend(active.values())
            recovery_boundaries.append({
                "line": line_number,
                "utc": record["utc"],
                "from_session": active_session,
                "to_session": session,
                "interrupted_workers": sorted(active),
            })
            active.clear()
            active_session = session

        event = record.get("event")
        if event == "claim":
            gap_s = (utc - previous_utc).total_seconds() if previous_utc else 0.0
            # v1.25 has no session identifier.  A long quiet interval after a finish
            # and before a new claim is recorded as a supervisor recovery segment.
            if (
                session == "legacy" and not active and previous_record is not None
                and previous_record.get("event") == "finish" and gap_s >= 300
            ):
                recovery_boundaries.append({
                    "line": line_number,
                    "utc": record["utc"],
                    "quiet_gap_s": gap_s,
                    "prior_stop_exit": previous_record.get("exit"),
                    "interrupted_workers": [],
                })
            if worker in active:
                # A legacy reboot can only be inferred when the worker index is reused
                # after a long quiet interval.  Anything faster is a true double claim.
                if session == "legacy" and gap_s >= 300:
                    interrupted_claims.extend(active.values())
                    recovery_boundaries.append({
                        "line": line_number,
                        "utc": record["utc"],
                        "quiet_gap_s": gap_s,
                        "interrupted_workers": sorted(active),
                    })
                    active.clear()
                else:
                    problems.append(
                        f"journal line {line_number}: worker {worker} claimed while active"
                    )
            active[worker] = signature
            claims += 1
            per_worker_claims[worker] += 1
            claim_signatures[signature] += 1
        elif event == "finish":
            finishes += 1
            expected = active.pop(worker, None)
            if expected is None:
                problems.append(f"journal line {line_number}: finish without active claim")
            elif expected != signature:
                problems.append(
                    f"journal line {line_number}: finish {signature} != claim {expected}"
                )
            if record.get("wrote_row") is True:
                immutable_finishes += 1
                finish_signatures[signature] += 1
            else:
                marker = (session, worker, signature)
                if marker in declared_no_row:
                    matched_no_row.add(marker)
                else:
                    problems.append(
                        f"journal line {line_number}: undeclared finish wrote no immutable row"
                    )
            if not isinstance(record.get("exit"), int):
                problems.append(f"journal line {line_number}: finish lacks integer exit")
            exits[str(record.get("exit"))] += 1
            if isinstance(record.get("wall_s"), (int, float)):
                walls.append(float(record["wall_s"]))
            pacing = record.get("pacing") or {}
            if isinstance(pacing.get("rtf"), (int, float)):
                rtfs.append(float(pacing["rtf"]))
        else:
            problems.append(f"journal line {line_number}: unknown event {event!r}")
        previous_utc = utc
        previous_record = record

    if active:
        problems.append(f"journal has unfinished workers {sorted(active)}")
    if claims != finishes + len(interrupted_claims):
        problems.append(
            "claims do not reconcile with finishes plus recovery-interrupted claims: "
            f"{claims}/{finishes}/{len(interrupted_claims)}"
        )
    undeclared_missing = declared_no_row - matched_no_row
    if undeclared_missing:
        problems.append(
            f"{len(undeclared_missing)} interruption declarations have no journal finish"
        )
    declared_extra_finishes = sum(
        count - 1 for count in declared_reexecutions.values()
    )
    if immutable_finishes != expected_finishes + declared_extra_finishes:
        problems.append(
            f"journal immutable finishes {immutable_finishes} != expected "
            f"{expected_finishes} plus {declared_extra_finishes} declared reexecutions"
        )
    if require_full_key:
        duplicate_finished = {
            signature: count for signature, count in finish_signatures.items()
            if count != declared_reexecutions.get(signature, 1)
        }
        if duplicate_finished:
            problems.append(f"full manifest keys have non-unit finish counts: {duplicate_finished}")
        missing_declarations = set(declared_reexecutions) - set(finish_signatures)
        if missing_declarations:
            problems.append(
                f"declared reexecutions absent from journal: {sorted(missing_declarations)}"
            )

    return {
        "identity_fields": list(fields),
        "full_manifest_key_recorded": require_full_key,
        "claims": claims,
        "finishes": finishes,
        "immutable_row_finishes": immutable_finishes,
        "declared_no_row_finishes": len(matched_no_row),
        "claims_per_worker": dict(sorted(per_worker_claims.items())),
        "exit_codes": dict(sorted(exits.items())),
        "execution_segments": len(recovery_boundaries) + 1,
        "recovery_boundaries": recovery_boundaries,
        "interrupted_unwritten_claims": len(interrupted_claims),
        "declared_reexecuted_keys": len(declared_reexecutions),
        "recovered_torn_prefixes": recovered_torn_prefixes,
        "wall_s_median": statistics.median(walls) if walls else None,
        "achieved_rtf_median": statistics.median(rtfs) if rtfs else None,
    }, problems


def teardown_audit(rows: list[dict], logs: pathlib.Path) -> tuple[dict, list[str]]:
    death_codes: Counter = Counter()
    death_components: Counter = Counter()
    affected: list[str] = []
    post_shutdown_defects: list[dict] = []
    pre_shutdown_invalid_failures: list[dict] = []
    problems: list[str] = []
    for row in rows:
        run_id = row.get("run_id", "")
        sim_path = logs / run_id / "sim.log"
        controller_path = logs / run_id / "controller.log"
        if not sim_path.exists() or not controller_path.exists():
            problems.append(f"{run_id}: missing simulator/controller log")
            continue
        sim = sim_path.read_text(errors="replace")
        controller = controller_path.read_text(errors="replace")
        marker = sim.find("signal_handler(SIGINT/SIGTERM)")
        deaths = [
            (match.start(), match.group(1), match.group(2))
            for match in DEATH.finditer(sim)
        ]
        if deaths:
            affected.append(run_id)
        for position, component, code in deaths:
            death_components[component] += 1
            death_codes[code] += 1
            snapshot_then_fallback = (
                truthy(row.get("measurement_snapshot_complete"))
                and "measurement snapshot complete" in controller
                and "Nav2 lifecycle shutdown failed; using signal fallback" in controller
                and component.startswith("gz-")
            )
            before_shutdown = (marker < 0 or position < marker) and not snapshot_then_fallback
            detail = {"run_id": run_id, "component": component, "exit_code": code}
            if before_shutdown:
                if row.get("terminal_state") == "invalid":
                    pre_shutdown_invalid_failures.append(
                        dict(detail, invalid_reason=row.get("invalid_reason"))
                    )
                else:
                    problems.append(
                        f"{run_id}: {component} exit {code} preceded intentional "
                        "shutdown but the immutable row is not invalid"
                    )
            elif code != "0":
                post_shutdown_defects.append(detail)
        if any(component.startswith("parameter_bridge") for _, component, _ in deaths):
            if "sim bridge shutdown found=1" not in controller:
                problems.append(f"{run_id}: bridge death lacks controller shutdown ordering")

    return {
        "affected_runs": len(affected),
        "affected_run_ids": sorted(affected),
        "death_exit_codes": dict(sorted(death_codes.items())),
        "death_components": dict(sorted(death_components.items())),
        "post_shutdown_nonzero_exits": post_shutdown_defects,
        "pre_shutdown_failures_reconciled_to_invalid_rows": pre_shutdown_invalid_failures,
        "valid_rows_with_pre_shutdown_process_death": 0 if not problems else None,
    }, problems


def bag_audit(
    rows: list[dict], manifest: list[dict], scratch: pathlib.Path | None,
    archive: pathlib.Path | None, allowed_archive: set[str] | None = None,
) -> tuple[dict, list[str]]:
    problems: list[str] = []
    failed = {row["run_id"]: row for row in rows if not truthy(row.get("success"))}
    results_by_key = {row_key(row): row for row in rows}
    retained_candidate_keys = {
        row_key(row) for row in manifest if truthy(row.get("retain_success_bag"))
    }
    retained_successes = {
        result["run_id"]
        for key in retained_candidate_keys
        if (result := results_by_key.get(key)) is not None
        and truthy(result.get("success"))
    }
    expected_archive = set(failed) | retained_successes
    scratch_items = sorted(path.name for path in scratch.iterdir()) if scratch and scratch.exists() else []
    archive_items = {path.name for path in archive.iterdir()} if archive and archive.exists() else set()
    allowed_archive = allowed_archive or set()
    unexpected = sorted(archive_items - expected_archive - allowed_archive)
    missing = sorted(expected_archive - archive_items)
    allowed_no_bag = sorted(
        run_id for run_id in missing
        if run_id in failed
        and failed[run_id].get("terminal_state") == "invalid"
        and failed[run_id].get("invalid_reason") in PREFLIGHT_WITHOUT_BAG
    )
    unexplained_missing = sorted(set(missing) - set(allowed_no_bag))
    if scratch_items:
        problems.append(f"active bag scratch is not empty ({len(scratch_items)} entries)")
    if unexpected:
        problems.append(f"archive has {len(unexpected)} bags not prospectively retained")
    if unexplained_missing:
        problems.append(
            f"{len(unexplained_missing)} required retained bags are missing"
        )
    return {
        "non_success_rows": len(failed),
        "prospective_success_bag_candidates": len(retained_candidate_keys),
        "successful_candidate_bags_expected": len(retained_successes),
        "successful_candidate_bags_retained": len(retained_successes & archive_items),
        "retained_archive_bags": len(archive_items),
        "preflight_invalid_attempts_before_bag_start": allowed_no_bag,
        "scratch_entries": scratch_items,
        "unexpected_archive_entries": unexpected,
        "declared_recovery_archive_entries": sorted(archive_items & allowed_archive),
        "unexplained_missing_required_bags": unexplained_missing,
    }, problems


def audit(
    manifest_path: pathlib.Path,
    results: pathlib.Path,
    journal: pathlib.Path,
    logs: pathlib.Path,
    workers: int,
    require_full_key: bool = False,
    scratch: pathlib.Path | None = None,
    archive: pathlib.Path | None = None,
    interruptions: pathlib.Path | None = None,
    execution_deviations: pathlib.Path | None = None,
) -> tuple[dict, list[str]]:
    manifest_hash = hashlib.sha256(manifest_path.read_bytes()).hexdigest()
    with manifest_path.open() as handle:
        manifest = list(csv.DictReader(handle))
    repeated, declared_empty, allowed_archive, deviation_problems = \
        read_execution_deviations(execution_deviations, manifest_hash)
    rows, problems, empty_artifacts = read_single_row_csvs(results)
    problems.extend(deviation_problems)
    actual_empty = set(empty_artifacts)
    if actual_empty != declared_empty:
        problems.append(
            "empty CSV artifacts disagree with execution declaration: "
            f"undeclared={sorted(actual_empty - declared_empty)} "
            f"missing={sorted(declared_empty - actual_empty)}"
        )
    manifest_counts = Counter(row_key(row) for row in manifest)
    result_counts = Counter(row_key(row) for row in rows)
    if any(value != 1 for value in manifest_counts.values()):
        problems.append("manifest contains duplicate full keys")
    if any(value != 1 for value in result_counts.values()):
        problems.append("results contain duplicate full keys")
    missing = set(manifest_counts) - set(result_counts)
    unexpected = set(result_counts) - set(manifest_counts)
    if missing or unexpected:
        problems.append(
            f"manifest/result key sets differ: missing={len(missing)} "
            f"unexpected={len(unexpected)}"
        )
    run_ids = [row.get("run_id", "") for row in rows]
    if len(set(run_ids)) != len(run_ids) or any(not value for value in run_ids):
        problems.append("run IDs are empty or non-unique")
    row_hashes = Counter(row.get("manifest_hash") for row in rows)
    if row_hashes != Counter({manifest_hash: len(rows)}):
        problems.append(f"row manifest hashes disagree: {dict(row_hashes)}")

    declared_no_row, interruption_problems = read_interruption_declarations(
        interruptions, manifest_hash
    )
    journal_report, journal_problems = journal_audit(
        journal, workers, len(rows), require_full_key, declared_no_row, repeated
    )
    teardown_report, teardown_problems = teardown_audit(rows, logs)
    bag_report, bag_problems = bag_audit(
        rows, manifest, scratch, archive, allowed_archive
    )
    problems.extend(interruption_problems)
    problems.extend(journal_problems)
    problems.extend(teardown_problems)
    problems.extend(bag_problems)
    terminal_states = Counter(row.get("terminal_state") for row in rows)
    invalid_reasons = Counter(
        row.get("invalid_reason") for row in rows if row.get("terminal_state") == "invalid"
    )
    protected = any(str(row.get("map_id", "")).startswith("test_") for row in rows)
    report = {
        "campaign": manifest[0].get("campaign_id") if manifest else None,
        "protected_data_used": protected,
        "manifest_sha256": manifest_hash,
        "manifest_rows": len(manifest),
        "immutable_rows": len(rows),
        "empty_csv_artifacts": sorted(empty_artifacts),
        "unique_manifest_keys": len(manifest_counts),
        "unique_result_keys": len(result_counts),
        "unique_run_ids": len(set(run_ids)),
        "commit_shas": dict(Counter(row.get("commit_sha") for row in rows)),
        "measurement_versions": dict(Counter(row.get("measurement_version") for row in rows)),
        "terminal_states": dict(sorted(terminal_states.items())),
        "invalid_reasons": dict(sorted(invalid_reasons.items())),
        "journal": journal_report,
        "teardown_health": teardown_report,
        "bag_retention": bag_report,
        "result_exact_once_pass": not problems,
        "execution_exact_once_pass": not problems and not repeated,
        "exact_once_pass": not problems and not repeated,
        "audit_reconciled": not problems,
        "problems": problems,
    }
    return report, problems


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=pathlib.Path, required=True)
    parser.add_argument("--results", type=pathlib.Path, required=True)
    parser.add_argument("--journal", type=pathlib.Path, required=True)
    parser.add_argument("--logs", type=pathlib.Path, required=True)
    parser.add_argument("--workers", type=int, required=True)
    parser.add_argument("--require-full-key", action="store_true")
    parser.add_argument("--bag-scratch", type=pathlib.Path)
    parser.add_argument("--bag-archive", type=pathlib.Path)
    parser.add_argument("--interruptions", type=pathlib.Path)
    parser.add_argument("--execution-deviations", type=pathlib.Path)
    parser.add_argument("--out", type=pathlib.Path, required=True)
    args = parser.parse_args()
    report, problems = audit(
        args.manifest, args.results, args.journal, args.logs, args.workers,
        args.require_full_key, args.bag_scratch, args.bag_archive,
        args.interruptions, args.execution_deviations,
    )
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    print(
        f"{'PASS WITH DECLARED DEVIATIONS' if not problems and not report['execution_exact_once_pass'] else ('PASS' if not problems else 'FAIL')}: "
        f"{report['immutable_rows']}/"
        f"{report['manifest_rows']} immutable rows; "
        f"{report['journal']['finishes']} journal finishes; "
        f"{report['teardown_health']['affected_runs']} runs with logged process exits"
    )
    for problem in problems:
        print(f"  {problem}")
    print(f"report: {args.out}")
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())

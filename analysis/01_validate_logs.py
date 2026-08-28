#!/usr/bin/env python3
"""Gate G2. Verify that the results on disk match the manifest exactly.

Checks: every manifest row has exactly one result; no duplicates; no unexpected rows;
every row passes schema validation; provenance is complete; exclusions are accounted for.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import pathlib
import sys
from collections import Counter

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from rcn.schema import EpisodeSummary, FIELD_NAMES  # noqa: E402
from rcn.exclusions import read_exclusions  # noqa: E402

KEY = ("system_id", "map_id", "route_id", "shift_family", "severity", "seed")
V3_ONLY_FIELDS = {
    "raw_ece", "raw_nll", "raw_brier", "perception_frame_count",
    "perception_pixel_count", "calibration_bins_json",
    "measurement_snapshot_complete", "teardown_diagnostics_json",
}


def required_fields(row: dict) -> tuple[str, ...]:
    """Return the fields required by the row's prospective measurement contract."""
    if str(row.get("measurement_version", "")).strip() == "2.0":
        return tuple(name for name in FIELD_NAMES if name not in V3_ONLY_FIELDS)
    return tuple(FIELD_NAMES)


def read_results(results_dir: pathlib.Path) -> list[dict]:
    rows = []
    for path in sorted(results_dir.rglob("*.csv")):
        with path.open() as fh:
            rows.extend(dict(r, _file=str(path)) for r in csv.DictReader(fh))
    return rows


def key_of(row: dict) -> tuple:
    return tuple(str(row[k]) for k in KEY)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", default="results/raw")
    ap.add_argument("--manifest")
    ap.add_argument("--expect", type=int, help="expected row count, for the smoke test")
    ap.add_argument(
        "--allow-incomplete", action="store_true",
        help="validate a resumable manifest prefix/subset without requiring missing keys",
    )
    ap.add_argument(
        "--exclusions", help="append-only exclusion ledger for this result set"
    )
    args = ap.parse_args()

    results_dir = pathlib.Path(args.results)
    if not results_dir.exists():
        print(f"FAIL: {results_dir} does not exist. No episodes have been run.", file=sys.stderr)
        return 1

    rows = read_results(results_dir)
    problems: list[str] = []

    # A shared raw archive may contain many immutable campaigns.  Once a manifest is
    # supplied, validate only rows that explicitly carry that file's byte hash.  This
    # is the same identity used by the resumable runner and prevents historical
    # eligibility/smoke rows from appearing as unexpected campaign episodes.
    if args.manifest:
        manifest_path = pathlib.Path(args.manifest)
        manifest_hash = hashlib.sha256(manifest_path.read_bytes()).hexdigest()
        rows = [row for row in rows if row.get("manifest_hash") == manifest_hash]

    if args.expect is not None and len(rows) != args.expect:
        problems.append(f"expected {args.expect} rows, found {len(rows)}")

    # Duplicates.
    counts = Counter(key_of(r) for r in rows)
    for k, n in counts.items():
        if n > 1:
            problems.append(f"duplicate treatment cell run {n} times: {dict(zip(KEY, k))}")

    # Schema.
    for r in rows:
        missing = [f for f in required_fields(r) if f not in r]
        if missing:
            problems.append(f"{r.get('_file')}: missing fields {missing}")
            continue
        try:
            typed = _coerce(r)
            problems.extend(f"{r['run_id']}: {p}" for p in typed.validate())
        except Exception as exc:  # noqa: BLE001
            problems.append(f"{r.get('run_id', '?')}: could not parse row: {exc}")

    # Manifest coverage.
    if args.manifest:
        with open(args.manifest) as fh:
            expected = {key_of(m) for m in csv.DictReader(fh)}
        found = set(counts)
        if not args.allow_incomplete:
            for k in sorted(expected - found):
                problems.append(f"MISSING episode: {dict(zip(KEY, k))}")
        for k in sorted(found - expected):
            problems.append(f"UNEXPECTED episode not in manifest: {dict(zip(KEY, k))}")

    # Exclusions must be declared, never silent.
    if args.exclusions:
        excl = pathlib.Path(args.exclusions)
    else:
        # Only the repository's canonical raw archive inherits its canonical ledger.
        # A temporary or independently supplied result directory has no exclusions
        # unless the caller explicitly supplies one.
        canonical = (pathlib.Path.cwd() / "results" / "raw").resolve()
        try:
            results_dir.resolve().relative_to(canonical)
            excl = pathlib.Path("results/exclusions.log")
        except ValueError:
            excl = pathlib.Path("/__rcn_no_exclusion_ledger__")
    by_run_id = {row.get("run_id"): row for row in rows}
    try:
        all_declared = read_exclusions(excl)
    except ValueError as exc:
        problems.append(str(exc))
        all_declared = {}
    declared = {run_id: record for run_id, record in all_declared.items()
                if run_id in by_run_id}
    invalid_ids = {run_id for run_id, row in by_run_id.items()
                   if row.get("terminal_state") == "invalid"}
    for run_id in sorted(invalid_ids - set(declared)):
        problems.append(f"invalid episode {run_id} has no exclusion declaration")
    for run_id, record in declared.items():
        row = by_run_id[run_id]
        if row.get("terminal_state") == "invalid":
            if record.rule != row.get("invalid_reason"):
                problems.append(
                    f"{run_id}: ledger rule {record.rule!r} disagrees with "
                    f"invalid_reason {row.get('invalid_reason')!r}"
                )
        elif record.rule != "external_interruption":
            problems.append(
                f"{run_id}: a non-invalid immutable row may only be excluded for "
                "external_interruption"
            )

    if problems:
        print(f"VALIDATION FAILED: {len(problems)} problem(s)", file=sys.stderr)
        for p in problems[:100]:
            print(f"  {p}", file=sys.stderr)
        if len(problems) > 100:
            print(f"  ... and {len(problems) - 100} more", file=sys.stderr)
        return 1

    posthoc = sum(by_run_id[run_id].get("terminal_state") != "invalid"
                  for run_id in declared)
    coverage = ""
    if args.manifest and args.allow_incomplete:
        coverage = f", {len(rows)} completed rows validated"
    print(
        f"OK: {len(rows)} episodes, schema valid, no duplicates, exclusions "
        f"reconciled ({len(invalid_ids)} raw invalid, {posthoc} post-hoc external)"
        f"{coverage}."
    )
    return 0


def _coerce(r: dict) -> EpisodeSummary:
    """CSV gives strings. Convert to the declared types before validating.

    `from __future__ import annotations` makes dataclass field types plain strings, so
    the annotation is matched by name rather than by identity. Order matters: bool is a
    subclass of int and "int" is a substring of nothing here, but "float" must be checked
    before the str fallback.
    """
    import dataclasses

    kw = {}
    for f in dataclasses.fields(EpisodeSummary):
        ann = f.type if isinstance(f.type, str) else getattr(f.type, "__name__", str(f.type))
        optional = "Optional" in ann
        is_bool = "bool" in ann
        is_int = "int" in ann
        is_float = "float" in ann
        is_str = (not is_bool) and (not is_int) and (not is_float)

        v = r.get(f.name, "")
        if v is None or str(v).strip() == "" or str(v).strip().lower() in ("none", "null", "nan"):
            if optional:
                kw[f.name] = None
            elif is_str:
                kw[f.name] = ""
            elif is_bool:
                kw[f.name] = False
            else:
                kw[f.name] = 0
            continue

        if is_bool:
            kw[f.name] = str(v).strip().lower() in ("1", "true", "yes")
        elif is_int:
            kw[f.name] = int(float(v))
        elif is_float:
            kw[f.name] = float(v)
        else:
            kw[f.name] = str(v)
    return EpisodeSummary(**kw)


if __name__ == "__main__":
    raise SystemExit(main())

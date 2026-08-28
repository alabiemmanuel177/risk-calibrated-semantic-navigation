#!/usr/bin/env python3
"""Compare the deterministic key outputs from reference and clean-clone reruns."""
from __future__ import annotations

import argparse
import hashlib
import json
import pathlib

ARTIFACTS = (
    "confirmatory_h1.json",
    "confirmatory_navigation.json",
    "tables/table0_confirmatory_key_results.csv",
    "tables/table0_confirmatory_key_results.md",
    "tables/table0_confirmatory_key_results.tex",
    "tables/table0_confirmatory_key_results.inventory.json",
)


def digest(path: pathlib.Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def compare(reference: pathlib.Path, candidate: pathlib.Path) -> dict:
    rows = []
    for name in ARTIFACTS:
        left = reference / name
        right = candidate / name
        left_hash = digest(left) if left.is_file() else None
        right_hash = digest(right) if right.is_file() else None
        rows.append({
            "artifact": name,
            "reference_sha256": left_hash,
            "candidate_sha256": right_hash,
            "match": left_hash is not None and left_hash == right_hash,
        })
    return {
        "schema_version": 1,
        "artifacts": rows,
        "passed": all(row["match"] for row in rows),
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reference", type=pathlib.Path, required=True)
    parser.add_argument("--candidate", type=pathlib.Path, required=True)
    parser.add_argument("--out", type=pathlib.Path, required=True)
    args = parser.parse_args(argv)
    report = compare(args.reference, args.candidate)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    for row in report["artifacts"]:
        print(f"{'MATCH' if row['match'] else 'MISMATCH'} {row['artifact']}")
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

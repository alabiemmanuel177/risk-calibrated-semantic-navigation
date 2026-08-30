#!/usr/bin/env python3
"""Create a deterministic content inventory for the external G7 release dataset."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import pathlib


def sha256(path: pathlib.Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def inventory(root: pathlib.Path, pattern: str = "**/*") -> dict:
    if not root.is_dir():
        raise ValueError(f"dataset root is absent: {root}")
    files = []
    for path in sorted(root.glob(pattern)):
        if path.is_symlink():
            raise ValueError(f"release dataset contains a symlink: {path}")
        if not path.is_file():
            continue
        relative = path.relative_to(root).as_posix()
        files.append({
            "path": relative,
            "bytes": path.stat().st_size,
            "sha256": sha256(path),
        })
    tree = hashlib.sha256()
    for item in files:
        tree.update(
            f"{item['sha256']}  {item['bytes']}  {item['path']}\n".encode()
        )
    return {
        "files": files,
        "file_count": len(files),
        "total_bytes": sum(item["bytes"] for item in files),
        "tree_sha256": tree.hexdigest(),
    }


def selected_directory_inventory(root: pathlib.Path, names: list[str]) -> dict:
    """Inventory only named run directories inside a shared multi-campaign root."""
    if not root.is_dir():
        raise ValueError(f"dataset root is absent: {root}")
    files = []
    for name in sorted(names):
        directory = root / name
        if not directory.is_dir():
            raise ValueError(f"required run directory is absent: {directory}")
        for path in sorted(directory.rglob("*")):
            if path.is_symlink():
                raise ValueError(f"release dataset contains a symlink: {path}")
            if path.is_file():
                files.append({
                    "path": path.relative_to(root).as_posix(),
                    "bytes": path.stat().st_size,
                    "sha256": sha256(path),
                })
    tree = hashlib.sha256()
    for item in files:
        tree.update(
            f"{item['sha256']}  {item['bytes']}  {item['path']}\n".encode()
        )
    return {
        "files": files,
        "file_count": len(files),
        "total_bytes": sum(item["bytes"] for item in files),
        "tree_sha256": tree.hexdigest(),
    }


def selected_file_inventory(root: pathlib.Path, paths: list[pathlib.Path]) -> dict:
    """Inventory an explicit set of files relative to one collection root."""
    files = []
    for path in sorted(paths):
        if path.is_symlink() or not path.is_file():
            raise ValueError(f"required release file is invalid: {path}")
        files.append({
            "path": path.relative_to(root).as_posix(),
            "bytes": path.stat().st_size,
            "sha256": sha256(path),
        })
    tree = hashlib.sha256()
    for item in files:
        tree.update(
            f"{item['sha256']}  {item['bytes']}  {item['path']}\n".encode()
        )
    return {
        "files": files,
        "file_count": len(files),
        "total_bytes": sum(item["bytes"] for item in files),
        "tree_sha256": tree.hexdigest(),
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=pathlib.Path, required=True)
    parser.add_argument("--results", type=pathlib.Path, required=True)
    parser.add_argument("--journal", type=pathlib.Path, required=True)
    parser.add_argument("--exclusions", type=pathlib.Path, required=True)
    parser.add_argument("--logs", type=pathlib.Path, required=True)
    parser.add_argument("--bags", type=pathlib.Path, required=True)
    parser.add_argument("--execution-deviations", type=pathlib.Path, required=True)
    parser.add_argument("--out", type=pathlib.Path, required=True)
    args = parser.parse_args(argv)

    all_result_paths = sorted(args.results.glob("*.csv"))
    result_paths = [path for path in all_result_paths if path.stat().st_size > 0]
    empty_paths = [path for path in all_result_paths if path.stat().st_size == 0]
    run_ids = [path.stem for path in result_paths]
    if len(run_ids) != len(set(run_ids)):
        raise SystemExit("REFUSING: immutable-summary filenames are not unique")
    with args.manifest.open(newline="") as handle:
        manifest_rows = sum(1 for _ in csv.DictReader(handle))
    if len(result_paths) != manifest_rows:
        raise SystemExit(
            "REFUSING: release inventory requires complete manifest coverage "
            f"({len(result_paths)}/{manifest_rows} summaries)"
        )
    deviations = json.loads(args.execution_deviations.read_text())
    if deviations.get("manifest_sha256") != sha256(args.manifest):
        raise SystemExit("REFUSING: execution deviations do not match the manifest")
    declared_empty = set(deviations.get("empty_csv_artifacts", []))
    actual_empty = {path.name for path in empty_paths}
    if actual_empty != declared_empty:
        raise SystemExit(
            "REFUSING: zero-byte recovery artifacts disagree with declaration"
        )
    payload = {
        "schema_version": 2,
        "manifest_rows": manifest_rows,
        "manifest_sha256": sha256(args.manifest),
        "manifest_bytes": args.manifest.stat().st_size,
        "journal_sha256": sha256(args.journal),
        "journal_bytes": args.journal.stat().st_size,
        "exclusions_sha256": sha256(args.exclusions),
        "exclusions_bytes": args.exclusions.stat().st_size,
        "collections": {
            "immutable_summaries": selected_file_inventory(
                args.results, result_paths
            ),
            "zero_byte_recovery_artifacts": selected_file_inventory(
                args.results, empty_paths
            ),
            "process_logs": selected_directory_inventory(args.logs, run_ids),
            "retained_bags": inventory(args.bags),
        },
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n")
    print(
        "wrote release inventory: "
        + ", ".join(
            f"{name}={values['file_count']} files"
            for name, values in payload["collections"].items()
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

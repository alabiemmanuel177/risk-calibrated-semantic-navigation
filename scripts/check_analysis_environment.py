#!/usr/bin/env python3
"""Fail early when the G7 analysis environment differs from its frozen lock."""
from __future__ import annotations

import importlib
import importlib.metadata
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
LOCK = ROOT / "requirements-analysis.lock.txt"
IMPORT_NAMES = {
    "PyYAML": "yaml",
    "matplotlib": "matplotlib.pyplot",
}


def locked_versions(path: pathlib.Path = LOCK) -> dict[str, str]:
    versions = {}
    for line in path.read_text().splitlines():
        value = line.strip()
        if not value or value.startswith("#"):
            continue
        if "==" not in value:
            raise ValueError(f"analysis lock entry is not exact: {value}")
        name, version = value.split("==", 1)
        versions[name] = version
    return versions


def main() -> int:
    problems = []
    for name, expected in locked_versions().items():
        try:
            actual = importlib.metadata.version(name)
            importlib.import_module(IMPORT_NAMES.get(name, name.lower()))
        except Exception as exc:  # noqa: BLE001
            problems.append(f"{name}: cannot import ({exc})")
            continue
        if actual != expected:
            problems.append(f"{name}: installed {actual}, locked {expected}")
    if problems:
        print("ANALYSIS ENVIRONMENT MISMATCH:", file=sys.stderr)
        for problem in problems:
            print(f"  {problem}", file=sys.stderr)
        print(
            "Run: python3 -m pip install --user --break-system-packages "
            "--upgrade -r requirements-analysis.lock.txt",
            file=sys.stderr,
        )
        return 1
    print(f"OK: analysis environment matches {LOCK.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

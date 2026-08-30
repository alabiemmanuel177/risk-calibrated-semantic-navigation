#!/usr/bin/env python3
"""Build local source and core-evidence archives without copying the 1 TB bag corpus."""
from __future__ import annotations

import argparse
import hashlib
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "release/artifacts"


def digest(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(8 * 1024 * 1024), b""): h.update(block)
    return h.hexdigest()


def source_archive() -> Path:
    tracked = subprocess.check_output(
        ["git", "ls-files", "--cached", "--others", "--exclude-standard", "-z"], cwd=ROOT
    ).split(b"\0")
    files = sorted(p.decode() for p in tracked if p and not p.startswith(b"release/artifacts/"))
    version = (ROOT / "VERSION").read_text().strip()
    target = OUT / f"risk-calibrated-nav-source-v{version}.tar.zst"
    with tempfile.NamedTemporaryFile("wb") as listing:
        listing.write(b"\0".join(p.encode() for p in files) + b"\0"); listing.flush()
        subprocess.run(["tar", "--zstd", "-cf", target, "--null", "-T", listing.name], cwd=ROOT, check=True)
    return target


def core_archive() -> Path:
    paths = [
        "manifests/confirmatory.csv", "manifests/confirmatory.lock.json",
        "manifests/confirmatory_execution_deviations_v2_2.json",
        "results/raw/confirmatory", "results/logs", "results/derived/confirmatory",
        "results/exclusions.log", "results/derived/confirmatory_session_interruptions.json",
        "results/derived/route_analysis_sets_v1_1.json", "requirements-analysis.lock.txt",
    ]
    missing = [p for p in paths if not (ROOT / p).exists()]
    if missing: raise SystemExit("missing core release paths: " + ", ".join(missing))
    target = OUT / "risk-calibrated-nav-confirmatory-core-v1.tar.zst"
    subprocess.run(["tar", "--zstd", "-cf", target, *paths], cwd=ROOT, check=True)
    return target


def main() -> None:
    ap = argparse.ArgumentParser(); ap.add_argument("--source-only", action="store_true")
    args = ap.parse_args(); OUT.mkdir(parents=True, exist_ok=True)
    made = [source_archive()]
    if not args.source_only: made.append(core_archive())
    checksum = OUT / "SHA256SUMS"
    checksum.write_text("".join(f"{digest(p)}  {p.name}\n" for p in made))
    for p in made: print(f"{p.name}: {p.stat().st_size} bytes")
    print(f"checksums: {checksum}")


if __name__ == "__main__": main()

"""Execute every row of an immutable manifest, exactly once, in order.

Resumable: a row whose result already exists is skipped, never rerun. This is what makes
a 7,650-episode campaign survive a machine reboot without corrupting the record.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import os
import pathlib
import sys
import time

REPO = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO))

KEY = ("system_id", "map_id", "route_id", "shift_family", "severity", "seed")


def manifest_hash(path: pathlib.Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def completed_keys(results_dir: pathlib.Path, expected_manifest_hash: str) -> set[tuple]:
    done = set()
    for f in results_dir.rglob("*.csv"):
        with f.open() as fh:
            for row in csv.DictReader(fh):
                if row.get("manifest_hash") == expected_manifest_hash:
                    done.add(tuple(str(row[k]) for k in KEY))
    return done


def request_from_row(row: dict, results_dir: pathlib.Path):
    """Construct one complete episode request from an immutable manifest row."""
    from experiment_controller.run_episode import EpisodeRequest

    split = {"dev": "development", "val": "validation", "test": "test"}[
        row["map_id"].split("_", 1)[0]
    ]
    return EpisodeRequest(
        system=f"configs/systems/{row['system_id'].lower()}.yaml",
        map_dir=str(REPO / "data" / split / row["map_id"]),
        route_id=row["route_id"], shift_family=row["shift_family"],
        severity=int(row["severity"]), seed=int(row["seed"]),
        out_dir=str(results_dir), record_bag=True,
        expected_shift_params_json=row.get("shift_params_json"),
    )


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--manifest", required=True)
    ap.add_argument("--results", default="results/raw")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args(argv)

    mpath = pathlib.Path(a.manifest)
    lock = mpath.with_suffix(".lock.json")
    if not lock.exists():
        print(f"REFUSING: {lock} missing. Run scripts/freeze_config.sh {mpath.stem} first.",
              file=sys.stderr)
        return 1

    mhash = manifest_hash(mpath)
    sidecar = mpath.with_suffix(".sha256")
    if sidecar.exists() and mhash not in sidecar.read_text():
        print("REFUSING: manifest has been edited since it was generated.", file=sys.stderr)
        print("A manifest is immutable after freezing. Do not edit it mid-campaign.", file=sys.stderr)
        return 1

    results_dir = pathlib.Path(a.results)
    results_dir.mkdir(parents=True, exist_ok=True)
    done = completed_keys(results_dir, mhash)
    os.environ["RCN_MANIFEST_HASH"] = mhash

    with mpath.open() as fh:
        rows = list(csv.DictReader(fh))

    todo = [r for r in rows if tuple(str(r[k]) for k in KEY) not in done]
    print(f"manifest {mpath} hash {mhash[:12]}")
    print(f"{len(rows)} episodes total, {len(done)} already complete, {len(todo)} to run")
    if a.dry_run:
        return 0

    from experiment_controller.run_episode import run

    t0 = time.time()
    for i, r in enumerate(todo, 1):
        req = request_from_row(r, results_dir)
        try:
            run(req)
        except NotImplementedError:
            print("run_episode is not implemented yet. Week 1 deliverable.", file=sys.stderr)
            return 1
        except Exception as exc:  # noqa: BLE001
            # A crashed episode is recorded, not silently skipped. The invalid-episode
            # rules in protocol section 10 decide whether it counts.
            print(f"episode raised: {exc}", file=sys.stderr)
        rate = i / max(time.time() - t0, 1e-9)
        eta = (len(todo) - i) / rate if rate else float("inf")
        print(f"[{i}/{len(todo)}] {rate*3600:.0f} ep/h  ETA {eta/3600:.1f} h", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""Execute every row of an immutable manifest, exactly once, in order.

Resumable: a row whose result already exists is skipped, never rerun. This is what makes
a 7,650-episode campaign survive a machine reboot without corrupting the record.
"""
from __future__ import annotations

import argparse
import csv
import datetime
import hashlib
import json
import os
import pathlib
import queue
import re
import subprocess
import sys
import threading
import time

REPO = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO))

KEY = ("system_id", "map_id", "route_id", "shift_family", "severity", "seed")
MAX_WORKERS = 12


def manifest_hash(path: pathlib.Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def parse_shard(spec: str | None) -> tuple[frozenset[int], int] | None:
    """Parse ``residues/modulus`` (e.g. ``0,1,2,3,4/6``) into a shard filter.

    Sharding assigns every manifest row, by its immutable position in the one
    frozen manifest, to exactly one host: row index modulo the modulus must be
    one of the listed residues.  Two hosts running complementary residue sets
    are disjoint by construction and jointly cover the manifest exactly.
    """
    if spec is None:
        return None
    residues_text, _, modulus_text = spec.partition("/")
    modulus = int(modulus_text)
    residues = frozenset(int(r) for r in residues_text.split(","))
    if modulus < 2 or not residues or not all(0 <= r < modulus for r in residues):
        raise ValueError(f"invalid shard spec {spec!r}: need residues in [0, modulus)")
    return residues, modulus


def shard_rows(rows: list[dict], shard: tuple[frozenset[int], int] | None) -> list[dict]:
    if shard is None:
        return rows
    residues, modulus = shard
    return [row for index, row in enumerate(rows) if index % modulus in residues]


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


def worker_environment(worker_index: int, domain_base: int, campaign: str) -> dict:
    """Return the frozen middleware and logging environment for one worker."""
    worker_id = f"{campaign}-w{worker_index}"
    environment = os.environ.copy()
    environment.update({
        "RMW_IMPLEMENTATION": "rmw_cyclonedds_cpp",
        "CYCLONEDDS_URI": f"file://{REPO / 'configs' / 'dds' / 'cyclonedds.xml'}",
        "ROS_AUTOMATIC_DISCOVERY_RANGE": "LOCALHOST",
        "GZ_IP": "127.0.0.1",
        "RCN_WORKER_ID": worker_id,
        "ROS_DOMAIN_ID": str(domain_base + worker_index),
        "GZ_PARTITION": worker_id,
        "ROS_LOG_DIR": f"/tmp/rcn_ros_logs/{worker_id}",
        "GZ_HOMEDIR": f"/tmp/rcn_gz/{worker_id}",
        # Megabyte-scale image buffers sit above glibc's default mmap threshold, so
        # every message can cost a fresh mmap + zero-fill.  Keep them on the heap
        # and bound arena sprawl across the many DDS threads.
        "MALLOC_MMAP_THRESHOLD_": "134217728",
        "MALLOC_ARENA_MAX": "4",
    })
    pathlib.Path(environment["ROS_LOG_DIR"]).mkdir(parents=True, exist_ok=True)
    pathlib.Path(environment["GZ_HOMEDIR"]).mkdir(parents=True, exist_ok=True)
    return environment


def episode_command(row: dict, results_dir: pathlib.Path) -> list[str]:
    """Build the argument-vector form of a manifest row; no shell interpolation."""
    request = request_from_row(row, results_dir)
    return [
        sys.executable, "-m", "experiment_controller.run_episode",
        "--system", request.system, "--map", request.map_dir,
        "--route", request.route_id, "--shift", request.shift_family,
        "--severity", str(request.severity), "--seed", str(request.seed),
        "--out", request.out_dir, "--record-bag",
        "--expected-shift-params-json", request.expected_shift_params_json,
    ]


PACING_LINE = re.compile(
    r"^pacing sim=(?P<sim>[0-9.]+)s wall=(?P<wall>[0-9.]+)s rtf=(?P<rtf>[0-9.]+)$"
)


def episode_pacing(stdout: str) -> dict | None:
    """Extract the episode's simulated/wall pacing evidence, if it was printed."""
    for line in stdout.splitlines():
        match = PACING_LINE.match(line)
        if match:
            return {key: float(value) for key, value in match.groupdict().items()}
    return None


def run_parallel(rows: list[dict], results_dir: pathlib.Path, workers: int,
                 domain_base: int, campaign: str) -> int:
    """Run an atomic work queue with fixed, isolated worker environments.

    Each worker claims its next row the moment it finishes one; there is no batch
    barrier.  The append-only scheduling journal records every claim and finish with
    wall timestamps so batch throughput can be decomposed into steady-state rate,
    per-episode overhead and end-of-queue drain after the fact.
    """
    work: queue.Queue[dict] = queue.Queue()
    for row in rows:
        work.put(row)
    progress_lock = threading.Lock()
    journal_lock = threading.Lock()
    journal_path = results_dir / f"scheduling_{campaign}.jsonl"
    completed = 0
    episode_walls: list[float] = []
    started = time.time()
    failures: list[str] = []
    stop = threading.Event()

    def journal(event: str, index: int, row: dict, **extra) -> None:
        record = {
            "event": event, "worker": index,
            "utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            "route_id": row.get("route_id"), "seed": row.get("seed"),
            "shift_family": row.get("shift_family"), "severity": row.get("severity"),
            **extra,
        }
        with journal_lock, journal_path.open("a") as fh:
            fh.write(json.dumps(record) + "\n")

    def worker(index: int) -> None:
        nonlocal completed
        environment = worker_environment(index, domain_base, campaign)
        environment["RCN_MANIFEST_HASH"] = os.environ["RCN_MANIFEST_HASH"]
        while not stop.is_set():
            try:
                row = work.get_nowait()
            except queue.Empty:
                return
            journal("claim", index, row)
            claim_started = time.time()
            result = subprocess.run(
                episode_command(row, results_dir), env=environment,
                capture_output=True, text=True,
            )
            episode_wall = time.time() - claim_started
            wrote_row = any(line.startswith("wrote ") for line in result.stdout.splitlines())
            journal("finish", index, row, exit=result.returncode,
                    wrote_row=wrote_row, wall_s=round(episode_wall, 3),
                    pacing=episode_pacing(result.stdout))
            if not wrote_row:
                key = dict(zip(KEY, (row[name] for name in KEY)))
                failures.append(
                    f"worker {index} produced no immutable row for {key}; "
                    f"exit={result.returncode}\n{result.stdout[-1000:]}\n{result.stderr[-2000:]}"
                )
                stop.set()
            elif result.returncode != 0:
                # An invalid episode is still an immutable row, but it is also a host
                # health circuit-breaker.  Continuing after a sensor/preflight failure
                # can turn one wedged renderer into dozens of protocol exclusions.
                # Already-running siblings may finish; no worker may claim another row.
                key = dict(zip(KEY, (row[name] for name in KEY)))
                failures.append(
                    f"worker {index} wrote an invalid row for {key}; "
                    f"campaign stopped before another claim\n"
                    f"{result.stdout[-1000:]}\n{result.stderr[-2000:]}"
                )
                stop.set()
            with progress_lock:
                if wrote_row:
                    completed += 1
                    episode_walls.append(episode_wall)
                rate = completed / max(time.time() - started, 1e-9)
                eta = (len(rows) - completed) / rate if rate else float("inf")
                print(
                    f"[{completed}/{len(rows)}] worker={index} "
                    f"{rate * 3600:.0f} ep/h ETA {eta / 3600:.1f} h",
                    flush=True,
                )
            work.task_done()

    threads = [threading.Thread(target=worker, args=(index,), daemon=False)
               for index in range(workers)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    wall = max(time.time() - started, 1e-9)
    busy = sum(episode_walls)
    print(
        f"steady-state: {completed} episodes in {wall:.0f}s wall = "
        f"{completed * 3600 / wall:.1f} ep/h; mean episode wall "
        f"{busy / max(completed, 1):.1f}s; worker-slot utilization "
        f"{busy / (wall * workers) * 100:.0f}%",
        flush=True,
    )
    if failures:
        print("PARALLEL CAMPAIGN STOPPED:\n" + "\n".join(failures), file=sys.stderr)
        return 1
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--manifest", required=True)
    ap.add_argument("--results", default="results/raw")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--workers", type=int, default=1)
    ap.add_argument("--domain-base", type=int, default=60)
    ap.add_argument("--shard", default=None,
                    help="residues/modulus row filter over the frozen manifest, "
                         "e.g. 0,1,2,3,4/6; hosts with complementary residues "
                         "are disjoint and jointly complete")
    a = ap.parse_args(argv)
    try:
        shard = parse_shard(a.shard)
    except ValueError as error:
        print(f"REFUSING: {error}", file=sys.stderr)
        return 1
    if not 1 <= a.workers <= MAX_WORKERS:
        print(
            f"REFUSING: protocol v1.19 permits 1-{MAX_WORKERS} workers only.",
            file=sys.stderr,
        )
        return 1
    if not 0 <= a.domain_base <= 230 or a.domain_base + a.workers - 1 > 232:
        print("REFUSING: worker ROS domain IDs must be within 0..232.", file=sys.stderr)
        return 1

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

    sharded = shard_rows(rows, shard)
    todo = [r for r in sharded if tuple(str(r[k]) for k in KEY) not in done]
    print(f"manifest {mpath} hash {mhash[:12]}")
    if shard is not None:
        print(f"shard {a.shard}: {len(sharded)} of {len(rows)} manifest rows")
    print(f"{len(rows)} episodes total, {len(done)} already complete, {len(todo)} to run")
    if a.dry_run:
        return 0

    if a.workers > 1:
        from experiment_controller.run_episode import orphan_count, sweep_orphans
        # Exactly one global cleanup happens before workers exist. Every cleanup after
        # this point is restricted by RCN_WORKER_ID inside run_episode.
        sweep_orphans()
        if orphan_count():
            print("REFUSING: simulator/navigation processes survived initial cleanup.",
                  file=sys.stderr)
            return 1
        return run_parallel(todo, results_dir, a.workers, a.domain_base, mpath.stem)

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

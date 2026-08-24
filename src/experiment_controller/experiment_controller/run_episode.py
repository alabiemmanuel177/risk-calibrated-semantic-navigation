"""Run exactly one navigation episode and write exactly one immutable summary row.

Protocol section 10, episode sequence:
  1. Reset simulator, robot pose, actors and RNGs.
  2. Load map, route, system variant, shift family and severity from the manifest.
  3. Wait for localisation convergence and required sensors.
  4. Begin logging BEFORE sending the goal.
  5. Terminate on success, collision, timeout, planner failure or localisation failure.
  6. Write one immutable summary and retain the bag per the retention policy.

No episode is ever manually rerun or deleted.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import socket
import subprocess
import sys
import uuid
from dataclasses import dataclass

REPO = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO))


@dataclass
class EpisodeRequest:
    system: str
    map_dir: str
    route_id: str
    shift_family: str
    severity: int
    seed: int
    out_dir: str
    record_bag: bool = False


def provenance() -> dict:
    """Every result row must resolve to committed configuration. Gate G2."""
    def git(*a):
        try:
            return subprocess.run(["git", *a], cwd=REPO, capture_output=True,
                                  text=True, check=True).stdout.strip()
        except Exception:  # noqa: BLE001
            return ""
    return {
        "commit_sha": git("rev-parse", "HEAD") or "uncommitted",
        "dirty": bool(git("status", "--porcelain")),
        "host": socket.gethostname(),
        "container_digest": _container_digest(),
    }


def _container_digest() -> str:
    cg = pathlib.Path("/proc/self/cgroup")
    if cg.exists() and "docker" in cg.read_text():
        return "docker:unknown"
    return f"native:{socket.gethostname()}"


def run(req: EpisodeRequest) -> dict:
    run_id = str(uuid.uuid4())
    prov = provenance()
    if prov["dirty"]:
        raise SystemExit(
            "REFUSING: working tree is dirty. A result that cannot be traced to a commit "
            "is not evidence. Commit, then rerun."
        )

    # TODO(week1): bring up Gazebo Harmonic headless with the requested world and shift,
    # spawn the robot, wait for AMCL convergence and all mandatory topics, start the bag,
    # send the Nav2 goal, and poll until a terminal condition.
    #
    # Order matters: logging starts BEFORE the goal is sent, otherwise the first metres
    # of every episode are invisible and the path-length denominator is wrong.
    raise NotImplementedError(
        "Week 1 deliverable. Implement bring-up, goal dispatch and terminal detection.\n"
        "Until then this refuses rather than emitting a plausible-looking fake row."
    )


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--system", required=True)
    ap.add_argument("--map", dest="map_dir", required=True)
    ap.add_argument("--route", required=True)
    ap.add_argument("--shift", default="clean")
    ap.add_argument("--severity", type=int, default=0)
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--out", dest="out_dir", default="results/raw")
    ap.add_argument("--record-bag", action="store_true")
    a = ap.parse_args(argv)

    if (a.shift == "clean") != (a.severity == 0):
        print("clean must have severity 0 and severity 0 must be clean", file=sys.stderr)
        return 2

    summary = run(EpisodeRequest(a.system, a.map_dir, a.route, a.shift,
                                 a.severity, a.seed, a.out_dir, a.record_bag))
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

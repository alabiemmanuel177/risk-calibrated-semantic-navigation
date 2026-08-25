"""Write exactly one immutable summary row per episode.

Raw logs are never overwritten. Derived tables are regenerated into a separate directory.
"""
from __future__ import annotations

import csv
import pathlib
import sys

REPO = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO))

from rcn.schema import EpisodeSummary, FIELD_NAMES  # noqa: E402


class SummaryWriter:
    def __init__(self, out_dir: str | pathlib.Path):
        self.dir = pathlib.Path(out_dir)
        self.dir.mkdir(parents=True, exist_ok=True)

    def write(self, summary: EpisodeSummary) -> pathlib.Path:
        problems = summary.validate()
        if problems:
            raise ValueError(
                "refusing to write a malformed episode summary:\n  " + "\n  ".join(problems)
            )
        path = self.dir / f"{summary.run_id}.csv"
        if path.exists():
            raise FileExistsError(
                f"{path} already exists. Raw logs are immutable; an episode is never rerun."
            )
        with path.open("w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=list(FIELD_NAMES))
            w.writeheader()
            w.writerow(summary.to_dict())
        return path


TOPICS_TO_RECORD = [
    # sensors
    "/scan", "/camera/image_raw", "/camera/depth", "/imu", "/odom",
    # transforms and localisation
    "/tf", "/tf_static", "/amcl_pose", "/particle_cloud",
    # navigation
    "/plan", "/local_plan", "/cmd_vel", "/behavior_tree_log",
    "/global_costmap/costmap", "/local_costmap/costmap",
    # semantic method
    "/semantic/classes", "/semantic/confidence", "/semantic/uncertainty",
    "/semantic/probabilities", "/semantic/inference_latency_ms",
    "/semantic/risk_grid", "/semantic/risk_grid_odom",
    # safety and outcome
    "/collision_event", "/minimum_clearance", "/recovery_event", "/episode_state",
    # evaluation only. NEVER subscribed by the planner.
    "/ground_truth_pose", "/gazebo/contacts", "/camera/segmentation",
]

EVALUATION_ONLY_TOPICS = {
    "/ground_truth_pose", "/gazebo/contacts", "/camera/segmentation",
}

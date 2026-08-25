"""Episode preflight: confirm every mandatory topic is live at its expected rate.

Protocol section 10, step 3: wait for localisation convergence and required sensors
before the goal is sent. An episode that starts before its sensors are up produces a
row that looks valid and is not, which is the most expensive kind of bad data.

Also enforces the evaluation-only boundary: this module records which topics are
ground truth so that a later audit can prove the planner never consumed them.
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field

import rclpy
from rclpy.node import Node
from rclpy.qos import QoSDurabilityPolicy, QoSHistoryPolicy, QoSProfile, QoSReliabilityPolicy

from geometry_msgs.msg import PoseStamped, PoseWithCovarianceStamped
from nav_msgs.msg import OccupancyGrid, Odometry
from rosgraph_msgs.msg import Clock
from sensor_msgs.msg import Image, Imu, LaserScan

# topic -> (msg type, minimum acceptable rate in Hz)
# Rates are floors, not targets. The simulator runs slower than wall clock under load,
# so a floor at roughly half the nominal rate distinguishes "alive" from "stalled"
# without failing an episode merely because the machine is busy.
MANDATORY = {
    "/clock": (Clock, 10.0),
    "/scan": (LaserScan, 4.0),
    "/odom": (Odometry, 10.0),
    "/imu": (Imu, 20.0),
}

PERCEPTION = {
    "/camera/image": (Image, 4.0),
    "/camera/depth_image": (Image, 4.0),
    # Separate evaluation camera. Required for semantic metric reconstruction and
    # forbidden to the planner/perception node itself.
    "/camera/segmentation": (Image, 4.0),
}

SEMANTIC_OUTPUTS = {
    "/semantic/classes": (Image, 2.0),
    "/semantic/confidence": (Image, 2.0),
    "/semantic/uncertainty": (Image, 2.0),
    "/semantic/probabilities": (Image, 2.0),
    "/semantic/inference_latency_ms": (Image, 2.0),
    "/semantic/risk_grid": (OccupancyGrid, 2.0),
    "/semantic/risk_grid_odom": (OccupancyGrid, 2.0),
}

# Ground truth. Required for measurement, forbidden to the navigation stack.
EVALUATION_ONLY = {
    "/ground_truth_pose": (PoseStamped, 4.0),
}

LOCALISATION = {
    "/amcl_pose": (PoseWithCovarianceStamped, 0.0),   # presence only; AMCL is event-driven
}

SENSOR_QOS = QoSProfile(
    reliability=QoSReliabilityPolicy.BEST_EFFORT,
    history=QoSHistoryPolicy.KEEP_LAST,
    depth=10,
    durability=QoSDurabilityPolicy.VOLATILE,
)


@dataclass
class TopicReport:
    topic: str
    expected_hz: float
    count: int = 0
    first_stamp: float | None = None
    last_stamp: float | None = None

    @property
    def measured_hz(self) -> float:
        if self.count < 2 or self.first_stamp is None or self.last_stamp is None:
            return 0.0
        span = self.last_stamp - self.first_stamp
        return (self.count - 1) / span if span > 0 else 0.0

    @property
    def ok(self) -> bool:
        if self.expected_hz == 0.0:
            return self.count > 0
        return self.measured_hz >= self.expected_hz


@dataclass
class PreflightResult:
    reports: dict = field(default_factory=dict)

    @property
    def ok(self) -> bool:
        return all(r.ok for r in self.reports.values())

    def failures(self) -> list[str]:
        return [
            f"{r.topic}: {r.measured_hz:.1f} Hz measured, {r.expected_hz:.1f} Hz required"
            f" ({r.count} msgs)"
            for r in self.reports.values() if not r.ok
        ]

    def summary(self) -> str:
        lines = []
        for r in sorted(self.reports.values(), key=lambda x: x.topic):
            mark = "ok  " if r.ok else "FAIL"
            lines.append(f"  {mark} {r.topic:<26} {r.measured_hz:6.1f} Hz "
                         f"(>= {r.expected_hz:.1f}, n={r.count})")
        return "\n".join(lines)


class PreflightNode(Node):
    def __init__(self, spec: dict):
        super().__init__("rcn_preflight")
        self.reports = {t: TopicReport(t, hz) for t, (_, hz) in spec.items()}
        self._subs = []
        for topic, (msg_type, _) in spec.items():
            self._subs.append(
                self.create_subscription(
                    msg_type, topic, self._make_cb(topic), SENSOR_QOS
                )
            )

    def _make_cb(self, topic: str):
        def cb(_msg):
            r = self.reports[topic]
            now = time.monotonic()
            if r.first_stamp is None:
                r.first_stamp = now
            r.last_stamp = now
            r.count += 1
        return cb


def check(spec: dict, duration_s: float = 6.0) -> PreflightResult:
    """Observe `spec` topics for `duration_s` and report measured rates.

    Only tears the rclpy context down if it brought it up. A caller that already holds a
    context keeps it: shutting down a context another part of the episode is using
    silently breaks every subscription created afterwards.
    """
    owns_context = not rclpy.ok()
    if owns_context:
        rclpy.init()
    node = PreflightNode(spec)
    end = time.monotonic() + duration_s
    try:
        while time.monotonic() < end:
            rclpy.spin_once(node, timeout_sec=0.05)
    finally:
        node.destroy_node()
        if owns_context:
            rclpy.shutdown()
    return PreflightResult(reports=node.reports)


def wait_until_ready(spec: dict, timeout_s: float = 60.0,
                     window_s: float = 4.0) -> PreflightResult:
    """Poll until every topic in `spec` meets its rate floor, or give up.

    Returns the last result either way. The caller decides whether to abort; an
    episode that cannot reach preflight is an invalid episode under
    `missing_mandatory_topic_before_goal`, not a navigation failure.
    """
    deadline = time.monotonic() + timeout_s
    result = PreflightResult()
    while time.monotonic() < deadline:
        result = check(spec, duration_s=window_s)
        if result.ok:
            return result
    return result


def main(argv=None) -> int:
    import argparse

    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--duration", type=float, default=6.0)
    ap.add_argument("--with-perception", action="store_true")
    ap.add_argument("--with-localisation", action="store_true")
    a = ap.parse_args(argv)

    spec = dict(MANDATORY)
    spec.update(EVALUATION_ONLY)
    if a.with_perception:
        spec.update(PERCEPTION)
    if a.with_localisation:
        spec.update(LOCALISATION)

    res = check(spec, duration_s=a.duration)
    print(res.summary())
    print()
    if res.ok:
        print("PREFLIGHT OK")
        return 0
    print("PREFLIGHT FAILED")
    for f in res.failures():
        print(f"  {f}")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())

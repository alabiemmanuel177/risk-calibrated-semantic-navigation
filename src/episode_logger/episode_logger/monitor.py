"""Per-episode measurement.

Everything the episode summary reports about what physically happened is measured here,
from ground truth where ground truth exists. Nothing is inferred from the navigation
stack's own opinion of itself: path length comes from simulator pose rather than
odometry, and collisions come from the contact sensor rather than from a proximity
heuristic. A study about whether a robot's confidence is trustworthy cannot measure its
own outcomes using that same confidence.
"""
from __future__ import annotations

import bisect
import math
import threading
from collections import deque
from dataclasses import dataclass, field

import rclpy
from rclpy.node import Node
from rclpy.qos import QoSDurabilityPolicy, QoSHistoryPolicy, QoSProfile, QoSReliabilityPolicy

from geometry_msgs.msg import PoseStamped, PoseWithCovarianceStamped
from sensor_msgs.msg import LaserScan

try:
    from ros_gz_interfaces.msg import Contacts
    HAVE_CONTACTS = True
except ImportError:  # pragma: no cover
    HAVE_CONTACTS = False

SENSOR_QOS = QoSProfile(
    reliability=QoSReliabilityPolicy.BEST_EFFORT,
    history=QoSHistoryPolicy.KEEP_LAST,
    depth=10,
    durability=QoSDurabilityPolicy.VOLATILE,
)
RELIABLE_QOS = QoSProfile(
    reliability=QoSReliabilityPolicy.RELIABLE,
    history=QoSHistoryPolicy.KEEP_LAST,
    depth=10,
    durability=QoSDurabilityPolicy.VOLATILE,
)

# Distance from the robot footprint, not from the lidar origin.
FOOTPRINT_RADIUS_M = 0.22
# A near collision is an excursion below this footprint clearance.
NEAR_COLLISION_M = 0.10
# Contacts within this window count as one collision event rather than fifty.
COLLISION_DEBOUNCE_S = 1.0
# Ground-truth history kept for timestamp matching against AMCL.
GT_HISTORY = 600
# An AMCL pose older than this has no comparable ground truth and is skipped.
MAX_STAMP_GAP_S = 0.5


@dataclass
class EpisodeMeasurements:
    path_length_m: float = 0.0
    minimum_clearance_m: float = float("inf")
    near_collision_count: int = 0
    collision_count: int = 0
    collision: bool = False
    localisation_errors: list = field(default_factory=list)
    gt_positions: list = field(default_factory=list)
    scan_count: int = 0
    gt_count: int = 0

    @property
    def localisation_error_mean_m(self) -> float:
        return float(sum(self.localisation_errors) / len(self.localisation_errors)) \
            if self.localisation_errors else 0.0

    @property
    def localisation_error_max_m(self) -> float:
        return float(max(self.localisation_errors)) if self.localisation_errors else 0.0

    @property
    def final_clearance(self) -> float:
        return 0.0 if math.isinf(self.minimum_clearance_m) else self.minimum_clearance_m


class EpisodeMonitor(Node):
    """Accumulates ground-truth measurements for exactly one episode."""

    def __init__(self, sim_clock: bool = True):
        super().__init__("rcn_episode_monitor")
        if sim_clock:
            self.set_parameters([rclpy.parameter.Parameter(
                "use_sim_time", rclpy.Parameter.Type.BOOL, True)])

        self.m = EpisodeMeasurements()
        self._lock = threading.Lock()
        self._last_gt: tuple[float, float] | None = None
        self._last_gt_yaw: float | None = None
        self._last_amcl_yaw: float | None = None
        self._last_amcl: tuple[float, float] | None = None
        # (stamp_seconds, x, y) history, so AMCL is compared against the ground truth
        # at ITS OWN timestamp rather than against the newest sample.
        self._gt_hist: deque = deque(maxlen=GT_HISTORY)
        self._gt_stamps: deque = deque(maxlen=GT_HISTORY)
        self._last_collision_t: float | None = None
        self._active = False

        self.create_subscription(
            PoseStamped, "/ground_truth_pose", self._on_gt, SENSOR_QOS)
        self.create_subscription(
            PoseWithCovarianceStamped, "/amcl_pose", self._on_amcl, RELIABLE_QOS)
        self.create_subscription(LaserScan, "/scan", self._on_scan, SENSOR_QOS)
        if HAVE_CONTACTS:
            self.create_subscription(
                Contacts, "/collision_event", self._on_contact, SENSOR_QOS)
        else:
            self.get_logger().error(
                "ros_gz_interfaces not available: collisions cannot be measured. "
                "Refusing to treat this as a clean episode."
            )

    # --- lifecycle -------------------------------------------------------
    def start(self) -> None:
        """Begin accumulating. Called immediately before the goal is dispatched."""
        with self._lock:
            self._active = True
            self._last_gt = None

    def stop(self) -> None:
        with self._lock:
            self._active = False

    # --- callbacks -------------------------------------------------------
    @staticmethod
    def _stamp_s(msg) -> float:
        return msg.header.stamp.sec + msg.header.stamp.nanosec * 1e-9

    @staticmethod
    def _yaw(q) -> float:
        return math.atan2(2.0 * (q.w * q.z + q.x * q.y),
                          1.0 - 2.0 * (q.y * q.y + q.z * q.z))

    def _on_gt(self, msg: PoseStamped) -> None:
        p = (msg.pose.position.x, msg.pose.position.y)
        yaw = self._yaw(msg.pose.orientation)
        t = self._stamp_s(msg)
        with self._lock:
            self.m.gt_count += 1
            self._gt_stamps.append(t)
            self._gt_hist.append(p)
            self._last_gt_yaw = yaw
            if self._active:
                if self._last_gt is not None:
                    self.m.path_length_m += math.dist(p, self._last_gt)
                self._last_gt = p
                self.m.gt_positions.append(p)
            else:
                self._last_gt = p

    def _gt_at(self, t: float) -> tuple[float, float] | None:
        """Ground truth nearest in time to `t`, or None if nothing is close enough.

        AMCL publishes its estimate for the time of the last scan it processed, which
        lags the newest ground-truth sample. Comparing the two directly charges the
        filter for the publication delay: at 0.25 m/s that is a constant ~0.2 m of
        apparent error that has nothing to do with localisation quality.
        """
        if not self._gt_stamps:
            return None
        i = bisect.bisect_left(self._gt_stamps, t)
        best, gap = None, float("inf")
        for j in (i - 1, i, i + 1):
            if 0 <= j < len(self._gt_stamps):
                d = abs(self._gt_stamps[j] - t)
                if d < gap:
                    best, gap = self._gt_hist[j], d
        return best if gap <= MAX_STAMP_GAP_S else None

    def _on_amcl(self, msg: PoseWithCovarianceStamped) -> None:
        a = (msg.pose.pose.position.x, msg.pose.pose.position.y)
        ayaw = self._yaw(msg.pose.pose.orientation)
        t = self._stamp_s(msg)
        with self._lock:
            self._last_amcl = a
            self._last_amcl_yaw = ayaw
            if not self._active:
                return
            gt = self._gt_at(t)
            if gt is not None:
                self.m.localisation_errors.append(math.dist(a, gt))

    def _on_scan(self, msg: LaserScan) -> None:
        finite = [r for r in msg.ranges
                  if not math.isinf(r) and not math.isnan(r) and r > msg.range_min]
        if not finite:
            return
        clearance = max(0.0, min(finite) - FOOTPRINT_RADIUS_M)
        with self._lock:
            self.m.scan_count += 1
            if not self._active:
                return
            if clearance < self.m.minimum_clearance_m:
                self.m.minimum_clearance_m = clearance
            if clearance < NEAR_COLLISION_M:
                self.m.near_collision_count += 1

    def _on_contact(self, msg) -> None:
        if not msg.contacts:
            return
        t = self.get_clock().now().nanoseconds * 1e-9
        with self._lock:
            if not self._active:
                return
            if (self._last_collision_t is None
                    or t - self._last_collision_t > COLLISION_DEBOUNCE_S):
                self.m.collision_count += 1
                self._last_collision_t = t
            self.m.collision = True

    # --- readout ---------------------------------------------------------
    def snapshot(self) -> EpisodeMeasurements:
        with self._lock:
            return self.m

    def distance_to(self, x: float, y: float) -> float:
        """Ground-truth distance from the robot to a world point."""
        with self._lock:
            if self._last_gt is None:
                return float("inf")
            return math.dist(self._last_gt, (x, y))

    def amcl_converged(self, threshold_m: float = 0.5,
                       threshold_rad: float = 0.35) -> bool:
        """True once AMCL agrees with ground truth in BOTH position and heading.

        Checking position alone is not enough. A filter seeded at the right spot facing
        the wrong way passes a distance test immediately, then diverges by metres as
        soon as the robot moves, because every scan is matched against the map from the
        wrong bearing. That failure presents as bad localisation during navigation
        rather than as a setup error, which is where it actually belongs.

        Ground truth is used only as a readiness gate before the goal is dispatched. It
        is never an input to navigation and never an outcome.
        """
        with self._lock:
            if (self._last_amcl is None or self._last_gt is None
                    or self._last_amcl_yaw is None or self._last_gt_yaw is None):
                return False
            if math.dist(self._last_amcl, self._last_gt) > threshold_m:
                return False
            dyaw = abs(math.atan2(math.sin(self._last_amcl_yaw - self._last_gt_yaw),
                                  math.cos(self._last_amcl_yaw - self._last_gt_yaw)))
            return dyaw <= threshold_rad

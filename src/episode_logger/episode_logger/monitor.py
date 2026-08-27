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

import numpy as np

import rclpy
from rclpy.node import Node
from rclpy.qos import QoSDurabilityPolicy, QoSHistoryPolicy, QoSProfile, QoSReliabilityPolicy

from geometry_msgs.msg import PoseStamped, PoseWithCovarianceStamped
from sensor_msgs.msg import Image, LaserScan

from rcn.collisions import ContactEventCounter, RAW_CONTACT_TOPICS, disqualifying_pairs
from rcn.perception_metrics import PerceptionAccumulator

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
# A new event requires this much silence after the preceding contact message.
COLLISION_REARM_S = 0.25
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
    active_scan_count: int = 0
    minimum_lidar_range_m: float = float("inf")
    minimum_clearance_censored: bool = False
    gt_count: int = 0
    perception: dict = field(default_factory=dict)

    @property
    def localisation_error_mean_m(self) -> float:
        return float(sum(self.localisation_errors) / len(self.localisation_errors)) \
            if self.localisation_errors else 0.0

    @property
    def localisation_error_max_m(self) -> float:
        return float(max(self.localisation_errors)) if self.localisation_errors else 0.0

    @property
    def final_clearance(self) -> float | None:
        return None if math.isinf(self.minimum_clearance_m) else self.minimum_clearance_m

    @property
    def final_lidar_range(self) -> float | None:
        return None if math.isinf(self.minimum_lidar_range_m) else self.minimum_lidar_range_m


class EpisodeMonitor(Node):
    """Accumulates ground-truth measurements for exactly one episode."""

    def __init__(self, sim_clock: bool = True, perception_enabled: bool = False,
                 perception_input_topic: str = "/camera/image",
                 raw_temperature: float | None = None):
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
        self._collision_events = ContactEventCounter(COLLISION_REARM_S)
        self._prestart_collision = False
        self._near_clearance = False
        self._active = False
        self._perception = (
            PerceptionAccumulator(raw_temperature=raw_temperature)
            if perception_enabled else None
        )
        self._perception_buffers: dict[str, dict[int, Image]] = {
            key: {} for key in ("probabilities", "uncertainty", "latency", "labels")
        }

        self.create_subscription(
            PoseStamped, "/ground_truth_pose", self._on_gt, SENSOR_QOS)
        self.create_subscription(
            PoseWithCovarianceStamped, "/amcl_pose", self._on_amcl, RELIABLE_QOS)
        self.create_subscription(LaserScan, "/scan", self._on_scan, SENSOR_QOS)
        if self._perception is not None:
            # Raw subscription: the input stream is only counted for the
            # missed-frame denominator, so deserializing each ~1 MB image into a
            # Python message is pure waste under paced load.
            self.create_subscription(
                Image, perception_input_topic, self._on_perception_input, SENSOR_QOS,
                raw=True,
            )
            for topic, kind in (
                ("/semantic/probabilities", "probabilities"),
                ("/semantic/uncertainty", "uncertainty"),
                ("/semantic/inference_latency_ms", "latency"),
                ("/camera/segmentation", "labels"),
            ):
                self.create_subscription(
                    Image, topic, lambda msg, k=kind: self._on_perception_output(k, msg),
                    SENSOR_QOS,
                )
        if HAVE_CONTACTS:
            self._collision_pub = self.create_publisher(
                Contacts, "/collision_event", SENSOR_QOS
            )
            self._contact_subscriptions = [
                self.create_subscription(Contacts, topic, self._on_contact, SENSOR_QOS)
                for topic in RAW_CONTACT_TOPICS
            ]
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
            self._near_clearance = False

    def stop(self) -> None:
        with self._lock:
            self._active = False

    def spawned_in_collision(self) -> bool:
        with self._lock:
            return self._prestart_collision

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
        minimum_range = min(finite)
        with self._lock:
            self.m.scan_count += 1
            if not self._active:
                return
            self.m.active_scan_count += 1
            self.m.minimum_lidar_range_m = min(
                self.m.minimum_lidar_range_m, minimum_range
            )
            if clearance < self.m.minimum_clearance_m:
                self.m.minimum_clearance_m = clearance
                self.m.minimum_clearance_censored = minimum_range <= FOOTPRINT_RADIUS_M
            # Count entries into the threshold region, not every 10 Hz scan within it.
            if self._near_clearance and clearance >= NEAR_COLLISION_M + 0.02:
                self._near_clearance = False
            if not self._near_clearance and clearance < NEAR_COLLISION_M:
                self.m.near_collision_count += 1
                self._near_clearance = True

    @staticmethod
    def _image_array(message: Image, channels: int = 1,
                     stride: tuple[int, int] = (1, 1)) -> np.ndarray:
        """Decode an evaluation image, subsampling by ``stride`` BEFORE copying.

        Striding on the zero-copy view first means a full-resolution label frame
        costs one small strided copy instead of a megabyte-scale copy that is then
        mostly discarded.  ``stride=(1, 1)`` reproduces the original behaviour
        bit-for-bit; any other stride selects exactly the pixels the caller would
        have kept anyway.
        """
        encoding = message.encoding.lower()
        if encoding in {"rgb8", "bgr8", "8uc3"}:
            dtype, actual_channels = np.uint8, 3
        elif encoding in {"mono8", "8uc1"}:
            dtype, actual_channels = np.uint8, 1
        elif encoding.startswith("32fc"):
            dtype = np.dtype(">f4" if message.is_bigendian else "<f4")
            suffix = encoding.removeprefix("32fc")
            actual_channels = int(suffix or channels)
        else:
            raise ValueError(f"unsupported evaluation image encoding {message.encoding!r}")
        row_values = int(message.step) // np.dtype(dtype).itemsize
        raw = np.frombuffer(message.data, dtype=dtype)
        rows = raw.reshape(int(message.height), row_values)
        values = rows[:, : int(message.width) * actual_channels]
        if actual_channels == 1:
            view = values.reshape(int(message.height), int(message.width))
            return view[:: stride[0], :: stride[1]].copy()
        view = values.reshape(
            int(message.height), int(message.width), actual_channels
        )
        return view[:: stride[0], :: stride[1]].copy()

    def _on_perception_input(self, _message: bytes) -> None:
        with self._lock:
            if self._active and self._perception is not None:
                self._perception.observe_input()

    def _on_perception_output(self, kind: str, message: Image) -> None:
        stamp = int(message.header.stamp.sec) * 1_000_000_000 \
            + int(message.header.stamp.nanosec)
        with self._lock:
            if not self._active or self._perception is None:
                return
            buffer = self._perception_buffers[kind]
            buffer[stamp] = message
            while len(buffer) > 12:
                del buffer[min(buffer)]
            self._try_perception_pair()

    def _try_perception_pair(self) -> None:
        if not all(self._perception_buffers.values()) or self._perception is None:
            return
        # Labels arrive at the camera's 10 Hz rate while semantic outputs can lag
        # under load. Anchoring only on the newest label permanently starves an older
        # complete output whenever a newer, not-yet-processed label is present. Search
        # the bounded buffers oldest-first and consume the first complete frame.
        selected = None
        for label_stamp in sorted(self._perception_buffers["labels"]):
            candidate = {"labels": label_stamp}
            for kind in ("probabilities", "uncertainty", "latency"):
                nearest = min(
                    self._perception_buffers[kind], key=lambda t: abs(t - label_stamp)
                )
                if abs(nearest - label_stamp) > 2_000_000:
                    break
                candidate[kind] = nearest
            else:
                selected = candidate
                break
        if selected is None:
            return
        messages = {
            kind: self._perception_buffers[kind].pop(stamp)
            for kind, stamp in selected.items()
        }
        probabilities = self._image_array(messages["probabilities"], channels=6)
        uncertainty = self._image_array(messages["uncertainty"])
        latency = float(self._image_array(messages["latency"])[0, 0])
        target_h, target_w = probabilities.shape[:2]
        label_h = int(messages["labels"].height)
        label_w = int(messages["labels"].width)
        if (label_h, label_w) != (target_h, target_w):
            if label_h % target_h or label_w % target_w:
                raise ValueError("semantic labels cannot be aligned to inference output")
            label_stride = (label_h // target_h, label_w // target_w)
        else:
            label_stride = (1, 1)
        # Subsample on the zero-copy view; the channel-agreement guard then runs on
        # exactly the pixels the metrics consume.
        labels = self._image_array(messages["labels"], stride=label_stride)
        if labels.ndim == 3:
            if not np.array_equal(labels[..., 0], labels[..., 1]) or not np.array_equal(
                labels[..., 0], labels[..., 2]
            ):
                raise ValueError("Gazebo semantic label channels disagree")
            labels = labels[..., 0]
        self._perception.observe(probabilities, labels, uncertainty, latency)

    def _on_contact(self, msg) -> None:
        if not disqualifying_pairs(msg.contacts):
            return
        t = self.get_clock().now().nanoseconds * 1e-9
        with self._lock:
            if not self._active:
                self._prestart_collision = True
                return
            self._collision_pub.publish(msg)
            if self._collision_events.observe(t):
                self.m.collision_count += 1
            self.m.collision = True

    # --- readout ---------------------------------------------------------
    def snapshot(self) -> EpisodeMeasurements:
        with self._lock:
            if self._perception is not None:
                self.m.perception = self._perception.snapshot()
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

"""Canonical episode summary schema.

One row per attempted episode. Immutable once written. Every field here must also be
documented in docs/data_dictionary.md; `tests/test_schema.py` enforces that.
"""
from __future__ import annotations

from dataclasses import dataclass, field, asdict, fields
from typing import Optional

TERMINAL_STATES = (
    "success",
    "collision",
    "timeout",
    "planner_failure",
    "localisation_failure",
    # The navigation stack reported arrival but ground truth says the robot is outside
    # the goal tolerance. A confidently wrong arrival is a distinct outcome from a
    # planner that gave up, and conflating the two would hide precisely the behaviour
    # this study measures.
    "false_arrival",
    "invalid",
)

SYSTEM_IDS = ("S0", "S1", "S2", "S3", "S4")

SHIFT_FAMILIES = (
    "clean",
    "lighting",
    "texture",
    "camera",
    "novelty",
    "dynamic",
    "layout",
)

# Protocol section 10. An episode may be marked invalid ONLY for one of these reasons.
# Planner timeout, perception node failure, localisation divergence and resource
# exhaustion caused by the tested system are outcomes, not invalid episodes.
INVALID_REASONS = (
    "simulator_crash",
    "missing_mandatory_topic_before_goal",
    "manifest_mismatch",
    "logging_failure",
    "spawn_in_collision",
    "spawn_outside_tolerance",
    "external_interruption",
)

FAILURE_CODES = (
    "F-PER", "F-CAL", "F-LOC", "F-PLN", "F-CTL", "F-DYN", "F-REC", "F-SYS",
)


@dataclass
class EpisodeSummary:
    # --- identity ---
    run_id: str
    commit_sha: str
    container_digest: str
    timestamp: str
    system_id: str
    map_id: str
    route_id: str
    seed: int

    # --- treatment ---
    shift_family: str
    severity: int
    shift_params_json: str
    perception_ckpt: str
    calibration_ckpt: str
    risk_config_hash: str

    # --- outcome ---
    terminal_state: str
    success: bool
    collision: bool
    timeout: bool
    invalid_reason: str
    duration_s: float
    path_length_m: float
    shortest_path_m: float
    spl: float

    # --- safety ---
    minimum_clearance_m: Optional[float]
    near_collision_count: int
    collision_count: int
    emergency_stop_count: int

    # --- navigation ---
    planning_failures: int
    replans: int
    recoveries: int
    recovery_time_s: float
    localisation_error_mean_m: float
    localisation_error_max_m: float
    goal_distance_gt_m: float

    # --- provenance ---
    host: str
    gpu: str
    ros_distro: str
    gazebo_version: str
    package_lock_hash: str
    manifest_hash: str

    # --- perception (null for S0) ---
    miou: Optional[float] = None
    ece: Optional[float] = None
    nll: Optional[float] = None
    brier: Optional[float] = None
    mean_uncertainty: Optional[float] = None
    p95_uncertainty: Optional[float] = None
    inference_latency_ms_median: Optional[float] = None
    inference_latency_ms_p95: Optional[float] = None
    missed_frame_rate: Optional[float] = None

    # --- measurement-v2 additions (legacy pilot rows predate these fields) ---
    minimum_lidar_range_m: Optional[float] = None
    minimum_clearance_censored: Optional[bool] = None
    scan_count: int = 0
    measurement_version: str = "2.0"

    def validate(self) -> list[str]:
        """Return a list of problems. Empty list means the row is well formed."""
        p: list[str] = []
        if self.system_id not in SYSTEM_IDS:
            p.append(f"system_id {self.system_id!r} not in {SYSTEM_IDS}")
        if self.terminal_state not in TERMINAL_STATES:
            p.append(f"terminal_state {self.terminal_state!r} not in {TERMINAL_STATES}")
        if self.shift_family not in SHIFT_FAMILIES:
            p.append(f"shift_family {self.shift_family!r} not in {SHIFT_FAMILIES}")
        if not (0 <= self.severity <= 3):
            p.append(f"severity {self.severity} outside 0..3")
        if (self.shift_family == "clean") != (self.severity == 0):
            p.append("clean must have severity 0 and severity 0 must be clean")

        # Exactly one terminal state, consistently reflected in the boolean flags.
        if self.terminal_state == "false_arrival" and self.success:
            p.append("false_arrival cannot be a success")
        if self.success and self.terminal_state != "success":
            p.append("success=True but terminal_state is not 'success'")
        if self.terminal_state == "success" and not self.success:
            p.append("terminal_state='success' but success=False")
        if self.timeout != (self.terminal_state == "timeout"):
            p.append("timeout flag disagrees with terminal_state")
        if self.success and self.collision:
            p.append("an episode cannot be both a success and a disqualifying collision")
        if self.collision and self.collision_count < 1:
            p.append("collision=True but collision_count < 1")

        if self.terminal_state == "invalid":
            if self.invalid_reason not in INVALID_REASONS:
                p.append(f"invalid_reason {self.invalid_reason!r} not in {INVALID_REASONS}")
        elif self.invalid_reason:
            p.append("invalid_reason set on a valid episode")

        if self.shortest_path_m is not None and self.shortest_path_m <= 0:
            p.append("shortest_path_m must be positive")
        if self.path_length_m is not None and self.path_length_m < 0:
            p.append("path_length_m must be non-negative")
        if self.terminal_state != "invalid":
            if self.minimum_clearance_m is None or self.minimum_lidar_range_m is None:
                p.append("valid episodes require observed LiDAR clearance")
            if self.scan_count < 1:
                p.append("valid episodes require at least one active LiDAR scan")
            if self.minimum_clearance_censored is None:
                p.append("valid episodes require an explicit clearance censoring flag")
            if self.minimum_clearance_m is not None and self.minimum_clearance_m < 0:
                p.append("minimum_clearance_m must be non-negative")
            if self.minimum_lidar_range_m is not None and self.minimum_lidar_range_m <= 0:
                p.append("minimum_lidar_range_m must be positive")
            if self.minimum_clearance_censored is True and self.minimum_clearance_m != 0:
                p.append("censored minimum clearance must equal its zero-metre floor")
            if self.minimum_clearance_censored is False \
                    and self.minimum_clearance_m is not None \
                    and self.minimum_lidar_range_m is not None:
                expected_clearance = max(0.0, self.minimum_lidar_range_m - 0.22)
                if abs(self.minimum_clearance_m - expected_clearance) > 2e-4:
                    p.append("clearance disagrees with raw LiDAR range and footprint")

        # SPL must agree with its own definition to avoid a silent metric drift.
        if self.terminal_state != "invalid":
            from rcn.metrics import spl as _spl
            expected = _spl(self.success, self.shortest_path_m, self.path_length_m)
            if self.spl is not None and abs(self.spl - expected) > 1e-6:
                p.append(f"spl {self.spl} disagrees with definition ({expected})")

        if self.system_id == "S0" and self.miou is not None:
            p.append("S0 has no perception model and must not report miou")
        if self.system_id != "S0" and self.perception_ckpt in ("", "none"):
            p.append(f"{self.system_id} requires a perception checkpoint hash")
        perception_fields = (
            "miou", "ece", "nll", "brier", "mean_uncertainty", "p95_uncertainty",
            "inference_latency_ms_median", "inference_latency_ms_p95",
            "missed_frame_rate",
        )
        if self.system_id == "S0":
            for name in perception_fields:
                if getattr(self, name) is not None:
                    p.append(f"S0 must not report {name}")
        elif self.terminal_state != "invalid":
            for name in perception_fields:
                value = getattr(self, name)
                if value is None or not __import__("math").isfinite(value):
                    p.append(f"valid semantic episode requires finite {name}")
            for name in ("miou", "ece", "mean_uncertainty", "p95_uncertainty",
                         "missed_frame_rate"):
                value = getattr(self, name)
                if value is not None and not 0 <= value <= 1:
                    p.append(f"{name} must lie in [0, 1]")
            for name in ("nll", "brier", "inference_latency_ms_median",
                         "inference_latency_ms_p95"):
                value = getattr(self, name)
                if value is not None and value < 0:
                    p.append(f"{name} must be non-negative")
        if self.gpu.startswith("device,") or self.gpu.startswith("Card Series,"):
            p.append("gpu provenance contains a CSV header rather than a device")
        if self.measurement_version != "2.0":
            p.append("new episode rows require measurement_version='2.0'")

        for f in ("commit_sha", "manifest_hash", "risk_config_hash", "run_id"):
            if not getattr(self, f):
                p.append(f"missing provenance field {f}")
        return p

    def to_dict(self) -> dict:
        return asdict(self)


FIELD_NAMES = tuple(f.name for f in fields(EpisodeSummary))

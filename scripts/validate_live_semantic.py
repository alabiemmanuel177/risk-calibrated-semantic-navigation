#!/usr/bin/env python3
"""Validate the live RGB-D -> semantic outputs -> Nav2 risk-layer ROS path."""
from __future__ import annotations

import argparse
import json
import pathlib
import subprocess
import time

import numpy as np
import rclpy
from nav_msgs.msg import OccupancyGrid
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import Image

ROOT = pathlib.Path(__file__).resolve().parents[1]
TOPICS = {
    "/semantic/classes": Image,
    "/semantic/confidence": Image,
    "/semantic/uncertainty": Image,
    "/semantic/risk_grid": OccupancyGrid,
    "/semantic/risk_grid_odom": OccupancyGrid,
}


class Inspector(Node):
    def __init__(self) -> None:
        super().__init__("live_semantic_validator")
        self.messages: dict[str, object] = {}
        self.arrivals = {topic: [] for topic in TOPICS}
        self._topic_subscriptions = []
        for topic, message_type in TOPICS.items():
            self._topic_subscriptions.append(self.create_subscription(
                message_type, topic, lambda msg, key=topic: self._receive(key, msg),
                qos_profile_sensor_data,
            ))

    def _receive(self, topic: str, message: object) -> None:
        self.messages[topic] = message
        self.arrivals[topic].append(time.monotonic())


def _rate(stamps: list[float]) -> float:
    if len(stamps) < 2 or stamps[-1] <= stamps[0]:
        return 0.0
    return (len(stamps) - 1) / (stamps[-1] - stamps[0])


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--duration-s", type=float, default=8.0)
    parser.add_argument("--min-rate-hz", type=float, default=2.0)
    parser.add_argument("--out", type=pathlib.Path)
    parser.add_argument("--allow-dirty", action="store_true")
    args = parser.parse_args()
    status = subprocess.run(
        ["git", "status", "--porcelain"], cwd=ROOT, check=True,
        capture_output=True, text=True,
    ).stdout.strip()
    if status and not args.allow_dirty:
        raise SystemExit("REFUSING: live semantic evidence requires a clean committed tree")
    commit = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=ROOT, check=True,
        capture_output=True, text=True,
    ).stdout.strip()

    rclpy.init()
    node = Inspector()
    deadline = time.monotonic() + args.duration_s
    try:
        while time.monotonic() < deadline:
            rclpy.spin_once(node, timeout_sec=0.1)
        missing = sorted(set(TOPICS) - set(node.messages))
        if missing:
            raise SystemExit(f"missing live semantic outputs: {missing}")
        rates = {topic: _rate(stamps) for topic, stamps in node.arrivals.items()}
        slow = {topic: rate for topic, rate in rates.items() if rate < args.min_rate_hz}
        if slow:
            raise SystemExit(f"live semantic outputs below {args.min_rate_hz} Hz: {slow}")

        classes = node.messages["/semantic/classes"]
        confidence = node.messages["/semantic/confidence"]
        uncertainty = node.messages["/semantic/uncertainty"]
        grid = node.messages["/semantic/risk_grid"]
        odom_grid = node.messages["/semantic/risk_grid_odom"]
        labels = np.frombuffer(bytes(classes.data), dtype=np.uint8)
        conf = np.frombuffer(bytes(confidence.data), dtype=np.float32)
        unc = np.frombuffer(bytes(uncertainty.data), dtype=np.float32)
        values = np.asarray(grid.data, dtype=np.int16)
        if (classes.height, classes.width, classes.encoding) != (120, 160, "mono8"):
            raise SystemExit("invalid /semantic/classes shape or encoding")
        for name, message in (("confidence", confidence), ("uncertainty", uncertainty)):
            if (message.height, message.width, message.encoding) != (120, 160, "32FC1"):
                raise SystemExit(f"invalid /semantic/{name} shape or encoding")
        if not set(int(value) for value in np.unique(labels)) <= set(range(6)):
            raise SystemExit("live class image contains an invalid ontology ID")
        if not np.isfinite(conf).all() or not np.all((conf >= 0) & (conf <= 1)):
            raise SystemExit("confidence contains invalid values")
        if not np.isfinite(unc).all() or not np.all(unc >= 0):
            raise SystemExit("uncertainty contains invalid values")
        if grid.header.frame_id != "map" or (grid.info.height, grid.info.width) != (120, 120):
            raise SystemExit("risk grid is not a 120x120 map-frame grid")
        if abs(grid.info.resolution - 0.1) > 1e-6:
            raise SystemExit("risk grid resolution is not 0.1 m")
        if odom_grid.header.frame_id != "odom" or (
            odom_grid.info.height, odom_grid.info.width
        ) != (120, 120):
            raise SystemExit("local risk grid is not a 120x120 odom-frame grid")
        if not np.all((values >= -1) & (values <= 100)):
            raise SystemExit("risk grid contains values outside OccupancyGrid range")
        observed = int(np.count_nonzero(values >= 0))
        nonzero = int(np.count_nonzero(values > 0))
        if observed <= 50 or nonzero == 0:
            raise SystemExit("risk grid has insufficient observed/nonzero cells")

        semantic_inputs = node.get_subscriber_names_and_types_by_node("semantic_live_risk", "/")
        input_topics = sorted(topic for topic, _types in semantic_inputs)
        if "/camera/segmentation" in input_topics:
            raise SystemExit("ground-truth semantic labels leaked into live perception")
        map_risk_subscribers = {
            endpoint.node_name for endpoint in node.get_subscriptions_info_by_topic(
                "/semantic/risk_grid"
            ) if endpoint.node_name != node.get_name()
        }
        odom_risk_subscribers = {
            endpoint.node_name for endpoint in node.get_subscriptions_info_by_topic(
                "/semantic/risk_grid_odom"
            ) if endpoint.node_name != node.get_name()
        }
        if "global_costmap" not in map_risk_subscribers:
            raise SystemExit(
                f"map risk grid not consumed by global costmap: {sorted(map_risk_subscribers)}"
            )
        if "local_costmap" not in odom_risk_subscribers:
            raise SystemExit(
                f"odom risk grid not consumed by local costmap: {sorted(odom_risk_subscribers)}"
            )
        report = {
            "commit_sha": commit,
            "dirty_allowed": bool(args.allow_dirty),
            "topics": {topic: {"messages": len(node.arrivals[topic]), "rate_hz": rates[topic]}
                       for topic in TOPICS},
            "semantic_inputs": input_topics,
            "map_risk_grid_consumers": sorted(map_risk_subscribers),
            "odom_risk_grid_consumers": sorted(odom_risk_subscribers),
            "class_ids_seen": sorted(int(value) for value in np.unique(labels)),
            "confidence_range": [float(conf.min()), float(conf.max())],
            "uncertainty_range": [float(unc.min()), float(unc.max())],
            "grid_observed_cells": observed,
            "grid_nonzero_cells": nonzero,
            "grid_risk_range": [int(values[values >= 0].min()), int(values.max())],
            "ground_truth_input": False,
        }
        print(json.dumps(report, indent=2))
        if args.out:
            args.out.parent.mkdir(parents=True, exist_ok=True)
            args.out.write_text(json.dumps(report, indent=2) + "\n")
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

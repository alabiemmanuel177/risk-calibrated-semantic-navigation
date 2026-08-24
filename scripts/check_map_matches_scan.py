#!/usr/bin/env python3
"""Compare the live lidar against a ray-cast of the static map from ground truth.

This is the only test that actually verifies a map and its world agree. Checking that
the boxes written into the SDF land on occupied grid cells verifies the rasteriser
against its own transform, and passes even if that transform is systematically wrong.
Ray-casting checks the thing AMCL depends on: that what the sensor sees matches what the
map predicts from the same pose.

Run against a live simulation. Requires nothing from Nav2.
"""
from __future__ import annotations

import argparse
import math
import sys
import threading
import time

import numpy as np

sys.path.insert(0, "/home/eao/risk-calibrated-nav")

import rclpy
from rclpy.executors import SingleThreadedExecutor
from rclpy.node import Node
from rclpy.qos import QoSHistoryPolicy, QoSProfile, QoSReliabilityPolicy

from geometry_msgs.msg import PoseStamped
from sensor_msgs.msg import LaserScan

from rcn.shortest_path import load_map

QOS = QoSProfile(reliability=QoSReliabilityPolicy.BEST_EFFORT,
                 history=QoSHistoryPolicy.KEEP_LAST, depth=5)
LIDAR_OFFSET_X = -0.064          # lidar origin in the robot frame


class Collector(Node):
    def __init__(self):
        super().__init__("map_scan_check")
        self.scan = None
        self.pose = None
        self.create_subscription(LaserScan, "/scan", self._scan, QOS)
        self.create_subscription(PoseStamped, "/ground_truth_pose", self._pose, QOS)

    def _scan(self, m):
        self.scan = m

    def _pose(self, m):
        q = m.pose.orientation
        yaw = math.atan2(2 * (q.w * q.z + q.x * q.y),
                         1 - 2 * (q.y * q.y + q.z * q.z))
        self.pose = (m.pose.position.x, m.pose.position.y, yaw)


def raycast(grid, meta, x, y, yaw, angles, max_range, step=0.02):
    h, w = grid.shape
    res = float(meta["resolution"])
    ox, oy = float(meta["origin"][0]), float(meta["origin"][1])
    out = np.full(len(angles), np.inf)
    for i, a in enumerate(angles):
        ca, sa = math.cos(yaw + a), math.sin(yaw + a)
        d = 0.0
        while d < max_range:
            px, py = x + ca * d, y + sa * d
            c = int((px - ox) / res)
            r = h - 1 - int((py - oy) / res)
            if not (0 <= r < h and 0 <= c < w):
                break
            if grid[r, c]:
                out[i] = d
                break
            d += step
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--map", required=True)
    ap.add_argument("--beams", type=int, default=72)
    ap.add_argument("--tolerance", type=float, default=0.15,
                    help="a beam agrees if |predicted - measured| is within this")
    a = ap.parse_args()

    grid, meta = load_map(a.map)

    rclpy.init()
    n = Collector()
    ex = SingleThreadedExecutor()
    ex.add_node(n)
    threading.Thread(target=ex.spin, daemon=True).start()

    deadline = time.time() + 30
    while time.time() < deadline and (n.scan is None or n.pose is None):
        time.sleep(0.2)
    if n.scan is None or n.pose is None:
        print("no scan or ground-truth pose received", file=sys.stderr)
        return 1

    scan, (x, y, yaw) = n.scan, n.pose
    lx = x + LIDAR_OFFSET_X * math.cos(yaw)
    ly = y + LIDAR_OFFSET_X * math.sin(yaw)

    idx = np.linspace(0, len(scan.ranges) - 1, a.beams).astype(int)
    angles = [scan.angle_min + i * scan.angle_increment for i in idx]
    measured = np.array([scan.ranges[i] for i in idx], dtype=float)
    predicted = raycast(grid, meta, lx, ly, yaw, angles, scan.range_max)

    both = np.isfinite(measured) & np.isfinite(predicted) & (measured < scan.range_max)
    if both.sum() == 0:
        print("no comparable beams", file=sys.stderr)
        return 1
    err = np.abs(measured[both] - predicted[both])
    agree = (err <= a.tolerance).mean()

    print(f"pose        x={x:.3f} y={y:.3f} yaw={math.degrees(yaw):.1f} deg")
    print(f"beams       {both.sum()} comparable of {a.beams} sampled")
    print(f"error       median {np.median(err):.3f} m   mean {err.mean():.3f} m   "
          f"p90 {np.percentile(err, 90):.3f} m")
    print(f"agreement   {agree:.1%} of beams within {a.tolerance} m")
    print()
    for i in range(0, min(12, both.sum())):
        m_, p_ = measured[both][i], predicted[both][i]
        print(f"  beam {i:2d}  measured {m_:6.3f}  predicted {p_:6.3f}  diff {m_-p_:+.3f}")
    print()
    print("VERDICT:", "map matches world" if agree > 0.85 else "MAP AND WORLD DISAGREE")

    ex.shutdown()
    n.destroy_node()
    rclpy.shutdown()
    return 0 if agree > 0.85 else 2


if __name__ == "__main__":
    raise SystemExit(main())

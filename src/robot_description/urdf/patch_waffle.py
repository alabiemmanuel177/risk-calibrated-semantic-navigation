#!/usr/bin/env python3
"""Derive the study robot from the upstream TurtleBot3 Waffle description.

Every edit is asserted, so an upstream change that invalidates a patch fails loudly
instead of silently producing a robot with different dynamics than the protocol
specifies. Protocol section 5, robot and sensor specification.

Deltas applied:
  1. LiDAR 5 Hz -> 10 Hz.
  2. Depth-only camera 320x240 @ 5 Hz -> RGB-D 640x480 @ 10 Hz.
  3. Velocity limits 0.46 m/s and 1.9 rad/s -> frozen 0.35 m/s and 1.0 rad/s.
  4. Contact sensors on every collision geometry, for ground-truth collision detection.
  5. Model pose publisher, for ground-truth pose. EVALUATION ONLY.
  6. Geometrically matched semantic-label camera. DATASET AUTHORING ONLY.
"""
from __future__ import annotations

import hashlib
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
SRC = HERE / "upstream" / "gz_waffle.sdf.xacro.orig"
DST = HERE / "rcn_waffle.sdf.xacro"
PIN = HERE / "upstream" / "UPSTREAM.sha256"

HEADER = """<?xml version="1.0"?>
<!--
  GENERATED FILE. Do not edit by hand.
  Produced by robot_description/urdf/patch_waffle.py from the vendored upstream
  TurtleBot3 Waffle description (Apache-2.0, OSRF / Open Navigation).

  Study deltas: 10 Hz LiDAR, 640x480 RGB-D at 10 Hz, frozen velocity limits of
  0.35 m/s and 1.0 rad/s, a contact sensor for collision ground truth, and a model
  pose publisher for pose ground truth.

  The pose, contact and semantic-label outputs are EVALUATION ONLY. Nothing in the
  navigation stack may subscribe to them. See episode_logger.writer.EVALUATION_ONLY_TOPICS.
-->
"""


def replace_once(text: str, old: str, new: str, what: str) -> str:
    n = text.count(old)
    if n != 1:
        raise SystemExit(
            f"PATCH FAILED [{what}]: expected exactly 1 occurrence, found {n}.\n"
            f"Upstream has changed. Re-vendor and revisit the patch before continuing."
        )
    return text.replace(old, new)


def insert_contact_sensor(
    text: str, *, link_name: str, collision_name: str, sensor_name: str,
) -> str:
    """Attach one contact sensor to one collision within an exact link block."""
    link_anchors = (f'<link name="{link_name}">', f"<link name='{link_name}'>")
    starts = [text.find(anchor) for anchor in link_anchors if text.find(anchor) >= 0]
    if len(starts) != 1:
        raise SystemExit(
            f"PATCH FAILED [contact]: link {link_name!r} not uniquely identifiable"
        )
    start = starts[0]
    end = text.find("</link>", start)
    if end < 0:
        raise SystemExit(f"PATCH FAILED [contact]: link {link_name!r} is unclosed")
    block = text[start:end]
    collision_anchors = (
        f'<collision name="{collision_name}">',
        f"<collision name='{collision_name}'>",
    )
    offsets = [block.find(anchor) for anchor in collision_anchors if block.find(anchor) >= 0]
    if len(offsets) != 1:
        raise SystemExit(
            f"PATCH FAILED [contact]: collision {link_name}/{collision_name} "
            "not uniquely identifiable"
        )
    close = text.find("</collision>", start + offsets[0]) + len("</collision>")
    sensor = f"""

        <!-- study addition: full-body collision ground truth. EVALUATION ONLY. -->
        <sensor name="{sensor_name}" type="contact">
          <always_on>true</always_on>
          <update_rate>50</update_rate>
          <topic>collision_event</topic>
          <contact>
            <collision>{collision_name}</collision>
          </contact>
        </sensor>"""
    return text[:close] + sensor + text[close:]


def main() -> int:
    if not SRC.exists():
        raise SystemExit(f"missing vendored upstream at {SRC}")
    actual = hashlib.sha256(SRC.read_bytes()).hexdigest()
    expected = PIN.read_text().strip()
    if actual != expected:
        raise SystemExit(
            f"vendored upstream hash mismatch\n  expected {expected}\n  actual   {actual}"
        )

    t = SRC.read_text()
    t = t.split("\n", 1)[1] if t.startswith("<?xml") else t

    # 1. LiDAR to 10 Hz. Scoped by the surrounding sensor block so the camera's
    #    identical update_rate line is not caught by accident.
    lidar_old = """        <sensor name="hls_lfcd_lds" type="gpu_lidar">
          <always_on>true</always_on>
          <visualize>true</visualize>
          <pose>-0.064 0 0.15 0 0 0</pose>
          <update_rate>5</update_rate>"""
    lidar_new = """        <sensor name="hls_lfcd_lds" type="gpu_lidar">
          <always_on>true</always_on>
          <visualize>true</visualize>
          <pose>-0.064 0 0.15 0 0 0</pose>
          <!-- study delta: 5 Hz -> 10 Hz, protocol section 5 -->
          <update_rate>10</update_rate>"""
    t = replace_once(t, lidar_old, lidar_new, "lidar update rate")

    # 2. RGB-D camera at 640x480, 10 Hz, replacing the depth-only sensor.
    cam_start = '        <sensor name="intel_realsense_r200_depth" type="depth">'
    cam_end = "        </sensor>\n      </link>"
    i = t.index(cam_start)
    j = t.index(cam_end, i) + len("        </sensor>")
    cam_new = """        <!-- study delta: depth-only 320x240 @5 Hz -> RGB-D 640x480 @10 Hz -->
        <sensor name="rcn_rgbd" type="rgbd_camera">
          <always_on>1</always_on>
          <update_rate>10</update_rate>
          <pose>0.064 -0.047 0.107 0 0 0</pose>
          <topic>camera</topic>
          <gz_frame_id>camera_depth_frame</gz_frame_id>
          <camera name="rcn_rgbd_camera">
            <horizontal_fov>1.047</horizontal_fov>
            <image>
              <width>640</width>
              <height>480</height>
              <format>R8G8B8</format>
            </image>
            <clip>
              <near>0.05</near>
              <far>10.0</far>
            </clip>
            <depth_camera>
              <clip>
                <near>0.05</near>
                <far>10.0</far>
              </clip>
            </depth_camera>
            <noise>
              <type>gaussian</type>
              <mean>0.0</mean>
              <stddev>0.005</stddev>
            </noise>
          </camera>
        </sensor>

        <!-- EVALUATION / DATASET AUTHORING ONLY.
             Pixel labels must never be subscribed to by a navigation node.  This
             camera is geometrically identical to rcn_rgbd so RGB, depth and labels
             can be paired by simulation timestamp without reprojection. -->
        <sensor name="rcn_semantic_labels" type="segmentation">
          <always_on>1</always_on>
          <update_rate>10</update_rate>
          <pose>0.064 -0.047 0.107 0 0 0</pose>
          <topic>camera/segmentation</topic>
          <gz_frame_id>camera_depth_frame</gz_frame_id>
          <camera name="rcn_semantic_camera">
            <segmentation_type>semantic</segmentation_type>
            <horizontal_fov>1.047</horizontal_fov>
            <image>
              <width>640</width>
              <height>480</height>
            </image>
            <clip>
              <near>0.05</near>
              <far>10.0</far>
            </clip>
          </camera>
        </sensor>"""
    t = t[:i] + cam_new + t[j:]

    # 3. Frozen velocity limits.
    for old, new, what in (
        ("<max_linear_velocity>0.46</max_linear_velocity>",
         "<max_linear_velocity>0.35</max_linear_velocity>", "max linear"),
        ("<min_linear_velocity>-0.46</min_linear_velocity>",
         "<min_linear_velocity>-0.35</min_linear_velocity>", "min linear"),
        ("<max_angular_velocity>1.9</max_angular_velocity>",
         "<max_angular_velocity>1.0</max_angular_velocity>", "max angular"),
        ("<min_angular_velocity>-1.9</min_angular_velocity>",
         "<min_angular_velocity>-1.0</min_angular_velocity>", "min angular"),
    ):
        t = replace_once(t, old, new, what)

    # 4. Every physical collision geometry is observed. Expected wheel/caster support
    #    contacts with the ground are filtered by the episode logger, not omitted here.
    for link_name, collision_name, sensor_name in (
        ("base_link", "base_collision", "base_contact"),
        ("wheel_left_link", "wheel_left_collision", "wheel_left_contact"),
        ("wheel_right_link", "wheel_right_collision", "wheel_right_contact"),
        ("caster_back_right_link", "collision", "caster_back_right_contact"),
        ("caster_back_left_link", "collision", "caster_back_left_contact"),
        ("base_scan", "lidar_sensor_collision", "lidar_contact"),
        ("camera_link", "collision", "camera_contact"),
    ):
        t = insert_contact_sensor(
            t, link_name=link_name, collision_name=collision_name,
            sensor_name=sensor_name,
        )

    # 5. Model pose publisher. Pose ground truth.
    plugin_anchor = """      <plugin
        filename="gz-sim-joint-state-publisher-system\""""
    pose_plugin = """      <!-- study addition: pose ground truth. EVALUATION ONLY.
           Never subscribed by AMCL, the planner or the controller. -->
      <plugin
        filename="gz-sim-pose-publisher-system"
        name="gz::sim::systems::PosePublisher">
        <publish_link_pose>false</publish_link_pose>
        <publish_visual_pose>false</publish_visual_pose>
        <publish_collision_pose>false</publish_collision_pose>
        <publish_sensor_pose>false</publish_sensor_pose>
        <publish_model_pose>true</publish_model_pose>
        <publish_nested_model_pose>false</publish_nested_model_pose>
        <use_pose_vector_msg>false</use_pose_vector_msg>
        <static_publisher>false</static_publisher>
        <update_frequency>30</update_frequency>
      </plugin>

"""
    t = replace_once(t, plugin_anchor, pose_plugin + plugin_anchor, "pose publisher")

    DST.write_text(HEADER + t)
    print(f"wrote {DST}")
    print("  lidar 10 Hz, RGB-D 640x480 @10 Hz, limits 0.35 / 1.0,")
    print("  full-body contact, pose and semantic-label evaluation sensors added")
    return 0


if __name__ == "__main__":
    sys.exit(main())

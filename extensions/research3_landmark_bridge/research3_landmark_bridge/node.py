"""Publish catalogue-associated RGB-D landmarks as semantic-observation/v1."""
from __future__ import annotations

import json
import pathlib
import threading

import numpy as np
import rclpy
from language_nav_interfaces.msg import SemanticObservation
from rclpy.duration import Duration
from rclpy.node import Node
from rclpy.qos import QoSProfile, ReliabilityPolicy, qos_profile_sensor_data
from rclpy.time import Time
from sensor_msgs.msg import CameraInfo, Image
from tf2_ros import Buffer, TransformException, TransformListener

from .core import (
    OBSERVATION_SCHEMA_VERSION,
    associate_detections,
    calibration_temperature,
    detect_color_markers,
    load_landmark_scene,
    project_pixel_to_frame,
)
from semantic_perception.live_risk_node import decode_image
from semantic_perception.projection import quaternion_matrix


def _stamp_ns(message: Image) -> int:
    return int(message.header.stamp.sec) * 1_000_000_000 + int(message.header.stamp.nanosec)


class LandmarkObservationNode(Node):
    def __init__(self) -> None:
        super().__init__("research3_landmark_bridge")
        self.declare_parameter("scene", "")
        self.declare_parameter("calibration", "")
        self.declare_parameter("rgb_topic", "/camera/image")
        self.declare_parameter("depth_topic", "/camera/depth_image")
        self.declare_parameter("camera_info_topic", "/camera/camera_info")
        self.declare_parameter("output_topic", "/semantic_observations")
        self.declare_parameter("sync_tolerance_ms", 3.0)
        self.declare_parameter("color_tolerance", 38.0)
        self.declare_parameter("min_pixels", 18)
        self.declare_parameter("association_radius_m", 0.9)
        self.declare_parameter("review_log", "")

        scene_path = pathlib.Path(str(self.get_parameter("scene").value)).expanduser()
        if not str(scene_path) or not scene_path.is_file():
            raise ValueError("scene parameter must name an existing landmark-scene/v1 catalogue")
        self.scene = load_landmark_scene(scene_path)
        calibration_value = str(self.get_parameter("calibration").value)
        self.temperature = calibration_temperature(calibration_value or None)
        if not calibration_value:
            self.get_logger().warning(
                "no landmark calibration artifact supplied; confidence is uncalibrated development output"
            )
        self.sync_tolerance_ns = int(float(self.get_parameter("sync_tolerance_ms").value) * 1e6)
        self.color_tolerance = float(self.get_parameter("color_tolerance").value)
        self.min_pixels = int(self.get_parameter("min_pixels").value)
        self.association_radius_m = float(self.get_parameter("association_radius_m").value)
        self.source = f"research3-landmark-bridge:{self.scene.map_id}:v1"
        review_value = str(self.get_parameter("review_log").value)
        self.review_handle = None
        if review_value:
            review_path = pathlib.Path(review_value).expanduser()
            review_path.parent.mkdir(parents=True, exist_ok=True)
            self.review_handle = review_path.open("x", encoding="utf-8", buffering=1)
        self.sequence = 0
        self.rgb: dict[int, Image] = {}
        self.depth: dict[int, Image] = {}
        self.camera_info: CameraInfo | None = None
        self.processing_lock = threading.Lock()
        self.tf_buffer = Buffer()
        self.tf_listener = TransformListener(self.tf_buffer, self)
        output_qos = QoSProfile(depth=20, reliability=ReliabilityPolicy.RELIABLE)
        self.publisher = self.create_publisher(
            SemanticObservation, str(self.get_parameter("output_topic").value), output_qos
        )
        self.create_subscription(
            Image, str(self.get_parameter("rgb_topic").value), self._rgb,
            qos_profile_sensor_data,
        )
        self.create_subscription(
            Image, str(self.get_parameter("depth_topic").value), self._depth,
            qos_profile_sensor_data,
        )
        self.create_subscription(
            CameraInfo, str(self.get_parameter("camera_info_topic").value), self._info,
            qos_profile_sensor_data,
        )

    def _info(self, message: CameraInfo) -> None:
        self.camera_info = message

    def _rgb(self, message: Image) -> None:
        self._add(self.rgb, message)
        self._try_pair()

    def _depth(self, message: Image) -> None:
        self._add(self.depth, message)
        self._try_pair()

    @staticmethod
    def _add(buffer: dict[int, Image], message: Image) -> None:
        buffer[_stamp_ns(message)] = message
        while len(buffer) > 8:
            del buffer[min(buffer)]

    def _try_pair(self) -> None:
        if self.camera_info is None or not self.rgb or not self.depth:
            return
        if not self.processing_lock.acquire(blocking=False):
            return
        rgb_time = max(self.rgb)
        depth_time = min(self.depth, key=lambda value: abs(value - rgb_time))
        if abs(depth_time - rgb_time) > self.sync_tolerance_ns:
            self.processing_lock.release()
            return
        rgb_message = self.rgb.pop(rgb_time)
        depth_message = self.depth.pop(depth_time)
        try:
            self._process(rgb_message, depth_message)
        except TransformException as exc:
            self.get_logger().warning(
                f"waiting for camera-to-map transform: {exc}", throttle_duration_sec=5.0
            )
        except (KeyError, TypeError, ValueError) as exc:
            self.get_logger().error(
                f"dropping malformed landmark frame: {exc}", throttle_duration_sec=5.0
            )
        finally:
            self.processing_lock.release()

    def _process(self, rgb_message: Image, depth_message: Image) -> None:
        rgb = decode_image(rgb_message)
        depth = decode_image(depth_message).astype(np.float64)
        detections = detect_color_markers(
            rgb, depth, self.scene,
            color_tolerance=self.color_tolerance,
            min_pixels=self.min_pixels,
        )
        if not detections:
            self.sequence += 1
            return
        frame_id = rgb_message.header.frame_id or "camera_depth_optical_frame"
        transform = self.tf_buffer.lookup_transform(
            "map", frame_id, Time.from_msg(rgb_message.header.stamp),
            timeout=Duration(seconds=0.2),
        ).transform
        q, t = transform.rotation, transform.translation
        rotation = quaternion_matrix(q.x, q.y, q.z, q.w)
        translation = np.asarray([t.x, t.y, t.z], dtype=np.float64)
        camera_matrix = np.asarray(self.camera_info.k, dtype=np.float64).reshape(3, 3)
        points = [
            project_pixel_to_frame(item, camera_matrix, rotation, translation)
            for item in detections
        ]
        observations = associate_detections(
            detections, points, self.scene,
            maximum_distance_m=self.association_radius_m,
            temperature=self.temperature,
        )
        observed_at_ns = _stamp_ns(rgb_message)
        for item in observations:
            message = SemanticObservation()
            message.schema_version = OBSERVATION_SCHEMA_VERSION
            message.observation_id = f"{self.source}:{observed_at_ns}:{item.entity.entity_id}"
            message.entity_id = item.entity.entity_id
            message.category = item.entity.category
            attributes = sorted(item.entity.attributes.items())
            message.attribute_keys = [key for key, _ in attributes]
            message.attribute_values = [value for _, value in attributes]
            message.x = item.x
            message.y = item.y
            message.yaw = item.entity.yaw
            message.covariance = list(item.entity.covariance)
            message.confidence = item.confidence
            message.observed_at_ns = observed_at_ns
            message.frame_id = "map"
            message.source = self.source
            message.sequence = self.sequence
            message.region_id = item.entity.region_id
            self.publisher.publish(message)
            if self.review_handle is not None:
                self.review_handle.write(json.dumps({
                    "schema_version": "landmark-review-task/v1",
                    "observation_id": message.observation_id,
                    "partition": self.scene.partition,
                    "category": message.category,
                    "probability": message.confidence,
                    "entity_id": message.entity_id,
                    "region_id": message.region_id,
                    "observed_at_ns": observed_at_ns,
                    "source": self.source,
                    "pixel": {"u": item.detection.u, "v": item.detection.v},
                    "depth_m": item.detection.depth_m,
                    "pixels": item.detection.pixels,
                    "review_status": "pending_human_review",
                    "reviewer_id": "",
                    "correct": None,
                }, sort_keys=True) + "\n")
        self.sequence += 1


def main(args=None) -> None:
    rclpy.init(args=args)
    node = LandmarkObservationNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        if node.review_handle is not None:
            node.review_handle.close()
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":
    main()

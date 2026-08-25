"""Live RGB-D semantic inference and map-frame risk-grid ROS publisher."""
from __future__ import annotations

import json
import pathlib
import threading
import time

import numpy as np
import yaml

import rclpy
from builtin_interfaces.msg import Time
from nav_msgs.msg import OccupancyGrid
from rclpy.duration import Duration
from rclpy.executors import MultiThreadedExecutor
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from rclpy.time import Time as RclTime
from sensor_msgs.msg import CameraInfo, Image
from tf2_ros import Buffer, TransformException, TransformListener

from semantic_perception.model import GaussianPixelModel, ensemble_predict
from semantic_perception.projection import (
    inference_settings, pixel_risk, project_to_rolling_grid, quaternion_matrix,
)


def _deep_merge(parent: dict, child: dict) -> dict:
    result = dict(parent)
    for key, value in child.items():
        if key == "extends":
            continue
        if isinstance(value, dict) and isinstance(result.get(key), dict):
            result[key] = _deep_merge(result[key], value)
        else:
            result[key] = value
    return result


def load_system_config(
    path: pathlib.Path, root: pathlib.Path,
    seen: set[pathlib.Path] | None = None,
) -> dict:
    path = path.resolve()
    seen = set() if seen is None else seen
    if path in seen:
        raise ValueError(f"system config inheritance cycle at {path}")
    seen.add(path)
    config = yaml.safe_load(path.read_text())
    if config.get("extends"):
        parent = pathlib.Path(config["extends"])
        parent = parent if parent.is_absolute() else root / parent
        config = _deep_merge(load_system_config(parent, root, seen), config)
    return config


def decode_image(message: Image) -> np.ndarray:
    encoding = message.encoding.lower()
    if encoding in {"rgb8", "bgr8", "8uc3"}:
        channels, dtype = 3, np.uint8
    elif encoding == "32fc1":
        channels = 1
        dtype = np.dtype(">f4" if message.is_bigendian else "<f4")
    else:
        raise ValueError(f"unsupported live image encoding {message.encoding!r}")
    itemsize = np.dtype(dtype).itemsize
    row_values = int(message.step) // itemsize
    raw = np.frombuffer(message.data, dtype=dtype)
    if raw.size != int(message.height) * row_values:
        raise ValueError("image data length does not match height/step")
    values = raw.reshape(int(message.height), row_values)[:, : int(message.width) * channels]
    if channels == 1:
        return values.reshape(int(message.height), int(message.width)).copy()
    image = values.reshape(int(message.height), int(message.width), channels).copy()
    return image[..., ::-1] if encoding == "bgr8" else image


def _stamp_ns(message: Image) -> int:
    return int(message.header.stamp.sec) * 1_000_000_000 + int(message.header.stamp.nanosec)


class LiveRiskNode(Node):
    def __init__(self) -> None:
        super().__init__("semantic_live_risk")
        self.declare_parameter("repo_root", "")
        self.declare_parameter("system_config", "")
        self.declare_parameter("downsample", 4)
        self.declare_parameter("sync_tolerance_ms", 2.0)
        self.declare_parameter("grid_resolution", 0.10)
        self.declare_parameter("grid_width", 120)
        self.declare_parameter("grid_height", 120)
        self.declare_parameter("rgb_topic", "/camera/image")
        root_value = self.get_parameter("repo_root").value
        config_value = self.get_parameter("system_config").value
        if not root_value or not config_value:
            raise ValueError("repo_root and system_config parameters are required")
        self.root = pathlib.Path(root_value).resolve()
        config_path = pathlib.Path(config_value)
        config_path = config_path if config_path.is_absolute() else self.root / config_path
        self.system = load_system_config(config_path, self.root)
        if not self.system.get("perception", {}).get("enabled"):
            raise ValueError("live risk node requires a semantic system")

        checkpoint = pathlib.Path(self.system["perception"]["checkpoint"])
        checkpoint = checkpoint if checkpoint.is_absolute() else self.root / checkpoint
        calibration = yaml.safe_load((checkpoint / "calibration.yaml").read_text())
        members, self.temperature, self.lambda_u = inference_settings(self.system)
        scale = self.system.get("risk", {}).get("uncertainty_scale")
        self.uncertainty_scale = float(scale) if scale is not None else None
        self.models = [
            GaussianPixelModel.load(checkpoint / f"member_{index}.npz")
            for index in range(members)
        ]
        if members > 1 and members != len(calibration.get("member_sha256", [])):
            raise ValueError("configured ensemble size does not match calibrated checkpoint")
        ontology_path = pathlib.Path(self.system["perception"]["ontology"])
        ontology_path = ontology_path if ontology_path.is_absolute() else self.root / ontology_path
        ontology = yaml.safe_load(ontology_path.read_text())
        classes = sorted(ontology["classes"], key=lambda item: item["id"])
        if [item["id"] for item in classes] != list(range(6)):
            raise ValueError("live projection requires contiguous ontology IDs 0..5")
        self.class_weights = np.asarray(
            [item["hazard_weight"] for item in classes], dtype=np.float32
        )
        self.downsample = int(self.get_parameter("downsample").value)
        self.sync_tolerance_ns = int(float(self.get_parameter("sync_tolerance_ms").value) * 1e6)
        self.grid_resolution = float(self.get_parameter("grid_resolution").value)
        self.grid_width = int(self.get_parameter("grid_width").value)
        self.grid_height = int(self.get_parameter("grid_height").value)

        self.rgb: dict[int, Image] = {}
        self.depth: dict[int, Image] = {}
        self.processing_lock = threading.Lock()
        self.camera_info: CameraInfo | None = None
        self.tf_buffer = Buffer()
        self.tf_listener = TransformListener(self.tf_buffer, self)
        self.classes_pub = self.create_publisher(
            Image, "/semantic/classes", qos_profile_sensor_data
        )
        self.confidence_pub = self.create_publisher(
            Image, "/semantic/confidence", qos_profile_sensor_data
        )
        self.uncertainty_pub = self.create_publisher(
            Image, "/semantic/uncertainty", qos_profile_sensor_data
        )
        # Full probabilities and a frame-stamped latency sample are evaluation outputs.
        # Navigation consumes neither; the episode monitor pairs them with Gazebo's
        # evaluation-only labels to populate the preregistered perception outcomes.
        self.probabilities_pub = self.create_publisher(
            Image, "/semantic/probabilities", qos_profile_sensor_data
        )
        self.latency_pub = self.create_publisher(
            Image, "/semantic/inference_latency_ms", qos_profile_sensor_data
        )
        self.risk_pub = self.create_publisher(
            OccupancyGrid, "/semantic/risk_grid", qos_profile_sensor_data
        )
        self.odom_risk_pub = self.create_publisher(
            OccupancyGrid, "/semantic/risk_grid_odom", qos_profile_sensor_data
        )
        self.create_subscription(
            Image, str(self.get_parameter("rgb_topic").value), self._rgb,
            qos_profile_sensor_data,
        )
        self.create_subscription(Image, "/camera/depth_image", self._depth, qos_profile_sensor_data)
        self.create_subscription(
            CameraInfo, "/camera/camera_info", self._info, qos_profile_sensor_data
        )
        self.get_logger().info(json.dumps({
            "system_id": self.system["system_id"], "members": len(self.models),
            "temperature": self.temperature, "lambda_u": self.lambda_u,
            "uncertainty_scale": self.uncertainty_scale,
        }, sort_keys=True))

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
        rgb_msg = self.rgb.pop(rgb_time)
        depth_msg = self.depth.pop(depth_time)
        try:
            self._process(rgb_msg, depth_msg)
        except TransformException as exc:
            self.get_logger().warning(
                f"waiting for camera-to-map transform: {exc}", throttle_duration_sec=5.0
            )
        except (ValueError, OSError) as exc:
            self.get_logger().error(
                f"dropping malformed RGB-D pair: {exc}", throttle_duration_sec=5.0
            )
        finally:
            self.processing_lock.release()

    def _process(self, rgb_msg: Image, depth_msg: Image) -> None:
        rgb = decode_image(rgb_msg)[:: self.downsample, :: self.downsample]
        depth = decode_image(depth_msg)[:: self.downsample, :: self.downsample].astype(np.float32)
        if rgb.shape[:2] != depth.shape:
            raise ValueError(f"RGB/depth shapes disagree: {rgb.shape}, {depth.shape}")
        inference_started = time.perf_counter()
        probabilities, _entropy, uncertainty = ensemble_predict(
            self.models, rgb[None], self.temperature
        )
        inference_latency_ms = (time.perf_counter() - inference_started) * 1000.0
        probabilities, uncertainty = probabilities[0], uncertainty[0]
        classes = probabilities.argmax(axis=-1).astype(np.uint8)
        confidence = probabilities.max(axis=-1).astype(np.float32)
        risk = pixel_risk(
            probabilities, self.class_weights, uncertainty, self.lambda_u,
            self.uncertainty_scale,
        )

        frame_id = rgb_msg.header.frame_id or "camera_depth_frame"
        k = np.asarray(self.camera_info.k, dtype=np.float64).reshape(3, 3).copy()
        k[0, :] /= self.downsample
        k[1, :] /= self.downsample
        k[2, 2] = 1.0
        grids = {}
        for target_frame in ("map", "odom"):
            transform = self.tf_buffer.lookup_transform(
                target_frame, frame_id, RclTime.from_msg(rgb_msg.header.stamp),
                timeout=Duration(seconds=0.2),
            ).transform
            q, t = transform.rotation, transform.translation
            rotation = quaternion_matrix(q.x, q.y, q.z, q.w)
            translation = np.asarray([t.x, t.y, t.z])
            grids[target_frame] = project_to_rolling_grid(
                risk, depth, k, rotation, translation, self.grid_resolution,
                self.grid_width, self.grid_height,
            )
        self.classes_pub.publish(self._image(classes, "mono8", rgb_msg))
        self.confidence_pub.publish(self._image(confidence, "32FC1", rgb_msg))
        self.uncertainty_pub.publish(self._image(uncertainty.astype(np.float32), "32FC1", rgb_msg))
        self.probabilities_pub.publish(
            self._image(probabilities.astype(np.float32), "32FC6", rgb_msg)
        )
        self.latency_pub.publish(self._image(
            np.asarray([[inference_latency_ms]], dtype=np.float32), "32FC1", rgb_msg
        ))
        self.risk_pub.publish(self._grid(*grids["map"], rgb_msg.header.stamp, "map"))
        self.odom_risk_pub.publish(self._grid(*grids["odom"], rgb_msg.header.stamp, "odom"))

    @staticmethod
    def _image(array: np.ndarray, encoding: str, source: Image) -> Image:
        array = np.ascontiguousarray(array)
        message = Image()
        message.header = source.header
        message.height, message.width = array.shape[:2]
        message.encoding = encoding
        message.is_bigendian = False
        message.step = int(array.strides[0])
        message.data = array.tobytes()
        return message

    def _grid(
        self, grid: np.ndarray, origin: tuple[float, float], stamp: Time, frame_id: str
    ) -> OccupancyGrid:
        message = OccupancyGrid()
        message.header.stamp = stamp
        message.header.frame_id = frame_id
        message.info.map_load_time = stamp
        message.info.resolution = self.grid_resolution
        message.info.width = self.grid_width
        message.info.height = self.grid_height
        message.info.origin.position.x = origin[0]
        message.info.origin.position.y = origin[1]
        message.info.origin.orientation.w = 1.0
        message.data = grid.reshape(-1).astype(np.int8).tolist()
        return message


def main(args=None) -> None:
    rclpy.init(args=args)
    node = LiveRiskNode()
    # TransformListener uses a reentrant callback group. A two-thread executor lets TF
    # advance while the node's mutually-exclusive camera group performs inference.
    executor = MultiThreadedExecutor(num_threads=2)
    executor.add_node(node)
    try:
        executor.spin()
    except KeyboardInterrupt:
        # Normal episode teardown sends SIGINT to the owned process group.
        pass
    finally:
        executor.shutdown()
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":
    main()

"""Deterministically corrupt RGB images for the frozen camera-shift treatment."""
from __future__ import annotations

import numpy as np
import rclpy
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import Image

from semantic_perception.live_risk_node import decode_image


def box_blur(image: np.ndarray, kernel: int) -> np.ndarray:
    kernel = int(kernel)
    if kernel <= 1:
        return image.copy()
    if kernel % 2 == 0:
        raise ValueError("blur kernel must be odd")
    radius = kernel // 2
    padded = np.pad(image.astype(np.float32), ((0, 0), (radius, radius), (0, 0)), mode="edge")
    cumulative = np.cumsum(padded, axis=1, dtype=np.float32)
    cumulative = np.pad(cumulative, ((0, 0), (1, 0), (0, 0)))
    return ((cumulative[:, kernel:] - cumulative[:, :-kernel]) / kernel).astype(np.uint8)


def corrupt(image: np.ndarray, params: dict, seed: int) -> np.ndarray:
    output = image.astype(np.float32)
    ev = float(params.get("exposure_error_ev", 0.0))
    output *= 2.0 ** ev
    sigma = float(params.get("gaussian_noise_sigma", 0.0))
    if sigma:
        output += np.random.default_rng(seed).normal(0.0, sigma, output.shape)
    output = np.clip(output, 0, 255).astype(np.uint8)
    kernel = int(params.get("blur_kernel", params.get("motion_blur_px",
                 params.get("severe_blur_px", 1))))
    output = box_blur(output, kernel)
    fraction = float(params.get("lens_occlusion_fraction", 0.0))
    if fraction:
        width = max(1, round(output.shape[1] * fraction))
        output[:, -width:] = 0
    return output


class CameraShiftNode(Node):
    def __init__(self) -> None:
        super().__init__("camera_shift")
        self.declare_parameter("seed", 0)
        self.declare_parameter("gaussian_noise_sigma", 0.0)
        self.declare_parameter("blur_kernel", 1)
        self.declare_parameter("motion_blur_px", 1)
        self.declare_parameter("exposure_error_ev", 0.0)
        self.declare_parameter("dropout_probability", 0.0)
        self.declare_parameter("severe_blur_px", 1)
        self.declare_parameter("lens_occlusion_fraction", 0.0)
        self.seed = int(self.get_parameter("seed").value)
        self.params = {name: self.get_parameter(name).value for name in (
            "gaussian_noise_sigma", "blur_kernel", "motion_blur_px",
            "exposure_error_ev", "dropout_probability", "severe_blur_px",
            "lens_occlusion_fraction",
        )}
        self.publisher = self.create_publisher(Image, "/camera/shifted_image", qos_profile_sensor_data)
        self.create_subscription(Image, "/camera/image", self._receive, qos_profile_sensor_data)

    def _receive(self, message: Image) -> None:
        stamp = int(message.header.stamp.sec) * 1_000_000_000 + int(message.header.stamp.nanosec)
        frame_seed = (self.seed * 1_000_003 + stamp) % (2**63 - 1)
        dropout = float(self.params["dropout_probability"])
        if dropout and np.random.default_rng(frame_seed).random() < dropout:
            return
        image = corrupt(decode_image(message), self.params, frame_seed)
        shifted = Image()
        shifted.header = message.header
        shifted.height, shifted.width = image.shape[:2]
        shifted.encoding = "rgb8"
        shifted.is_bigendian = False
        shifted.step = shifted.width * 3
        shifted.data = image.tobytes()
        self.publisher.publish(shifted)


def main() -> None:
    rclpy.init()
    node = CameraShiftNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":
    main()

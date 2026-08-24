#!/usr/bin/env python3
"""Capture synchronized native RGB/depth/semantic frames from data-only Gazebo scenes."""
from __future__ import annotations

import argparse
import json
import os
import pathlib
import signal
import subprocess
import sys
import time

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
ALLOWED_MAPS = {
    "development": {f"dev_{index:02d}" for index in range(1, 6)},
    "validation": {f"val_{index:02d}" for index in range(3)},
}

try:
    import rclpy
    from rclpy.node import Node
    from rclpy.qos import qos_profile_sensor_data
    from sensor_msgs.msg import CameraInfo, Image
except ImportError as exc:  # pragma: no cover - exercised on the ROS workstation
    raise SystemExit("source scripts/env.sh before capture") from exc


def stamp_ns(message) -> int:
    return int(message.header.stamp.sec) * 1_000_000_000 + int(message.header.stamp.nanosec)


def file_sha256(path: pathlib.Path) -> str:
    import hashlib
    return hashlib.sha256(path.read_bytes()).hexdigest()


def capture_provenance() -> dict:
    status = subprocess.run(
        ["git", "status", "--porcelain"], cwd=ROOT, check=True,
        capture_output=True, text=True,
    ).stdout.strip()
    if status:
        raise SystemExit(
            "REFUSING: semantic capture requires a clean committed tree; commit the "
            "sensor, generator, manifests and capture code first"
        )
    commit = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=ROOT, check=True,
        capture_output=True, text=True,
    ).stdout.strip()
    return {
        "commit_sha": commit,
        "capture_script_sha256": file_sha256(pathlib.Path(__file__)),
        "scene_generator_sha256": file_sha256(ROOT / "rcn" / "semantic_scenes.py"),
        "robot_sensor_sha256": file_sha256(
            ROOT / "src" / "robot_description" / "urdf" / "rcn_waffle.sdf.xacro"
        ),
        "bridge_config_sha256": file_sha256(
            ROOT / "src" / "simulation_worlds" / "config" / "bridge.yaml"
        ),
    }


def validate_manifest_scope(manifest: dict, manifest_path: pathlib.Path) -> None:
    """Refuse any capture manifest that could touch protected or off-split assets."""
    split = manifest.get("split")
    if split not in ALLOWED_MAPS:
        raise SystemExit("capture is restricted to development and validation splits")
    if manifest.get("protected_test_read") is not False:
        raise SystemExit("manifest does not explicitly attest protected_test_read=false")
    expected_world_dir = (manifest_path.parent / "worlds").resolve()
    for record in manifest.get("records", []):
        world = pathlib.Path(record.get("world_path", ""))
        world = world if world.is_absolute() else ROOT / world
        try:
            world.resolve().relative_to(expected_world_dir)
        except ValueError as exc:
            raise SystemExit(f"{record.get('scene_id')}: world is outside split world directory") from exc
        if record.get("split") != split or record.get("map_id") not in ALLOWED_MAPS[split]:
            raise SystemExit(f"{record.get('scene_id')}: record crossed its declared split")
        if not world.is_file():
            raise SystemExit(f"{record.get('scene_id')}: missing rendered world {world}")


def decode_image(message: Image) -> np.ndarray:
    encoding = message.encoding.lower()
    if encoding in {"rgb8", "bgr8", "8uc3"}:
        channels, dtype = 3, np.uint8
    elif encoding in {"mono8", "8uc1"}:
        channels, dtype = 1, np.uint8
    elif encoding in {"32fc1"}:
        channels, dtype = 1, np.dtype(">f4" if message.is_bigendian else "<f4")
    else:
        raise ValueError(f"unsupported image encoding {message.encoding!r}")
    itemsize = np.dtype(dtype).itemsize
    row_values = int(message.step) // itemsize
    raw = np.frombuffer(message.data, dtype=dtype)
    if raw.size != int(message.height) * row_values:
        raise ValueError("image data length does not match height/step")
    rows = raw.reshape(int(message.height), row_values)
    values = rows[:, : int(message.width) * channels]
    if channels == 1:
        return values.reshape(int(message.height), int(message.width)).copy()
    image = values.reshape(int(message.height), int(message.width), channels).copy()
    return image[..., ::-1] if encoding == "bgr8" else image


class PairedFrameCollector(Node):
    def __init__(self, warmup_frames: int, tolerance_ns: int):
        super().__init__("semantic_dataset_collector")
        self.warmup_frames = warmup_frames
        self.tolerance_ns = tolerance_ns
        self.buffers: dict[str, dict[int, Image]] = {"rgb": {}, "depth": {}, "labels": {}}
        self.camera_info: CameraInfo | None = None
        self.matches = 0
        self.result: dict | None = None
        self.create_subscription(Image, "/camera/image", lambda msg: self._add("rgb", msg), qos_profile_sensor_data)
        self.create_subscription(Image, "/camera/depth_image", lambda msg: self._add("depth", msg), qos_profile_sensor_data)
        self.create_subscription(
            Image, "/camera/segmentation", lambda msg: self._add("labels", msg), qos_profile_sensor_data
        )
        self.create_subscription(CameraInfo, "/camera/camera_info", self._camera_info, qos_profile_sensor_data)

    def _camera_info(self, message: CameraInfo) -> None:
        self.camera_info = message

    def _add(self, kind: str, message: Image) -> None:
        buffer = self.buffers[kind]
        buffer[stamp_ns(message)] = message
        while len(buffer) > 12:
            del buffer[min(buffer)]
        self._try_match()

    def _try_match(self) -> None:
        if self.result is not None or self.camera_info is None or not all(self.buffers.values()):
            return
        label_time = max(self.buffers["labels"])
        selected = {"labels": label_time}
        for kind in ("rgb", "depth"):
            nearest = min(self.buffers[kind], key=lambda value: abs(value - label_time))
            if abs(nearest - label_time) > self.tolerance_ns:
                return
            selected[kind] = nearest
        rgb_msg = self.buffers["rgb"].pop(selected["rgb"])
        depth_msg = self.buffers["depth"].pop(selected["depth"])
        labels_msg = self.buffers["labels"].pop(selected["labels"])
        self.matches += 1
        if self.matches <= self.warmup_frames:
            return
        rgb = decode_image(rgb_msg)
        depth = decode_image(depth_msg).astype(np.float32)
        label_rgb = decode_image(labels_msg)
        if label_rgb.ndim == 3:
            if not np.array_equal(label_rgb[..., 0], label_rgb[..., 1]) or not np.array_equal(
                label_rgb[..., 0], label_rgb[..., 2]
            ):
                raise ValueError("Gazebo labels_map channels disagree")
            labels = label_rgb[..., 0]
        else:
            labels = label_rgb
        if rgb.shape[:2] != depth.shape or depth.shape != labels.shape:
            raise ValueError(f"unaligned frame shapes: {rgb.shape}, {depth.shape}, {labels.shape}")
        self.result = {
            "rgb": rgb,
            "depth": depth,
            "labels": labels.astype(np.uint8),
            "camera_k": np.asarray(self.camera_info.k, dtype=np.float64),
            "rgb_stamp_ns": selected["rgb"],
            "depth_stamp_ns": selected["depth"],
            "label_stamp_ns": selected["labels"],
            "sync_delta_ns": max(selected.values()) - min(selected.values()),
            "encodings": {
                "rgb": rgb_msg.encoding,
                "depth": depth_msg.encoding,
                "labels": labels_msg.encoding,
            },
        }


def stop_group(process: subprocess.Popen) -> None:
    if process.poll() is not None:
        return
    os.killpg(process.pid, signal.SIGINT)
    try:
        process.wait(timeout=12)
    except subprocess.TimeoutExpired:
        os.killpg(process.pid, signal.SIGKILL)
        process.wait(timeout=5)


def capture_scene(
    record: dict, native_dir: pathlib.Path, warmup: int, timeout_s: float, provenance: dict
) -> pathlib.Path:
    out = native_dir / f"{record['scene_id']}.npz"
    if out.exists():
        with np.load(out, allow_pickle=False) as data:
            metadata = json.loads(str(data["metadata"]))
        if metadata["world_sha256"] != record["world_sha256"] or metadata.get(
            "capture_provenance"
        ) != provenance:
            raise ValueError(f"{out}: existing capture belongs to a different world")
        print(f"skip {record['scene_id']}: existing verified capture")
        return out
    native_dir.mkdir(parents=True, exist_ok=True)
    log_dir = ROOT / "results" / "logs" / "semantic_capture"
    log_dir.mkdir(parents=True, exist_ok=True)
    pose = record["robot_pose"]
    world_path = pathlib.Path(record["world_path"])
    if not world_path.is_absolute():
        world_path = ROOT / world_path
    command = [
        "ros2", "launch", "simulation_worlds", "sim.launch.py",
        f"world_path:={world_path}",
        f"x_pose:={pose['x']}", f"y_pose:={pose['y']}", f"yaw:={pose['yaw']}",
    ]
    environment = os.environ.copy()
    environment["ROS_LOG_DIR"] = "/tmp/rcn_ros_logs"
    environment["GZ_LOG_PATH"] = "/tmp/rcn_gz_log"
    environment["GZ_FUEL_CACHE_PATH"] = "/tmp/rcn_gz_fuel"
    for path in (environment["ROS_LOG_DIR"], environment["GZ_LOG_PATH"], environment["GZ_FUEL_CACHE_PATH"]):
        pathlib.Path(path).mkdir(parents=True, exist_ok=True)
    log_path = log_dir / f"{record['scene_id']}.log"
    with log_path.open("w") as log:
        process = subprocess.Popen(
            command, cwd=ROOT, env=environment, stdout=log, stderr=subprocess.STDOUT,
            start_new_session=True, text=True,
        )
        node = PairedFrameCollector(warmup, tolerance_ns=2_000_000)
        deadline = time.monotonic() + timeout_s
        try:
            while node.result is None and time.monotonic() < deadline and process.poll() is None:
                rclpy.spin_once(node, timeout_sec=0.2)
            if node.result is None:
                raise RuntimeError(f"{record['scene_id']}: timed out; inspect {log_path}")
            result = node.result
        finally:
            node.destroy_node()
            stop_group(process)
    unique = set(int(value) for value in np.unique(result["labels"]))
    if not unique <= set(range(6)):
        raise ValueError(f"{record['scene_id']}: unexpected semantic IDs {sorted(unique)}")
    metadata = {**record, "capture_provenance": provenance, **{key: result[key] for key in (
        "rgb_stamp_ns", "depth_stamp_ns", "label_stamp_ns", "sync_delta_ns", "encodings"
    )}}
    np.savez_compressed(
        out, rgb=result["rgb"], depth=result["depth"], labels=result["labels"],
        camera_k=result["camera_k"], metadata=json.dumps(metadata, sort_keys=True),
    )
    print(f"captured {record['scene_id']}: classes={sorted(unique)} sync={result['sync_delta_ns']}ns")
    return out


def aggregate(manifest: dict, native_dir: pathlib.Path, out: pathlib.Path) -> None:
    images, depths, labels, metadata = [], [], [], []
    for record in manifest["records"]:
        path = native_dir / f"{record['scene_id']}.npz"
        with np.load(path, allow_pickle=False) as data:
            images.append(data["rgb"][::4, ::4])
            depths.append(data["depth"][::4, ::4])
            labels.append(data["labels"][::4, ::4])
            metadata.append(json.loads(str(data["metadata"])))
    image_array = np.stack(images)
    depth_array = np.stack(depths)
    label_array = np.stack(labels)
    counts = np.bincount(label_array.reshape(-1), minlength=6)
    if np.any(counts == 0):
        raise ValueError(f"aggregate is missing semantic classes: {counts.tolist()}")
    if any(item["sync_delta_ns"] > 2_000_000 for item in metadata):
        raise ValueError("aggregate contains a pair outside the 2 ms synchronization limit")
    np.savez_compressed(
        out, images=image_array, depth=depth_array, labels=label_array,
        scene_ids=np.asarray([item["scene_id"] for item in metadata]),
        map_ids=np.asarray([item["map_id"] for item in metadata]),
        scene_seeds=np.asarray([item["scene_seed"] for item in metadata]),
        metadata_json=json.dumps(metadata, sort_keys=True),
    )
    print(f"wrote {out}: images={image_array.shape} class_fraction={(counts/counts.sum()).round(5).tolist()}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=pathlib.Path, required=True)
    parser.add_argument("--limit", type=int)
    parser.add_argument("--warmup-frames", type=int, default=3)
    parser.add_argument("--timeout-s", type=float, default=45.0)
    args = parser.parse_args()
    if not os.environ.get("ROS_DISTRO"):
        raise SystemExit("source scripts/env.sh before capture")
    manifest = json.loads(args.manifest.read_text())
    validate_manifest_scope(manifest, args.manifest)
    provenance = capture_provenance()
    records = manifest["records"][: args.limit] if args.limit else manifest["records"]
    native_dir = args.manifest.parent / "native"
    rclpy.init()
    try:
        for record in records:
            capture_scene(record, native_dir, args.warmup_frames, args.timeout_s, provenance)
    finally:
        rclpy.shutdown()
    if args.limit is None:
        aggregate(manifest, native_dir, args.manifest.parent / "dataset.npz")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

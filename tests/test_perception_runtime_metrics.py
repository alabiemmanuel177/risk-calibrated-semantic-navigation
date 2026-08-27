from __future__ import annotations

import json

import numpy as np

from episode_logger.monitor import EpisodeMonitor
from rcn.perception_metrics import PerceptionAccumulator, validate_metric_snapshot


def test_streaming_metrics_are_complete_and_frame_loss_is_measured():
    acc = PerceptionAccumulator(classes=2, ece_bins=2)
    acc.observe_input(); acc.observe_input(); acc.observe_input()
    probabilities = np.asarray([[[.9, .1], [.2, .8]]])
    acc.observe(probabilities, np.asarray([[0, 1]]), np.asarray([[.01, .03]]), 8.0)
    acc.observe(probabilities, np.asarray([[0, 1]]), np.asarray([[.02, .04]]), 12.0)
    result = acc.snapshot()
    assert validate_metric_snapshot(result)
    assert result["miou"] == 1.0
    assert abs(result["ece"] - .15) < 1e-12
    assert result["inference_latency_ms_median"] == 10.0
    assert result["missed_frame_rate"] == 1 / 3


def test_empty_semantic_metrics_are_not_valid():
    assert not validate_metric_snapshot(PerceptionAccumulator().snapshot())


def test_s2_snapshot_preserves_same_frame_raw_and_calibrated_sufficient_stats():
    temperature = 2.0
    raw = np.asarray([[[.8, .2], [.3, .7]]], dtype=np.float64)
    calibrated = np.power(raw, 1.0 / temperature)
    calibrated /= calibrated.sum(axis=2, keepdims=True)
    acc = PerceptionAccumulator(classes=2, raw_temperature=temperature)
    acc.observe_input()
    acc.observe(
        calibrated, np.asarray([[0, 1]]), np.asarray([[.01, .03]]), 8.0,
    )
    result = acc.snapshot()
    assert result["perception_frame_count"] == 1
    assert result["perception_pixel_count"] == 2
    assert result["raw_nll"] < result["nll"]
    assert result["raw_brier"] < result["brier"]
    bins = json.loads(result["calibration_bins_json"])
    assert set(bins) == {"10", "15", "20"}
    for count in (10, 15, 20):
        for kind in ("calibrated", "raw"):
            assert sum(bins[str(count)][kind]["count"]) == 2


def test_monitor_pairs_oldest_complete_semantic_frame_before_newer_label():
    """A faster label stream must not starve a lagging, fully matchable output."""
    class LabelMessage:
        height = 1
        width = 1

    old_stamp = 100_000_000
    new_stamp = 200_000_000
    old_labels = LabelMessage()
    new_labels = LabelMessage()
    monitor = EpisodeMonitor.__new__(EpisodeMonitor)
    monitor._perception_buffers = {
        "labels": {old_stamp: old_labels, new_stamp: new_labels},
        "probabilities": {old_stamp: "probabilities"},
        "uncertainty": {old_stamp: "uncertainty"},
        "latency": {old_stamp: "latency"},
    }
    arrays = {
        old_labels: np.asarray([[0]], dtype=np.uint8),
        new_labels: np.asarray([[1]], dtype=np.uint8),
        "probabilities": np.full((1, 1, 6), 1.0 / 6.0, dtype=np.float32),
        "uncertainty": np.asarray([[0.1]], dtype=np.float32),
        "latency": np.asarray([[12.0]], dtype=np.float32),
    }
    monitor._image_array = lambda message, channels=1, stride=(1, 1): arrays[message]

    class Recorder:
        def __init__(self):
            self.calls = []

        def observe(self, probabilities, labels, uncertainty, latency):
            self.calls.append((probabilities, labels, uncertainty, latency))

    monitor._perception = Recorder()
    monitor._try_perception_pair()

    assert len(monitor._perception.calls) == 1
    assert old_stamp not in monitor._perception_buffers["labels"]
    assert new_stamp in monitor._perception_buffers["labels"]


def _image_message(array: np.ndarray, encoding: str):
    from types import SimpleNamespace

    channels = 1 if array.ndim == 2 else array.shape[2]
    itemsize = array.dtype.itemsize
    return SimpleNamespace(
        height=array.shape[0], width=array.shape[1], encoding=encoding,
        is_bigendian=False, step=array.shape[1] * channels * itemsize,
        data=array.tobytes(),
    )


def test_strided_decode_matches_full_decode_then_stride():
    rng = np.random.default_rng(7)
    rgb = rng.integers(0, 255, (8, 12, 3), dtype=np.uint8)
    mono = rng.integers(0, 255, (8, 12), dtype=np.uint8)
    floats = rng.random((8, 12), dtype=np.float32)
    for array, encoding, channels in (
        (rgb, "rgb8", 3), (mono, "mono8", 1), (floats, "32fc1", 1),
    ):
        message = _image_message(array, encoding)
        full = EpisodeMonitor._image_array(message, channels=channels)
        strided = EpisodeMonitor._image_array(
            message, channels=channels, stride=(4, 4))
        assert np.array_equal(strided, full[::4, ::4])
        assert np.array_equal(
            EpisodeMonitor._image_array(message, channels=channels, stride=(1, 1)),
            full,
        )


def test_full_resolution_labels_pair_bit_exactly_with_strided_decode():
    """The strided label path must feed observe() the exact pixels the old
    full-decode-then-downsample path selected."""
    rng = np.random.default_rng(11)
    label_full = rng.integers(0, 6, (8, 12), dtype=np.uint8)
    label_rgb = np.repeat(label_full[:, :, None], 3, axis=2)
    probabilities = rng.random((2, 3, 6), dtype=np.float32)
    probabilities /= probabilities.sum(axis=2, keepdims=True)
    uncertainty = rng.random((2, 3), dtype=np.float32)
    latency = np.full((1, 1), 9.5, dtype=np.float32)

    stamp = 42
    monitor = EpisodeMonitor.__new__(EpisodeMonitor)
    monitor._perception_buffers = {
        "labels": {stamp: _image_message(label_rgb, "rgb8")},
        "probabilities": {stamp: _image_message(probabilities, "32fc6")},
        "uncertainty": {stamp: _image_message(uncertainty, "32fc1")},
        "latency": {stamp: _image_message(latency, "32fc1")},
    }

    class Recorder:
        def observe(self, probabilities, labels, uncertainty, latency):
            self.labels = labels

    monitor._perception = Recorder()
    monitor._try_perception_pair()
    assert np.array_equal(monitor._perception.labels, label_full[::4, ::4])


def test_raw_input_subscription_only_counts_frames():
    acc = PerceptionAccumulator()
    monitor = EpisodeMonitor.__new__(EpisodeMonitor)
    import threading

    monitor._lock = threading.Lock()
    monitor._active = True
    monitor._perception = acc
    monitor._on_perception_input(b"\x00" * 32)
    monitor._on_perception_input(b"\x00" * 32)
    assert acc.input_frames == 2


def test_monitor_executor_prefers_events_executor():
    import pathlib
    import sys

    sys.path.insert(0, str(
        pathlib.Path(__file__).resolve().parents[1] / "src" / "experiment_controller"))
    from experiment_controller.run_episode import make_monitor_executor

    executor = make_monitor_executor()
    try:
        assert type(executor).__name__ in {"EventsExecutor", "SingleThreadedExecutor"}
    finally:
        try:
            executor.shutdown()
        except Exception:  # noqa: BLE001
            pass

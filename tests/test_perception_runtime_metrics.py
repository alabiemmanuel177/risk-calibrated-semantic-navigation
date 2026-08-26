from __future__ import annotations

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


def test_monitor_pairs_oldest_complete_semantic_frame_before_newer_label():
    """A faster label stream must not starve a lagging, fully matchable output."""
    old_stamp = 100_000_000
    new_stamp = 200_000_000
    monitor = EpisodeMonitor.__new__(EpisodeMonitor)
    monitor._perception_buffers = {
        "labels": {old_stamp: "old_labels", new_stamp: "new_labels"},
        "probabilities": {old_stamp: "probabilities"},
        "uncertainty": {old_stamp: "uncertainty"},
        "latency": {old_stamp: "latency"},
    }
    arrays = {
        "old_labels": np.asarray([[0]], dtype=np.uint8),
        "new_labels": np.asarray([[1]], dtype=np.uint8),
        "probabilities": np.full((1, 1, 6), 1.0 / 6.0, dtype=np.float32),
        "uncertainty": np.asarray([[0.1]], dtype=np.float32),
        "latency": np.asarray([[12.0]], dtype=np.float32),
    }
    monitor._image_array = lambda message, channels=1: arrays[message]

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

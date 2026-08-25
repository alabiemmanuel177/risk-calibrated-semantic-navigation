from __future__ import annotations

import numpy as np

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

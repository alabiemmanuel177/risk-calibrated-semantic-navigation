import numpy as np
import pytest

from rcn.risk import exponential_smooth, preserve_hard_obstacles, risk_score, risk_to_cost


def test_risk_is_monotonic_in_uncertainty():
    p = [0.7, 0.3]
    w = [0.0, 1.0]
    low = risk_score(p, w, uncertainty=0.1, lambda_u=0.4)
    high = risk_score(p, w, uncertainty=0.8, lambda_u=0.4)
    assert high >= low
    assert risk_to_cost(high) >= risk_to_cost(low)


def test_hard_obstacles_and_unknown_are_preserved():
    master = np.array([0, 120, 253, 254, 255], dtype=np.uint8)
    semantic = np.array([80, 80, 252, 252, 252], dtype=np.uint8)
    assert preserve_hard_obstacles(master, semantic).tolist() == [80, 120, 253, 254, 255]


def test_temporal_smoothing_is_bounded():
    out = exponential_smooth(np.array([0.0, 1.0]), np.array([1.0, 0.0]), 0.25)
    assert out.tolist() == pytest.approx([0.25, 0.75])
    with pytest.raises(ValueError):
        exponential_smooth([0], [1], 0.0)

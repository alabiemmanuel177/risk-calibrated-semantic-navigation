"""Metric fixtures. Hand-calculated values, so a refactor cannot silently change a
number that appears in the paper."""
import numpy as np
import pytest

from rcn.metrics import (
    brier_score, collisions_per_100m, expected_calibration_error, mean_iou,
    mutual_information, negative_log_likelihood, path_length, predictive_entropy,
    spl, temperature_scale,
)


class TestSPL:
    def test_failure_is_zero_regardless_of_path(self):
        assert spl(False, 10.0, 10.0) == 0.0

    def test_perfect_path_is_one(self):
        assert spl(True, 10.0, 10.0) == pytest.approx(1.0)

    def test_detour_is_penalised(self):
        assert spl(True, 10.0, 20.0) == pytest.approx(0.5)

    def test_shortcut_cannot_exceed_one(self):
        # A robot that cuts a corner must not be rewarded above 1.0.
        assert spl(True, 10.0, 5.0) == pytest.approx(1.0)


class TestPathLength:
    def test_straight_line(self):
        xy = np.array([[0.0, 0.0], [3.0, 4.0]])
        assert path_length(xy) == pytest.approx(5.0)

    def test_single_point_is_zero(self):
        assert path_length(np.array([[1.0, 1.0]])) == 0.0


class TestCalibration:
    def test_perfectly_calibrated_has_zero_ece(self):
        # 100 samples at confidence 1.0, all correct.
        conf = np.ones(100)
        correct = np.ones(100, dtype=bool)
        assert expected_calibration_error(conf, correct) == pytest.approx(0.0)

    def test_maximally_overconfident(self):
        conf = np.ones(100)
        correct = np.zeros(100, dtype=bool)
        assert expected_calibration_error(conf, correct) == pytest.approx(1.0)

    def test_half_right_at_full_confidence(self):
        conf = np.ones(100)
        correct = np.array([True] * 50 + [False] * 50)
        assert expected_calibration_error(conf, correct) == pytest.approx(0.5)

    def test_shape_mismatch_raises(self):
        with pytest.raises(ValueError):
            expected_calibration_error(np.ones(5), np.ones(4, dtype=bool))


class TestScoringRules:
    def test_nll_of_certain_correct_prediction_is_zero(self):
        probs = np.array([[1.0, 0.0], [0.0, 1.0]])
        assert negative_log_likelihood(probs, np.array([0, 1])) == pytest.approx(0.0)

    def test_brier_of_certain_correct_prediction_is_zero(self):
        probs = np.array([[1.0, 0.0]])
        assert brier_score(probs, np.array([0])) == pytest.approx(0.0)

    def test_brier_of_certain_wrong_prediction_is_two(self):
        probs = np.array([[1.0, 0.0]])
        assert brier_score(probs, np.array([1])) == pytest.approx(2.0)


class TestTemperature:
    def test_temperature_one_is_plain_softmax(self):
        z = np.array([[2.0, 1.0, 0.1]])
        p = temperature_scale(z, 1.0)
        assert p.sum() == pytest.approx(1.0)
        assert np.argmax(p) == 0

    def test_high_temperature_flattens(self):
        z = np.array([[5.0, 0.0]])
        assert temperature_scale(z, 100.0).max() < temperature_scale(z, 1.0).max()

    def test_non_positive_temperature_raises(self):
        with pytest.raises(ValueError):
            temperature_scale(np.array([[1.0, 2.0]]), 0.0)


class TestUncertainty:
    def test_entropy_zero_when_certain(self):
        assert predictive_entropy(np.array([1.0, 0.0, 0.0])) == pytest.approx(0.0)

    def test_entropy_maximal_when_uniform(self):
        p = np.array([0.25] * 4)
        assert predictive_entropy(p) == pytest.approx(np.log(4))

    def test_agreeing_ensemble_has_no_mutual_information(self):
        # Members agree, so disagreement is zero even though each is uncertain.
        member = np.array([[0.5, 0.5], [0.5, 0.5], [0.5, 0.5]])
        assert mutual_information(member) == pytest.approx(0.0, abs=1e-9)

    def test_disagreeing_ensemble_has_positive_mutual_information(self):
        member = np.array([[1.0, 0.0], [0.0, 1.0]])
        assert mutual_information(member) > 0.5


class TestIoU:
    def test_perfect_prediction(self):
        a = np.array([0, 1, 2, 1])
        assert mean_iou(a, a, n_classes=3) == pytest.approx(1.0)

    def test_ignore_index_excluded(self):
        pred = np.array([0, 1, 0])
        target = np.array([0, 1, 255])
        assert mean_iou(pred, target, n_classes=2) == pytest.approx(1.0)

    def test_absent_class_does_not_count_as_perfect(self):
        # Class 2 appears in neither prediction nor target: excluded, not scored 1.0.
        pred = np.array([0, 0])
        target = np.array([0, 1])
        v = mean_iou(pred, target, n_classes=3)
        assert v < 1.0


def test_collisions_per_100m():
    assert collisions_per_100m(2, 50.0) == pytest.approx(4.0)
    assert np.isnan(collisions_per_100m(1, 0.0))

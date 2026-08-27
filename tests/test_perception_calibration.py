import pathlib
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src" / "semantic_perception"))
sys.path.insert(0, str(ROOT / "src" / "uncertainty_estimation"))

from semantic_perception.model import GaussianPixelModel, ensemble_predict  # noqa: E402
from uncertainty_estimation.calibration import (  # noqa: E402
    ece, ensemble_probabilities, fit_ensemble_temperature, fit_temperature, nll,
    softmax,
)


def test_temperature_fit_does_not_worsen_calibration_nll():
    logits = np.array([[8.0, 0.0], [7.0, 1.0], [6.0, 2.0], [5.0, 3.0]])
    labels = np.array([0, 0, 1, 1])
    temperature = fit_temperature(logits, labels)
    assert temperature > 1.0
    assert nll(softmax(logits, temperature), labels) < nll(softmax(logits), labels)


def test_ece_is_zero_for_correct_certain_predictions():
    p = np.array([[1.0, 0.0], [0.0, 1.0]])
    assert ece(p, np.array([0, 1])) == 0.0


def test_ensemble_uncertainty_shapes_and_nonnegative_mi():
    means = np.array([[0.2] * 8, [0.8] * 8], dtype=np.float32)
    variances = np.full_like(means, 0.05)
    models = [GaussianPixelModel(means, variances),
              GaussianPixelModel(means + 0.02, variances)]
    images = np.zeros((1, 4, 5, 3), dtype=np.uint8)
    p, entropy, mi = ensemble_predict(models, images)
    assert p.shape == (1, 4, 5, 2)
    assert entropy.shape == mi.shape == (1, 4, 5)
    assert (mi >= 0).all()


def test_ensemble_temperature_fits_runtime_probability_aggregation():
    member_logits = np.array([
        [[8.0, 0.0], [5.0, 3.0]],
        [[7.0, 1.0], [4.0, 4.0]],
    ])
    labels = np.array([0, 1])
    temperature = fit_ensemble_temperature(member_logits, labels)
    raw = ensemble_probabilities(member_logits, 1.0)
    calibrated = ensemble_probabilities(member_logits, temperature)
    assert temperature > 1.0
    assert nll(calibrated, labels) < nll(raw, labels)


def test_mean_softmax_is_not_softmax_of_mean_logits():
    logits = np.array([[[8.0, 0.0]], [[1.0, 0.0]]])
    runtime = ensemble_probabilities(logits, 2.0)
    wrong = softmax(logits.mean(axis=0), 2.0)
    assert not np.allclose(runtime, wrong)

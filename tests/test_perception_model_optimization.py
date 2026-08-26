"""Regression checks for the allocation-bounded live ensemble evaluator."""
from __future__ import annotations

import numpy as np

import semantic_perception.model as model_module
from semantic_perception.model import GaussianPixelModel, ensemble_predict, pixel_features


def _legacy_logits(model: GaussianPixelModel, images: np.ndarray) -> np.ndarray:
    features = pixel_features(images)
    delta = features[..., None, :] - model.means
    return -0.5 * np.sum(
        delta * delta / model.variances + np.log(model.variances), axis=-1
    )


def test_quadratic_logits_preserve_gaussian_predictions():
    rng = np.random.default_rng(42)
    means = rng.random((6, 8), dtype=np.float32)
    variances = rng.uniform(0.01, 0.5, (6, 8)).astype(np.float32)
    images = rng.integers(0, 256, size=(2, 24, 32, 3), dtype=np.uint8)
    model = GaussianPixelModel(means, variances)

    legacy = _legacy_logits(model, images)
    optimized = model.logits(images)

    np.testing.assert_allclose(optimized, legacy, rtol=2e-5, atol=2e-5)
    np.testing.assert_array_equal(optimized.argmax(axis=-1), legacy.argmax(axis=-1))


def test_ensemble_extracts_shared_features_once(monkeypatch):
    rng = np.random.default_rng(7)
    means = rng.random((6, 8), dtype=np.float32)
    variances = rng.uniform(0.01, 0.5, (6, 8)).astype(np.float32)
    models = [GaussianPixelModel(means + index * 0.01, variances) for index in range(3)]
    images = rng.integers(0, 256, size=(1, 24, 32, 3), dtype=np.uint8)
    original = model_module.pixel_features
    calls = 0

    def counted(values):
        nonlocal calls
        calls += 1
        return original(values)

    monkeypatch.setattr(model_module, "pixel_features", counted)
    probabilities, entropy, uncertainty = ensemble_predict(models, images, 1.3)

    assert calls == 1
    assert probabilities.shape == (1, 24, 32, 6)
    assert entropy.shape == uncertainty.shape == (1, 24, 32)

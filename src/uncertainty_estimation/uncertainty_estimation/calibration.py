"""Calibration and segmentation metrics shared by training, evaluation and pilots."""
from __future__ import annotations

import numpy as np
from scipy.optimize import minimize_scalar


def softmax(logits: np.ndarray, temperature: float = 1.0) -> np.ndarray:
    z = logits / max(float(temperature), 1e-6)
    z -= z.max(axis=-1, keepdims=True)
    exp = np.exp(z)
    return exp / exp.sum(axis=-1, keepdims=True)


def nll(probabilities: np.ndarray, labels: np.ndarray) -> float:
    flat_p = probabilities.reshape(-1, probabilities.shape[-1])
    flat_y = labels.reshape(-1)
    return float(-np.log(np.maximum(flat_p[np.arange(len(flat_y)), flat_y], 1e-9)).mean())


def brier(probabilities: np.ndarray, labels: np.ndarray) -> float:
    one_hot = np.eye(probabilities.shape[-1], dtype=np.float32)[labels]
    return float(np.sum((probabilities - one_hot) ** 2, axis=-1).mean())


def ece(probabilities: np.ndarray, labels: np.ndarray, bins: int = 15) -> float:
    confidence = probabilities.max(axis=-1).reshape(-1)
    prediction = probabilities.argmax(axis=-1).reshape(-1)
    target = labels.reshape(-1)
    edges = np.linspace(0.0, 1.0, bins + 1)
    value = 0.0
    for lo, hi in zip(edges[:-1], edges[1:]):
        mask = (confidence > lo) & (confidence <= hi)
        if mask.any():
            value += mask.mean() * abs((prediction[mask] == target[mask]).mean()
                                       - confidence[mask].mean())
    return float(value)


def mean_iou(prediction: np.ndarray, labels: np.ndarray, n_classes: int = 6) -> float:
    values = []
    for class_id in range(n_classes):
        pred = prediction == class_id
        true = labels == class_id
        union = np.logical_or(pred, true).sum()
        if union:
            values.append(np.logical_and(pred, true).sum() / union)
    return float(np.mean(values))


def fit_temperature(logits: np.ndarray, labels: np.ndarray) -> float:
    result = minimize_scalar(
        lambda log_t: nll(softmax(logits, np.exp(log_t)), labels),
        bounds=(np.log(0.05), np.log(20.0)), method="bounded",
        options={"xatol": 1e-5},
    )
    if not result.success:
        raise RuntimeError(f"temperature fit failed: {result.message}")
    return float(np.exp(result.x))

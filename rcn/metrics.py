"""Metric definitions. Every formula lives here exactly once so that the paper, the
logger and the tests cannot drift apart."""
from __future__ import annotations

import numpy as np


def spl(success: bool, shortest_m: float, executed_m: float) -> float:
    """Success weighted by Path Length.

    SPL = S * L / max(L, P), where L is the shortest feasible path and P the executed
    path. Anderson et al. 2018.
    """
    if not success:
        return 0.0
    if shortest_m is None or executed_m is None:
        return float("nan")
    denom = max(float(shortest_m), float(executed_m))
    if denom <= 0:
        return float("nan")
    return float(shortest_m) / denom


def expected_calibration_error(
    confidences: np.ndarray, correct: np.ndarray, n_bins: int = 15
) -> float:
    """ECE = sum_b (n_b / n) * |acc(b) - conf(b)|.

    Equal-width binning over [0, 1]. Report the binning rule and at least one
    sensitivity analysis, per the protocol.
    """
    confidences = np.asarray(confidences, dtype=float).ravel()
    correct = np.asarray(correct, dtype=bool).ravel()
    if confidences.size == 0:
        return float("nan")
    if confidences.shape != correct.shape:
        raise ValueError("confidences and correct must have the same shape")

    edges = np.linspace(0.0, 1.0, n_bins + 1)
    # np.digitize with right=True puts 0.0 in bin 0 and 1.0 in the last bin.
    idx = np.clip(np.digitize(confidences, edges[1:-1], right=True), 0, n_bins - 1)
    n = confidences.size
    ece = 0.0
    for b in range(n_bins):
        m = idx == b
        n_b = int(m.sum())
        if n_b == 0:
            continue
        ece += (n_b / n) * abs(correct[m].mean() - confidences[m].mean())
    return float(ece)


def reliability_bins(
    confidences: np.ndarray, correct: np.ndarray, n_bins: int = 15
) -> dict:
    """Per-bin counts, accuracy and mean confidence, for the reliability diagram."""
    confidences = np.asarray(confidences, dtype=float).ravel()
    correct = np.asarray(correct, dtype=bool).ravel()
    edges = np.linspace(0.0, 1.0, n_bins + 1)
    idx = np.clip(np.digitize(confidences, edges[1:-1], right=True), 0, n_bins - 1)
    counts, acc, conf = [], [], []
    for b in range(n_bins):
        m = idx == b
        counts.append(int(m.sum()))
        acc.append(float(correct[m].mean()) if m.any() else float("nan"))
        conf.append(float(confidences[m].mean()) if m.any() else float("nan"))
    return {"edges": edges, "counts": counts, "accuracy": acc, "confidence": conf}


def negative_log_likelihood(probs: np.ndarray, targets: np.ndarray, eps: float = 1e-12) -> float:
    """Mean NLL of the true class. probs is (N, K), targets is (N,) of class indices."""
    probs = np.asarray(probs, dtype=float)
    targets = np.asarray(targets, dtype=int).ravel()
    if probs.ndim != 2:
        raise ValueError("probs must be (N, K)")
    p_true = probs[np.arange(targets.size), targets]
    return float(-np.log(np.clip(p_true, eps, 1.0)).mean())


def brier_score(probs: np.ndarray, targets: np.ndarray) -> float:
    """Mean multiclass Brier score: sum_k (p_k - y_k)^2, averaged over samples."""
    probs = np.asarray(probs, dtype=float)
    targets = np.asarray(targets, dtype=int).ravel()
    onehot = np.zeros_like(probs)
    onehot[np.arange(targets.size), targets] = 1.0
    return float(((probs - onehot) ** 2).sum(axis=1).mean())


def temperature_scale(logits: np.ndarray, temperature: float) -> np.ndarray:
    """Softmax(z / T). Fit T on validation data only, never on the held-out test set."""
    if temperature <= 0:
        raise ValueError("temperature must be positive")
    z = np.asarray(logits, dtype=float) / float(temperature)
    z = z - z.max(axis=-1, keepdims=True)
    e = np.exp(z)
    return e / e.sum(axis=-1, keepdims=True)


def predictive_entropy(probs: np.ndarray, eps: float = 1e-12) -> np.ndarray:
    """Total uncertainty of the predictive distribution. probs is (..., K)."""
    p = np.asarray(probs, dtype=float)
    return -(p * np.log(np.clip(p, eps, 1.0))).sum(axis=-1)


def mutual_information(member_probs: np.ndarray, eps: float = 1e-12) -> np.ndarray:
    """Ensemble disagreement: H[mean_m p_m] - mean_m H[p_m].

    member_probs is (M, ..., K). This isolates epistemic uncertainty from the total,
    which predictive entropy alone conflates with aleatoric noise.
    """
    p = np.asarray(member_probs, dtype=float)
    if p.ndim < 2:
        raise ValueError("member_probs must be (M, ..., K)")
    mean_p = p.mean(axis=0)
    total = predictive_entropy(mean_p, eps)
    expected = predictive_entropy(p, eps).mean(axis=0)
    return total - expected


def mean_iou(pred: np.ndarray, target: np.ndarray, n_classes: int, ignore_index: int = 255) -> float:
    """Mean intersection-over-union. Classes absent from both prediction and target are
    excluded rather than counted as perfect or as zero."""
    pred = np.asarray(pred).ravel()
    target = np.asarray(target).ravel()
    keep = target != ignore_index
    pred, target = pred[keep], target[keep]
    ious = []
    for k in range(n_classes):
        p, t = pred == k, target == k
        union = np.logical_or(p, t).sum()
        if union == 0:
            continue
        ious.append(np.logical_and(p, t).sum() / union)
    return float(np.mean(ious)) if ious else float("nan")


def path_length(xy: np.ndarray) -> float:
    """Executed path length from a sequence of ground-truth positions, shape (N, 2)."""
    xy = np.asarray(xy, dtype=float)
    if xy.ndim != 2 or xy.shape[1] != 2 or xy.shape[0] < 2:
        return 0.0
    return float(np.linalg.norm(np.diff(xy, axis=0), axis=1).sum())


def collisions_per_100m(collision_count: int, path_length_m: float) -> float:
    if path_length_m is None or path_length_m <= 0:
        return float("nan")
    return 100.0 * float(collision_count) / float(path_length_m)

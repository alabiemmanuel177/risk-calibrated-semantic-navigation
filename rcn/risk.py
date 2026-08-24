"""Reference risk-cost computation used by fixtures and the offline pilot."""
from __future__ import annotations

import numpy as np


def risk_score(class_probabilities, class_weights, uncertainty=0.0, staleness=0.0,
               lambda_u=0.0, lambda_a=0.0):
    p = np.asarray(class_probabilities, dtype=float)
    w = np.asarray(class_weights, dtype=float)
    score = np.sum(p * w, axis=-1) + lambda_u * np.asarray(uncertainty) \
        + lambda_a * np.asarray(staleness)
    return np.clip(score, 0.0, 1.0)


def risk_to_cost(score, max_cost=252):
    return np.rint(np.clip(score, 0.0, 1.0) * max_cost).astype(np.uint8)


def preserve_hard_obstacles(master_cost, semantic_cost):
    """Fuse by maximum; 253-255 can therefore never be lowered."""
    return np.maximum(np.asarray(master_cost, dtype=np.uint8),
                      np.asarray(semantic_cost, dtype=np.uint8))


def exponential_smooth(previous, current, alpha):
    if not 0.0 < alpha <= 1.0:
        raise ValueError("alpha must be in (0, 1]")
    return alpha * np.asarray(current, dtype=float) \
        + (1.0 - alpha) * np.asarray(previous, dtype=float)

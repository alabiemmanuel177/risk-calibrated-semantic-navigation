"""Small reproducible semantic model used for the G3 engineering gate.

The model is a diagonal Gaussian pixel classifier over colour, chromaticity and image
coordinates.  It is deliberately dependency-light so the baseline can be reproduced
without silently installing a CUDA build on this ROCm workstation.  The interface
exposes logits, so temperature scaling and ensemble disagreement are evaluated exactly
as they will be for a later neural checkpoint.
"""
from __future__ import annotations

import pathlib

import numpy as np


def pixel_features(images: np.ndarray) -> np.ndarray:
    """Return per-pixel features for uint8 RGB images, shape (..., 8)."""
    rgb = images.astype(np.float32) / 255.0
    total = rgb.sum(axis=-1, keepdims=True) + 1e-4
    chroma = rgb / total
    h, w = rgb.shape[-3:-1]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    coords = np.stack((xx / max(w - 1, 1), yy / max(h - 1, 1)), axis=-1)
    coords = np.broadcast_to(coords, (*rgb.shape[:-3], h, w, 2))
    return np.concatenate((rgb, chroma, coords), axis=-1)


class GaussianPixelModel:
    def __init__(self, means: np.ndarray, variances: np.ndarray):
        self.means = np.asarray(means, dtype=np.float32)
        self.variances = np.asarray(variances, dtype=np.float32)
        # Expand the diagonal-Gaussian quadratic once at model load.  The live node
        # evaluates the same RGB-D frame for every ensemble member, so constructing a
        # (..., classes, features) delta tensor per member wastes memory bandwidth.
        self._precision = np.reciprocal(self.variances)
        self._linear = self.means * self._precision
        self._constant = np.sum(
            self.means * self._linear + np.log(self.variances), axis=-1
        )

    @classmethod
    def fit(cls, images: np.ndarray, labels: np.ndarray, n_classes: int = 6,
            scene_indices: np.ndarray | None = None) -> "GaussianPixelModel":
        if scene_indices is not None:
            images, labels = images[scene_indices], labels[scene_indices]
        feats = pixel_features(images).reshape(-1, 8)
        target = labels.reshape(-1)
        means, variances = [], []
        for class_id in range(n_classes):
            values = feats[target == class_id]
            if not len(values):
                raise ValueError(f"class {class_id} absent from training data")
            means.append(values.mean(axis=0))
            variances.append(np.maximum(values.var(axis=0), 2.5e-3))
        return cls(np.stack(means), np.stack(variances))

    def logits(self, images: np.ndarray) -> np.ndarray:
        return self.logits_from_features(pixel_features(images))

    def logits_from_features(self, features: np.ndarray) -> np.ndarray:
        """Evaluate precomputed pixel features without a class-sized delta tensor."""
        return -0.5 * (
            np.square(features) @ self._precision.T
            - 2.0 * features @ self._linear.T
            + self._constant
        )

    def save(self, path: str | pathlib.Path) -> pathlib.Path:
        path = pathlib.Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        np.savez(path, means=self.means, variances=self.variances)
        return path

    @classmethod
    def load(cls, path: str | pathlib.Path) -> "GaussianPixelModel":
        data = np.load(path)
        return cls(data["means"], data["variances"])


def softmax(logits: np.ndarray, temperature: float = 1.0) -> np.ndarray:
    z = logits / max(float(temperature), 1e-6)
    z = z - z.max(axis=-1, keepdims=True)
    exp = np.exp(z)
    return exp / exp.sum(axis=-1, keepdims=True)


def ensemble_predict(models: list[GaussianPixelModel], images: np.ndarray,
                     temperature: float = 1.0) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    # Feature extraction includes chromaticity and a coordinate grid.  It depends only
    # on the image, not the ensemble member, so compute it once per live frame.
    features = pixel_features(images)
    members = np.stack([
        softmax(model.logits_from_features(features), temperature)
        for model in models
    ])
    mean = members.mean(axis=0)
    entropy = -np.sum(mean * np.log(np.maximum(mean, 1e-9)), axis=-1)
    member_entropy = -np.sum(members * np.log(np.maximum(members, 1e-9)), axis=-1)
    mutual_information = entropy - member_entropy.mean(axis=0)
    return mean, entropy, np.maximum(mutual_information, 0.0)

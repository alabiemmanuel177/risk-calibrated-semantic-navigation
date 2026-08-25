"""Streaming, evaluation-only perception metrics for one navigation episode."""
from __future__ import annotations

import math

import numpy as np


class PerceptionAccumulator:
    """Accumulate frame-matched metrics without retaining episode-sized tensors."""

    def __init__(self, classes: int = 6, ece_bins: int = 15) -> None:
        self.classes = int(classes)
        self.ece_bins = int(ece_bins)
        self.confusion = np.zeros((classes, classes), dtype=np.int64)
        self.ece_count = np.zeros(ece_bins, dtype=np.int64)
        self.ece_confidence = np.zeros(ece_bins, dtype=np.float64)
        self.ece_correct = np.zeros(ece_bins, dtype=np.float64)
        self.nll_sum = 0.0
        self.brier_sum = 0.0
        self.pixel_count = 0
        self.uncertainty_values: list[np.ndarray] = []
        self.latencies_ms: list[float] = []
        self.input_frames = 0
        self.output_frames = 0

    def observe_input(self) -> None:
        self.input_frames += 1

    def observe(
        self,
        probabilities: np.ndarray,
        labels: np.ndarray,
        uncertainty: np.ndarray,
        latency_ms: float,
    ) -> None:
        probabilities = np.asarray(probabilities, dtype=np.float64)
        labels = np.asarray(labels, dtype=np.int64)
        uncertainty = np.asarray(uncertainty, dtype=np.float64)
        if probabilities.ndim != 3 or probabilities.shape[-1] != self.classes:
            raise ValueError("probabilities must have shape HxWxC")
        if labels.shape != probabilities.shape[:2] or uncertainty.shape != labels.shape:
            raise ValueError("probability, label and uncertainty shapes disagree")
        valid = (labels >= 0) & (labels < self.classes)
        if not np.any(valid):
            return
        probs = probabilities[valid]
        truth = labels[valid]
        unc = uncertainty[valid]
        if not np.all(np.isfinite(probs)) or not np.all(np.isfinite(unc)):
            raise ValueError("perception outputs must be finite")
        if np.any(probs < 0) or not np.allclose(probs.sum(axis=1), 1.0, atol=1e-4):
            raise ValueError("probabilities must be normalized")

        pred = probs.argmax(axis=1)
        np.add.at(self.confusion, (truth, pred), 1)
        confidence = probs.max(axis=1)
        correct = pred == truth
        bins = np.minimum((confidence * self.ece_bins).astype(int), self.ece_bins - 1)
        np.add.at(self.ece_count, bins, 1)
        np.add.at(self.ece_confidence, bins, confidence)
        np.add.at(self.ece_correct, bins, correct.astype(float))
        selected = np.clip(probs[np.arange(len(truth)), truth], 1e-12, 1.0)
        self.nll_sum += float(-np.log(selected).sum())
        one_hot = np.eye(self.classes, dtype=np.float64)[truth]
        self.brier_sum += float(np.square(probs - one_hot).sum(axis=1).sum())
        self.pixel_count += len(truth)
        # One deterministic stride sample per frame bounds memory while preserving the
        # pixel distribution far better than averaging each frame first.
        stride = max(1, len(unc) // 4096)
        self.uncertainty_values.append(unc[::stride].astype(np.float32, copy=True))
        self.latencies_ms.append(float(latency_ms))
        self.output_frames += 1

    def snapshot(self) -> dict[str, float | None]:
        if self.pixel_count == 0 or not self.latencies_ms:
            return {key: None for key in (
                "miou", "ece", "nll", "brier", "mean_uncertainty",
                "p95_uncertainty", "inference_latency_ms_median",
                "inference_latency_ms_p95", "missed_frame_rate",
            )}
        union = self.confusion.sum(axis=0) + self.confusion.sum(axis=1) \
            - np.diag(self.confusion)
        present = union > 0
        iou = np.diag(self.confusion)[present] / union[present]
        occupied = self.ece_count > 0
        accuracy = np.divide(
            self.ece_correct, self.ece_count, out=np.zeros(self.ece_bins), where=occupied
        )
        confidence = np.divide(
            self.ece_confidence, self.ece_count,
            out=np.zeros(self.ece_bins), where=occupied,
        )
        ece = np.sum(
            self.ece_count[occupied] / self.pixel_count
            * np.abs(accuracy[occupied] - confidence[occupied])
        )
        uncertainty = np.concatenate(self.uncertainty_values)
        latency = np.asarray(self.latencies_ms, dtype=float)
        missed = max(0, self.input_frames - self.output_frames)
        return {
            "miou": float(np.mean(iou)),
            "ece": float(ece),
            "nll": self.nll_sum / self.pixel_count,
            "brier": self.brier_sum / self.pixel_count,
            "mean_uncertainty": float(np.mean(uncertainty)),
            "p95_uncertainty": float(np.percentile(uncertainty, 95)),
            "inference_latency_ms_median": float(np.median(latency)),
            "inference_latency_ms_p95": float(np.percentile(latency, 95)),
            "missed_frame_rate": missed / max(1, self.input_frames),
        }


def validate_metric_snapshot(values: dict[str, float | None]) -> bool:
    """Return true only when every required semantic metric is finite."""
    return all(value is not None and math.isfinite(float(value)) for value in values.values())

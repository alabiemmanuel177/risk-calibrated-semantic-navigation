"""Streaming, evaluation-only perception metrics for one navigation episode."""
from __future__ import annotations

import math
import json

import numpy as np


class PerceptionAccumulator:
    """Accumulate frame-matched metrics without retaining episode-sized tensors."""

    def __init__(self, classes: int = 6, ece_bins: int = 15,
                 raw_temperature: float | None = None,
                 calibration_bin_counts: tuple[int, ...] = (10, 15, 20)) -> None:
        self.classes = int(classes)
        self.ece_bins = int(ece_bins)
        self.raw_temperature = (
            float(raw_temperature) if raw_temperature is not None else None
        )
        if self.raw_temperature is not None and self.raw_temperature <= 0:
            raise ValueError("raw_temperature must be positive")
        self.calibration_bin_counts = tuple(sorted(set(
            int(value) for value in (*calibration_bin_counts, self.ece_bins)
        )))
        self.confusion = np.zeros((classes, classes), dtype=np.int64)
        self.calibration_bins = {
            kind: {
                count: {
                    "count": np.zeros(count, dtype=np.int64),
                    "confidence_sum": np.zeros(count, dtype=np.float64),
                    "correct_sum": np.zeros(count, dtype=np.float64),
                }
                for count in self.calibration_bin_counts
            }
            for kind in ("calibrated", "raw")
        }
        self.nll_sum = 0.0
        self.brier_sum = 0.0
        self.raw_nll_sum = 0.0
        self.raw_brier_sum = 0.0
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
        self._observe_calibration("calibrated", probs, truth)
        selected = np.clip(probs[np.arange(len(truth)), truth], 1e-12, 1.0)
        self.nll_sum += float(-np.log(selected).sum())
        one_hot = np.eye(self.classes, dtype=np.float64)[truth]
        self.brier_sum += float(np.square(probs - one_hot).sum(axis=1).sum())
        if self.raw_temperature is not None:
            # The runtime publishes q=softmax(logits/T).  Its exact uncalibrated
            # counterpart is normalize(q**T), so H1 compares the same pixels and
            # frames without logging a second full probability tensor.
            raw = np.power(np.clip(probs, 1e-300, 1.0), self.raw_temperature)
            raw /= raw.sum(axis=1, keepdims=True)
            self._observe_calibration("raw", raw, truth)
            raw_selected = np.clip(raw[np.arange(len(truth)), truth], 1e-12, 1.0)
            self.raw_nll_sum += float(-np.log(raw_selected).sum())
            self.raw_brier_sum += float(
                np.square(raw - one_hot).sum(axis=1).sum()
            )
        self.pixel_count += len(truth)
        # One deterministic stride sample per frame bounds memory while preserving the
        # pixel distribution far better than averaging each frame first.
        stride = max(1, len(unc) // 4096)
        self.uncertainty_values.append(unc[::stride].astype(np.float32, copy=True))
        self.latencies_ms.append(float(latency_ms))
        self.output_frames += 1

    def _observe_calibration(self, kind: str, probabilities: np.ndarray,
                             truth: np.ndarray) -> None:
        pred = probabilities.argmax(axis=1)
        confidence = probabilities.max(axis=1)
        correct = (pred == truth).astype(float)
        for count, totals in self.calibration_bins[kind].items():
            indices = np.minimum((confidence * count).astype(int), count - 1)
            np.add.at(totals["count"], indices, 1)
            np.add.at(totals["confidence_sum"], indices, confidence)
            np.add.at(totals["correct_sum"], indices, correct)

    def _ece(self, kind: str, count: int) -> float:
        totals = self.calibration_bins[kind][count]
        occupied = totals["count"] > 0
        accuracy = np.divide(
            totals["correct_sum"], totals["count"],
            out=np.zeros(count), where=occupied,
        )
        confidence = np.divide(
            totals["confidence_sum"], totals["count"],
            out=np.zeros(count), where=occupied,
        )
        return float(np.sum(
            totals["count"][occupied] / self.pixel_count
            * np.abs(accuracy[occupied] - confidence[occupied])
        ))

    def _bins_json(self) -> str:
        if self.raw_temperature is None:
            return ""
        payload = {}
        for count in self.calibration_bin_counts:
            payload[str(count)] = {}
            for kind in ("calibrated", "raw"):
                totals = self.calibration_bins[kind][count]
                payload[str(count)][kind] = {
                    "count": totals["count"].tolist(),
                    "confidence_sum": totals["confidence_sum"].tolist(),
                    "correct_sum": totals["correct_sum"].tolist(),
                }
        return json.dumps(payload, sort_keys=True, separators=(",", ":"))

    def snapshot(self) -> dict[str, float | int | str | None]:
        if self.pixel_count == 0 or not self.latencies_ms:
            result = {key: None for key in (
                "miou", "ece", "nll", "brier", "mean_uncertainty",
                "p95_uncertainty", "inference_latency_ms_median",
                "inference_latency_ms_p95", "missed_frame_rate",
            )}
            result.update({
                "raw_ece": None, "raw_nll": None, "raw_brier": None,
                "perception_frame_count": 0, "perception_pixel_count": 0,
                "calibration_bins_json": "",
            })
            return result
        union = self.confusion.sum(axis=0) + self.confusion.sum(axis=1) \
            - np.diag(self.confusion)
        present = union > 0
        iou = np.diag(self.confusion)[present] / union[present]
        ece = self._ece("calibrated", self.ece_bins)
        uncertainty = np.concatenate(self.uncertainty_values)
        latency = np.asarray(self.latencies_ms, dtype=float)
        missed = max(0, self.input_frames - self.output_frames)
        return {
            "miou": float(np.mean(iou)),
            "ece": float(ece),
            "nll": self.nll_sum / self.pixel_count,
            "brier": self.brier_sum / self.pixel_count,
            "raw_ece": (
                self._ece("raw", self.ece_bins)
                if self.raw_temperature is not None else None
            ),
            "raw_nll": (
                self.raw_nll_sum / self.pixel_count
                if self.raw_temperature is not None else None
            ),
            "raw_brier": (
                self.raw_brier_sum / self.pixel_count
                if self.raw_temperature is not None else None
            ),
            "mean_uncertainty": float(np.mean(uncertainty)),
            "p95_uncertainty": float(np.percentile(uncertainty, 95)),
            "inference_latency_ms_median": float(np.median(latency)),
            "inference_latency_ms_p95": float(np.percentile(latency, 95)),
            "missed_frame_rate": missed / max(1, self.input_frames),
            "perception_frame_count": self.output_frames,
            "perception_pixel_count": self.pixel_count,
            "calibration_bins_json": self._bins_json(),
        }


def validate_metric_snapshot(values: dict[str, object]) -> bool:
    """Return true only when every required semantic metric is finite."""
    required = (
        "miou", "ece", "nll", "brier", "mean_uncertainty",
        "p95_uncertainty", "inference_latency_ms_median",
        "inference_latency_ms_p95", "missed_frame_rate",
    )
    return all(
        values.get(name) is not None and math.isfinite(float(values[name]))
        for name in required
    )

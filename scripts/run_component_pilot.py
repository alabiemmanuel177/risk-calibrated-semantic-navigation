#!/usr/bin/env python3
"""Run the unattended G5 perception-to-risk engineering pilot."""
from __future__ import annotations

import csv
import pathlib
import sys
import time

import numpy as np
import yaml

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src/semantic_perception"))
sys.path.insert(0, str(ROOT / "src/uncertainty_estimation"))

from rcn.risk import preserve_hard_obstacles, risk_score, risk_to_cost  # noqa: E402
from semantic_perception.model import GaussianPixelModel, ensemble_predict  # noqa: E402
from uncertainty_estimation.calibration import brier, ece, mean_iou, nll, softmax  # noqa: E402

FIELDS = ["system_id", "condition", "severity", "scene_id", "miou", "ece",
          "nll", "brier", "mean_uncertainty", "mean_risk", "latency_ms",
          "hard_obstacle_preserved", "risk_monotonic"]


def corrupt(images, severity, rng):
    if severity == 0:
        return images
    sigma = {1: 5.0, 2: 13.0, 3: 28.0}[severity]
    exposure = {1: 0.94, 2: 0.82, 3: 0.65}[severity]
    noise = rng.normal(0, sigma, images.shape)
    return np.clip(images.astype(float) * exposure + noise, 0, 255).astype(np.uint8)


def main() -> int:
    out = ROOT / "results/pilot/component_pilot.csv"
    if out.exists():
        raise SystemExit(f"REFUSING: immutable pilot output already exists: {out}")
    data = np.load(ROOT / "data/semantic/validation/dataset.npz")
    # Same held-out half used by the G3 report; T was fitted on the other half.
    images, labels = data["images"][15:], data["labels"][15:]
    model_dir = ROOT / "models/semantic/g3_numpy_ensemble"
    models = [GaussianPixelModel.load(model_dir / f"member_{i}.npz") for i in range(3)]
    temperature = yaml.safe_load((model_dir / "calibration.yaml").read_text())["temperature"]
    ontology = yaml.safe_load((ROOT / "configs/ontology.yaml").read_text())
    weights = np.array([c["hazard_weight"] for c in ontology["classes"]])
    rows = []
    for severity in range(4):
        shifted = corrupt(images, severity, np.random.default_rng(53000 + severity))
        condition = "clean" if severity == 0 else "camera"
        member_logits = [m.logits(shifted) for m in models]
        mean_logits = np.mean(member_logits, axis=0)
        for system_id in ("S1", "S2", "S3"):
            start = time.perf_counter()
            if system_id == "S1":
                probabilities = softmax(mean_logits)
                uncertainty = np.zeros(labels.shape, dtype=float)
                lambda_u = 0.0
            elif system_id == "S2":
                probabilities = softmax(mean_logits, temperature)
                uncertainty = np.zeros(labels.shape, dtype=float)
                lambda_u = 0.0
            else:
                probabilities, _, uncertainty = ensemble_predict(
                    models, shifted, temperature)
                uncertainty = uncertainty / np.log(probabilities.shape[-1])
                lambda_u = 0.25
            elapsed = (time.perf_counter() - start) * 1000 / len(images)
            risk = risk_score(probabilities, weights, uncertainty=uncertainty,
                              lambda_u=lambda_u)
            higher = risk_score(probabilities, weights, uncertainty=uncertainty + 0.1,
                                lambda_u=lambda_u)
            semantic_cost = risk_to_cost(risk)
            master = np.zeros(labels.shape, dtype=np.uint8)
            master[labels == 1] = 254
            fused = preserve_hard_obstacles(master, semantic_cost)
            for scene_id in range(len(images)):
                p, y = probabilities[scene_id], labels[scene_id]
                rows.append({
                    "system_id": system_id, "condition": condition,
                    "severity": severity, "scene_id": scene_id,
                    "miou": mean_iou(p.argmax(axis=-1), y), "ece": ece(p, y),
                    "nll": nll(p, y), "brier": brier(p, y),
                    "mean_uncertainty": float(uncertainty[scene_id].mean()),
                    "mean_risk": float(risk[scene_id].mean()), "latency_ms": elapsed,
                    "hard_obstacle_preserved": bool(
                        np.all(fused[scene_id][master[scene_id] >= 253] >= 253)),
                    "risk_monotonic": bool(np.all(higher[scene_id] >= risk[scene_id])),
                })
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    print(f"wrote {out}: {len(rows)} rows")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""Train the three-member G3 model and evaluate calibration on held-out validation."""
from __future__ import annotations

import json
import pathlib
import sys
import time

import numpy as np
import yaml

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src" / "semantic_perception"))
sys.path.insert(0, str(ROOT / "src" / "uncertainty_estimation"))

from semantic_perception.model import GaussianPixelModel, ensemble_predict  # noqa: E402
from uncertainty_estimation.calibration import (  # noqa: E402
    brier, ece, fit_temperature, mean_iou, nll, softmax,
)


def main() -> int:
    dev = np.load(ROOT / "data/semantic/development/dataset.npz")
    val = np.load(ROOT / "data/semantic/validation/dataset.npz")
    images, labels = dev["images"], dev["labels"]
    rng = np.random.default_rng(20260824)
    models = []
    model_dir = ROOT / "models/semantic/g3_numpy_ensemble"
    for member in range(3):
        sample = rng.integers(0, len(images), len(images))
        model = GaussianPixelModel.fit(images, labels, scene_indices=sample)
        model.save(model_dir / f"member_{member}.npz")
        models.append(model)

    # Validation is split before fitting T: first half calibration, second half report.
    cut = len(val["images"]) // 2
    cal_images, eval_images = val["images"][:cut], val["images"][cut:]
    cal_labels, eval_labels = val["labels"][:cut], val["labels"][cut:]
    cal_logits = np.mean([m.logits(cal_images) for m in models], axis=0)
    temperature = fit_temperature(cal_logits, cal_labels)
    eval_logits = np.mean([m.logits(eval_images) for m in models], axis=0)
    raw = softmax(eval_logits)
    calibrated = softmax(eval_logits, temperature)
    t0 = time.perf_counter()
    mean, entropy, mi = ensemble_predict(models, eval_images, temperature)
    latency_ms = (time.perf_counter() - t0) * 1000 / len(eval_images)
    majority = int(np.bincount(labels.reshape(-1)).argmax())
    trivial = np.full(eval_labels.shape, majority, dtype=np.uint8)
    report = {
        "model": "diagonal_gaussian_pixel_ensemble",
        "members": 3,
        "development_scenes": int(len(images)),
        "calibration_scenes": int(cut),
        "evaluation_scenes": int(len(eval_images)),
        "temperature": temperature,
        "model_miou": mean_iou(mean.argmax(axis=-1), eval_labels),
        "trivial_miou": mean_iou(trivial, eval_labels),
        "raw_ece": ece(raw, eval_labels),
        "calibrated_ece": ece(calibrated, eval_labels),
        "raw_nll": nll(raw, eval_labels),
        "calibrated_nll": nll(calibrated, eval_labels),
        "calibrated_brier": brier(calibrated, eval_labels),
        "mean_predictive_entropy": float(entropy.mean()),
        "mean_mutual_information": float(mi.mean()),
        "latency_ms_per_frame": latency_ms,
    }
    if report["model_miou"] <= report["trivial_miou"]:
        raise SystemExit("G3 FAIL: model does not beat trivial baseline")
    if report["calibrated_nll"] > report["raw_nll"] + 1e-8:
        raise SystemExit("G3 FAIL: fitted temperature worsened held-out NLL")
    model_dir.mkdir(parents=True, exist_ok=True)
    (model_dir / "calibration.yaml").write_text(yaml.safe_dump({
        "method": "temperature_scaling", "temperature": temperature,
        "fit_split": "validation scenes [0:15]",
    }, sort_keys=False))
    out = ROOT / "results/derived/perception_g3.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))
    print("G3 PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

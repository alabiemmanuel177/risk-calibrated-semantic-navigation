#!/usr/bin/env python3
"""Train G3 on paired Gazebo frames and evaluate calibration on held-out validation."""
from __future__ import annotations

import argparse
import hashlib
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
    brier, ece, ensemble_probabilities, fit_ensemble_temperature,
    fit_temperature, mean_iou, nll, softmax,
)

MEMBERS = 5
TRAINING_SEED = 20260824


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--dataset-root", type=pathlib.Path,
        default=ROOT / "data" / "semantic_gazebo",
    )
    parser.add_argument(
        "--model-dir", type=pathlib.Path,
        default=ROOT / "models" / "semantic" / "g3_gazebo_ensemble",
    )
    parser.add_argument(
        "--out", type=pathlib.Path,
        default=ROOT / "results" / "derived" / "perception_g3_gazebo.json",
    )
    args = parser.parse_args()
    dev_path = args.dataset_root / "development" / "dataset.npz"
    val_path = args.dataset_root / "validation" / "dataset.npz"
    dev = np.load(dev_path)
    val = np.load(val_path)
    images, labels = dev["images"], dev["labels"]
    rng = np.random.default_rng(TRAINING_SEED)
    models = []
    model_dir = args.model_dir
    model_dir.mkdir(parents=True, exist_ok=True)
    for member in range(MEMBERS):
        sample = rng.integers(0, len(images), len(images))
        model = GaussianPixelModel.fit(images, labels, scene_indices=sample)
        model.save(model_dir / f"member_{member}.npz")
        models.append(model)
    member_hashes = [
        hashlib.sha256((model_dir / f"member_{member}.npz").read_bytes()).hexdigest()
        for member in range(MEMBERS)
    ]
    capture_commits = {
        item["capture_provenance"]["commit_sha"]
        for archive in (dev, val)
        for item in json.loads(str(archive["metadata_json"]))
    }
    if len(capture_commits) != 1:
        raise SystemExit(f"G3 FAIL: dataset spans capture commits {sorted(capture_commits)}")

    # Validation is split before fitting T: first half calibration, second half report.
    cut = len(val["images"]) // 2
    cal_images, eval_images = val["images"][:cut], val["images"][cut:]
    cal_labels, eval_labels = val["labels"][:cut], val["labels"][cut:]
    cal_member_logits = np.stack([m.logits(cal_images) for m in models])
    eval_member_logits = np.stack([m.logits(eval_images) for m in models])
    s2_temperature = fit_temperature(cal_member_logits[0], cal_labels)
    s3_temperature = fit_ensemble_temperature(cal_member_logits, cal_labels)
    s2_raw = softmax(eval_member_logits[0])
    s2_calibrated = softmax(eval_member_logits[0], s2_temperature)
    s3_raw = ensemble_probabilities(eval_member_logits, 1.0)
    s3_calibrated = ensemble_probabilities(eval_member_logits, s3_temperature)
    t0 = time.perf_counter()
    mean, entropy, mi = ensemble_predict(models, eval_images, s3_temperature)
    latency_ms = (time.perf_counter() - t0) * 1000 / len(eval_images)
    majority = int(np.bincount(labels.reshape(-1)).argmax())
    trivial = np.full(eval_labels.shape, majority, dtype=np.uint8)
    report = {
        "dataset": "paired_gazebo_rgb_depth_semantic",
        "model": "diagonal_gaussian_pixel_ensemble",
        "members": MEMBERS,
        "training_seed": TRAINING_SEED,
        "member_sha256": member_hashes,
        "capture_commit_sha": next(iter(capture_commits)),
        "development_scenes": int(len(images)),
        "calibration_scenes": int(cut),
        "evaluation_scenes": int(len(eval_images)),
        "model_miou": mean_iou(mean.argmax(axis=-1), eval_labels),
        "trivial_miou": mean_iou(trivial, eval_labels),
        "s2": {
            "members": 1,
            "aggregation": "member_0_softmax",
            "temperature": s2_temperature,
            "raw_ece": ece(s2_raw, eval_labels),
            "calibrated_ece": ece(s2_calibrated, eval_labels),
            "raw_nll": nll(s2_raw, eval_labels),
            "calibrated_nll": nll(s2_calibrated, eval_labels),
            "calibrated_brier": brier(s2_calibrated, eval_labels),
        },
        "s3": {
            "members": MEMBERS,
            "aggregation": "mean_per_member_temperature_scaled_probabilities",
            "temperature": s3_temperature,
            "raw_ece": ece(s3_raw, eval_labels),
            "calibrated_ece": ece(s3_calibrated, eval_labels),
            "raw_nll": nll(s3_raw, eval_labels),
            "calibrated_nll": nll(s3_calibrated, eval_labels),
            "calibrated_brier": brier(s3_calibrated, eval_labels),
        },
        "mean_predictive_entropy": float(entropy.mean()),
        "mean_mutual_information": float(mi.mean()),
        "latency_ms_per_frame": latency_ms,
        "development_maps": sorted(set(str(value) for value in dev["map_ids"])),
        "validation_maps": sorted(set(str(value) for value in val["map_ids"])),
        "native_resolution": [480, 640],
        "training_resolution": list(images.shape[1:3]),
        "development_dataset_sha256": hashlib.sha256(dev_path.read_bytes()).hexdigest(),
        "validation_dataset_sha256": hashlib.sha256(val_path.read_bytes()).hexdigest(),
        "development_class_fraction": (
            np.bincount(labels.reshape(-1), minlength=6) / labels.size
        ).tolist(),
        "evaluation_class_fraction": (
            np.bincount(eval_labels.reshape(-1), minlength=6) / eval_labels.size
        ).tolist(),
    }
    if report["model_miou"] <= report["trivial_miou"]:
        raise SystemExit("G3 FAIL: model does not beat trivial baseline")
    if any(report[name]["calibrated_nll"] > report[name]["raw_nll"] + 1e-8
           for name in ("s2", "s3")):
        raise SystemExit("G3 FAIL: a runtime-aligned temperature worsened held-out NLL")
    (model_dir / "calibration.yaml").write_text(yaml.safe_dump({
        "method": "temperature_scaling",
        "s2": {
            "members": 1, "member": 0, "temperature": s2_temperature,
            "aggregation": "member_0_softmax",
        },
        "s3": {
            "members": MEMBERS, "temperature": s3_temperature,
            "aggregation": "mean_per_member_temperature_scaled_probabilities",
        },
        "fit_split": "Gazebo validation scenes [0:15]",
        "evaluation_split": "Gazebo validation scenes [15:30]",
        "dataset_root": str(args.dataset_root.resolve().relative_to(ROOT)),
        "capture_commit_sha": report["capture_commit_sha"],
        "development_dataset_sha256": report["development_dataset_sha256"],
        "validation_dataset_sha256": report["validation_dataset_sha256"],
        "member_sha256": member_hashes,
        "training_seed": TRAINING_SEED,
        "protected_data_used": False,
    }, sort_keys=False))
    out = args.out
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))
    print("G3 PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""Fit the protocol-v2.0 five-member MI scale on validation data only."""
from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import sys

import numpy as np
import yaml

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src" / "semantic_perception"))

from semantic_perception.model import GaussianPixelModel, ensemble_predict  # noqa: E402

LAMBDA_U = 0.25


def sha256(path: pathlib.Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def compute(
    dataset_path: pathlib.Path | None = None,
    checkpoint: pathlib.Path | None = None,
) -> dict:
    dataset_path = dataset_path or ROOT / "data/semantic_gazebo/validation/dataset.npz"
    checkpoint = checkpoint or ROOT / "models/semantic/g3_gazebo_ensemble"
    calibration = yaml.safe_load((checkpoint / "calibration.yaml").read_text())
    members = int(calibration["s3"]["members"])
    temperature = float(calibration["s3"]["temperature"])
    with np.load(dataset_path) as data:
        images = data["images"][15:30]
    member_paths = [checkpoint / f"member_{index}.npz" for index in range(members)]
    models = [GaussianPixelModel.load(path) for path in member_paths]
    _, _, uncertainty = ensemble_predict(models, images, temperature)
    scale = float(np.percentile(uncertainty, 95))
    normalized = np.clip(uncertainty / scale, 0.0, 1.0)
    return {
        "protocol_version": "2.0",
        "selection_scope": "validation scenes 15-29 only",
        "selection_rule": "p95 mutual information; normalize by scale and clip to [0,1]",
        "pixel_count": int(uncertainty.size),
        "members": members,
        "temperature": temperature,
        "runtime_aggregation": calibration["s3"]["aggregation"],
        "mi_mean": float(uncertainty.mean()),
        "mi_p95": scale,
        "normalized_mi_mean": float(normalized.mean()),
        "normalized_mi_p95": float(np.percentile(normalized, 95)),
        "lambda_u": LAMBDA_U,
        "mean_risk_contribution": float((LAMBDA_U * normalized).mean()),
        "p95_risk_contribution": float(np.percentile(LAMBDA_U * normalized, 95)),
        "validation_dataset_sha256": sha256(dataset_path),
        "member_sha256": [sha256(path) for path in member_paths],
        "calibration_sha256": sha256(checkpoint / "calibration.yaml"),
        "protected_data_used": False,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--out", type=pathlib.Path,
        default=ROOT / "results/derived/uncertainty_scale_v2_0.json",
    )
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    rendered = json.dumps(compute(), indent=2) + "\n"
    if args.check:
        if not args.out.exists() or args.out.read_text() != rendered:
            raise SystemExit(f"FAIL: {args.out} does not match validation-only recomputation")
        print(f"OK: {args.out}")
        return 0
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(rendered)
    print(f"wrote {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

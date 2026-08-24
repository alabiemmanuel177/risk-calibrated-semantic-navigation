#!/usr/bin/env python3
"""Generate paired RGB/semantic navigation scenes with split-separated seeds."""
from __future__ import annotations

import argparse
import pathlib

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
SEEDS = {"development": 31000, "validation": 41000}
PALETTE = np.array([
    [112, 112, 105],  # floor
    [185, 174, 154],  # wall / fixed obstacle
    [52, 76, 172],    # dynamic obstacle
    [82, 62, 43],     # doorway
    [145, 181, 192],  # glass / uncertain
    [126, 88, 137],   # unknown
], dtype=np.float32)


def render_scene(rng: np.random.Generator, h: int = 96, w: int = 128):
    labels = np.zeros((h, w), dtype=np.uint8)
    horizon = int(rng.integers(h // 4, h // 2))
    labels[:horizon] = 1
    door_w = int(rng.integers(w // 10, w // 5))
    door_x = int(rng.integers(door_w, w - 2 * door_w))
    labels[horizon // 4:horizon, door_x:door_x + door_w] = 3
    # Every class occurs in every scene, preventing absent-class mIoU inflation.
    for class_id, y_band, size in ((2, (h//2, h-12), (8, 17)),
                                    (4, (h//3, h-18), (10, 22)),
                                    (5, (h//2, h-10), (7, 15))):
        rh = int(rng.integers(size[0], size[1]))
        rw = int(rng.integers(size[0], size[1]))
        y = int(rng.integers(y_band[0], max(y_band[0] + 1, y_band[1] - rh)))
        x = int(rng.integers(4, w - rw - 4))
        labels[y:y+rh, x:x+rw] = class_id
    # Fixed obstacles on the floor.
    for _ in range(2):
        rh, rw = int(rng.integers(8, 18)), int(rng.integers(8, 20))
        y, x = int(rng.integers(h//2, h-rh)), int(rng.integers(0, w-rw))
        labels[y:y+rh, x:x+rw] = 1

    colours = PALETTE + rng.normal(0, 10, PALETTE.shape)
    image = colours[labels]
    yy, xx = np.mgrid[0:h, 0:w]
    illumination = rng.uniform(0.72, 1.28) * (
        0.88 + 0.12 * np.sin(xx / rng.uniform(8, 24) + rng.uniform(0, 6.28)))
    texture = rng.normal(0, rng.uniform(3, 11), (h, w, 1))
    image = np.clip(image * illumination[..., None] + texture, 0, 255).astype(np.uint8)
    return image, labels


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", choices=sorted(SEEDS), required=True)
    ap.add_argument("--scenes", type=int, default=60)
    ap.add_argument("--out", default="data/semantic")
    args = ap.parse_args()
    rng = np.random.default_rng(SEEDS[args.split])
    pairs = [render_scene(rng) for _ in range(args.scenes)]
    images = np.stack([x[0] for x in pairs])
    labels = np.stack([x[1] for x in pairs])
    out = ROOT / args.out / args.split
    out.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(out / "dataset.npz", images=images, labels=labels,
                        scene_ids=np.arange(args.scenes), seed=SEEDS[args.split])
    counts = np.bincount(labels.reshape(-1), minlength=6)
    print(f"wrote {out/'dataset.npz'}: {images.shape}")
    print("class_fraction", (counts / counts.sum()).round(4).tolist())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

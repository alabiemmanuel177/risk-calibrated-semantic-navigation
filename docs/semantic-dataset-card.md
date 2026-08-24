# G3 Gazebo semantic dataset card

Generated: 2026-08-24

## Purpose and evidence status

This dataset replaces the procedural G3 raster surrogate with synchronized RGB,
depth and semantic-label frames rendered by Gazebo on frozen development and
validation map geometry. It remains component evidence: the staged data-authoring
worlds are never navigation worlds, and no protected test map or outcome is read.

The provenance-valid capture completed from clean commit `7d709cf`. An earlier
90-scene engineering pilot created while the implementation was uncommitted remains
preserved locally under `native_uncommitted_pilot/` and is excluded from all evidence.

## Construction

`scripts/make_gazebo_semantic_scenes.py` deterministically derives data-only worlds
from the frozen geometry of `dev_01`-`dev_05` and `val_00`-`val_02`. It does not modify
the frozen navigation worlds. Each scene retains the base walls and fixed obstacles,
labels them as class 1, and adds a fixed, seeded visibility stage containing one prop
for every non-floor class. Lighting, material colour, stage pose and prop dimensions
are deterministic from the committed seed.

| Split | Scenes | Seeds | Maps | Permitted use |
| --- | ---: | --- | --- | --- |
| Development | 60 | 61000-61059 | `dev_01`-`dev_05` | Fit three ensemble members. |
| Validation/calibration | 15 | 71000-71014 | `val_00`-`val_02` | Fit temperature only. |
| Validation/evaluation | 15 | 71015-71029 | `val_00`-`val_02` | Report G3 metrics only. |

The Gazebo RGB-D and semantic cameras share pose, 1.047 rad horizontal FOV, 640 x 480
resolution, 0.05-10 m clipping and 10 Hz update rate. The bridge exposes the semantic
camera's `labels_map` only as evaluation ground truth. The collector requires RGB,
depth and labels within 2 ms, validates image alignment and class IDs, saves native
frames, then deterministically downsamples to 120 x 160 for the component model.

Each native capture records the source commit plus SHA-256 hashes of the capture
script, scene generator, robot sensor description, bridge configuration and rendered
world. `scripts/validate_gazebo_semantic_dataset.py` checks those records, split/map
isolation, scene counts, hashes, shapes, types, class coverage, finite depth and sync.
Capture refuses a dirty worktree.

## G3 result

All 60 development and 30 validation scenes passed validation. Every frame contains
all six classes and the maximum RGB/depth/label timestamp delta is 0 ns. Native finite
depth coverage is 98.21% for development and 97.86% for validation; remaining pixels
are beyond the configured far clip.

At 120 x 160, the three-member component model achieved mIoU 0.77749 on untouched
validation scenes 15-29 versus 0.06579 for the development-majority baseline.
Temperature 1.6614911575890858, fitted only on scenes 0-14, reduced held-out ECE from
0.05872 to 0.04454 and NLL from 0.36979 to 0.31977. Calibrated Brier score is 0.18005.
The exact checkpoint is `models/semantic/g3_gazebo_ensemble/`; machine-readable dataset
and metric evidence is in `results/derived/semantic_gazebo_dataset.json` and
`results/derived/perception_g3_gazebo.json`.

## Limitations

The semantic props are seeded primitive approximations staged for visibility, not a
naturalistic object corpus. Frames come from frozen map geometry but are not collected
during navigation. The diagonal-Gaussian NumPy ensemble is a lightweight integration
model, not a production semantic network. G3 therefore verifies paired-data,
calibration and uncertainty plumbing; it does not establish real-world perception
quality or close the live RGB-D-to-risk-grid integration required before G6.

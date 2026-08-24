# G3 Gazebo semantic dataset card

Generated: 2026-08-24

## Purpose and evidence status

This dataset replaces the procedural G3 raster surrogate with synchronized RGB,
depth and semantic-label frames rendered by Gazebo on frozen development and
validation map geometry. It remains component evidence: the staged data-authoring
worlds are never navigation worlds, and no protected test map or outcome is read.

The capture pipeline and deterministic scenes are ready for a provenance-valid run.
An initial 90-scene engineering pilot completed successfully while the implementation
was uncommitted; it is preserved locally under `native_uncommitted_pilot/` and is not
accepted as final G3 evidence. Final metrics must be regenerated after this pipeline is
committed and the clean-tree capture guard records that commit in every frame.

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

## Pilot observation (not final evidence)

The uncommitted engineering pilot captured all 60 development and 30 validation
scenes. Every frame contained all six classes and RGB/depth/labels had identical
timestamps. At 120 x 160, the three-member component model reached mIoU 0.7775 versus
0.0658 for the majority baseline. Temperature scaling fitted on validation scenes
0-14 reduced held-out ECE from 0.0585 to 0.0442 and NLL from 0.3699 to 0.3198. These
numbers are diagnostic only and must be replaced by the committed recapture report.

## Limitations

The semantic props are seeded primitive approximations staged for visibility, not a
naturalistic object corpus. Frames come from frozen map geometry but are not collected
during navigation. The diagonal-Gaussian NumPy ensemble is a lightweight integration
model, not a production semantic network. G3 therefore verifies paired-data,
calibration and uncertainty plumbing; it does not establish real-world perception
quality or close the live RGB-D-to-risk-grid integration required before G6.

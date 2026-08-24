# G3 semantic dataset card

Generated: 2026-08-24

## Purpose and scope

This dataset closes the G3 engineering acceptance check: a semantic classifier must
beat a trivial baseline and expose calibration metrics before simulator integration.
It is a deterministic procedural raster surrogate, not camera data captured from the
Gazebo study worlds. Consequently, its scores are component evidence only and must not
be presented as the study's final perception result.

## Construction

`scripts/make_semantic_dataset.py` creates paired 64 x 96 RGB images and label masks.
Each scene contains all six navigation classes: free space, wall, obstacle, doorway or
passage, person, and unknown. Colour, illumination, texture, position and geometry are
seeded and varied independently enough to exercise the complete training, calibration
and uncertainty path.

| Split | Scenes | Seed base | Permitted use |
| --- | ---: | ---: | --- |
| Development | 60 | 31000 | Fit the three ensemble members. |
| Validation/calibration | 15 | 41000-41014 | Fit temperature only. |
| Validation/evaluation | 15 | 41015-41029 | Report G3 metrics only. |

The development and validation seed ranges do not overlap. The evaluator slices the
validation archive before fitting temperature, so evaluation pixels never participate
in training or calibration. No protected `data/test/` asset is read.

## G3 result

The diagonal-Gaussian three-member pixel ensemble achieved mean IoU 0.8088 on the
held-out validation half, compared with 0.0959 for the majority-class baseline.
Temperature scaling reduced NLL from 0.3030 to 0.2833. ECE changed from 0.0254 to
0.0317, so calibration is evaluable but did not improve that particular metric. The
calibrated Brier score was 0.1396. Full machine-readable evidence is in
`results/derived/perception_g3.json`.

## Required replacement before G6

Collect paired RGB/depth/semantic labels from the frozen Gazebo development and
validation maps, train the protocol model on those frames, and repeat the untouched
evaluation. The component checkpoint under `models/semantic/g3_numpy_ensemble/` is a
gate scaffold, not the confirmatory model.

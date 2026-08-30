# Landmark bridge review data

This directory intentionally contains no invented calibration labels. Live development or
validation runs must write review tasks from the bridge using a new create-once path:

```bash
ros2 run research3_landmark_bridge landmark_observation_node --ros-args \
  -p scene:=/absolute/path/to/configs/landmark_bridge/scenes/val_00.yaml \
  -p review_log:=/absolute/path/to/data/landmark_bridge/val_00-review.jsonl
```

Record the synchronized camera stream alongside the observation topic so a human can
inspect each `observed_at_ns` frame. For every JSONL row, the reviewer must set:

- `review_status` to `human_verified`;
- `reviewer_id` to a non-empty stable reviewer identifier; and
- `correct` to `1` only when category, stable entity association, and pose are acceptable,
  otherwise `0`.

Do not add route or grounding answers. Convert the reviewed create-once file with:

```bash
python3 scripts/finalize_landmark_calibration_samples.py \
  --reviewed data/landmark_bridge/val_00-review.jsonl \
  --output data/landmark_bridge/validation-calibration-samples.jsonl
```

Then Research 3 freezes its calibration artifact with its own
`scripts/freeze_landmark_calibration.py`. Protected test observations are forbidden from
this workflow. A calibration artifact is not complete until the required real detections
have been reviewed by a human; simulation catalogue truth must not be relabelled as human
evidence.

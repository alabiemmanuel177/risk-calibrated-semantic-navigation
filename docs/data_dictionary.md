# Data dictionary

One row per attempted navigation episode. Written by `episode_logger`. Immutable.

## Identity

| Field | Type | Description |
| --- | --- | --- |
| run_id | str | UUID4, unique per episode attempt |
| commit_sha | str | Git commit of the repository at launch |
| container_digest | str | Image digest, or `native:<hostname>` if not containerised |
| timestamp | str | ISO 8601 UTC at goal acceptance |
| system_id | str | One of S0, S1, S2, S3, S4 |
| map_id | str | Map identifier, e.g. `test_02` |
| route_id | str | Route identifier within the map, e.g. `test_02_r3` |
| seed | int | Master RNG seed for simulator, actors and perception |

## Treatment

| Field | Type | Description |
| --- | --- | --- |
| shift_family | str | clean, lighting, texture, camera, novelty, dynamic, layout |
| severity | int | 0 (clean) to 3 |
| shift_params_json | str | Exact realised parameter values, JSON |
| perception_ckpt | str | SHA256 of the segmentation checkpoint, or `none` for S0 |
| calibration_ckpt | str | SHA256 of the calibration artefact, or `none` |
| risk_config_hash | str | SHA256 of the resolved risk configuration |

## Outcome

| Field | Type | Description |
| --- | --- | --- |
| terminal_state | str | success, collision, timeout, planner_failure, localisation_failure, false_arrival, invalid |
| success | bool | GROUND TRUTH within goal tolerance before timeout, no disqualifying collision. Never the navigation stack's own claim. |
| collision | bool | At least one disqualifying contact |
| timeout | bool | Episode time limit reached |
| invalid_reason | str | Empty unless terminal_state is invalid; see protocol section 10 |
| duration_s | float | Goal acceptance to terminal state |
| path_length_m | float | Executed path length, integrated from odometry-free ground truth |
| shortest_path_m | float | Precomputed shortest feasible path for the route |
| spl | float | success x shortest / max(shortest, executed) |

## Safety

| Field | Type | Description |
| --- | --- | --- |
| minimum_clearance_m | float or null | Footprint-adjusted minimum distance, floored at zero; null only for an invalid attempt with no active scan |
| minimum_lidar_range_m | float or null | Minimum finite raw LiDAR range; null only for an invalid attempt with no active scan |
| minimum_clearance_censored | bool or null | True when footprint subtraction reached the zero-metre reporting floor; null only for an invalid attempt with no active scan |
| scan_count | int | Number of valid LiDAR scans observed while the episode was active |
| near_collision_count | int | Excursions below the frozen clearance threshold |
| collision_count | int | Distinct contact events |
| emergency_stop_count | int | Collision monitor activations |

## Perception

| Field | Type | Description |
| --- | --- | --- |
| miou | float | Mean IoU over evaluated frames, null for S0 |
| ece | float | Expected calibration error over evaluated frames |
| nll | float | Mean negative log-likelihood |
| brier | float | Mean multiclass Brier score |
| mean_uncertainty | float | Mean predictive uncertainty over evaluated frames |
| p95_uncertainty | float | 95th percentile predictive uncertainty |
| inference_latency_ms_median | float | Median perception wall-clock latency |
| inference_latency_ms_p95 | float | 95th percentile latency |
| missed_frame_rate | float | Fraction of camera frames dropped by perception |
| raw_ece | float or null | S2 same-frame uncalibrated ECE reconstructed exactly from the published temperature-scaled probabilities; null for other systems |
| raw_nll | float or null | S2 same-frame uncalibrated mean negative log-likelihood; null for other systems |
| raw_brier | float or null | S2 same-frame uncalibrated multiclass Brier score; null for other systems |
| perception_frame_count | int | Number of complete probability/label/uncertainty/latency frame tuples evaluated |
| perception_pixel_count | int | Number of valid labelled pixels contributing to perception metrics |
| calibration_bins_json | str | S2 sufficient statistics for calibrated and raw ECE at the frozen 10, 15 and 20-bin resolutions |

## Navigation

| Field | Type | Description |
| --- | --- | --- |
| planning_failures | int | Planner returned no valid plan |
| replans | int | Global replan count |
| recoveries | int | Recovery behaviour activations |
| recovery_time_s | float | Total time spent in recovery |
| localisation_error_mean_m | float | Mean AMCL-to-ground-truth position error |
| localisation_error_max_m | float | Maximum position error |
| goal_distance_gt_m | float | Ground-truth distance from the robot to the goal at termination; -1 if unknown |

## Provenance

| Field | Type | Description |
| --- | --- | --- |
| host | str | Hostname |
| gpu | str | GPU model string, or `cpu` |
| ros_distro | str | e.g. jazzy |
| gazebo_version | str | e.g. Harmonic 8.x |
| package_lock_hash | str | SHA256 of the resolved package lock |
| manifest_hash | str | SHA256 of the manifest file the row came from |
| measurement_snapshot_complete | bool | True only when the immutable measurement snapshot completed before stack teardown began |
| teardown_diagnostics_json | str | JSON counts for simulator bridges found, bridges that disappeared after signal, and stack processes requiring forced kill; disappearance is not represented as a clean exit code |
| measurement_version | str | Measurement contract version; the completed pilot uses `2.0`, and the confirmatory campaign uses `3.0` |

## Failure taxonomy codes

F-PER perception, F-CAL calibration, F-LOC localisation, F-PLN planning,
F-CTL control, F-DYN dynamic interaction, F-REC recovery, F-SYS system.
Assigned during analysis, not at logging time. Stored in `results/derived/taxonomy.csv`.
The confirmatory summary-level coding hierarchy is frozen in protocol amendment v2.1:
dynamic-condition collision -> F-DYN; other collision -> F-CTL; localisation failure or
false arrival -> F-LOC; planner failure -> F-PLN; timeout with planning failures ->
F-PLN; other timeout with recovery activity -> F-REC; otherwise timeout -> F-CTL.
Invalid and externally interrupted attempts are excluded before taxonomy coding. F-PER
and F-CAL are reserved for separately labelled diagnostic case review and are never
inferred from an outcome-dependent threshold.

# Tests

These are not decoration. Each one blocks a specific way the study could produce a
number that is wrong but looks fine.

| File | Failure it catches |
| --- | --- |
| `test_metrics.py` | A refactor silently changing SPL, ECE, NLL, Brier, entropy, mutual information or mIoU. |
| `test_schema.py` | An impossible or untraceable episode row reaching `results/raw`. |
| `test_configs.py` | A missing shift family, a leaked semantic layer into S0, cost values colliding with Nav2's reserved range. |
| `test_live_risk_projection.py` | Non-monotonic semantic risk, invalid RGB-D projection, bad depth handling, or collapsed S1-S3 ablations. |
| `test_analysis_exclusions.py` | Malformed/duplicate exclusion ledgers or failure to remove externally interrupted immutable rows from analysis. |
| `test_manifest_guard.py` | A campaign launched on placeholder treatment parameters. |
| `test_validate_detects_corruption.py` | An analysis pipeline that cannot detect a corrupted run. Gate G5. |

Still to write, as the corresponding code lands:
- `test_cost_monotonicity` (gate G4): increasing uncertainty never lowers cost.
- `test_projection_consistency` (gate G4): known 3D points land in the expected cells.
- `test_calibration_split_integrity` (gate G3): test samples cannot enter temperature fitting.
- `test_manifest_determinism` (gate G2): same row plus same version reproduces the same treatment.

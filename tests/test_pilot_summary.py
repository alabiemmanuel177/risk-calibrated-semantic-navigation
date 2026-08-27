import importlib.util
import pathlib

import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "pilot_summary", ROOT / "analysis" / "12_summarize_pilot.py"
)
pilot = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(pilot)


def test_collision_discordance_labels_candidate_improvements_as_wins():
    rows = []
    outcomes = [(False, True), (False, True), (True, False), (False, False)]
    for seed, (candidate, reference) in enumerate(outcomes):
        common = {
            "map_id": "dev_00", "route_id": "dev_00_r0",
            "shift_family": "novelty", "severity": 3, "seed": seed,
        }
        rows.extend([
            dict(common, system_id="S3", collision=candidate),
            dict(common, system_id="S2", collision=reference),
        ])
    result = pilot.paired_binary_contrast(pd.DataFrame(rows), "S3", "S2", "collision")
    assert result["candidate_wins"] == 2
    assert result["candidate_losses"] == 1
    assert result["candidate_rate"] == 0.25
    assert result["reference_rate"] == 0.5


def test_analysis_sets_preserve_validation_and_remove_only_dev_replacements():
    frame = pd.DataFrame([
        {"map_id": "dev_02", "route_id": "dev_02_r2_repl1"},
        {"map_id": "dev_02", "route_id": "dev_02_r0"},
        {"map_id": "val_00", "route_id": "val_00_r0"},
    ])
    sets = {
        "balanced_replacement_set": {"development": ["dev_02_r0", "dev_02_r2_repl1"]},
        "originally_eligible_sensitivity_set": {"development": ["dev_02_r0"]},
    }
    result = pilot.analysis_sets(frame, sets)
    assert len(result["balanced_replacement"]) == 3
    assert result["originally_eligible"].route_id.tolist() == ["dev_02_r0", "val_00_r0"]

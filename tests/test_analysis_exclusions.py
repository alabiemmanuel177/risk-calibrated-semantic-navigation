import importlib.util
import pathlib

import numpy as np
import pandas as pd

from rcn.exclusions import Exclusion, read_exclusions

ROOT = pathlib.Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location(
    "compute_metrics", ROOT / "analysis" / "02_compute_metrics.py"
)
metrics = importlib.util.module_from_spec(spec)
spec.loader.exec_module(metrics)


def test_ledger_rejects_duplicate_run_ids(tmp_path):
    ledger = tmp_path / "exclusions.log"
    line = "2026-08-26T00:00:00Z | r1 | external_interruption | test | crash\n"
    ledger.write_text(line + line)
    try:
        read_exclusions(ledger)
    except ValueError as exc:
        assert "duplicate run_id r1" in str(exc)
    else:
        raise AssertionError("duplicate exclusion was accepted")


def test_analysis_drops_raw_and_posthoc_invalid_rows():
    frame = pd.DataFrame([
        {"run_id": "ok", "terminal_state": "success", "invalid_reason": ""},
        {"run_id": "raw", "terminal_state": "invalid", "invalid_reason": "logging_failure"},
        {"run_id": "crash", "terminal_state": "planner_failure", "invalid_reason": ""},
    ])
    declared = {
        "crash": Exclusion("t", "crash", "external_interruption", "test", "crash")
    }
    analysed, excluded = metrics.apply_exclusions(frame, declared)
    assert analysed.run_id.tolist() == ["ok"]
    assert set(excluded.run_id) == {"raw", "crash"}
    assert dict(zip(excluded.run_id, excluded.analysis_exclusion_reason)) == {
        "raw": "logging_failure", "crash": "external_interruption",
    }


def test_hierarchical_bootstrap_resamples_routes_before_episode_rows():
    frame = pd.DataFrame([
        {"map_id": "m", "route_id": "r0", "value": 0.0},
        {"map_id": "m", "route_id": "r0", "value": 0.0},
        {"map_id": "m", "route_id": "r1", "value": 1.0},
        {"map_id": "m", "route_id": "r1", "value": 1.0},
    ])
    draws = metrics._hierarchical_bootstrap_statistics(
        frame, "value", n_boot=200, seed=7
    )
    # Two routes are sampled as clusters, so their means can only be 0, 0.5 or 1.
    assert set(np.unique(draws)) <= {0.0, 0.5, 1.0}
    assert {0.0, 0.5, 1.0} <= set(np.unique(draws))


def test_metrics_loader_ignores_zero_byte_recovery_artifacts(tmp_path):
    (tmp_path / "empty.csv").write_bytes(b"")
    (tmp_path / "row.csv").write_text("run_id\nr1\n")
    assert [path.name for path in metrics.nonempty_csv_files(tmp_path)] == ["row.csv"]

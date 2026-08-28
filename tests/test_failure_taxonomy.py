"""The outcome-blind taxonomy is total, deterministic, and one row per failure."""
from __future__ import annotations

import importlib.util
import pathlib

import pandas as pd
import pytest


ROOT = pathlib.Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "failure_taxonomy", ROOT / "analysis/13_failure_taxonomy.py"
)
taxonomy = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(taxonomy)


def row(run_id, terminal, *, family="lighting", planning=0, recoveries=0):
    return {
        "run_id": run_id, "system_id": "S3", "map_id": "test_00",
        "route_id": "test_00_r0", "shift_family": family, "severity": 1,
        "terminal_state": terminal, "success": terminal == "success",
        "planning_failures": planning, "recoveries": recoveries,
    }


def test_every_failure_receives_exactly_one_frozen_code():
    frame = pd.DataFrame([
        row("ok", "success"), row("dynamic", "collision", family="dynamic"),
        row("static", "collision"), row("loc", "localisation_failure"),
        row("arrival", "false_arrival"), row("plan", "planner_failure"),
        row("timeout-plan", "timeout", planning=1),
        row("timeout-recovery", "timeout", recoveries=1),
        row("timeout-control", "timeout"),
    ])
    result = taxonomy.classify(frame)
    assert result.run_id.tolist() == sorted(frame.loc[frame.run_id != "ok", "run_id"])
    assert dict(zip(result.run_id, result.failure_code)) == {
        "arrival": "F-LOC", "dynamic": "F-DYN", "loc": "F-LOC",
        "plan": "F-PLN", "static": "F-CTL", "timeout-control": "F-CTL",
        "timeout-plan": "F-PLN", "timeout-recovery": "F-REC",
    }


def test_taxonomy_refuses_invalid_rows_and_unknown_outcomes():
    with pytest.raises(ValueError, match="exclude invalid"):
        taxonomy.classify(pd.DataFrame([row("bad", "invalid")]))
    with pytest.raises(ValueError, match="unclassifiable"):
        taxonomy.classify(pd.DataFrame([row("bad", "mystery")]))

"""Synthetic checks for the frozen same-frame H1 analysis."""
from __future__ import annotations

import importlib.util
import json
import pathlib


ROOT = pathlib.Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "confirmatory_h1", ROOT / "analysis" / "14_confirmatory_h1.py"
)
h1 = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(h1)


def _bins():
    payload = {}
    for bins in (10, 15, 20):
        calibrated_count = [0] * bins
        calibrated_conf = [0.0] * bins
        calibrated_correct = [0.0] * bins
        calibrated_index = min(int(.7 * bins), bins - 1)
        calibrated_count[calibrated_index] = 10
        calibrated_conf[calibrated_index] = 7.0
        calibrated_correct[calibrated_index] = 7.0
        raw_count = [0] * bins
        raw_conf = [0.0] * bins
        raw_correct = [0.0] * bins
        raw_index = min(int(.95 * bins), bins - 1)
        raw_count[raw_index] = 10
        raw_conf[raw_index] = 9.5
        raw_correct[raw_index] = 7.0
        payload[str(bins)] = {
            "calibrated": {"count": calibrated_count,
                           "confidence_sum": calibrated_conf,
                           "correct_sum": calibrated_correct},
            "raw": {"count": raw_count, "confidence_sum": raw_conf,
                    "correct_sum": raw_correct},
        }
    return json.dumps(payload)


def _rows():
    return [{
        "run_id": f"{map_id}-{route_id}",
        "system_id": "S2", "map_id": map_id, "route_id": route_id,
        "shift_family": "lighting", "severity": "1", "seed": "0",
        "terminal_state": "success", "measurement_version": "3.0",
        "perception_pixel_count": "10", "nll": ".3", "raw_nll": ".5",
        "calibration_bins_json": _bins(),
    } for map_id in ("test_00", "test_01") for route_id in (
        f"{map_id}_r0", f"{map_id}_r1",
    )]


def test_pixel_pooled_h1_effect_has_the_declared_direction():
    rows = h1.prepare(_rows(), {row["route_id"] for row in _rows()})
    ece_improvement, nll_improvement = h1.estimate(rows, 15)
    assert abs(ece_improvement - .25) < 1e-12
    assert abs(nll_improvement - .2) < 1e-12
    diagram = h1.reliability(rows, 15)
    assert sum(diagram["raw"]["count"]) == 40
    assert sum(diagram["calibrated"]["count"]) == 40
    raw_bin = next(i for i, count in enumerate(diagram["raw"]["count"]) if count)
    calibrated_bin = next(
        i for i, count in enumerate(diagram["calibrated"]["count"]) if count
    )
    assert diagram["raw"]["mean_confidence"][raw_bin] == .95
    assert diagram["calibrated"]["accuracy"][calibrated_bin] == .7


def test_hierarchical_h1_bootstrap_is_deterministic_and_applies_floors():
    route_ids = [row["route_id"] for row in _rows()]
    route_sets = {
        "balanced_replacement_set": {"test": route_ids},
        "originally_eligible_sensitivity_set": {"test": route_ids[:-1]},
    }
    first = h1.analyze(_rows(), route_sets, replicates=20)
    second = h1.analyze(_rows(), route_sets, replicates=20)
    assert first == second
    assert first["primary_success"] is True
    assert first["sets"]["balanced_replacement"]["routes"] == 4
    assert first["sets"]["originally_eligible"]["routes"] == 3
    assert first["sets"]["execution_integrity_sensitivity"]["routes"] == 4


def test_execution_integrity_sensitivity_drops_the_declared_stratum():
    rows = _rows()
    route_ids = [row["route_id"] for row in rows]
    route_sets = {
        "balanced_replacement_set": {"test": route_ids},
        "originally_eligible_sensitivity_set": {"test": route_ids},
    }
    dropped = {tuple(rows[0][name] for name in h1.STRATUM)}
    report = h1.analyze(rows, route_sets, replicates=5, integrity_strata=dropped)
    sensitivity = report["sets"]["execution_integrity_sensitivity"]
    assert sensitivity["valid_s2_rows"] == len(rows) - 1
    assert sensitivity["matched_strata_dropped"] == 1


def test_declared_external_interruption_is_excluded_from_h1():
    rows = _rows()
    excluded = {rows[0]["run_id"]}
    prepared = h1.prepare(
        rows, {row["route_id"] for row in rows}, excluded_run_ids=excluded
    )
    assert len(prepared) == len(rows) - 1

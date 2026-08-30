"""The G7 table packages frozen results without changing their estimates."""
from __future__ import annotations

import importlib.util
import json
import pathlib


ROOT = pathlib.Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "confirmatory_table", ROOT / "analysis" / "16_make_confirmatory_table.py"
)
table = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(table)


def fixtures():
    h1_sets = {}
    nav_sets = {}
    for name in table.SET_ORDER:
        h1_sets[name] = {
            "success": True,
            "estimates": {"15": {
                "ece_raw_minus_calibrated": .03,
                "nll_raw_minus_calibrated": .04,
                "ece_bootstrap_95_interval": [.02, .05],
                "nll_bootstrap_95_interval": [.03, .06],
            }},
        }
        nav_sets[name] = {
            "model": {
                "h2": {"risk_difference_interval": [-.08, -.06, -.03],
                       "success": True},
                "h4": {"slope_interval": [-.04, -.03, -.01], "success": True,
                       "multiplicity_success": True},
            },
            "h3": {"median_s3_s0_spl_ratio": .98,
                   "bootstrap_95_interval": [.93, 1.02], "success": True,
                   "multiplicity_success": True},
        }
    return {"sets": h1_sets}, {"analysis_sets": nav_sets}


def test_table_contains_every_frozen_hypothesis_for_all_required_sets():
    h1, navigation = fixtures()
    rows = table.build_rows(h1, navigation)
    assert len(rows) == 15
    assert {row["analysis_set"] for row in rows} == set(table.SET_ORDER)
    for name in table.SET_ORDER:
        assert {row["hypothesis"] for row in rows if row["analysis_set"] == name} \
            == {"H1", "H2", "H3", "H4"}


def test_table_copies_frozen_point_estimates_and_intervals():
    h1, navigation = fixtures()
    rows = table.build_rows(h1, navigation)
    h2 = next(row for row in rows if row["analysis_set"] == "balanced_replacement"
              and row["hypothesis"] == "H2")
    assert h2["estimate"] == -.06
    assert (h2["ci_lower"], h2["ci_upper"]) == (-.08, -.03)
    assert h2["hypothesis_pass"] is True


def test_cli_outputs_are_byte_stable_and_location_independent(tmp_path):
    h1, navigation = fixtures()
    manifest_hash = "a" * 64
    h1["manifest_sha256"] = manifest_hash
    navigation["manifest_sha256"] = manifest_hash
    scope = {
        "manifest_sha256": manifest_hash,
        "protected_test_maps_present": True,
    }
    inputs = []
    for name, payload in (("h1.json", h1), ("nav.json", navigation),
                          ("scope.json", scope)):
        path = tmp_path / name
        path.write_text(json.dumps(payload))
        inputs.append(path)
    first = tmp_path / "one"
    second = tmp_path / "two"
    for out in (first, second):
        assert table.main([
            "--h1", str(inputs[0]), "--navigation", str(inputs[1]),
            "--scope", str(inputs[2]), "--out", str(out),
        ]) == 0
    for name in (
        "table0_confirmatory_key_results.csv",
        "table0_confirmatory_key_results.md",
        "table0_confirmatory_key_results.tex",
        "table0_confirmatory_key_results.inventory.json",
    ):
        assert (first / name).read_bytes() == (second / name).read_bytes()

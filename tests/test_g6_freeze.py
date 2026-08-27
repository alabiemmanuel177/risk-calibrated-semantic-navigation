"""Outcome-blind invariants for the confirmatory freeze."""
from __future__ import annotations

import importlib.util
import pathlib


ROOT = pathlib.Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "freeze_g6", ROOT / "analysis" / "13_freeze_g6.py"
)
freeze_g6 = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(freeze_g6)


def test_confirmatory_manifest_is_balanced_and_finite():
    manifest = ROOT / "manifests" / "confirmatory.csv"
    rows = freeze_g6.load_manifest(manifest)
    assert len(rows) == 6840
    assert {row["seed"] for row in rows} == {"0", "1", "2", "3", "4"}
    assert sum(row["retain_success_bag"] == "True" for row in rows) == 76


def test_confirmatory_routes_preserve_strata_and_original_only_sensitivity():
    rows = freeze_g6.load_manifest(ROOT / "manifests" / "confirmatory.csv")
    evidence = freeze_g6.verify_routes(rows)
    assert evidence["balanced_count"] == 18
    assert evidence["original_only_count"] == 17
    assert evidence["replacement_geometry_and_difficulty_constraints_pass"] is True
    assert all(
        counts == {"short": 2, "medium": 2, "long": 2}
        for counts in evidence["difficulty_strata_by_map"].values()
    )
    assert evidence["original_failures_preserved"] == [
        "dev_02_r2", "dev_05_r2", "test_01_r3",
    ]

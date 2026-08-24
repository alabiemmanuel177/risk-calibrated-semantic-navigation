"""Consistency guards for the committed live semantic integration evidence."""
from __future__ import annotations

import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]


def _read(name: str) -> dict:
    return json.loads((ROOT / "results/derived" / name).read_text())


def test_live_graph_evidence_is_clean_isolated_and_frame_matched():
    report = _read("live_semantic_smoke.json")
    assert report["dirty_allowed"] is False
    assert report["ground_truth_input"] is False
    assert "/camera/segmentation" not in report["semantic_inputs"]
    assert report["map_risk_grid_consumers"] == ["global_costmap"]
    assert report["odom_risk_grid_consumers"] == ["local_costmap"]
    assert all(item["rate_hz"] >= 2.0 for item in report["topics"].values())
    assert report["grid_observed_cells"] > 50
    assert report["grid_nonzero_cells"] > 0


def test_live_motion_evidence_matches_graph_revision_and_is_nonconfirmatory():
    graph = _read("live_semantic_smoke.json")
    motion = _read("live_navigation_smoke.json")
    assert motion["commit_sha"] == graph["commit_sha"]
    assert motion["evidence_type"] == "non_confirmatory_development_live_integration"
    assert motion["map_id"].startswith("dev_")
    assert motion["protected_test_read"] is False
    assert motion["semantic_preflight_passed"] is True
    assert motion["perception_shutdown_traceback"] is False
    assert motion["success"] is True
    assert motion["collision"] is False

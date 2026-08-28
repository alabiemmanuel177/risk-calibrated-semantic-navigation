"""All generated release figures, including empty taxonomy, are fail-closed."""
from __future__ import annotations

import json
import pathlib
import subprocess
import sys

import pandas as pd


ROOT = pathlib.Path(__file__).resolve().parents[1]


def test_release_figure_chain_emits_figures_three_through_seven(tmp_path):
    rows = []
    for index, system in enumerate(("S1", "S2", "S3")):
        rows.append({
            "system_id": system, "shift_family": "lighting", "severity": 1,
            "n": 10, "collision_mean": .3 - index * .05,
            "collision_lo": .1, "collision_hi": .4,
            "success_mean": .7 + index * .05,
            "success_lo": .6, "success_hi": .9,
            "spl_mean": .6 + index * .05, "spl_lo": .5, "spl_hi": .8,
        })
    pd.DataFrame(rows).to_csv(tmp_path / "by_condition.csv", index=False)
    pd.DataFrame(columns=[
        "run_id", "system_id", "map_id", "route_id", "shift_family",
        "severity", "terminal_state", "failure_code", "coding_rule",
    ]).to_csv(tmp_path / "taxonomy.csv", index=False)
    bins = {
        "bin_count": 15,
        "raw": {"count": [10] + [0] * 14,
                "mean_confidence": [.8] + [0] * 14,
                "accuracy": [.6] + [0] * 14},
        "calibrated": {"count": [10] + [0] * 14,
                       "mean_confidence": [.65] + [0] * 14,
                       "accuracy": [.6] + [0] * 14},
    }
    h1 = tmp_path / "h1.json"
    h1.write_text(json.dumps({
        "sets": {"balanced_replacement": {"reliability_15_bins": bins}}
    }))
    completed = subprocess.run([
        sys.executable, str(ROOT / "analysis/05_make_figures.py"),
        "--derived", str(tmp_path), "--h1", str(h1),
    ], check=False)
    assert completed.returncode == 0
    stems = (
        "fig3_reliability", "fig4_collision_mean", "fig4_success_mean",
        "fig5_pareto", "fig6_admitted_system_ablation", "fig7_taxonomy",
    )
    for stem in stems:
        assert (tmp_path / "figures" / f"{stem}.png").is_file()
        assert (tmp_path / "figures" / f"{stem}.pdf").is_file()

#!/usr/bin/env python3
"""Development/validation-only pilot summary and route-set sensitivity analysis."""
from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import sys

import numpy as np
import pandas as pd
from scipy.stats import binomtest

PAIR_KEY = ["map_id", "route_id", "shift_family", "severity", "seed"]


def paired_binary_contrast(
    frame: pd.DataFrame, candidate: str, reference: str, outcome: str,
) -> dict:
    selected = frame[frame["system_id"].isin([candidate, reference])]
    pivot = selected.pivot_table(
        index=PAIR_KEY, columns="system_id", values=outcome, aggfunc="first"
    ).dropna(subset=[candidate, reference])
    a = pivot[candidate].astype(bool)
    b = pivot[reference].astype(bool)
    # For collision, a win means candidate=False/reference=True.  The helper is
    # intentionally outcome-specific so label direction cannot be silently swapped.
    if outcome != "collision":
        raise ValueError("paired_binary_contrast currently defines collision direction")
    wins = int((~a & b).sum())
    losses = int((a & ~b).sum())
    discordant = wins + losses
    p_value = float(binomtest(wins, discordant, 0.5).pvalue) if discordant else 1.0
    return {
        "candidate": candidate,
        "reference": reference,
        "outcome": outcome,
        "paired_cells": len(pivot),
        "candidate_rate": float(a.mean()),
        "reference_rate": float(b.mean()),
        "candidate_minus_reference": float(a.mean() - b.mean()),
        "candidate_wins": wins,
        "candidate_losses": losses,
        "ties": int(len(pivot) - discordant),
        "mcnemar_exact_two_sided_p": p_value,
    }


def paired_spl_ratio_bootstrap(frame: pd.DataFrame, replicates: int = 10_000) -> dict:
    clean = frame[(frame["severity"] == 0) & frame["system_id"].isin(["S0", "S3"])]
    pivot = clean.pivot_table(
        index=["map_id", "route_id", "seed"], columns="system_id", values="spl",
        aggfunc="first",
    ).dropna(subset=["S0", "S3"]).reset_index()
    ratio = float(pivot["S3"].median() / pivot["S0"].median())
    rng = np.random.default_rng(20260827)
    maps = pivot["map_id"].drop_duplicates().to_numpy()
    routes = {
        map_id: pivot.loc[pivot.map_id == map_id, "route_id"].drop_duplicates().to_numpy()
        for map_id in maps
    }
    route_values = {
        (map_id, route_id): pivot.loc[
            (pivot.map_id == map_id) & (pivot.route_id == route_id), ["S0", "S3"]
        ].to_numpy(dtype=float)
        for map_id in maps for route_id in routes[map_id]
    }
    boots = np.empty(replicates)
    for index in range(replicates):
        pieces = []
        for map_id in rng.choice(maps, len(maps), replace=True):
            for route_id in rng.choice(routes[map_id], len(routes[map_id]), replace=True):
                values = route_values[(map_id, route_id)]
                pieces.append(values[rng.integers(0, len(values), len(values))])
        sample = np.concatenate(pieces)
        denominator = np.median(sample[:, 0])
        boots[index] = np.median(sample[:, 1]) / denominator if denominator else np.nan
    return {
        "paired_cells": len(pivot),
        "median_s3_spl": float(pivot["S3"].median()),
        "median_s0_spl": float(pivot["S0"].median()),
        "median_ratio": ratio,
        "bootstrap_replicates": replicates,
        "bootstrap_seed": 20260827,
        "bootstrap_95_interval": [
            float(np.nanpercentile(boots, 2.5)),
            float(np.nanpercentile(boots, 97.5)),
        ],
    }


def analysis_sets(frame: pd.DataFrame, route_sets: dict) -> dict[str, pd.DataFrame]:
    balanced_dev = set(route_sets["balanced_replacement_set"]["development"])
    original_dev = set(route_sets["originally_eligible_sensitivity_set"]["development"])
    is_validation = frame["map_id"].astype(str).str.startswith("val_")
    return {
        "balanced_replacement": frame[is_validation | frame["route_id"].isin(balanced_dev)],
        "originally_eligible": frame[is_validation | frame["route_id"].isin(original_dev)],
    }


def summarize(frame: pd.DataFrame, route_sets: dict, source: pathlib.Path) -> dict:
    if frame["map_id"].astype(str).str.startswith("test_").any():
        raise ValueError("REFUSING: pilot summary input contains protected test maps")
    base_counts = frame.groupby(PAIR_KEY)["system_id"].nunique().value_counts().sort_index()
    report = {
        "protected_data_used": False,
        "source": str(source),
        "source_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
        "rows": len(frame),
        "maps": int(frame["map_id"].nunique()),
        "routes": int(frame[["map_id", "route_id"]].drop_duplicates().shape[0]),
        "paired_system_count_distribution": {
            str(int(key)): int(value) for key, value in base_counts.items()
        },
        "clearance": {
            "censored_count": int(frame["minimum_clearance_censored"].astype(bool).sum()),
            "censored_fraction": float(frame["minimum_clearance_censored"].astype(bool).mean()),
            "continuous_model_fitted": False,
        },
        "perception_missing_by_system": {
            system: {
                metric: int(group[metric].isna().sum())
                for metric in ("miou", "ece", "nll", "brier")
            }
            for system, group in frame.groupby("system_id")
        },
        "h1": {
            "status": "not_estimable_from_measurement_v2",
            "reason": "pilot rows store calibrated scores but no same-frame raw sufficient statistics",
        },
        "analysis_sets": {},
    }
    for name, subset in analysis_sets(frame, route_sets).items():
        shifted = subset[subset["severity"] > 0]
        item = {
            "rows": len(subset),
            "routes": int(subset[["map_id", "route_id"]].drop_duplicates().shape[0]),
            "h2_s3_vs_s1": paired_binary_contrast(shifted, "S3", "S1", "collision"),
            "secondary_s3_vs_s2": paired_binary_contrast(
                shifted, "S3", "S2", "collision"
            ),
            "secondary_s2_vs_s1": paired_binary_contrast(
                shifted, "S2", "S1", "collision"
            ),
            "h3_clean_spl": paired_spl_ratio_bootstrap(subset),
            "severity": {},
            "family": {},
        }
        for severity in (1, 2, 3):
            at_severity = shifted[shifted["severity"] == severity]
            item["severity"][str(severity)] = {
                "s3_vs_s0": paired_binary_contrast(
                    at_severity, "S3", "S0", "collision"
                ),
                "s3_vs_s2": paired_binary_contrast(
                    at_severity, "S3", "S2", "collision"
                ),
            }
        for family in sorted(shifted["shift_family"].unique()):
            at_family = shifted[shifted["shift_family"] == family]
            item["family"][family] = {
                "s3_vs_s1": paired_binary_contrast(
                    at_family, "S3", "S1", "collision"
                ),
                "s3_vs_s2": paired_binary_contrast(
                    at_family, "S3", "S2", "collision"
                ),
            }
        report["analysis_sets"][name] = item
    return report


def markdown(report: dict) -> str:
    lines = [
        "# Pilot v1.25 development/validation analysis",
        "",
        f"Analysed rows: {report['rows']}; protected data used: **false**.",
        "",
        "This is design-stage evidence, not the protected confirmatory result.",
        "",
    ]
    for name, item in report["analysis_sets"].items():
        lines.extend([f"## {name.replace('_', ' ').title()}", ""])
        for label in ("h2_s3_vs_s1", "secondary_s3_vs_s2", "secondary_s2_vs_s1"):
            value = item[label]
            lines.append(
                f"- {label}: {value['candidate_rate']:.3%} vs "
                f"{value['reference_rate']:.3%}; {value['candidate_wins']}W/"
                f"{value['candidate_losses']}L; exact p={value['mcnemar_exact_two_sided_p']:.4f}."
            )
        h3 = item["h3_clean_spl"]
        lines.append(
            f"- H3 median SPL ratio S3/S0: {h3['median_ratio']:.4f}, 95% interval "
            f"[{h3['bootstrap_95_interval'][0]:.4f}, {h3['bootstrap_95_interval'][1]:.4f}]."
        )
        lines.append("")
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--episodes", type=pathlib.Path, required=True)
    parser.add_argument("--route-sets", type=pathlib.Path, required=True)
    parser.add_argument("--out", type=pathlib.Path, required=True)
    args = parser.parse_args()
    frame = pd.read_parquet(args.episodes)
    route_sets = json.loads(args.route_sets.read_text())
    try:
        report = summarize(frame, route_sets, args.episodes)
    except ValueError as exc:
        print(exc, file=sys.stderr)
        return 1
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "pilot_analysis.json").write_text(
        json.dumps(report, indent=2, sort_keys=True) + "\n"
    )
    (args.out / "pilot_analysis.md").write_text(markdown(report))
    print(f"wrote {args.out/'pilot_analysis.json'} and {args.out/'pilot_analysis.md'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

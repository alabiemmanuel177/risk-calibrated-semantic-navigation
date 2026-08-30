#!/usr/bin/env python3
"""Build the deterministic G7 key-result table from frozen H1-H4 outputs."""
from __future__ import annotations

import argparse
import hashlib
import json
import pathlib

import pandas as pd

SET_ORDER = (
    "balanced_replacement",
    "originally_eligible",
    "execution_integrity_sensitivity",
)


def _sha256(path: pathlib.Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _row(
    analysis_set: str,
    hypothesis: str,
    estimand: str,
    estimate: float,
    interval: list[float],
    criterion: str,
    criterion_pass: bool,
    hypothesis_pass: bool,
) -> dict:
    return {
        "analysis_set": analysis_set,
        "hypothesis": hypothesis,
        "estimand": estimand,
        "estimate": float(estimate),
        "ci_lower": float(interval[0]),
        "ci_upper": float(interval[-1]),
        "criterion": criterion,
        "criterion_pass": bool(criterion_pass),
        "hypothesis_pass": bool(hypothesis_pass),
    }


def build_rows(h1: dict, navigation: dict) -> list[dict]:
    """Flatten both prespecified route sets without recalculating any estimate."""
    rows: list[dict] = []
    for analysis_set in SET_ORDER:
        h1_set = h1["sets"][analysis_set]
        primary = h1_set["estimates"]["15"]
        h1_pass = bool(h1_set["success"])
        ece_interval = primary["ece_bootstrap_95_interval"]
        nll_interval = primary["nll_bootstrap_95_interval"]
        rows.extend([
            _row(
                analysis_set, "H1", "ECE raw - calibrated (15 bins)",
                primary["ece_raw_minus_calibrated"], ece_interval,
                "lower 95% bound > 0.01", ece_interval[0] > 0.01, h1_pass,
            ),
            _row(
                analysis_set, "H1", "NLL raw - calibrated",
                primary["nll_raw_minus_calibrated"], nll_interval,
                "lower 95% bound > 0.02", nll_interval[0] > 0.02, h1_pass,
            ),
        ])

        nav_set = navigation["analysis_sets"][analysis_set]
        model = nav_set["model"]
        h2 = model["h2"]
        h2_interval = h2["risk_difference_interval"]
        rows.append(_row(
            analysis_set, "H2", "S3 - S1 shifted collision risk",
            h2_interval[1], h2_interval,
            "upper 95% bound < 0 and estimate <= -0.05",
            bool(h2["success"]), bool(h2["success"]),
        ))
        h3 = nav_set["h3"]
        if "multiplicity_success" not in h3:
            raise ValueError("H3 output lacks the preregistered BH decision")
        rows.append(_row(
            analysis_set, "H3", "median clean SPL ratio S3 / S0",
            h3["median_s3_s0_spl_ratio"], h3["bootstrap_95_interval"],
            "lower 95% bound >= 0.90; BH q=0.05", bool(h3["success"]),
            bool(h3["multiplicity_success"]),
        ))
        h4 = model["h4"]
        if "multiplicity_success" not in h4:
            raise ValueError("H4 output lacks the preregistered BH decision")
        h4_interval = h4["slope_interval"]
        rows.append(_row(
            analysis_set, "H4", "severity slope of S3 - S2 collision risk",
            h4_interval[1], h4_interval, "upper 95% bound < 0; BH q=0.05",
            bool(h4["success"]), bool(h4["multiplicity_success"]),
        ))
    return rows


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--h1", type=pathlib.Path, required=True)
    parser.add_argument("--navigation", type=pathlib.Path, required=True)
    parser.add_argument("--scope", type=pathlib.Path, required=True)
    parser.add_argument("--out", type=pathlib.Path, required=True)
    args = parser.parse_args(argv)

    h1 = json.loads(args.h1.read_text())
    navigation = json.loads(args.navigation.read_text())
    scope = json.loads(args.scope.read_text())
    manifest_hashes = {
        h1.get("manifest_sha256"), navigation.get("manifest_sha256"),
        scope.get("manifest_sha256"),
    }
    if None in manifest_hashes or len(manifest_hashes) != 1:
        raise SystemExit("REFUSING: frozen analysis outputs do not share one manifest")
    if scope.get("protected_test_maps_present") is not True:
        raise SystemExit("REFUSING: analysis scope is not the protected test campaign")

    frame = pd.DataFrame(build_rows(h1, navigation))
    args.out.mkdir(parents=True, exist_ok=True)
    csv_path = args.out / "table0_confirmatory_key_results.csv"
    md_path = args.out / "table0_confirmatory_key_results.md"
    tex_path = args.out / "table0_confirmatory_key_results.tex"
    frame.to_csv(csv_path, index=False)
    md_path.write_text(frame.to_markdown(index=False, floatfmt=".6f") + "\n")
    tex_path.write_text(frame.to_latex(index=False, escape=True, float_format="%.6f"))

    inventory = {
        "manifest_sha256": next(iter(manifest_hashes)),
        "inputs": {
            "confirmatory_h1.json": _sha256(args.h1),
            "confirmatory_navigation.json": _sha256(args.navigation),
            "analysis_scope.json": _sha256(args.scope),
        },
        "outputs": {
            csv_path.name: _sha256(csv_path),
            md_path.name: _sha256(md_path),
            tex_path.name: _sha256(tex_path),
        },
        "rows": len(frame),
        "analysis_sets": list(SET_ORDER),
    }
    (args.out / "table0_confirmatory_key_results.inventory.json").write_text(
        json.dumps(inventory, indent=2, sort_keys=True) + "\n"
    )
    print(f"wrote {csv_path} ({len(frame)} rows, three required analysis sets)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

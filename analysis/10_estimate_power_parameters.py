#!/usr/bin/env python3
"""Estimate preregistration power parameters from pilot development/validation only."""
from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import sys

import numpy as np
import pandas as pd

FORMULA = (
    "collision ~ C(shift_family, Treatment('lighting')) "
    "+ C(severity, Treatment(2))"
)
RANDOM_FORMULAS = {"map": "0 + C(map_id)", "route": "0 + C(route_id)"}


def _sha256(path: pathlib.Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def marginal_probability(logits: np.ndarray, random_sd: float, nodes: int = 40) -> float:
    """Average a logistic-normal design using deterministic Gauss-Hermite quadrature."""
    points, weights = np.polynomial.hermite.hermgauss(nodes)
    shifted = logits[:, None] + np.sqrt(2.0) * random_sd * points[None, :]
    probability = 1.0 / (1.0 + np.exp(-np.clip(shifted, -40, 40)))
    return float(np.mean(np.sum(probability * weights[None, :], axis=1) / np.sqrt(np.pi)))


def estimate(frame: pd.DataFrame, source: pathlib.Path, mpicrd: float = 0.05) -> dict:
    maps = frame["map_id"].astype(str)
    if maps.str.startswith("test_").any():
        raise ValueError("REFUSING: power input contains protected test map IDs")
    if not maps.str.startswith(("dev_", "val_")).all():
        raise ValueError("power input must contain development/validation maps only")
    selected = frame[
        (frame["system_id"].astype(str) == "S1")
        & (frame["severity"].astype(int) > 0)
    ].copy()
    if "terminal_state" in selected and (selected["terminal_state"] == "invalid").any():
        raise ValueError("power input contains invalid rows; reconcile exclusions first")
    selected["collision"] = selected["collision"].astype(bool).astype(int)
    base = {
        "status": "not_estimable",
        "reason": None,
        "protected_data_used": False,
        "source": str(source),
        "source_sha256": _sha256(source),
        "formula": FORMULA,
        "random_effects": RANDOM_FORMULAS,
        "fixed_effect_prior_sd": 2.0,
        "log_random_sd_prior_sd": 1.0,
        "minimum_practical_absolute_reduction": mpicrd,
        "rows": len(selected),
        "maps": int(selected["map_id"].nunique()),
        "routes": int(selected["route_id"].nunique()),
        "events": int(selected["collision"].sum()),
        "empirical_collision_probability": float(selected["collision"].mean()),
    }
    if selected.empty or selected["collision"].nunique() < 2:
        base["reason"] = "collision outcome has no variation"
        return base
    if base["empirical_collision_probability"] <= mpicrd:
        base["reason"] = "pilot baseline cannot identify the fixed absolute reduction"
        return base

    from statsmodels.genmod.bayes_mixed_glm import BinomialBayesMixedGLM

    model = BinomialBayesMixedGLM.from_formula(
        FORMULA, RANDOM_FORMULAS, selected, vcp_p=1.0, fe_p=2.0
    )
    fit = model.fit_vb()
    success = bool(fit.optim_retvals.get("success", False))
    if not success or not np.all(np.isfinite(fit.fe_mean)) or not np.all(
        np.isfinite(fit.vcp_mean)
    ):
        base["reason"] = "Bayesian logistic mixed model did not converge to finite values"
        return base

    fixed = dict(zip(model.exog_names, map(float, fit.fe_mean)))
    fixed_sd = dict(zip(model.exog_names, map(float, fit.fe_sd)))
    random_sd = dict(zip(model.vcp_names, map(float, np.exp(fit.vcp_mean))))
    random_log_sd_post_sd = dict(zip(model.vcp_names, map(float, fit.vcp_sd)))
    families = ["lighting", "camera", "dynamic", "layout", "novelty", "texture"]
    severities = [1, 2, 3]
    condition_logits = []
    condition_labels = []
    for family in families:
        for severity in severities:
            value = fixed["Intercept"]
            family_name = f"C(shift_family, Treatment('lighting'))[T.{family}]"
            severity_name = f"C(severity, Treatment(2))[T.{severity}]"
            value += fixed.get(family_name, 0.0)
            value += fixed.get(severity_name, 0.0)
            condition_logits.append(value)
            condition_labels.append({"shift_family": family, "severity": severity})
    total_sd = float(np.hypot(random_sd["map"], random_sd["route"]))
    marginal = marginal_probability(np.asarray(condition_logits), total_sd)
    if marginal <= mpicrd:
        base["reason"] = "fitted marginal baseline cannot identify the fixed reduction"
        return base
    base.update({
        "status": "estimable",
        "reason": None,
        "fixed_effect_posterior_means": fixed,
        "fixed_effect_posterior_sds": fixed_sd,
        "random_intercept_sd": random_sd,
        "random_log_sd_posterior_sds": random_log_sd_post_sd,
        "condition_order": condition_labels,
        "condition_fixed_logits": list(map(float, condition_logits)),
        "fitted_marginal_collision_probability": marginal,
        "target_marginal_collision_probability": marginal - mpicrd,
        "optimizer_message": str(fit.optim_retvals.get("message", "")),
    })
    return base


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--episodes", type=pathlib.Path, required=True)
    parser.add_argument("--out", type=pathlib.Path, required=True)
    parser.add_argument("--mpicrd", type=float, default=0.05)
    args = parser.parse_args()
    frame = pd.read_parquet(args.episodes)
    try:
        report = estimate(frame, args.episodes, args.mpicrd)
    except ValueError as exc:
        print(exc, file=sys.stderr)
        return 1
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    print(
        f"{report['status']}: {report['events']}/{report['rows']} S1 shifted "
        f"collisions; report {args.out}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

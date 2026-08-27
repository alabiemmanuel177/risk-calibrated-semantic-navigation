#!/usr/bin/env python3
"""Deterministic nested map/route simulation for confirmatory seed selection."""
from __future__ import annotations

import argparse
import hashlib
import json
import pathlib

import numpy as np
from scipy.stats import t

MC_SEED = 20260827
REPLICATES = 5000
ALPHA = 0.05
TARGET_POWER = 0.90
MAX_SEEDS = 5
MAPS = 3
ROUTES_PER_MAP = 6


def sha256(path: pathlib.Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def expit(values: np.ndarray) -> np.ndarray:
    return 1.0 / (1.0 + np.exp(-np.clip(values, -40, 40)))


def marginal_probability(logits: np.ndarray, shift: float, sd: float) -> float:
    points, weights = np.polynomial.hermite.hermgauss(50)
    values = logits[:, None] + shift + np.sqrt(2.0) * sd * points[None, :]
    return float(np.mean(np.sum(expit(values) * weights[None, :], axis=1) / np.sqrt(np.pi)))


def calibrate_log_odds_shift(logits: np.ndarray, sd: float, reduction: float) -> float:
    baseline = marginal_probability(logits, 0.0, sd)
    target = baseline - reduction
    if target <= 0:
        raise ValueError("minimum practical reduction exceeds fitted baseline")
    lo, hi = -20.0, 0.0
    for _ in range(100):
        mid = (lo + hi) / 2.0
        if marginal_probability(logits, mid, sd) < target:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2.0


def simulate(params: dict, replicates: int = REPLICATES, mc_seed: int = MC_SEED) -> dict:
    base = {
        "status": "not_estimable",
        "reason": None,
        "protected_data_used": False,
        "replicates": replicates,
        "monte_carlo_seed": mc_seed,
        "alpha_two_sided": ALPHA,
        "target_power": TARGET_POWER,
        "candidate_seeds": list(range(1, MAX_SEEDS + 1)),
        "maps": MAPS,
        "routes_per_map": ROUTES_PER_MAP,
        "shift_conditions": 18,
        "test": "paired risk difference; map then route nested design; t reference df=2",
    }
    if params.get("status") != "estimable":
        base.update({
            "reason": f"power parameters {params.get('status')}: {params.get('reason')}",
            "selected_seeds": MAX_SEEDS,
            "selection_rule": "not estimable; use capped five-seed design",
            "power_by_seeds": [],
        })
        return base
    logits = np.asarray(params["condition_fixed_logits"], dtype=float)
    if logits.shape != (18,):
        raise ValueError("power parameter report must contain 18 condition logits")
    map_sd = float(params["random_intercept_sd"]["map"])
    route_sd = float(params["random_intercept_sd"]["route"])
    reduction = float(params["minimum_practical_absolute_reduction"])
    total_sd = float(np.hypot(map_sd, route_sd))
    treatment_shift = calibrate_log_odds_shift(logits, total_sd, reduction)

    rng = np.random.default_rng(mc_seed)
    map_effect = rng.normal(0.0, map_sd, size=(replicates, MAPS, 1, 1, 1))
    route_effect = rng.normal(
        0.0, route_sd, size=(replicates, MAPS, ROUTES_PER_MAP, 1, 1)
    )
    linear = logits.reshape(1, 1, 1, 18, 1) + map_effect + route_effect
    p_s1 = expit(linear)
    p_s3 = expit(linear + treatment_shift)
    shape = (replicates, MAPS, ROUTES_PER_MAP, 18, MAX_SEEDS)
    s1 = rng.random(shape) < p_s1
    s3 = rng.random(shape) < p_s3
    difference = s1.astype(np.int8) - s3.astype(np.int8)
    critical = float(t.ppf(1.0 - ALPHA / 2.0, df=MAPS - 1))
    estimates = []
    for seeds in range(1, MAX_SEEDS + 1):
        route_difference = difference[..., :seeds].mean(axis=(3, 4))
        map_difference = route_difference.mean(axis=2)
        effect = map_difference.mean(axis=1)
        standard_error = map_difference.std(axis=1, ddof=1) / np.sqrt(MAPS)
        lower = effect - critical * standard_error
        reject = (effect > 0) & (lower > 0)
        power = float(reject.mean())
        estimates.append({
            "seeds": seeds,
            "episodes_per_system_shifted": MAPS * ROUTES_PER_MAP * 18 * seeds,
            "estimated_power": power,
            "monte_carlo_standard_error": float(
                np.sqrt(power * (1.0 - power) / replicates)
            ),
            "mean_simulated_risk_difference": float(effect.mean()),
        })
    qualifying = [item["seeds"] for item in estimates if item["estimated_power"] >= TARGET_POWER]
    selected = min(qualifying) if qualifying else MAX_SEEDS
    base.update({
        "status": "estimable",
        "fitted_baseline_probability": float(params["fitted_marginal_collision_probability"]),
        "target_probability": float(params["target_marginal_collision_probability"]),
        "calibrated_s3_log_odds_shift": treatment_shift,
        "minimum_practical_absolute_reduction": reduction,
        "critical_t": critical,
        "power_by_seeds": estimates,
        "selected_seeds": selected,
        "selection_rule": (
            "smallest candidate with power >= 0.90"
            if qualifying else "no candidate reached 0.90; use capped five-seed design"
        ),
    })
    return base


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--params", type=pathlib.Path, required=True)
    parser.add_argument("--out", type=pathlib.Path, required=True)
    parser.add_argument("--replicates", type=int, default=REPLICATES)
    parser.add_argument("--mc-seed", type=int, default=MC_SEED)
    args = parser.parse_args()
    params = json.loads(args.params.read_text())
    report = simulate(params, args.replicates, args.mc_seed)
    report["parameter_report"] = str(args.params)
    report["parameter_report_sha256"] = sha256(args.params)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    print(
        f"selected {report['selected_seeds']} seed(s): {report['selection_rule']}; "
        f"report {args.out}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

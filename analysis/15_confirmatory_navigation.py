#!/usr/bin/env python3
"""Frozen H2-H4 confirmatory navigation analysis."""
from __future__ import annotations

import argparse
import hashlib
import json
import pathlib

import numpy as np
import pandas as pd
import patsy

ROOT = pathlib.Path(__file__).resolve().parents[1]
RNG_SEED = 20260827
FORMULA = (
    "collision ~ C(system_id, Treatment('S1')) * "
    "C(severity, Treatment(1)) + "
    "C(shift_family, Treatment('lighting'))"
)
RANDOM_FORMULAS = {"map": "0 + C(map_id)", "route": "0 + C(route_id)"}
SYSTEM_LEVELS = ["S0", "S1", "S2", "S3"]
FAMILY_LEVELS = ["lighting", "texture", "camera", "novelty", "dynamic", "layout"]
SEVERITY_LEVELS = [1, 2, 3]
SECONDARY_FDR_Q = 0.05
STRATUM = ("map_id", "route_id", "shift_family", "severity", "seed")


def execution_integrity_strata(path: pathlib.Path, manifest_hash: str) -> set[tuple[str, ...]]:
    payload = json.loads(path.read_text())
    if payload.get("manifest_sha256") != manifest_hash:
        raise ValueError("execution deviations do not match the confirmatory manifest")
    return {
        tuple(str(item["key"][name]) for name in STRATUM)
        for item in payload.get("reexecuted_keys", [])
    }


def benjamini_hochberg_adjusted(p_values: list[float]) -> list[float]:
    """Return monotone Benjamini-Hochberg adjusted p-values."""
    values = np.asarray(p_values, dtype=float)
    if values.ndim != 1 or not len(values) or not np.isfinite(values).all():
        raise ValueError("BH requires a finite one-dimensional p-value vector")
    if ((values < 0) | (values > 1)).any():
        raise ValueError("BH p-values must lie in [0, 1]")
    order = np.argsort(values)
    ranked = values[order] * len(values) / np.arange(1, len(values) + 1)
    ranked = np.minimum.accumulate(ranked[::-1])[::-1]
    adjusted = np.empty_like(ranked)
    adjusted[order] = np.minimum(ranked, 1.0)
    return [float(value) for value in adjusted]


def deterministic_fit_vb(model):
    """Seed statsmodels' global-RNG initialization without leaking RNG state."""
    state = np.random.get_state()
    try:
        np.random.seed(RNG_SEED)
        return model.fit_vb()
    finally:
        np.random.set_state(state)


def categorical(frame: pd.DataFrame) -> pd.DataFrame:
    frame = frame.copy()
    frame["system_id"] = pd.Categorical(frame["system_id"], categories=SYSTEM_LEVELS)
    frame["shift_family"] = pd.Categorical(
        frame["shift_family"], categories=FAMILY_LEVELS
    )
    frame["severity"] = pd.Categorical(
        frame["severity"].astype(int), categories=SEVERITY_LEVELS
    )
    frame["collision"] = frame["collision"].astype(bool).astype(int)
    return frame


def condition_frame(system: str) -> pd.DataFrame:
    return categorical(pd.DataFrame([
        {"system_id": system, "shift_family": family, "severity": severity,
         "collision": 0}
        for severity in SEVERITY_LEVELS for family in FAMILY_LEVELS
    ]))


def design_for(system: str, columns: list[str]) -> np.ndarray:
    rhs = FORMULA.split("~", 1)[1]
    design = patsy.dmatrix(rhs, condition_frame(system), return_type="dataframe")
    missing = set(columns) - set(design.columns)
    if missing:
        raise ValueError(f"standardization design is missing columns: {sorted(missing)}")
    return design[columns].to_numpy(dtype=float)


def marginal_draws(design: np.ndarray, beta: np.ndarray,
                   random_sd: np.ndarray, nodes: int = 20) -> np.ndarray:
    points, weights = np.polynomial.hermite.hermgauss(nodes)
    eta = beta @ design.T
    shifted = eta[:, :, None] + np.sqrt(2.0) * random_sd[:, None, None] \
        * points[None, None, :]
    probabilities = 1.0 / (1.0 + np.exp(-np.clip(shifted, -40, 40)))
    return np.sum(probabilities * weights[None, None, :], axis=2) / np.sqrt(np.pi)


def interval(values: np.ndarray) -> list[float]:
    return [float(value) for value in np.percentile(values, [2.5, 50, 97.5])]


def fit_h2_h4(frame: pd.DataFrame, posterior_draws: int = 10_000) -> dict:
    from statsmodels.genmod.bayes_mixed_glm import BinomialBayesMixedGLM

    shifted = categorical(frame[frame["severity"].astype(int) > 0])
    model = BinomialBayesMixedGLM.from_formula(
        FORMULA, RANDOM_FORMULAS, shifted, vcp_p=1.0, fe_p=2.0
    )
    fit = deterministic_fit_vb(model)
    if not fit.optim_retvals.get("success", False):
        raise RuntimeError(
            "primary Bayesian logistic mixed model failed to converge: "
            + str(fit.optim_retvals.get("message"))
        )
    rng = np.random.default_rng(RNG_SEED)
    beta = rng.normal(
        np.asarray(fit.fe_mean), np.asarray(fit.fe_sd),
        size=(posterior_draws, len(fit.fe_mean)),
    )
    log_sd = rng.normal(
        np.asarray(fit.vcp_mean), np.asarray(fit.vcp_sd),
        size=(posterior_draws, len(fit.vcp_mean)),
    )
    component_sd = np.exp(log_sd)
    total_sd = np.sqrt(np.square(component_sd).sum(axis=1))
    probabilities = {
        system: marginal_draws(
            design_for(system, list(model.exog_names)), beta, total_sd
        )
        for system in SYSTEM_LEVELS
    }
    risks = {system: values.mean(axis=1) for system, values in probabilities.items()}
    h2 = risks["S3"] - risks["S1"]
    h2_interval = interval(h2)
    odds_ratio = (
        risks["S3"] / (1.0 - risks["S3"])
        / (risks["S1"] / (1.0 - risks["S1"]))
    )
    # condition_frame is ordered severity-major, with six families per severity.
    h4_by_severity = {
        severity: (
            probabilities["S3"][:, index * len(FAMILY_LEVELS):(index + 1) * len(FAMILY_LEVELS)].mean(axis=1)
            - probabilities["S2"][:, index * len(FAMILY_LEVELS):(index + 1) * len(FAMILY_LEVELS)].mean(axis=1)
        )
        for index, severity in enumerate(SEVERITY_LEVELS)
    }
    h4_slope = (h4_by_severity[3] - h4_by_severity[1]) / 2.0
    h4_interval = interval(h4_slope)
    h4_tail_probability = float(
        (np.count_nonzero(h4_slope >= 0) + 1) / (len(h4_slope) + 1)
    )
    result = {
        "formula": FORMULA, "random_effects": RANDOM_FORMULAS,
        "fixed_effect_prior_sd": 2.0, "log_random_sd_prior_sd": 1.0,
        "posterior_draws": posterior_draws, "posterior_seed": RNG_SEED,
        "optimizer_initialization_seed": RNG_SEED,
        "optimizer_message": str(fit.optim_retvals.get("message", "")),
        "fixed_effect_posterior_mean": dict(zip(
            model.exog_names, map(float, fit.fe_mean)
        )),
        "random_intercept_sd_posterior_median": dict(zip(
            model.vcp_names, map(float, np.exp(fit.vcp_mean))
        )),
        "h2": {
            "contrast": "S3 minus S1 standardized shifted collision risk",
            "risk_s3_interval": interval(risks["S3"]),
            "risk_s1_interval": interval(risks["S1"]),
            "risk_difference_interval": h2_interval,
            "odds_ratio_interval": interval(odds_ratio),
            "mpicrd": 0.05,
            "success": h2_interval[2] < 0 and h2_interval[1] <= -0.05,
        },
        "h4": {
            "contrast": "linear severity slope of S3 minus S2 collision risk",
            "risk_differences_by_severity": {
                str(severity): interval(values)
                for severity, values in h4_by_severity.items()
            },
            "slope_interval": h4_interval,
            "directional_tail_probability": h4_tail_probability,
            "tail_probability_definition": "Pr_posterior(slope >= 0)",
            "success": h4_interval[2] < 0,
        },
    }
    try:
        import statsmodels.api as sm
        gee = sm.GEE.from_formula(
            FORMULA, groups="route_id", data=shifted,
            family=sm.families.Binomial(),
            cov_struct=sm.cov_struct.Exchangeable(),
        ).fit()
        gee_risks = {}
        for system in SYSTEM_LEVELS:
            conditions = condition_frame(system)
            # Supply arbitrary existing cluster identifiers; prediction uses fixed
            # population-average coefficients only.
            conditions["route_id"] = str(shifted["route_id"].iloc[0])
            gee_risks[system] = float(np.asarray(gee.predict(conditions)).mean())
        result["gee_sensitivity"] = {
            "status": "fit", "cluster": "route_id",
            "risk_s3": gee_risks["S3"], "risk_s1": gee_risks["S1"],
            "s3_minus_s1": gee_risks["S3"] - gee_risks["S1"],
            "parameters": {name: float(value) for name, value in gee.params.items()},
            "robust_standard_errors": {
                name: float(value) for name, value in gee.bse.items()
            },
        }
    except Exception as exc:  # noqa: BLE001
        result["gee_sensitivity"] = {"status": "failed", "reason": str(exc)}
    return result


def h3_spl(frame: pd.DataFrame, replicates: int = 10_000) -> dict:
    clean = frame[
        (frame["severity"].astype(int) == 0)
        & frame["system_id"].isin(["S0", "S3"])
    ]
    pivot = clean.pivot_table(
        index=["map_id", "route_id", "seed"], columns="system_id", values="spl",
        aggfunc="first",
    ).dropna(subset=["S0", "S3"]).reset_index()
    if pivot.empty:
        raise ValueError("H3 has no complete S0/S3 clean pairs")
    rng = np.random.default_rng(RNG_SEED)
    maps = pivot["map_id"].drop_duplicates().to_numpy()
    routes = {
        map_id: pivot.loc[pivot.map_id == map_id, "route_id"].drop_duplicates().to_numpy()
        for map_id in maps
    }
    groups = {
        (map_id, route_id): pivot.loc[
            (pivot.map_id == map_id) & (pivot.route_id == route_id), ["S0", "S3"]
        ].to_numpy(float)
        for map_id in maps for route_id in routes[map_id]
    }
    draws = np.empty(replicates)
    for replicate in range(replicates):
        pieces = []
        for map_id in rng.choice(maps, len(maps), replace=True):
            for route_id in rng.choice(routes[map_id], len(routes[map_id]), replace=True):
                values = groups[(map_id, route_id)]
                pieces.append(values[rng.integers(0, len(values), len(values))])
        sample = np.concatenate(pieces)
        denominator = np.median(sample[:, 0])
        draws[replicate] = np.median(sample[:, 1]) / denominator if denominator else np.nan
    point = float(pivot["S3"].median() / pivot["S0"].median())
    ci = [float(value) for value in np.nanpercentile(draws, [2.5, 97.5])]
    finite = draws[np.isfinite(draws)]
    tail_probability = float(
        (np.count_nonzero(finite <= 0.90) + 1) / (len(finite) + 1)
    )
    return {
        "paired_cells": len(pivot), "median_s3_s0_spl_ratio": point,
        "bootstrap_95_interval": ci, "bootstrap_replicates": replicates,
        "bootstrap_seed": RNG_SEED, "noninferiority_margin": 0.90,
        "directional_tail_probability": tail_probability,
        "tail_probability_definition": "Pr_bootstrap(S3/S0 median SPL ratio <= 0.90)",
        "success": ci[0] >= 0.90,
    }


def analyze(frame: pd.DataFrame, route_sets: dict, posterior_draws: int = 10_000,
            bootstrap_replicates: int = 10_000,
            integrity_strata: set[tuple[str, ...]] | None = None) -> dict:
    if not frame["map_id"].astype(str).str.startswith("test_").all():
        raise ValueError("confirmatory analysis requires protected test maps only")
    if "measurement_version" in frame and not (
        frame["measurement_version"].astype(str) == "3.0"
    ).all():
        raise ValueError("confirmatory analysis requires measurement_version 3.0")
    balanced = set(route_sets["balanced_replacement_set"]["test"])
    definitions = {
        "balanced_replacement": (balanced, set()),
        "originally_eligible": (set(
            route_sets["originally_eligible_sensitivity_set"]["test"]
        ), set()),
        "execution_integrity_sensitivity": (balanced, integrity_strata or set()),
    }
    report = {"hypotheses": ["H2", "H3", "H4"], "analysis_sets": {}}
    for name, (route_ids, dropped_strata) in definitions.items():
        subset = frame[frame["route_id"].isin(route_ids)].copy()
        if dropped_strata:
            keys = subset.loc[:, STRATUM].astype(str).apply(tuple, axis=1)
            subset = subset.loc[~keys.isin(dropped_strata)].copy()
        model = fit_h2_h4(subset, posterior_draws)
        h3 = h3_spl(subset, bootstrap_replicates)
        raw_p_values = [
            h3["directional_tail_probability"],
            model["h4"]["directional_tail_probability"],
        ]
        adjusted = benjamini_hochberg_adjusted(raw_p_values)
        rejected = [value <= SECONDARY_FDR_Q for value in adjusted]
        h3["bh_adjusted_p"] = adjusted[0]
        h3["multiplicity_success"] = bool(h3["success"] and rejected[0])
        model["h4"]["bh_adjusted_p"] = adjusted[1]
        model["h4"]["multiplicity_success"] = bool(
            model["h4"]["success"] and rejected[1]
        )
        report["analysis_sets"][name] = {
            "rows": len(subset), "routes": int(subset["route_id"].nunique()),
            "matched_strata_dropped": len(dropped_strata),
            "terminal_states": {
                str(key): int(value)
                for key, value in subset["terminal_state"].value_counts().items()
            },
            "collision_rates": {
                str(key): float(value)
                for key, value in subset.groupby("system_id", observed=True)["collision"].mean().items()
            },
            "model": model,
            "h3": h3,
            "secondary_multiplicity": {
                "method": "Benjamini-Hochberg",
                "q": SECONDARY_FDR_Q,
                "hypothesis_order": ["H3", "H4"],
                "directional_tail_probabilities": raw_p_values,
                "adjusted_p_values": adjusted,
                "rejected": rejected,
            },
        }
    return report


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--episodes", type=pathlib.Path, required=True)
    parser.add_argument("--manifest", type=pathlib.Path,
                        default=ROOT / "manifests/confirmatory.csv")
    parser.add_argument("--g6-lock", type=pathlib.Path,
                        default=ROOT / "manifests/confirmatory.lock.json")
    parser.add_argument("--route-sets", type=pathlib.Path,
                        default=ROOT / "results/derived/route_analysis_sets_v1_1.json")
    parser.add_argument(
        "--execution-deviations", type=pathlib.Path,
        default=ROOT / "manifests/confirmatory_execution_deviations_v2_2.json",
    )
    parser.add_argument("--out", type=pathlib.Path, required=True)
    parser.add_argument("--posterior-draws", type=int, default=10_000)
    parser.add_argument("--bootstrap-replicates", type=int, default=10_000)
    args = parser.parse_args(argv)
    if not args.g6_lock.exists():
        raise SystemExit("REFUSING: G6 lock is absent; protected outcomes remain sealed")
    lock = json.loads(args.g6_lock.read_text())
    manifest_hash = hashlib.sha256(args.manifest.read_bytes()).hexdigest()
    if lock.get("protocol_version") != "2.0" or lock.get("manifest_sha256") != manifest_hash:
        raise SystemExit("REFUSING: G6 lock does not bind protocol v2.0 to this manifest")
    frame = pd.read_parquet(args.episodes)
    route_sets = json.loads(args.route_sets.read_text())
    integrity_strata = execution_integrity_strata(
        args.execution_deviations, manifest_hash
    )
    report = analyze(
        frame, route_sets, args.posterior_draws, args.bootstrap_replicates,
        integrity_strata,
    )
    report["manifest_sha256"] = manifest_hash
    report["episodes_sha256"] = hashlib.sha256(args.episodes.read_bytes()).hexdigest()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    print(f"wrote {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

import importlib.util
import pathlib

import pandas as pd
import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]


def load(name, filename):
    spec = importlib.util.spec_from_file_location(name, ROOT / "analysis" / filename)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


estimate = load("power_parameters", "10_estimate_power_parameters.py")
simulate = load("simulate_power", "11_simulate_power.py")


def frame(map_id="dev_00", collisions=(False, True)):
    rows = []
    for index, collision in enumerate(collisions):
        rows.append({
            "map_id": map_id,
            "route_id": f"{map_id}_r{index}",
            "system_id": "S1",
            "severity": (index % 3) + 1,
            "shift_family": "novelty",
            "collision": collision,
            "terminal_state": "collision" if collision else "success",
        })
    return pd.DataFrame(rows)


def test_power_parameters_hard_refuse_protected_maps(tmp_path):
    source = tmp_path / "episodes.parquet"
    frame("test_00").to_parquet(source)
    with pytest.raises(ValueError, match="protected test"):
        estimate.estimate(pd.read_parquet(source), source)


def test_no_collision_variation_is_not_estimable(tmp_path):
    source = tmp_path / "episodes.parquet"
    frame(collisions=(False, False)).to_parquet(source)
    report = estimate.estimate(pd.read_parquet(source), source)
    assert report["status"] == "not_estimable"
    assert report["reason"] == "collision outcome has no variation"


def synthetic_params():
    return {
        "status": "estimable",
        "condition_fixed_logits": [-1.5] * 18,
        "random_intercept_sd": {"map": 0.2, "route": 0.4},
        "minimum_practical_absolute_reduction": 0.05,
        "fitted_marginal_collision_probability": 0.19,
        "target_marginal_collision_probability": 0.14,
    }


def test_simulation_is_deterministic_and_finite():
    first = simulate.simulate(synthetic_params(), replicates=200, mc_seed=19)
    second = simulate.simulate(synthetic_params(), replicates=200, mc_seed=19)
    assert first == second
    assert first["selected_seeds"] in range(1, 6)
    assert [item["seeds"] for item in first["power_by_seeds"]] == [1, 2, 3, 4, 5]


def test_not_estimable_parameters_force_finite_cap():
    report = simulate.simulate({"status": "not_estimable", "reason": "no events"})
    assert report["selected_seeds"] == 5
    assert report["power_by_seeds"] == []

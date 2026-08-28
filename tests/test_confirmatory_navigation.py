"""Synthetic invariants for the frozen H2-H4 navigation analysis."""
from __future__ import annotations

import importlib.util
import pathlib

import numpy as np
import pandas as pd
import patsy


ROOT = pathlib.Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "confirmatory_navigation", ROOT / "analysis" / "15_confirmatory_navigation.py"
)
nav = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(nav)


def test_standardization_design_contains_all_frozen_conditions_and_systems():
    reference = patsy.dmatrix(
        nav.FORMULA.split("~", 1)[1], nav.condition_frame("S1"),
        return_type="dataframe",
    )
    for system in nav.SYSTEM_LEVELS:
        design = nav.design_for(system, list(reference.columns))
        assert design.shape == (18, len(reference.columns))
        assert np.isfinite(design).all()


def test_logistic_normal_marginal_is_half_at_zero_logit():
    design = np.ones((18, 1))
    beta = np.zeros((4, 1))
    probability = nav.marginal_draws(design, beta, np.asarray([0., .5, 1., 2.]))
    assert np.allclose(probability, .5)


def test_h3_hierarchical_bootstrap_is_deterministic():
    rows = []
    for map_id in ("test_00", "test_01"):
        for route in (0, 1):
            for seed in (0, 1):
                for system, spl in (("S0", .8), ("S3", .8)):
                    rows.append({
                        "map_id": map_id, "route_id": f"{map_id}_r{route}",
                        "seed": seed, "system_id": system, "severity": 0,
                        "spl": spl,
                    })
    frame = pd.DataFrame(rows)
    first = nav.h3_spl(frame, replicates=25)
    second = nav.h3_spl(frame, replicates=25)
    assert first == second
    assert first["median_s3_s0_spl_ratio"] == 1.0
    assert first["success"] is True
    assert first["directional_tail_probability"] == 1 / 26


def test_benjamini_hochberg_adjustment_is_monotone_in_rank_order():
    adjusted = nav.benjamini_hochberg_adjusted([.01, .04, .03])
    assert np.allclose(adjusted, [.03, .04, .04])


def test_benjamini_hochberg_rejects_invalid_probabilities():
    import pytest

    with pytest.raises(ValueError):
        nav.benjamini_hochberg_adjusted([-.1, .2])


def test_variational_fit_initialization_is_seeded_and_restores_rng_state():
    class FakeModel:
        def fit_vb(self):
            return np.random.random(4)

    np.random.seed(123)
    state = np.random.get_state()
    first = nav.deterministic_fit_vb(FakeModel())
    after = np.random.random()
    np.random.set_state(state)
    expected_after = np.random.random()
    second = nav.deterministic_fit_vb(FakeModel())
    assert np.array_equal(first, second)
    assert after == expected_after

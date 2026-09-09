import importlib.util
import json
from pathlib import Path
import sys

import numpy as np
import pandas as pd

from rcn.supplementary import corrected_reporting, finite_json, predictive_checks

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src/semantic_perception'))
sys.path.insert(0, str(ROOT / 'src/experiment_controller'))
from semantic_perception.projection import inference_settings, pixel_risk
from experiment_controller.run_episode import load_system_config, write_episode_params


def test_correction_withdraws_fdr_and_marks_nonfinite_gee_without_changing_estimates():
    source = json.loads((ROOT / 'results/derived/confirmatory/confirmatory_navigation.json').read_text())
    corrected = corrected_reporting(source)
    for name, entry in corrected['analysis_sets'].items():
        assert entry['h3']['bootstrap_95_interval'] == source['analysis_sets'][name]['h3']['bootstrap_95_interval']
        assert 'bh_adjusted_p' not in entry['h3']
        assert entry['secondary_multiplicity']['status'] == 'withdrawn'
        assert entry['model']['gee_sensitivity']['status'] == 'non_estimable'
    json.dumps(corrected, allow_nan=False)
    assert source['analysis_sets']['balanced_replacement']['secondary_multiplicity']['method'] == 'Benjamini-Hochberg'


def test_zero_penalty_arm_changes_only_penalty_and_metadata():
    a, b = [load_system_config(ROOT / f'configs/followup/{name}.yaml')
            for name in ['s3_u0', 's3_u025']]
    assert inference_settings(a) == (5, 1.6011450212498115, 0.)
    assert inference_settings(b) == (5, 1.6011450212498115, .25)
    for spec in (a, b):
        spec.pop('description')
        spec.pop('followup_arm')
        spec['risk'].pop('lambda_u')
    assert a == b


def test_zero_penalty_does_not_change_nav2_parameters(tmp_path):
    a, b = [load_system_config(ROOT / f'configs/followup/{name}.yaml')
            for name in ['s3_u0', 's3_u025']]
    paths = [write_episode_params(ROOT / 'configs/nav2/nav2_common.yaml', tmp_path / f'{i}.yaml',
                                  0, 0, 0, spec) for i, spec in enumerate([a, b])]
    assert paths[0].read_bytes() == paths[1].read_bytes()


def test_penalty_changes_risk_but_can_be_masked_by_geometry():
    probs = np.array([[[.8, .2]]], dtype=np.float32)
    weights = np.array([0, 1])
    mi = np.array([[.008]])
    a = pixel_risk(probs, weights, mi, 0, .008)
    b = pixel_risk(probs, weights, mi, .25, .008)
    assert np.isclose(b.item()-a.item(), .25)
    assert np.maximum(254, np.rint(a*252)) == np.maximum(254, np.rint(b*252))


def test_predictive_checks_use_shared_draws_and_observed_denominators():
    from scipy.sparse import csr_matrix
    from types import SimpleNamespace
    data = pd.DataFrame({'system_id': ['S3']*4, 'map_id': ['m']*4,
                         'route_id': ['r']*4, 'shift_family': ['novelty']*4,
                         'severity': [1]*4, 'collision': [1]*4})
    model = SimpleNamespace(exog=np.ones((4, 1)), exog_vc=csr_matrix((4, 1)))
    payload = (data, model, np.full((20, 1), 100.), np.zeros((20, 1)))
    result = predictive_checks(payload, 20)
    for group in result['groups']:
        assert group['episodes'] == 4
        assert group['replicated_count_95_interval'] == [4., 4., 4.]


def test_actual_power_rule_can_fail_despite_interval_excluding_zero():
    spec = importlib.util.spec_from_file_location('power_actual', ROOT / 'analysis/19_actual_rule_power.py')
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    result = mod.summarize([{'status': 'fit', 'h2_original_rule_pass': False}, {'status': 'failed'}])
    assert result['passes'] == 0 and result['fit_failures'] == 1
    assert result['pass_probability_failures_count_as_nonpass'] == 0
    assert finite_json({'x': np.nan}) == {'x': None}


def test_actual_rule_fit_reproduces_frozen_posterior_contrasts():
    # A data-backed integration check: the supplementary implementation must not
    # silently change the estimator used in its "actual-rule" simulations.
    from rcn.supplementary import fit_model
    frame = pd.read_parquet(ROOT / 'results/derived/confirmatory/episodes.parquet')
    original = json.loads((ROOT / 'results/derived/confirmatory/confirmatory_navigation.json').read_text())
    fit, _ = fit_model(frame)
    frozen = original['analysis_sets']['balanced_replacement']['model']
    np.testing.assert_allclose(fit['h2_interval'], frozen['h2']['risk_difference_interval'], atol=1e-10)
    np.testing.assert_allclose(fit['h4_interval'], frozen['h4']['slope_interval'], atol=1e-10)


def test_audit_rejects_lowered_or_reserved_cost_changes_and_samples_path():
    from types import SimpleNamespace as N
    import pytest
    spec = importlib.util.spec_from_file_location('mechanism', ROOT / 'analysis/20_mechanism_bags.py')
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    meta = N(size_x=4, size_y=1, resolution=1., origin=N(position=N(x=0., y=0.)))
    before = N(metadata=meta, header=N(frame_id='map'), data=[0, 10, 254, 255])
    after = N(metadata=meta, header=N(frame_id='map'), data=[20, 30, 254, 255])
    assert mod.fusion_delta(before, after).tolist() == [20,20,0,0]
    after.data[2] = 252
    with pytest.raises(ValueError, match='Fusion lowered'):
        mod.fusion_delta(before, after)
    plan = N(header=N(frame_id='map'), poses=[N(pose=N(position=N(x=x,y=.5))) for x in [.5, 3.5]])
    assert mod.path_indices(plan, before).tolist() == [0,1,2,3]
    plan.header.frame_id = 'odom'
    assert len(mod.path_indices(plan,before)) == 0

import numpy as np
import pytest
from rcn.followup_perception import generic_uncertainty
from rcn.followup_statistics import paired_map_interval


def test_generic_preserves_mean_normalized_budget_and_removes_spatial_pattern():
    uncertainty=np.array([[0.,.001],[.007,.02]],dtype=np.float32);scale=.008
    generic=generic_uncertainty(uncertainty,scale)
    assert np.ptp(generic)==0
    assert np.mean(np.clip(generic/scale,0,1))==pytest.approx(np.mean(np.clip(uncertainty/scale,0,1)))


def test_map_interval_matches_hand_calculation_and_rejects_degenerate_data():
    from scipy.stats import t
    values=np.array([-.1,0,-.2,-.1]);result=paired_map_interval(values)
    expected=np.std(values,ddof=1)/2
    assert result['standard_error']==pytest.approx(expected)
    assert result['interval'][0]==pytest.approx(-.1-t.ppf(.975,3)*expected)
    assert not paired_map_interval([0,0,0])['threshold_pass']
    assert paired_map_interval([-.1,-.1,-.1])['status']=='nonestimable_zero_variance'


def test_hazard_has_collision_and_feasible_route(tmp_path):
    from pathlib import Path
    import yaml
    import xml.etree.ElementTree as ET
    from rcn.shifts import prepare_shifted_world
    from rcn.followup_scenarios import add_hazard
    root=Path(__file__).resolve().parents[1]
    route=yaml.safe_load((root/'configs/routes/dev_60000.yaml').read_text())['routes'][1]
    world,realised=prepare_shifted_world(root,'dev_60000',route,'clean',0,1400,tmp_path/'world.sdf')
    world,realised=add_hazard(root,'dev_60000',route,1400,world,realised)
    hazard=ET.parse(world).getroot().find("world/model[@name='followup_hazard']")
    assert hazard.find('link/collision') is not None
    assert 'safe_detour_m' in realised['followup_scenario_json']

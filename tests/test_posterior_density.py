"""Check NumPyro's implemented joint density against the frozen model."""
import importlib.util
from pathlib import Path
import numpy as np
import pytest
pytest.importorskip('numpyro')
from numpyro.infer.util import log_density
from scipy.special import gammaln
from rcn.supplementary import load_analysis


def test_noncentered_aggregated_joint_matches_frozen_bernoulli():
    validation=load_analysis('22_posterior_validation.py')
    power=load_analysis('19_actual_rule_power.py')
    import json
    params=json.loads((validation.ROOT/'results/derived/pilot_v1_25/power_parameters.json').read_text())
    model,args=validation.prepare(power.simulate_frame(params,.05,0))
    rng=np.random.default_rng(10)
    x,z,ident,n,y=args
    for _ in range(3):
        beta=rng.normal(0,.2,model.k_fep); logs=rng.normal(0,.2,2); raw=rng.normal(0,.2,model.k_vc)
        vc=raw*np.exp(logs[ident])
        actual,_=log_density(validation.posterior,(*args,2.),{},dict(beta=beta,log_sd=logs,raw=raw))
        normal_constants=-.5*(model.k_fep+2+model.k_vc)*np.log(2*np.pi)-model.k_fep*np.log(2)
        binomial_constants=np.sum(gammaln(n+1)-gammaln(y+1)-gammaln(n-y+1))
        expected=model.logposterior(np.r_[beta,logs,vc])+logs[ident].sum()+normal_constants+binomial_constants
        np.testing.assert_allclose(actual,expected,rtol=0,atol=1e-8)


@pytest.mark.parametrize('status,attempts,continues', [('diagnostics_failed',1,True),('diagnostics_failed',2,False),('fit',1,False)])
def test_resume_does_not_treat_a_partial_failure_as_complete(monkeypatch,tmp_path,status,attempts,continues):
    import json
    validation=load_analysis('22_posterior_validation.py')
    monkeypatch.setattr(validation,'OUT',tmp_path)
    retained={'status':status,'attempts':[{} for _ in range(attempts)]}
    (tmp_path/'resume.json').write_text(json.dumps(retained))
    def needs_continuation(frame):raise RuntimeError('continuation required')
    monkeypatch.setattr(validation,'prepare',needs_continuation)
    if continues:
        with pytest.raises(RuntimeError,match='continuation required'):
            validation.run_fit(None,'resume')
    else:
        assert validation.run_fit(None,'resume')==retained

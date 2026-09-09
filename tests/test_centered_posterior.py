"""The geometry repair must leave the target density and its gradient unchanged."""
import json
import numpy as np
import pytest
pytest.importorskip('numpyro')
from rcn.supplementary import load_analysis


def test_centered_density_and_gradient_match_frozen_target():
    c=load_analysis('27_centered_posterior.py')
    import jax
    import jax.numpy as jnp
    from numpyro.infer.util import log_density
    power=load_analysis('19_actual_rule_power.py')
    params=json.loads((c.ROOT/'results/derived/pilot_v1_25/power_parameters.json').read_text())
    model,args=c.v.prepare(power.simulate_frame(params,.05,2))
    k=model.k_fep;q=model.k_vc
    rng=np.random.default_rng(912)
    for fe in [1.,2.,4.]:
        model.fe_p=fe
        def target(theta):
            value,_=log_density(c.centered,(*[jnp.asarray(a) for a in args],fe),{},dict(beta=theta[:k],log_sd=theta[k:k+2],vc=theta[k+2:]))
            return value
        for _ in range(3):
            theta=rng.normal(0,.3,k+2+q)
            constants=-.5*(k+2+q)*np.log(2*np.pi)-k*np.log(fe)
            np.testing.assert_allclose(target(theta),model.logposterior(theta)+constants,atol=1e-8,rtol=0)
            np.testing.assert_allclose(jax.grad(target)(jnp.array(theta)),model.logposterior_grad(theta),atol=1e-8,rtol=0)


def test_mixed_density_and_gradient_match_original_after_jacobian():
    c=load_analysis('27_centered_posterior.py')
    import jax
    import jax.numpy as jnp
    from numpyro.infer.util import log_density
    power=load_analysis('19_actual_rule_power.py')
    params=json.loads((c.ROOT/'results/derived/pilot_v1_25/power_parameters.json').read_text())
    model,args=c.v.prepare(power.simulate_frame(params,.05,2))
    k=model.k_fep;ident=jnp.array(model.ident);rng=np.random.default_rng(99)
    for fe in [1.,2.,4.]:
        theta=jnp.array(rng.normal(0,.3,k+2+model.k_vc))
        def centered_target(t):
            vc=t[k+2:]*jnp.where(ident==0,jnp.exp(t[k:k+2][ident]),1.)
            value,_=log_density(c.centered,(*[jnp.array(a) for a in args],fe),{},dict(beta=t[:k],log_sd=t[k:k+2],vc=vc))
            return value+jnp.sum(jnp.where(ident==0,t[k:k+2][ident],0.))
        def mixed_target(t):
            value,_=log_density(c.mixed,(*[jnp.array(a) for a in args],fe),{},dict(beta=t[:k],log_sd=t[k:k+2],latent=t[k+2:]))
            return value
        np.testing.assert_allclose(mixed_target(theta),centered_target(theta),atol=1e-8,rtol=0)
        np.testing.assert_allclose(jax.grad(mixed_target)(theta),jax.grad(centered_target)(theta),atol=1e-8,rtol=0)

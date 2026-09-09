import numpy as np
from scipy.stats import multivariate_normal
from rcn.polya_gamma import collapsed_log_sd_density,gaussian_system


def test_collapsed_density_matches_integrated_gaussian():
    rng=np.random.default_rng(34);w=rng.normal(size=(7,5));omega=rng.uniform(.1,2,7);kappa=rng.normal(size=7);ident=np.array([0,1,1]);k=2;fe=2.
    gram=w.T@(omega[:,None]*w);b=w.T@kappa
    def direct(logs):
        variances=np.r_[np.full(k,fe**2),np.exp(2*logs[ident])]
        covariance=np.diag(1/omega)+(w*variances)@w.T
        return multivariate_normal.logpdf(kappa/omega,cov=covariance)-.5*logs@logs
    origin=np.zeros(2)
    for logs in [np.array([-.5,1.]),np.array([1.2,-.7])]:
        np.testing.assert_allclose(collapsed_log_sd_density(logs,gram,b,ident,k,fe)-collapsed_log_sd_density(origin,gram,b,ident,k,fe),direct(logs)-direct(origin),atol=1e-10)


def test_gaussian_block_solves_full_correlated_precision():
    rng=np.random.default_rng(9);w=rng.normal(size=(10,5));gram=w.T@w;b=rng.normal(size=5);logs=np.array([.5,-.2]);ident=np.array([0,1,1]);k=2
    factor,mean=gaussian_system(gram,b,logs,ident,k,2.)
    precision=gram+np.diag(np.r_[np.full(2,.25),np.exp(-2*logs[ident])])
    np.testing.assert_allclose(precision@mean,b,atol=1e-10)


def test_atomic_checkpoint_resume_matches_uninterrupted_chain(tmp_path):
    from rcn.supplementary import load_analysis
    sampler=load_analysis('29_polya_gamma_validation.py');sampler.OUT=tmp_path
    rng=np.random.default_rng(819);w=rng.normal(size=(9,5));n=np.full(9,3);y=rng.integers(0,4,9);ident=np.array([0,1,1]);args=(w,n,y,ident,2)
    sampler.chain(('whole',0,args,2.,2,12))
    sampler.chain(('split',0,args,2.,2,4))
    # The independent JSON sidecar is not authoritative: the atomic NPZ carries RNG state.
    (tmp_path/'split_chain0_state.json').write_text('{}')
    sampler.chain(('split',0,args,2.,2,12))
    whole=np.load(tmp_path/'whole_chain0.npz');split=np.load(tmp_path/'split_chain0.npz')
    np.testing.assert_array_equal(whole['samples'],split['samples'])
    np.testing.assert_array_equal(whole['log_samples'],split['log_samples'])

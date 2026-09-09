#!/usr/bin/env python3
"""Separately labeled full-posterior validation of the frozen collision model."""
import os
os.environ.setdefault('JAX_ENABLE_X64', 'true')
os.environ.setdefault('OMP_NUM_THREADS', '1')
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import json
import numpy as np
import pandas as pd
import jax
jax.config.update("jax_enable_x64", True)
import jax.numpy as jnp
import numpyro
CHAIN_METHOD=os.environ.get('RCN_NUTS_CHAIN_METHOD','parallel')
if CHAIN_METHOD=='parallel':numpyro.set_host_device_count(4)
import numpyro.distributions as dist
from numpyro.infer import MCMC, NUTS
from arviz_stats.base import array_stats
from statsmodels.genmod.bayes_mixed_glm import BinomialBayesMixedGLM
from rcn.supplementary import nav, write_json, digest, load_analysis
OUT = ROOT / 'results/derived/validation_2026_09_08'


def prepare(frame):
    data = nav.categorical(frame[frame.severity.astype(int) > 0]).reset_index(drop=True)
    model = BinomialBayesMixedGLM.from_formula(nav.FORMULA, nav.RANDOM_FORMULAS, data, fe_p=2, vcp_p=1)
    groups = data.groupby(['system_id','map_id','route_id','shift_family','severity'], observed=True, sort=True)
    indices = np.array([g.index[0] for _,g in groups])
    return model, (model.exog[indices], model.exog_vc[indices].toarray(), model.ident,
                   groups.size().to_numpy(), groups.collision.sum().to_numpy())


def posterior(x, z, ident, n, y, fe):
    beta = numpyro.sample('beta', dist.Normal(0,fe).expand([x.shape[1]]).to_event(1))
    log_sd = numpyro.sample('log_sd', dist.Normal(0,1).expand([2]).to_event(1))
    raw = numpyro.sample('raw', dist.Normal(0,1).expand([z.shape[1]]).to_event(1))
    eta = x @ beta + z @ (raw * jnp.exp(log_sd[ident]))
    numpyro.sample('observed', dist.Binomial(total_count=n, logits=eta), obs=y)


def validate_density(model, args):
    x,z,ident,n,y = args
    rng = np.random.default_rng(27)
    errors=[]
    for _ in range(5):
        beta=rng.normal(0,.2,model.k_fep); logs=rng.normal(0,.2,2); vc=rng.normal(0,.2,model.k_vc)
        eta=x@beta+z@vc
        # Statsmodels omits normalizing constants, including the fixed prior scale.
        manual=np.sum(y*eta-n*np.logaddexp(0,eta))-.5*np.sum((beta/2)**2)-.5*np.sum(logs**2)
        manual += np.sum(-.5*(vc/np.exp(logs[ident]))**2-logs[ident])
        errors.append(abs(manual-model.logposterior(np.r_[beta,logs,vc])))
    if max(errors)>1e-8: raise ValueError(errors)
    return max(errors)


def contrasts(samples, columns, nodes):
    shape=samples['beta'].shape[:2]
    beta=samples['beta'].reshape(-1,len(columns)); sd=np.sqrt(np.exp(2*samples['log_sd'].reshape(-1,2)).sum(1))
    probs={}
    for s in ['S1','S2','S3']:
        design=nav.design_for(s,columns)
        probs[s]=np.concatenate([nav.marginal_draws(design,beta[i:i+250],sd[i:i+250],nodes) for i in range(0,len(beta),250)])
    h2=(probs['S3']-probs['S1']).mean(1).reshape(shape)
    d=(probs['S3']-probs['S2']).reshape(-1,3,6).mean(2)
    return h2, ((d[:,2]-d[:,0])/2).reshape(shape)


def diagnostics(samples):
    values=np.concatenate([v.reshape(v.shape[0],v.shape[1],-1) for v in samples.values()],axis=2).transpose(2,0,1)
    return dict(max_rank_rhat=float(np.max(array_stats.rhat(values))),
                min_bulk_ess=float(np.min(array_stats.ess(values,method='bulk'))),
                min_tail_ess=float(np.min(array_stats.ess(values,method='tail',prob=(.05,.95)))))


def run_fit(frame,label,fe=2.,schedule=None):
    path=OUT/(label+'.json')
    if path.exists():
        retained=json.loads(path.read_text())
        if retained['status']=='fit' or len(retained['attempts'])>=len(schedule or [0,1]):
            return retained
    model,args=prepare(frame)
    report={'label':label,'chain_method':CHAIN_METHOD,'fixed_prior_sd':fe,'density_max_abs_error':validate_density(model,args),'attempts':[]}
    for attempt,(warmup,draws,accept) in enumerate(schedule or [(1500,2000,.95),(3000,4000,.99)]):
        trace_path=OUT/f'{label}_attempt{attempt}.npz'
        if trace_path.exists():
            trace=np.load(trace_path)
            samples={k:trace[k] for k in ['beta','log_sd','raw']}
            extra={k:trace[k] for k in ['diverging','num_steps','energy']}
        else:
            mcmc=MCMC(NUTS(posterior,target_accept_prob=accept,max_tree_depth=12),num_warmup=warmup,num_samples=draws,num_chains=4,chain_method=CHAIN_METHOD,progress_bar=False)
            mcmc.run(jax.random.PRNGKey(20260908+attempt),*[jnp.asarray(a) for a in args],fe,extra_fields=('diverging','num_steps','energy'))
            samples={k:np.asarray(v) for k,v in mcmc.get_samples(group_by_chain=True).items()}
            extra={k:np.asarray(v) for k,v in mcmc.get_extra_fields(group_by_chain=True).items()}
            np.savez_compressed(trace_path,**samples,**extra)
        h2,h4=contrasts(samples,list(model.exog_names),160)
        diag=diagnostics(dict(samples,h2=h2,h4=h4))
        diag.update(divergences=int(extra['diverging'].sum()),tree_depth_hits=int((extra['num_steps']>=4095).sum()),warmup=warmup,draws_per_chain=draws)
        diag['accepted']=bool(diag['max_rank_rhat']<1.01 and min(diag['min_bulk_ess'],diag['min_tail_ess'])>=400 and diag['divergences']==0 and diag['tree_depth_hits']==0)
        report['attempts'].append(diag)
        report.update(status='fit' if diag['accepted'] else 'diagnostics_failed',h2_interval=nav.interval(h2),h4_interval=nav.interval(h4),h2_mean_mcse=float(array_stats.mcse(h2)),h2_original_rule_pass=bool(np.quantile(h2,.975)<0 and np.median(h2)<=-.05))
        report['quadrature']={}
        for nodes in [20,80]:
            other,_=contrasts(samples,list(model.exog_names),nodes)
            report['quadrature'][str(nodes)]={'h2_interval':nav.interval(other),'max_abs_draw_difference_from_160':float(np.max(abs(other-h2))),'median_abs_draw_difference_from_160':float(np.median(abs(other-h2)))}
        ci20=report['quadrature']['20']['h2_interval']
        report['h2_threshold_rule_pass_160_nodes']=report['h2_original_rule_pass']
        report['h2_threshold_rule_pass_20_nodes']=bool(ci20[2]<0 and ci20[1]<=-.05)
        report['h2_original_rule_pass']=report['status']=='fit' and report['h2_threshold_rule_pass_20_nodes']
        write_json(path,report)
        print(label,diag,report['h2_interval'],flush=True)
        if diag['accepted']: break
    return report


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    original=ROOT/'results/derived/confirmatory/episodes.parquet'
    report={'status':'post_hoc_validation','original_data_sha256':digest(original),'fits':{}}
    frame=pd.read_parquet(original)
    for fe in [2.,1.,4.]:
        label=f'original_fe{int(fe)}'; report['fits'][label]=run_fit(frame,label,fe)
        write_json(OUT/'posterior_validation.json',report)
    power=load_analysis('19_actual_rule_power.py')
    params=json.loads((ROOT/'results/derived/pilot_v1_25/power_parameters.json').read_text())
    old=json.loads((ROOT/'results/derived/supplementary_2026_09_08/actual_rule_power.json').read_text())
    paired=[]
    for i in range(10):
        result=run_fit(power.simulate_frame(params,.05,i),f'simulation_{i:02d}')
        paired.append({'replicate':i,'nuts':result,'vb':old['effects']['0.05']['attempts'][i]})
        report['paired_simulations']=paired
        report['simulation_summary']={method:power.summarize([p[method] for p in paired],.05) for method in ['nuts','vb']}
        write_json(OUT/'posterior_validation.json',report)
    from importlib.metadata import version
    import platform
    write_json(OUT/'environment.json',{'python':platform.python_version(),'packages':{name:version(name) for name in ['numpyro','jax','jaxlib','numpy','pandas','scipy','statsmodels','arviz-stats']},'jax_x64':bool(jax.config.jax_enable_x64),'chain_method_for_resumed_runs':CHAIN_METHOD})

if __name__=='__main__': main()

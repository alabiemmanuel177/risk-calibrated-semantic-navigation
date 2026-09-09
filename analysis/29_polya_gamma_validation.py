#!/usr/bin/env python3
"""Independent full-posterior sampler with persistent chain checkpoints."""
import os
os.environ.setdefault('OPENBLAS_NUM_THREADS','1')
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import argparse
import json
import multiprocessing
from concurrent.futures import ProcessPoolExecutor
import numpy as np
import pandas as pd
from statsmodels.genmod.bayes_mixed_glm import BinomialBayesMixedGLM
from rcn.supplementary import nav,load_analysis,write_json,digest
from rcn.polya_gamma import step
OUT=ROOT/'results/derived/limitations_resolution_2026_09_08/polya_gamma'


def prepare(frame):
    data=nav.categorical(frame[frame.severity.astype(int)>0]).reset_index(drop=True)
    model=BinomialBayesMixedGLM.from_formula(nav.FORMULA,nav.RANDOM_FORMULAS,data,fe_p=2,vcp_p=1)
    groups=data.groupby(['system_id','map_id','route_id','shift_family','severity'],observed=True,sort=True)
    indices=np.array([g.index[0] for _,g in groups])
    w=np.c_[model.exog[indices],model.exog_vc[indices].toarray()]
    return model,(w,groups.size().to_numpy(),groups.collision.sum().to_numpy(),model.ident,model.k_fep)


def chain(job):
    label,chain_id,args,fe,warmup,draws=job
    w,n,y,ident,k=args;path=OUT/f'{label}_chain{chain_id}.npz';state=OUT/f'{label}_chain{chain_id}_state.json'
    rng=np.random.default_rng(np.random.SeedSequence([20260910,chain_id]))
    theta=rng.normal(0,.1,w.shape[1]);logs=rng.normal(0,.2,2);start=0;samples=[];log_samples=[]
    if path.exists():
        previous=np.load(path);meta=json.loads(str(previous['metadata'])) if 'metadata' in previous else json.loads(state.read_text())
        if len(previous['samples']) != max(0, meta['iterations'] - warmup):raise ValueError('Checkpoint iteration/trace mismatch')
        if meta['warmup']!=warmup or meta['fixed_prior_sd']!=fe:raise ValueError('Checkpoint mismatch')
        theta=previous['theta'];logs=previous['logs'];samples=list(previous['samples']);log_samples=list(previous['log_samples']);start=meta['iterations'];rng.bit_generator.state=meta['rng']
    for i in range(start,warmup+draws):
        theta,logs=step(w,n,y,ident,k,fe,theta,logs,rng)
        if i>=warmup:samples.append(theta.copy());log_samples.append(logs.copy())
        if (i+1)%2000==0 or i+1==warmup+draws:
            # Chain data replaces its own checkpoint atomically; summary is written last.
            meta={'iterations':i+1,'warmup':warmup,'fixed_prior_sd':fe,'rng':rng.bit_generator.state}
            tmp=path.with_suffix('.tmp.npz');np.savez_compressed(tmp,theta=theta,logs=logs,samples=np.asarray(samples),log_samples=np.asarray(log_samples),metadata=json.dumps(meta));tmp.replace(path)
            write_json(state,meta)
            print(label,'chain',chain_id,'iterations',i+1,flush=True)
    return str(path)


def diagnostics(samples):
    from arviz_stats.base import array_stats as a
    array=np.concatenate([s.reshape(s.shape[0],s.shape[1],-1) for s in samples.values()],axis=2).transpose(2,0,1)
    return {'max_rank_rhat':float(np.max(a.rhat(array))),'min_bulk_ess':float(np.min(a.ess(array,method='bulk'))),'min_tail_ess':float(np.min(a.ess(array,method='tail',prob=(.05,.95))))}


def run(frame,label,fe,draws):
    model,args=prepare(frame);k=model.k_fep
    prior_report=OUT/(label+'.json')
    if prior_report.exists():
        old=json.loads(prior_report.read_text());archive=OUT/f"{label}_draws{old['draws_per_chain']}";archive.mkdir(exist_ok=True)
        for source in [prior_report,*[OUT/f'{label}_chain{i}.npz' for i in range(4)]]:
            target=archive/source.name
            if not target.exists():os.link(source,target)
    with ProcessPoolExecutor(4,mp_context=multiprocessing.get_context('spawn')) as pool:
        paths=list(pool.map(chain,[(label,i,args,fe,2000,draws) for i in range(4)]))
    theta=np.stack([np.load(p)['samples'] for p in paths]);logs=np.stack([np.load(p)['log_samples'] for p in paths])
    beta=theta[:,:,:k];sd=np.sqrt(np.exp(2*logs.reshape(-1,2)).sum(1));b=beta.reshape(-1,k)
    probs={s:np.concatenate([nav.marginal_draws(nav.design_for(s,list(model.exog_names)),b[i:i+100],sd[i:i+100],160) for i in range(0,len(b),100)]) for s in ['S1','S2','S3']}
    h2=(probs['S3']-probs['S1']).mean(1).reshape(4,-1)
    d=(probs['S3']-probs['S2']).reshape(-1,3,6).mean(2);h4=((d[:,2]-d[:,0])/2).reshape(4,-1)
    np.savez_compressed(OUT/(label+'_estimands.npz'),h2=h2,h4=h4)
    diag=diagnostics({'theta':theta,'logs':logs,'h2':h2,'h4':h4})
    accepted=diag['max_rank_rhat']<1.01 and min(diag['min_bulk_ess'],diag['min_tail_ess'])>=400
    report={'label':label,'method':'collapsed Polya-Gamma Gibbs with log-SD slice updates','fixed_prior_sd':fe,'warmup_per_chain':2000,'draws_per_chain':draws,'status':'fit' if accepted else 'diagnostics_failed','diagnostics':diag,'h2_interval':nav.interval(h2),'h4_interval':nav.interval(h4),'hamiltonian_divergences':'not_applicable','h2_threshold_pass':bool(accepted and np.quantile(h2,.975)<0 and np.median(h2)<=-.05)}
    report_path=OUT/(label+'.json');temporary=report_path.with_suffix('.tmp.json');write_json(temporary,report);temporary.replace(report_path);print(report,flush=True)
    return report


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--draws',type=int,default=8000);ap.add_argument('--all',action='store_true');ap.add_argument('--label');args=ap.parse_args();OUT.mkdir(parents=True,exist_ok=True)
    frame=pd.read_parquet(ROOT/'results/derived/confirmatory/episodes.parquet')
    jobs=[('original_fe4',frame,4.),('original_fe2',frame,2.)]
    if args.all:
        jobs.append(('original_fe1',frame,1.));power=load_analysis('19_actual_rule_power.py');params=json.loads((ROOT/'results/derived/pilot_v1_25/power_parameters.json').read_text())
        jobs.extend((f'simulation_{i:02d}',power.simulate_frame(params,.05,i),2.) for i in range(10))
    for label,data,fe in jobs:
        if args.label is None or label==args.label:
            existing=OUT/(label+'.json')
            if args.all and existing.exists() and json.loads(existing.read_text())['status']=='fit':continue
            run(data,label,fe,args.draws)
if __name__=='__main__':main()

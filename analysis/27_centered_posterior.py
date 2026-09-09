#!/usr/bin/env python3
"""Equivalent centered target, independent of all retained earlier posterior fits."""
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import argparse
import json
import numpy as np
import pandas as pd
from rcn.supplementary import load_analysis,write_json
v=load_analysis('22_posterior_validation.py')
import jax.numpy as jnp
import numpyro
import numpyro.distributions as dist
v.OUT=ROOT/'results/derived/limitations_resolution_2026_09_08/posterior'


def centered(x,z,ident,n,y,fe):
    beta=numpyro.sample('beta',dist.Normal(0,fe).expand([x.shape[1]]).to_event(1))
    logs=numpyro.sample('log_sd',dist.Normal(0,1).expand([2]).to_event(1))
    sd=jnp.exp(logs[ident])
    vc=numpyro.sample('vc',dist.Normal(jnp.zeros(z.shape[1]),sd).to_event(1))
    numpyro.deterministic('raw',vc/sd)
    eta=x@beta+z@vc
    numpyro.factor('likelihood',jnp.sum(y*eta-n*jnp.logaddexp(0.,eta)))

def mixed(x,z,ident,n,y,fe):
    beta=numpyro.sample('beta',dist.Normal(0,fe).expand([x.shape[1]]).to_event(1))
    logs=numpyro.sample('log_sd',dist.Normal(0,1).expand([2]).to_event(1))
    sd=jnp.exp(logs[ident])
    auxiliary_scale=jnp.where(ident==0,1.,sd)
    latent=numpyro.sample('latent',dist.Normal(jnp.zeros(z.shape[1]),auxiliary_scale).to_event(1))
    vc=latent*jnp.where(ident==0,sd,1.)
    numpyro.deterministic('raw',vc/sd)
    eta=x@beta+z@vc
    numpyro.factor('likelihood',jnp.sum(y*eta-n*jnp.logaddexp(0.,eta)))

v.posterior=centered


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--all',action='store_true');ap.add_argument('--parameterization',choices=['centered','mixed'],default='centered');args=ap.parse_args()
    if args.parameterization=='mixed':
        v.posterior=mixed
        v.OUT=v.OUT.parent/'posterior_mixed'
    v.OUT.mkdir(parents=True,exist_ok=True)
    frame=pd.read_parquet(ROOT/'results/derived/confirmatory/episodes.parquet')
    power=load_analysis('19_actual_rule_power.py')
    params=json.loads((ROOT/'results/derived/pilot_v1_25/power_parameters.json').read_text())
    jobs=[('original_fe4',frame,4.),('simulation_02',power.simulate_frame(params,.05,2),2.)]
    if args.all:
        jobs += [(f'original_fe{fe}',frame,float(fe)) for fe in [2,1]]
        jobs += [(f'simulation_{i:02d}',power.simulate_frame(params,.05,i),2.) for i in range(10) if i!=2]
    report={'status':'post_hoc_parameterization_validation','parameterization':args.parameterization,'likelihood':'smooth aggregated Bernoulli log likelihood','fits':{}}
    for label,data,fe in jobs:
        fit=v.run_fit(data,label,fe,schedule=[(1500,2000,.99),(3000,4000,.99)])
        report['fits'][label]=fit
        write_json(v.OUT/'centered_validation.json',report)
        if not args.all and fit['status']!='fit':
            print('Pilot fit failed; retain result and diagnose before batching',flush=True)
            break

if __name__=='__main__':main()

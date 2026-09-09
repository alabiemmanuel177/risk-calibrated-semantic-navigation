#!/usr/bin/env python3
"""Independent Monte Carlo validation for a prospective paired-map design."""
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import argparse
import itertools
import numpy as np
from scipy.special import expit,roots_hermitenorm
from scipy.optimize import brentq
from scipy.stats import t
from statsmodels.stats.proportion import proportion_confint
from rcn.supplementary import write_json
OUT=ROOT/'results/derived/limitations_resolution_2026_09_08/design'


def marginal(logits,shift,sd):
    points,weights=roots_hermitenorm(160)
    return float(np.mean(expit(np.asarray(logits)[:,None]+shift+sd*points)@(weights/np.sqrt(2*np.pi))))


def run_case(maps,profile,heterogeneity,coupling,reduction,reps):
    logits=np.array([-1.8,-1.,-.3]) if profile=='intermediate' else np.array([-8.,-8.,.3])
    map_sd,route_sd=(.35,.8) if heterogeneity=='moderate' else (1.,2.)
    sd=np.hypot(map_sd,route_sd);base=marginal(logits,0,sd)
    shift=0. if reduction==0 else brentq(lambda x:marginal(logits,x,sd)-(base-reduction),-30,0)
    rng=np.random.default_rng(np.random.SeedSequence([20260909,maps,profile=='concentrated',heterogeneity=='high',int(100*coupling)]))
    critical=t.ppf(.975,maps-1);covered=passed=rejected=zero_variance=0;estimates=[];widths=[]
    for start in range(0,reps,100):
        n=min(100,reps-start)
        map_effect=rng.normal(0,map_sd,(n,maps,1,1,1))
        route_effect=rng.normal(0,route_sd,(n,maps,3,1,1))
        eta=logits[None,None,None,:,None]+map_effect+route_effect
        shape=(n,maps,3,3,2)
        u=rng.random(shape);v=rng.random(shape)
        shared=rng.random(shape)<coupling
        control=u<expit(eta)
        treatment=np.where(shared,u,v)<expit(eta+shift)
        delta=(treatment.astype(float)-control).mean(axis=(2,3,4))
        estimate=delta.mean(1);se=delta.std(1,ddof=1)/np.sqrt(maps)
        lo,hi=estimate-critical*se,estimate+critical*se
        covered+=int(np.sum((lo<=-reduction)&(-reduction<=hi)))
        passed+=int(np.sum((hi<0)&(estimate<=-.05)))
        rejected+=int(np.sum(hi<0));zero_variance+=int(np.sum(se==0))
        estimates.extend(estimate.tolist());widths.extend((hi-lo).tolist())
    return dict(maps=maps,profile=profile,heterogeneity=heterogeneity,coupling=coupling,true_reduction=reduction,replicates=reps,
                baseline_marginal_risk=base,map_sd=map_sd,route_sd=route_sd,routes_per_map=3,conditions=3,seeds=2,
                bias=float(np.mean(estimates)+reduction),coverage=covered/reps,coverage_wilson95=list(proportion_confint(covered,reps,method='wilson')),
                pass_probability=passed/reps,pass_wilson95=list(proportion_confint(passed,reps,method='wilson')),
                upper_interval_below_zero_probability=rejected/reps,rejection_wilson95=list(proportion_confint(rejected,reps,method='wilson')),
                mean_interval_width=float(np.mean(widths)),zero_variance_replicates=zero_variance)


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--replicates',type=int,default=2000);args=ap.parse_args()
    OUT.mkdir(parents=True,exist_ok=True)
    path=OUT/'paired_map_design.json';report={'status':'prospective_design_simulation','seed':20260909,'cases':[]}
    for maps,profile,heterogeneity,coupling,reduction in itertools.product([12,24,48,96],['intermediate','concentrated'],['moderate','high'],[0.,.5],[0.,.025,.05,.075]):
        key=f'{maps}_{profile}_{heterogeneity}_{coupling}_{reduction}'
        saved=OUT/(key+'.json')
        result=__import__('json').loads(saved.read_text()) if saved.exists() else run_case(maps,profile,heterogeneity,coupling,reduction,args.replicates)
        if result['replicates']!=args.replicates:raise ValueError('Do not reuse a different simulation size')
        write_json(saved,result);report['cases'].append(result);write_json(path,report)
        print(key,'coverage',round(result['coverage'],3),'pass',round(result['pass_probability'],3),flush=True)
    # Selection uses intermediate-difficulty profiles only; concentrated cases remain stress checks.
    choices=[]
    for maps in [12,24,48,96]:
        cases=[c for c in report['cases'] if c['maps']==maps and c['profile']=='intermediate']
        coverage_ok=all(c['coverage_wilson95'][0]>=.93 for c in cases)
        null_ok=all(c['rejection_wilson95'][1]<=.035 for c in cases if c['true_reduction']==0)
        power_ok=all(c['pass_wilson95'][0]>=.8 for c in cases if c['true_reduction']==.075)
        choices.append(dict(maps=maps,coverage_ok=coverage_ok,null_ok=null_ok,power_at_7_5pp_ok=power_ok))
    report['design_screen']=choices
    report['smallest_passing_map_count']=next((c['maps'] for c in choices if all(c[k] for k in ['coverage_ok','null_ok','power_at_7_5pp_ok'])),None)
    report['interpretation']='Validation under specified generating distributions, not universal calibration or power for the original Bayesian H2. At the practical-effect boundary, an unbiased point-estimate threshold typically passes about half the time.'
    write_json(path,report)
if __name__=='__main__':main()

#!/usr/bin/env python3
"""High-order integration and VB comparison for the retained posterior traces."""
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import json
import numpy as np
import pandas as pd
from scipy.special import roots_hermitenorm, expit
from statsmodels.genmod.bayes_mixed_glm import BinomialBayesMixedGLM
from rcn.supplementary import nav, load_analysis, write_json, predictive_checks
OUT=ROOT/'results/derived/validation_2026_09_08'


def risks(beta,logs,columns,nodes):
    points,weights=roots_hermitenorm(nodes);weights/=np.sqrt(2*np.pi)
    sd=np.sqrt(np.exp(2*logs).sum(1))
    output={}
    for system in ['S1','S2','S3']:
        eta=beta@nav.design_for(system,columns).T
        output[system]=np.concatenate([np.sum(expit(eta[i:i+100,:,None]+sd[i:i+100,None,None]*points)*weights,axis=2) for i in range(0,len(beta),100)])
    h2=(output['S3']-output['S1']).mean(1)
    d=(output['S3']-output['S2']).reshape(-1,3,6).mean(2)
    return h2,(d[:,2]-d[:,0])/2


def model_for(frame):
    data=nav.categorical(frame[frame.severity.astype(int)>0]).reset_index(drop=True)
    return data,BinomialBayesMixedGLM.from_formula(nav.FORMULA,nav.RANDOM_FORMULAS,data,fe_p=2,vcp_p=1)


def main():
    path=OUT/'numerical_validation.json'
    report=json.loads(path.read_text()) if path.exists() else {'scope':'numerical integration sensitivity, post hoc','original':{},'paired_vb':[]}
    data,model=model_for(pd.read_parquet(ROOT/'results/derived/confirmatory/episodes.parquet'))
    for fe in [2,1,4]:
        path=OUT/f'original_fe{fe}.json'
        if not path.exists():continue
        info=json.loads(path.read_text())
        if info['status']!='fit':
            dense=OUT/f'original_fe{fe}_dense.json'
            if not dense.exists():continue
            info=json.loads(dense.read_text())
            if info['status']!='fit':continue
        if str(fe) in report['original'] and report['original'][str(fe)].get('label',f'original_fe{fe}')==info['label']:continue
        attempt=len(info['attempts'])-1
        trace=np.load(OUT/f"{info['label']}_attempt{attempt}.npz")
        beta=trace['beta'].reshape(-1,model.k_fep);logs=trace['log_sd'].reshape(-1,2)
        comparisons={};last=None
        for nodes in [160,640,1280]:
            h2,h4=risks(beta,logs,list(model.exog_names),nodes)
            comparisons[str(nodes)]={'h2_interval':nav.interval(h2),'h4_interval':nav.interval(h4)}
            if last is not None:comparisons[str(nodes)]['max_abs_h2_draw_difference_from_previous']=float(abs(h2-last).max())
            last=h2
        vc=trace['raw'].reshape(-1,model.k_vc)*np.exp(logs[:,model.ident])
        report['original'][str(fe)]={'label':info['label'],'integration':comparisons,'random_sd_intervals':{name:nav.interval(np.exp(logs[:,i])) for i,name in enumerate(model.vcp_names)},'predictive_checks':predictive_checks((data,model,beta,vc))}
        write_json(OUT/'numerical_validation.json',report)
    power=load_analysis('19_actual_rule_power.py')
    params=json.loads((ROOT/'results/derived/pilot_v1_25/power_parameters.json').read_text())
    logits=np.array(params['condition_fixed_logits']);sd=np.hypot(*params['random_intercept_sd'].values())
    shift=power.power.calibrate_log_odds_shift(logits,sd,.05)
    points,weights=roots_hermitenorm(1280);weights/=np.sqrt(2*np.pi)
    report['simulation_true_rd_high_order']=float(np.mean((expit(logits[:,None]+shift+sd*points)-expit(logits[:,None]+sd*points))@weights))
    for i in range(len(report['paired_vb']),10):
        _,m=model_for(power.simulate_frame(params,.05,i))
        np.random.seed(nav.RNG_SEED);fit=m.fit_vb()
        rng=np.random.default_rng(nav.RNG_SEED)
        beta=rng.normal(fit.fe_mean,fit.fe_sd,(10000,m.k_fep));logs=rng.normal(fit.vcp_mean,fit.vcp_sd,(10000,2))
        h2,_=risks(beta,logs,list(m.exog_names),160)
        ci=nav.interval(h2)
        report['paired_vb'].append({'replicate':i,'h2_interval_160_nodes':ci,'covers_nominal_truth':bool(ci[0]<=-.05<=ci[2])})
        write_json(OUT/'numerical_validation.json',report)
    report['simulation_random_sd']={}
    for i in range(10):
        path=OUT/f'simulation_{i:02d}.json'
        if not path.exists():continue
        info=json.loads(path.read_text())
        if info['status']!='fit':
            path=OUT/f'simulation_{i:02d}_dense.json'
            if not path.exists():continue
            info=json.loads(path.read_text())
            if info['status']!='fit':continue
        trace=np.load(OUT/f"{info['label']}_attempt{len(info['attempts'])-1}.npz")
        logs=trace['log_sd'].reshape(-1,2)
        report['simulation_random_sd'][str(i)]={name:nav.interval(np.exp(logs[:,j])) for j,name in enumerate(model.vcp_names)}
    report['generating_random_sd']=params['random_intercept_sd']
    write_json(OUT/'numerical_validation.json',report)
    print('Numerical checks complete',flush=True)
if __name__=='__main__':main()

#!/usr/bin/env python3
"""Summarize validated independent fits; retain conditional scope and all failures."""
import sys,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import numpy as np
import pandas as pd
from statsmodels.stats.proportion import proportion_confint
from rcn.supplementary import load_analysis,write_json,predictive_checks,nav
pg=load_analysis('29_polya_gamma_validation.py');numerical=load_analysis('24_numerical_validation.py')
OUT=pg.OUT

def main():
    output=OUT/'validation_summary.json'
    report=json.loads(output.read_text()) if output.exists() else {'original':{},'scope':'post-hoc estimation and ten-dataset computational calibration pilot'}
    frame=pd.read_parquet(ROOT/'results/derived/confirmatory/episodes.parquet');data,model=numerical.model_for(frame)
    for fe in [1,2,4]:
        label=f'original_fe{fe}';fit=json.loads((OUT/(label+'.json')).read_text())
        if str(fe) in report['original']:continue
        if fit['status']!='fit':continue
        chains=[np.load(OUT/f'{label}_chain{i}.npz') for i in range(4)]
        # Fixed evenly spaced selection across all chains for expensive diagnostics.
        theta=np.concatenate([c['samples'][np.linspace(0,len(c['samples'])-1,1000,dtype=int)] for c in chains]);logs=np.concatenate([c['log_samples'][np.linspace(0,len(c['samples'])-1,1000,dtype=int)] for c in chains]);beta=theta[:,:model.k_fep];vc=theta[:,model.k_fep:]
        integration={};previous=None
        for nodes in [160,640,1280]:
            h2,h4=numerical.risks(beta,logs,list(model.exog_names),nodes)
            integration[str(nodes)]={'h2_interval':nav.interval(h2),'h4_interval':nav.interval(h4)}
            if previous is not None:integration[str(nodes)]['max_abs_h2_change']=float(abs(h2-previous).max())
            previous=h2
        # Round-robin chains so the first 2,000 PPC draws include all chains.
        order=np.arange(4000).reshape(4,1000).T.ravel()
        report['original'][str(fe)]={'fit':fit,'diagnostic_draw_selection':'1,000 equally spaced draws per chain; full traces used for inference','quadrature':integration,'random_sd_intervals':{name:nav.interval(np.exp(logs[:,j])) for j,name in enumerate(model.vcp_names)},'predictive_checks':predictive_checks((data,model,beta[order],vc[order]))}
        write_json(output,report)
    simulations=[]
    for i in range(10):
        path=OUT/f'simulation_{i:02d}.json'
        if path.exists():simulations.append(json.loads(path.read_text()))
    passing=[s for s in simulations if s['status']=='fit'];covered=sum(s['h2_interval'][0]<=-.05<=s['h2_interval'][2] for s in passing)
    report['simulation']={'planned':10,'completed':len(simulations),'usable':len(passing),'results':simulations,'coverage_among_usable':covered/len(passing) if passing else None,'coverage_wilson95':list(proportion_confint(covered,len(passing),method='wilson')) if passing else None,'operational_rule_pass_fraction':sum(s['h2_threshold_pass'] for s in simulations)/10,'interpretation':'Ten replicates are insufficient to establish nominal 95% coverage or a reliable power estimate.'}
    write_json(output,report);print('Report updated',len(simulations),len(passing),flush=True)
if __name__=='__main__':main()

#!/usr/bin/env python3
"""Development-only recheck of the prospective primary estimator."""
import json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import numpy as np
from scipy.special import expit
from scipy.optimize import brentq
from scipy.stats import t
from statsmodels.stats.proportion import proportion_confint
from rcn.supplementary import load_analysis,write_json,digest
base=load_analysis('28_followup_design_power.py')

def main():
    derived=ROOT/'results/derived/limitations_resolution_2026_09_08';admission=json.loads((derived/'development_admission.json').read_text())
    if not admission['admitted']:raise SystemExit('Admission not complete')
    rates=np.array([admission['families'][f]['rate'] for f in ['clean','lighting','camera']]);results=[];reps=5000;maps=48
    for heterogeneity,map_sd,route_sd in [('moderate',.35,.8),('high',1.,2.)]:
        sd=np.hypot(map_sd,route_sd);logits=np.array([brentq(lambda x:base.marginal([x],0,sd)-rate,-30,30) for rate in rates]);baseline=rates.mean()
        for coupling in [0.,.5]:
            for reduction in [0.,.025,.05,.075]:
                shift=0 if not reduction else brentq(lambda x:base.marginal(logits,x,sd)-(baseline-reduction),-30,0)
                rng=np.random.default_rng(np.random.SeedSequence([20260913,heterogeneity=='high',int(coupling*100)]));covered=passed=rejected=0;estimates=[]
                for start in range(0,reps,100):
                    shape=(100,maps,3,3,2);eta=logits[None,None,None,:,None]+rng.normal(0,map_sd,(100,maps,1,1,1))+rng.normal(0,route_sd,(100,maps,3,1,1))
                    u=rng.random(shape);v=rng.random(shape);shared=rng.random(shape)<coupling
                    delta=((np.where(shared,u,v)<expit(eta+shift)).astype(float)-(u<expit(eta))).mean((2,3,4));estimate=delta.mean(1);se=delta.std(1,ddof=1)/np.sqrt(maps);radius=t.ppf(.975,maps-1)*se;lo=estimate-radius;hi=estimate+radius
                    valid=np.ptp(delta,axis=1)>0;covered+=int(((lo<=-reduction)&(-reduction<=hi)&valid).sum());passed+=int(((hi<0)&(estimate<=-.05)&valid).sum());rejected+=int(((hi<0)&valid).sum());estimates.extend(estimate)
                results.append({'maps':maps,'heterogeneity':heterogeneity,'coupling':coupling,'true_reduction':reduction,'baseline_risks':rates.tolist(),'replicates':reps,'coverage':covered/reps,'coverage_wilson95':list(proportion_confint(covered,reps,method='wilson')),'pass_probability':passed/reps,'pass_wilson95':list(proportion_confint(passed,reps,method='wilson')),'rejection_wilson95':list(proportion_confint(rejected,reps,method='wilson')),'bias':float(np.mean(estimates)+reduction)})
    passed=all(r['coverage_wilson95'][0]>=.93 for r in results) and all(r['rejection_wilson95'][1]<=.035 for r in results if r['true_reduction']==0) and all(r['pass_wilson95'][0]>=.8 for r in results if r['true_reduction']==.075)
    report={'passed':passed,'admission_sha256':digest(derived/'development_admission.json'),'cases':results,'scope':'Plug-in development baseline risks with moderate/high latent heterogeneity and independent scenario seeds across visual conditions; conditional simulation assurance, not guaranteed real-world power'}
    write_json(derived/'design/development_recheck.json',report);print(passed,[(r['heterogeneity'],r['coupling'],r['pass_probability']) for r in results if r['true_reduction']==.075])
if __name__=='__main__':main()

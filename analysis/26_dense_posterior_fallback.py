#!/usr/bin/env python3
"""One explicitly labeled full-mass-matrix fallback for failed sampling diagnostics."""
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import json
import pandas as pd
from rcn.supplementary import load_analysis, write_json
validation=load_analysis('22_posterior_validation.py')
original_kernel=validation.NUTS

def dense_kernel(*args,**kwargs):
    return original_kernel(*args,dense_mass=True,**kwargs)
validation.NUTS=dense_kernel


def run(frame,label,fe):
    original=json.loads((validation.OUT/(label+'.json')).read_text())
    if original['status']=='fit' or len(original['attempts'])<2:return
    result=validation.run_fit(frame,label+'_dense',fe,schedule=[(3000,4000,.99)])
    result['mass_matrix']='dense'; result['fallback_for']=label
    write_json(validation.OUT/(label+'_dense.json'),result)


def main():
    run(pd.read_parquet(ROOT/'results/derived/confirmatory/episodes.parquet'),'original_fe4',4.)
    power=load_analysis('19_actual_rule_power.py')
    params=json.loads((ROOT/'results/derived/pilot_v1_25/power_parameters.json').read_text())
    for i in range(10):
        path=validation.OUT/f'simulation_{i:02d}.json'
        if path.exists():run(power.simulate_frame(params,.05,i),f'simulation_{i:02d}',2.)
if __name__=='__main__':main()

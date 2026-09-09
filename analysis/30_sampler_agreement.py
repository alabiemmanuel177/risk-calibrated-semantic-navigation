#!/usr/bin/env python3
"""Compare independent sampler means using their Monte Carlo errors."""
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import numpy as np
from arviz_stats.base import array_stats as a
from rcn.supplementary import write_json,load_analysis
pg=load_analysis('29_polya_gamma_validation.py')
import pandas as pd
model,_=pg.prepare(pd.read_parquet(ROOT/'results/derived/confirmatory/episodes.parquet'))
prior=np.load(ROOT/'results/derived/validation_2026_09_08/original_fe2_attempt0.npz')
new=[np.load(pg.OUT/f'original_fe2_chain{i}.npz') for i in range(4)]
old_theta=np.concatenate([prior['beta'],prior['raw']*np.exp(prior['log_sd'][:,:,model.ident])],axis=2)
old=np.concatenate([old_theta,prior['log_sd']],axis=2).transpose(2,0,1)
current=np.concatenate([np.stack([x['samples'] for x in new]),np.stack([x['log_samples'] for x in new])],axis=2).transpose(2,0,1)
difference=old.mean((1,2))-current.mean((1,2));error=np.sqrt(a.mcse(old)**2+a.mcse(current)**2);z=np.abs(difference)/error
report={'scope':'Monte Carlo agreement diagnostic, not a hypothesis test','maximum_absolute_mean_difference_over_combined_mcse':float(z.max()),'criterion':4.,'passed':bool(z.max()<4),'coordinates':len(z),'standardized_differences':z.tolist()}
write_json(pg.OUT/'independent_agreement.json',report);print(report)

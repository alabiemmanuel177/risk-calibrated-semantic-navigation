#!/usr/bin/env python3
"""Publication figure for the completed independent-map arm comparison."""
import json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter

def main():
    d=ROOT/'results/derived/limitations_resolution_2026_09_08';r=json.loads((d/'prospective_outcomes.json').read_text())
    if r['status']!='complete':raise SystemExit('Figure requires completed campaign')
    raw=ROOT/'results/raw/prospective_followup_2026_09_08';values={arm:{} for arm in ['s3_u0','s3_u025','s3_generic']}
    for path in sorted((raw/'attempts').glob('cell*/finished.json')):
        item=json.loads(path.read_text());c=item['cell'];values[c['arm']].setdefault(c['map_id'],[]).append(item['summary']['collision'])
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.spines.top':False,'axes.spines.right':False,'pdf.fonttype':42})
    fig,axes=plt.subplots(1,2,figsize=(10.8,4.5),gridspec_kw={'width_ratios':[1.15,1]},layout='constrained');rng=np.random.default_rng(819)
    for index,(arm,maps) in enumerate(values.items()):
        rates=np.array([np.mean(v) for v in maps.values()]);axes[0].bar(index,rates.mean(),width=.55,color=['#829AB1','#147D92','#B68432'][index],alpha=.8)
        axes[0].scatter(index+rng.uniform(-.15,.15,len(rates)),rates,s=12,color='#102A43',alpha=.5,zorder=3)
    axes[0].set_xticks(range(3),['Ensemble\nU = 0','Disagreement\nU = 0.25','Uniform\ncontrol']);axes[0].set_ylabel('Collision proportion');axes[0].yaxis.set_major_formatter(PercentFormatter(1));axes[0].set_ylim(0,1);axes[0].set_title('A. Each dot represents one map',loc='left',fontweight='bold')
    primary=r['comparisons'][0];delta=np.array(list(primary['map_collision_differences'].values()))*100;ci=primary['primary_interval']['interval'];mean=100*primary['mean_map_collision_difference']
    axes[1].scatter(delta,rng.uniform(-.15,.15,len(delta)),s=20,color='#147D92',alpha=.65,label='Paired map difference')
    axes[1].axvline(0,color='#829AB1',lw=1);axes[1].axvline(-5,color='#B68432',ls='--',lw=1.2,label='−5 pp practical cutoff')
    if ci:axes[1].errorbar(mean,.38,xerr=np.array([[mean-100*ci[0]],[100*ci[2]-mean]]),fmt='D',color='#102A43',capsize=5,label='Mean and 95% t interval')
    else:axes[1].scatter([mean],[.38],marker='D',color='#102A43',label='Mean; t interval nonestimable')
    axes[1].set_ylim(-.3,.65);axes[1].set_yticks([]);axes[1].set_xlabel('Collision risk difference (percentage points)');axes[1].set_title('B. Disagreement minus U = 0',loc='left',fontweight='bold');axes[1].legend(loc='upper center',bbox_to_anchor=(.5,-.2),frameon=False,fontsize=8)
    fig.suptitle('Independent-map follow-up: 48 maps, 864 episodes per arm',fontsize=13,fontweight='bold')
    path=ROOT/'paper/figures/fig7_followup_publication';fig.savefig(path.with_suffix('.png'),dpi=220,bbox_inches='tight');plt.close(fig);print(path.with_suffix('.png'))
if __name__=='__main__':main()

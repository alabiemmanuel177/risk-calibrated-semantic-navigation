#!/usr/bin/env python3
"""Reconcile all fixed admission cells and require complete measurement evidence."""
import json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from rcn.supplementary import write_json,digest
from statsmodels.stats.proportion import proportion_confint

def main():
    raw=ROOT/'results/raw/followup_development_2026_09_08';manifest=json.loads((raw/'admission_v2_manifest.json').read_text());rows=[];problems=[]
    for i,cell in enumerate(manifest['cells']):
        directory=raw/'attempts'/f'v2_cell{i:02d}'
        if not (directory/'finished.json').exists():problems.append(f'{i}: incomplete');continue
        record=json.loads((directory/'finished.json').read_text())
        if record['cell']!=cell:raise ValueError('Manifest mismatch')
        for filename in ['clock_parameters.json','measurements.json']:
            if not (directory/filename).exists():problems.append(f'{i}: missing {filename}')
        if (directory/'measurements.json').exists():
            measurement=json.loads((directory/'measurements.json').read_text())
            if measurement['status']!='measured':problems.append(f'{i}: invalid measurements')
            gap=measurement.get('clock_alignment',{}).get('p95_nearest_clock_gap_s')
            if gap is None or gap>.01:problems.append(f'{i}: clock misalignment')
        if (directory/'clock_parameters.json').exists() and not json.loads((directory/'clock_parameters.json').read_text())['complete']:problems.append(f'{i}: clock parameters incomplete')
        if record['event']!='finished' or record['summary']['terminal_state']=='invalid':problems.append(f'{i}: invalid episode')
        rows.append({'cell':cell,'summary':record.get('summary'), 'evidence_sha256':digest(directory/'finished.json')})
    families={}
    for family in ['clean','lighting','camera']:
        selected=[r for r in rows if r['cell']['shift_family']==family and r['summary']]
        n=len(selected);collisions=sum(r['summary']['collision'] for r in selected)
        families[family]={'episodes':n,'collisions':collisions,'rate':collisions/n if n else None,'wilson95':list(proportion_confint(collisions,n,method='wilson')) if n else None}
        if n!=8 or not .1<=collisions/n<=.6:problems.append(f'{family}: intermediate difficulty screen not met')
    for i in range(4):
        directory=raw/'attempts'/f'control{i:02d}'
        if not (directory/'measurements.json').exists():problems.append(f'control{i}: missing measurements');continue
        if json.loads((directory/'measurements.json').read_text())['status']!='measured':problems.append(f'control{i}: invalid measurements')
    report={'admitted':not problems,'problems':problems,'families':families,'rows':rows,'scope':'Baseline-only development screening, not a safety-benefit test; preserves the first recording failure separately','planned_baseline_episodes':24,'completed_baseline_episodes':len(rows)}
    write_json(ROOT/'results/derived/limitations_resolution_2026_09_08/development_admission.json',report);print(report['admitted'],families,problems)
if __name__=='__main__':main()

#!/usr/bin/env python3
"""Freeze a prospective paired-arm manifest only after development admission."""
import json,sys,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import numpy as np
from rcn.supplementary import write_json,digest


def main():
    derived=ROOT/'results/derived/limitations_resolution_2026_09_08'
    admission=json.loads((derived/'development_admission.json').read_text())
    if not admission['admitted']:raise SystemExit('Development design not admitted')
    preservation=json.loads((derived/'development_geometry_preservation.json').read_text())
    if not preservation['passed'] or preservation['scenario_source_sha256']!=digest(ROOT/'rcn/followup_scenarios.py'):raise SystemExit('Development preservation not verified for current source')
    recheck=json.loads((derived/'design/development_recheck.json').read_text())
    if not recheck['passed']:raise SystemExit('Development design simulation failed')
    layouts=json.loads((derived/'protected_layouts.json').read_text())['layouts']
    design=json.loads((derived/'design/paired_map_design.json').read_text())
    selected=[x['maps'] for x in design['design_screen'] if all(x[k] for k in ['coverage_ok','null_ok','power_at_7_5pp_ok'])]
    if len(layouts)!=min(selected):raise ValueError('Layout count differs from qualified design')
    geometry=json.loads((derived/'protected_geometry_v3.json').read_text())
    if not geometry['all_feasible']:raise SystemExit('Protected geometry has unresolved failures')
    lookup={(r['map_id'],r['route_id'],r['shift_family'],r['seed']):r['hazard_sha256'] for r in geometry['records']}
    cells=[];rng=np.random.default_rng(20260912)
    for layout in layouts:
        for route in layout['routes']:
            for family,severity in [('clean',0),('lighting',1),('camera',1)]:
                for seed in {'clean':[2200,2201],'lighting':[2210,2211],'camera':[2220,2221]}[family]:
                    for arm in rng.permutation(['s3_u0','s3_u025','s3_generic']):
                        cells.append({'map_id':layout['map_id'],'route_id':route,'shift_family':family,'severity':severity,'seed':seed,'arm':str(arm),'full_sensors':False,'hazard_sha256':lookup[(layout['map_id'],route,family,seed)]})
    output=derived/'prospective_manifest.json'
    if output.exists():raise SystemExit('Manifest already frozen')
    sources=[ROOT/'docs/review/remaining-limitations-plan.md',ROOT/'scripts/run_followup_episode.py',ROOT/'rcn/followup_scenarios.py',ROOT/'rcn/followup_perception.py',ROOT/'rcn/followup_statistics.py',ROOT/'configs/followup/mcap_zstd.yaml',ROOT/'analysis/32_followup_measurements.py',ROOT/'scripts/run_followup_campaign.py']
    write_json(output,{'study':'prospective independent-map paired-arm simulation follow-up','primary_contrast':'s3_u025 minus s3_u0 collision risk, equal weight per map and route/condition/seed cell','criterion':'95% paired map Student-t interval upper bound below zero and mean <= -0.05; zero variance nonestimable','generic_control':'secondary descriptive mechanism comparison, no multiplicity-adjusted significance claim','missing_outcomes':'retain all attempts; complete-pair estimate plus worst/best missing-outcome bounds; no claim that nominal power survives missingness','maps':len(layouts),'episodes':len(cells),'arm_order_seed':20260912,'admission_sha256':digest(derived/'development_admission.json'),'source_hashes':{str(p.relative_to(ROOT)):digest(p) for p in sources},'layout_hashes':{key:value for layout in layouts for key,value in layout['hashes'].items()},'cells':cells})
    print(output,len(cells))
if __name__=='__main__':main()

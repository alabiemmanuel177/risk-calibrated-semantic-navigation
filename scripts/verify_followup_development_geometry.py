#!/usr/bin/env python3
"""Ensure geometry-only fallbacks preserve every observed admission scenario."""
import json,tempfile,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import yaml
from rcn.shifts import prepare_shifted_world
from rcn.followup_scenarios import add_hazard
from rcn.supplementary import write_json,digest

def main():
    d=ROOT/'results/derived/limitations_resolution_2026_09_08';admission=json.loads((d/'development_admission.json').read_text());checks=[]
    with tempfile.TemporaryDirectory(prefix='rcn-geometry-') as tmp:
        for i,row in enumerate(admission['rows']):
            c=row['cell'];route=next(r for r in yaml.safe_load((ROOT/'configs/routes'/f"{c['map_id']}.yaml").read_text())['routes'] if r['route_id']==c['route_id'])
            world,realised=prepare_shifted_world(ROOT,c['map_id'],route,c['shift_family'],c['severity'],c['seed'],Path(tmp)/f'{i}.sdf')
            _,realised=add_hazard(ROOT,c['map_id'],route,c['seed'],world,realised);new=json.loads(realised['followup_scenario_json']);old=json.loads(json.loads(row['summary']['shift_params_json'])['followup_scenario_json'])
            checks.append({'cell':i,'identical_original_scenario_fields':all(new[k]==v for k,v in old.items()),'clearance_radius_m':new['clearance_radius_m']})
    report={'passed':all(c['identical_original_scenario_fields'] for c in checks),'checks':checks,'scenario_source_sha256':digest(ROOT/'rcn/followup_scenarios.py')};write_json(d/'development_geometry_preservation.json',report)
    if not report['passed']:raise SystemExit('Development scenario changed')
    print('All 24 admission scenarios unchanged')
if __name__=='__main__':main()

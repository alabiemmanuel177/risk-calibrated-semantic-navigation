#!/usr/bin/env python3
"""Check every protected hazard placement before any protected navigation outcome."""
import argparse,json,sys,hashlib
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import yaml
from rcn.shifts import prepare_shifted_world
from rcn.followup_scenarios import add_hazard
from rcn.supplementary import write_json,digest
OUT=ROOT/'results/derived/limitations_resolution_2026_09_08/geometry_v3'

def check(job):
    map_id,route,family,severity,seed=job;key=f"{route['route_id']}_{family}_{seed}";output=OUT/(key+'.json')
    if output.exists():return json.loads(output.read_text())
    record={'map_id':map_id,'route_id':route['route_id'],'shift_family':family,'severity':severity,'seed':seed,'scenario_source_sha256':digest(ROOT/'rcn/followup_scenarios.py')}
    try:
        world,realised=prepare_shifted_world(ROOT,map_id,route,family,severity,seed,OUT/(key+'.sdf'))
        world,realised=add_hazard(ROOT,map_id,route,seed,world,realised)
        record.update(status='feasible',hazard_sha256=hashlib.sha256(realised['followup_scenario_json'].encode()).hexdigest(),scenario=json.loads(realised['followup_scenario_json']))
    except Exception as exc:record.update(status='failed',error=str(exc))
    write_json(output,record);return record

def main():
    OUT.mkdir(parents=True,exist_ok=True);layouts=json.loads((OUT.parent/'protected_layouts.json').read_text())['layouts'];jobs=[]
    for layout in layouts:
        routes=yaml.safe_load((ROOT/'configs/followup/routes'/f"{layout['map_id']}.yaml").read_text())['routes']
        for route in routes:
            for family,severity in [('clean',0),('lighting',1),('camera',1)]:
                for seed in {'clean':[2200,2201],'lighting':[2210,2211],'camera':[2220,2221]}[family]:jobs.append((layout['map_id'],route,family,severity,seed))
    with ProcessPoolExecutor(4) as pool:
        records=[]
        for record in pool.map(check,jobs):
            records.append(record)
            if len(records)%18==0:print(len(records),sum(r['status']=='failed' for r in records),'failed',flush=True)
    write_json(OUT.parent/'protected_geometry_v3.json',{'scenarios':len(records),'outcomes_used':False,'all_feasible':all(r['status']=='feasible' for r in records),'records':records})
if __name__=='__main__':main()

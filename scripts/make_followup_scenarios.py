#!/usr/bin/env python3
"""Generate disjoint new layouts; propose hazards using geometry alone."""
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import argparse
import json
import numpy as np
import yaml
from rcn.layout import generate
from rcn.world_writer import write_world,write_map
from rcn.supplementary import digest,write_json
import importlib.util
spec=importlib.util.spec_from_file_location('map_builder',ROOT/'scripts/make_maps.py');builder=importlib.util.module_from_spec(spec);spec.loader.exec_module(builder)


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--phase',choices=['development','protected'],default='development');args=ap.parse_args()
    count,start,prefix,split=(4,60000,'dev','development') if args.phase=='development' else (48,62000,'test','test')
    output=ROOT/'results/derived/limitations_resolution_2026_09_08'/f'{args.phase}_layouts.json'
    if output.exists():raise SystemExit('Layout set already generated; preserve it')
    records=[]
    for index in range(count):
        seed=start+index;name=f'{prefix}_{seed}';mapdir=ROOT/'data'/split/name
        if mapdir.exists():raise ValueError('Existing map '+name)
        layout=generate(name,seed=seed,width_m=14.+2*(index%2),height_m=11.+(index%3),max_depth=3+(index%2),n_obstacles=4+index%4)
        world=write_world(layout,ROOT/'src/simulation_worlds/worlds'/f'{name}.sdf');map_yaml=write_map(layout,mapdir)
        routes=builder.propose_routes(map_yaml,6,seed)
        selected=[routes[i] for i in [1,3,5]]
        route_root=ROOT/('configs/followup/routes' if args.phase=='protected' else 'configs/routes');route_root.mkdir(parents=True,exist_ok=True)
        routefile=route_root/f'{name}.yaml'
        routefile.write_text(yaml.safe_dump({'map_id':name,'seed':seed,'generated_by':'scripts/make_followup_scenarios.py','frozen':True,'map_hash':digest(map_yaml),'goal_tolerance_m':.25,'goal_tolerance_rad':.5,'episode_timeout_s':180,'routes':selected},sort_keys=False))
        records.append({'map_id':name,'seed':seed,'split':split,'routes':[r['route_id'] for r in selected],'hashes':{str(p.relative_to(ROOT)):digest(p) for p in [world,map_yaml,mapdir/'map.pgm',routefile]}})
    write_json(output,{'phase':args.phase,'outcomes_used':False,'layouts':records});print(output)
if __name__=='__main__':main()

"""Prospective unmapped low hazards crossed with visual shift families."""
import hashlib
import xml.etree.ElementTree as ET
import numpy as np
from rcn import shifts
from rcn.shortest_path import load_map,inflate,world_to_cell,dijkstra_field


def add_hazard(root,map_id,route,seed,world_path,realised):
    split='development' if map_id.startswith('dev_') else 'test'
    blocked,meta=load_map(root/'data'/split/map_id/'map.yaml');h,w=blocked.shape;res=meta['resolution']
    rng=np.random.default_rng(np.random.SeedSequence([int(map_id.split('_')[1]),seed,20260911]))
    points=shifts._route_points(root,map_id,route,3,rng)
    center=np.array(points[1]);direction=np.array(points[2])-points[0];direction/=np.linalg.norm(direction)
    normal=np.array([-direction[1],direction[0]])
    kinds=[('known_block',(.34,.22,.12),(.35,.42,.55),1),('unknown_bar',(.55,.16,.10),(.58,.28,.68),5),('uncertain_block',(.28,.28,.16),(.30,.68,.76),4)]
    kind,size,colour,class_id=kinds[(seed+int(map_id.split('_')[1]))%3]
    start=world_to_cell(route['start']['x'],route['start']['y'],meta,h);goal=world_to_cell(route['goal']['x'],route['goal']['y'],meta,h)
    base_field=dijkstra_field(inflate(blocked,int(np.ceil(.30/res))),goal,res)
    clearance_radius=.30 if np.isfinite(base_field[start]) and base_field[start]<=1.8*route['shortest_path_m'] else .22
    attempts=[]
    for attempt in range(90):
        # Preserve the original first 30 proposals; later candidates use other route locations.
        if attempt>=30:center=np.array(points[0 if attempt<60 else 2])
        offset=float(rng.uniform(.0,.50))*rng.choice([-1,1]);xy=center+normal*offset+direction*rng.uniform(-.15,.15)
        x0,y0=xy-np.array(size[:2])/2;x1,y1=xy+np.array(size[:2])/2
        r0,c0=world_to_cell(x0,y1,meta,h);r1,c1=world_to_cell(x1,y0,meta,h)
        if min(r0,c0)<0 or r1>=h or c1>=w:attempts.append({'attempt':attempt,'admitted':False,'reason':'outside_map'});continue
        mask=np.zeros_like(blocked);mask[r0:r1+1,c0:c1+1]=True
        if blocked[mask].any():attempts.append({'attempt':attempt,'admitted':False,'reason':'overlaps_fixed_geometry'});continue
        updated=inflate(blocked|mask,int(np.ceil(clearance_radius/res)));field=dijkstra_field(updated,goal,res)
        detour=float(field[start]);admitted=np.isfinite(detour) and detour<=1.8*route['shortest_path_m']
        attempts.append({'attempt':attempt,'offset_m':offset,'admitted':bool(admitted),'detour_m':detour if np.isfinite(detour) else None})
        if admitted:break
    else:raise ValueError('No geometrically feasible hazard placement')
    tree=ET.parse(world_path);world=tree.getroot().find('world')
    world.append(shifts._box_model('followup_hazard',float(xy[0]),float(xy[1]),size,colour,class_id=class_id))
    tree.write(world_path,encoding='unicode',xml_declaration=True)
    info={'study':'prospective_low_hazard_factorial','hazard_kind':kind,'hazard_xyz_size':list(size),'hazard_xy':xy.tolist(),'hazard_label':class_id,'geometric_proposals':attempts,'clearance_radius_m':clearance_radius,'safe_detour_m':detour,'visual_shift':realised['family']}
    realised['followup_scenario_json']=__import__('json').dumps(info,sort_keys=True)
    realised['world_sha256']=hashlib.sha256(world_path.read_bytes()).hexdigest()
    return world_path,realised

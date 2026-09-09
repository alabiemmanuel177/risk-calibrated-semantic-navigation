#!/usr/bin/env python3
"""Stream final-costmap and clock checks from prospective compressed recordings."""
import argparse,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import numpy as np
from rcn.supplementary import load_analysis,write_json,digest
base=load_analysis('20_mechanism_bags.py')


def geometry(msg):
    m=msg.metadata
    return (msg.header.frame_id,m.size_x,m.size_y,m.resolution,m.origin)


def measure(path,scenario=None):
    import rosbag2_py
    from rclpy.serialization import deserialize_message
    from rosidl_runtime_py.utilities import get_message
    reader=rosbag2_py.SequentialReader();reader.open(rosbag2_py.StorageOptions(uri=str(path),storage_id='mcap'),rosbag2_py.ConverterOptions('',''))
    types={t.name:t.type for t in reader.get_all_topics_and_types()}
    wanted={t for t in types if t.endswith(('/audit_before','/audit_after','/costmap_raw'))}|({'/plan','/clock','/odom','/cmd_vel','/ground_truth_pose','/semantic/risk_grid','/semantic/risk_grid_odom'}&set(types))
    reader.set_filter(rosbag2_py.StorageFilter(topics=sorted(wanted)));classes={t:get_message(types[t]) for t in wanted}
    pending={};latest={};counts={};clock=None;plan=None;clock_gaps=[];clock_stamps=[];map_stamps=[];speeds=[];commands=[];trajectory=[];projected={name:{'frames':0,'known_cells':0,'positive_cells':0,'risk_sum':0} for name in ['/semantic/risk_grid','/semantic/risk_grid_odom']}
    groups={name:{'paired_fusion_frames':0,'semantic_raised_cells':0,'final_frames':0,'aligned_final_frames':0,'final_cells':0,'final_soft_cost_sum':0,'final_nonzero_soft_cells':0,'semantic_raised_cells_final_above_semantic':0,'semantic_raised_cells_final_equal_semantic':0,'semantic_raised_cells_final_below_semantic':0,'plan_cells':0,'plan_soft_cost_sum':0} for name in ['global_costmap','local_costmap']}
    while reader.has_next():
        topic,serialized,_=reader.read_next();msg=deserialize_message(serialized,classes[topic]);counts[topic]=counts.get(topic,0)+1
        if topic=='/clock':clock=msg.clock.sec*10**9+msg.clock.nanosec;clock_stamps.append(clock);continue
        if topic in projected:
            values=np.asarray(msg.data,dtype=np.int16);known=values>=0;g=projected[topic]
            g['frames']+=1;g['known_cells']+=int(known.sum());g['positive_cells']+=int((values>0).sum());g['risk_sum']+=int(values[known].sum());continue
        if topic=='/ground_truth_pose':
            point=[float(msg.pose.position.x),float(msg.pose.position.y)]
            if not trajectory or np.linalg.norm(np.asarray(point)-trajectory[-1])>=.02:trajectory.append(point)
            continue
        if topic=='/plan':plan=msg;continue
        if topic=='/odom':speeds.append(float(np.hypot(msg.twist.twist.linear.x,msg.twist.twist.linear.y)));continue
        if topic=='/cmd_vel':commands.append(float(np.hypot(msg.linear.x,msg.linear.y)));continue
        stamp=base.stamp_ns(msg);map_stamps.append(stamp)
        if clock is not None:clock_gaps.append(abs(stamp-clock)/1e9)
        name=topic.split('/')[1];g=groups[name]
        if '/audit_' in topic:
            key=(name,stamp);pair=pending.setdefault(key,{})
            pair['before' if topic.endswith('before') else 'after']=msg
            if len(pair)==2:
                delta=base.fusion_delta(pair['before'],pair['after']);latest[name]=(stamp,pair['after'],delta)
                g['paired_fusion_frames']+=1;g['semantic_raised_cells']+=int((delta>0).sum());del pending[key]
            if len(pending)>100:pending.pop(next(iter(pending)))
        else:
            g['final_frames']+=1;values=np.asarray(msg.data,dtype=np.int16);soft=values<253
            g['final_cells']+=int(soft.sum());g['final_soft_cost_sum']+=int(values[soft].sum());g['final_nonzero_soft_cells']+=int(((values>0)&soft).sum())
            if name in latest:
                previous,after,delta=latest[name]
                if 0<=stamp-previous<=100_000_000 and geometry(msg)==geometry(after):
                    g['aligned_final_frames']+=1;post=np.asarray(after.data,dtype=np.int16);raised=delta>0
                    g['semantic_raised_cells_final_above_semantic']+=int((raised&(values>post)).sum())
                    g['semantic_raised_cells_final_equal_semantic']+=int((raised&(values==post)).sum())
                    g['semantic_raised_cells_final_below_semantic']+=int((raised&(values<post)).sum())
            if plan is not None and 0<=stamp-base.stamp_ns(plan)<=1_000_000_000:
                indices=base.path_indices(plan,msg);indices=indices[values[indices]<253]
                g['plan_cells']+=len(indices);g['plan_soft_cost_sum']+=int(values[indices].sum())
    missing=[f'/{name}/{name}/audit_{stage}' for name in groups for stage in ['before','after'] if not counts.get(f'/{name}/{name}/audit_{stage}')]+[f'/{name}/costmap_raw' for name in groups if not counts.get(f'/{name}/costmap_raw')]
    missing += [topic for topic in ['/ground_truth_pose','/semantic/risk_grid','/semantic/risk_grid_odom'] if not counts.get(topic)]
    times=np.sort(np.asarray(clock_stamps,dtype=np.int64));headers=np.asarray(map_stamps,dtype=np.int64)
    within=(headers>=times[0])&(headers<=times[-1]) if len(times) else np.zeros(len(headers),dtype=bool)
    positions=np.searchsorted(times,headers[within]);nearest=np.minimum(abs(headers[within]-times[np.maximum(positions-1,0)]),abs(headers[within]-times[np.minimum(positions,len(times)-1)]))/1e9 if len(times) else np.array([])
    clearance=None
    if scenario and trajectory:
        xy=np.asarray(trajectory);center=np.asarray(scenario['hazard_xy']);half=np.asarray(scenario['hazard_xyz_size'][:2])/2
        clearance=float((np.linalg.norm(np.maximum(abs(xy-center)-half,0),axis=1)-.22).min())
    return {'projected_risk_grids':projected,'ground_truth_trajectory_xy':trajectory,'hazard_circle_clearance_m':clearance,'hazard_clearance_scope':'Signed axis-aligned hazard-box distance minus the configured 0.22 m navigation radius; geometric proxy, not a physical-body clearance measurement','analysis_sha256':digest(Path(__file__)),'clock_alignment':{'in_window_headers':int(within.sum()),'outside_recorded_clock_window':int((~within).sum()),'max_nearest_clock_gap_s':float(nearest.max()) if len(nearest) else None,'p95_nearest_clock_gap_s':float(np.quantile(nearest,.95)) if len(nearest) else None},'status':'measured' if not missing and counts.get('/clock') and all(g['aligned_final_frames'] for g in groups.values()) else 'missing_measurements','missing_topics':missing,'topic_counts':counts,'costmaps':groups,'max_gap_from_latest_received_clock_seconds':max(clock_gaps,default=None),'mean_recorded_odom_speed':float(np.mean(speeds)) if speeds else None,'mean_recorded_commanded_speed':float(np.mean(commands)) if commands else None,'scope':'Descriptive final-map costs and semantic-layer exposure. Final cost equality does not isolate a causal penalty contribution; inflation can mask added costs. Arm comparisons provide behavioral evidence. Header matching <=100 ms; recent plan <=1 s. Speeds include the complete recorded window.','mcap_bytes':sum(p.stat().st_size for p in path.glob('*.mcap')),'metadata_sha256':digest(path/'metadata.yaml')}


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--prefix',default='v2_cell');ap.add_argument('--raw',type=Path,default=ROOT/'results/raw/followup_development_2026_09_08');args=ap.parse_args()
    for directory in sorted((args.raw/'attempts').glob(args.prefix+'*')):
        final=directory/'finished.json';output=directory/'measurements.json'
        if not final.exists():continue
        if output.exists() and json.loads(output.read_text()).get('analysis_sha256')==digest(Path(__file__)):continue
        record=json.loads(final.read_text())
        if record['event']!='finished':continue
        scenario=json.loads(json.loads(record['summary']['shift_params_json'])['followup_scenario_json'])
        result=measure(directory/'bags'/record['summary']['run_id'],scenario);write_json(output,result);print(directory.name,result['status'],flush=True)
if __name__=='__main__':main()

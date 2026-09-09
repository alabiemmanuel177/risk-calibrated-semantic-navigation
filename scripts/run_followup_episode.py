#!/usr/bin/env python3
"""One append-only prospective development/holdout attempt from a clean snapshot."""
import argparse
import json
import os
from pathlib import Path
import shutil
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
for package in ['experiment_controller','episode_logger','semantic_perception']:
    sys.path.insert(0,str(ROOT/'src'/package))
import yaml
from rcn.supplementary import digest,write_json


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--cell',required=True);ap.add_argument('--out',type=Path,required=True);args=ap.parse_args()
    cell=json.loads(args.cell);out=args.out.resolve();out.mkdir(parents=True,exist_ok=False)
    if not os.environ.get('RCN_WORKER_ID'):raise SystemExit('Isolated worker ID required')
    if shutil.disk_usage(out).free<20*1024**3:raise SystemExit('Insufficient recording capacity')
    from experiment_controller import run_episode as episode
    from episode_logger import writer
    if episode.source_tree_dirty():raise SystemExit('Clean provenance snapshot required')
    from rcn.followup_clock import install
    from rcn.followup_scenarios import add_hazard
    install(episode,out/'clock_parameters.json')
    original_world=episode.prepare_shifted_world
    def prepare(*pos,**kw):
        path,realised=original_world(*pos,**kw)
        path,realised=add_hazard(pos[0],pos[1],pos[2],pos[5],path,realised)
        if cell.get('hazard_sha256'):
            import hashlib
            if hashlib.sha256(realised['followup_scenario_json'].encode()).hexdigest()!=cell['hazard_sha256']:raise ValueError('Frozen scenario geometry mismatch')
        return path,realised
    episode.prepare_shifted_world=prepare
    original_params=episode.write_episode_params
    def params(*pos,**kw):
        path=original_params(*pos,**kw);spec=yaml.safe_load(path.read_text())
        for name in ['global_costmap','local_costmap']:
            values=spec[name][name]['ros__parameters'];values['semantic_risk_layer']['plugin']='research1_mechanism_audit::AuditLayer'
            values['always_send_full_costmap']=True;values['publish_frequency']=2.0
        path.write_text(yaml.safe_dump(spec,sort_keys=False));return path
    episode.write_episode_params=params
    launch=episode.Stack.launch
    def audited_launch(self,name,cmd):
        if name=='perception' and cell['arm']=='s3_generic':cmd=[sys.executable,str(ROOT/'rcn/followup_perception.py'),*cmd[4:]]
        if name=='bag':cmd=[*cmd[:7],'--storage-config-file',str(ROOT/'configs/followup/mcap_zstd.yaml'),*cmd[7:]]
        if name=='camera_shift':
            # This metadata is retained in the episode summary, not a camera parameter.
            cmd=[part for i,part in enumerate(cmd) if not part.startswith('followup_scenario_json:=') and not(part=='-p' and i+1<len(cmd) and cmd[i+1].startswith('followup_scenario_json:='))]
        return launch(self,name,cmd)
    episode.Stack.launch=audited_launch
    writer.TOPICS_TO_RECORD=['/clock','/scan','/odom','/tf','/tf_static','/amcl_pose','/plan','/local_plan','/cmd_vel','/global_costmap/costmap_raw','/local_costmap/costmap_raw','/semantic/risk_grid','/semantic/risk_grid_odom','/semantic/inference_latency_ms','/collision_event','/minimum_clearance','/episode_state','/ground_truth_pose','/gazebo/contacts']+[f'/{name}/{name}/audit_{stage}' for name in ['global_costmap','local_costmap'] for stage in ['before','after']]
    if cell.get('full_sensors'):writer.TOPICS_TO_RECORD+=['/camera/image','/camera/shifted_image','/camera/depth_image','/camera/camera_info','/semantic/probabilities','/semantic/uncertainty']
    os.environ['RCN_BAG_ROOT']=str(out/'bags')
    config=ROOT/f"configs/followup/{cell['arm']}.yaml"
    record={'cell':cell,'config_sha256':digest(config),'source':episode.provenance(),'event':'started'}
    write_json(out/'started.json',record)
    split='development' if cell['map_id'].startswith('dev_') else 'test'
    try:
        summary=episode.run(episode.EpisodeRequest(system=str(config),map_dir=str(ROOT/'data'/split/cell['map_id']),route_id=cell['route_id'],shift_family=cell['shift_family'],severity=cell['severity'],seed=cell['seed'],out_dir=str(out/'summaries'),record_bag=True,keep_bag_on_success=True))
        record.update(event='finished',summary=summary)
        metadata=out/'bags'/summary['run_id']/'metadata.yaml'
        record['recording_complete']=metadata.exists()
        if not metadata.exists():record['event']='measurement_failed'
        else:
            from rcn.supplementary import load_analysis
            scenario=json.loads(json.loads(summary['shift_params_json'])['followup_scenario_json'])
            measurement=load_analysis('32_followup_measurements.py').measure(metadata.parent,scenario)
            write_json(out/'measurements.json',measurement)
            if measurement['status']!='measured':record['event']='measurement_failed'
        logdir=ROOT/'results/logs'/summary['run_id']
        if logdir.exists():shutil.copytree(logdir,out/'process_logs')
    except BaseException as exc:record.update(event='failed',error=f'{type(exc).__name__}: {exc}')
    write_json(out/'finished.json',record)
    if record['event']!='finished' or record['summary']['terminal_state']=='invalid':raise SystemExit('Attempt failed; preserved for reconciliation')
if __name__=='__main__':main()

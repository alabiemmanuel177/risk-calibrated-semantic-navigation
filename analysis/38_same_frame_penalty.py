#!/usr/bin/env python3
"""Exact pixel-risk counterfactuals for the prespecified recorded development frame set."""
import json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'src/semantic_perception')]
import numpy as np
import yaml
from rcn.supplementary import write_json,digest
from rcn.followup_perception import generic_uncertainty
from semantic_perception.projection import pixel_risk

def array(msg):
    channels=int(msg.encoding.lower().split('c')[-1]);dtype='>f4' if msg.is_bigendian else '<f4'
    return np.frombuffer(msg.data,dtype=dtype).reshape(msg.height,msg.step//4)[:,:msg.width*channels].reshape(msg.height,msg.width,channels).squeeze(-1) if channels==1 else np.frombuffer(msg.data,dtype=dtype).reshape(msg.height,msg.step//4)[:,:msg.width*channels].reshape(msg.height,msg.width,channels)

def main():
    import rosbag2_py
    from rclpy.serialization import deserialize_message
    from rosidl_runtime_py.utilities import get_message
    episode=ROOT/'results/raw/followup_development_2026_09_08/attempts/v2_cell00';record=json.loads((episode/'finished.json').read_text());bag=episode/'bags'/record['summary']['run_id']
    ontology=yaml.safe_load((ROOT/'configs/ontology.yaml').read_text())
    classes=ontology['classes'];weights=np.array([c['hazard_weight'] for c in sorted(classes,key=lambda c:c['id'])],dtype=np.float32)
    reader=rosbag2_py.SequentialReader();reader.open(rosbag2_py.StorageOptions(uri=str(bag),storage_id='mcap'),rosbag2_py.ConverterOptions('',''));types={t.name:t.type for t in reader.get_all_topics_and_types()};topics=['/semantic/probabilities','/semantic/uncertainty'];reader.set_filter(rosbag2_py.StorageFilter(topics=topics));types={t:get_message(types[t]) for t in topics};pending={};frames=[];scale=.008082988671958447
    while reader.has_next():
        topic,data,_=reader.read_next();msg=deserialize_message(data,types[topic]);stamp=msg.header.stamp.sec*10**9+msg.header.stamp.nanosec;pair=pending.setdefault(stamp,{});pair[topic]=array(msg)
        if len(pair)==2:
            probability=pair[topics[0]];uncertainty=pair[topics[1]];normalized=np.clip(uncertainty/scale,0,1)
            baseline=pixel_risk(probability,weights,uncertainty,0,scale);disagreement=pixel_risk(probability,weights,uncertainty,.25,scale);generic=pixel_risk(probability,weights,generic_uncertainty(uncertainty,scale),.25,scale)
            frames.append({'stamp_ns':stamp,'pixels':uncertainty.size,'raw_uncertainty_mean':float(uncertainty.mean()),'normalized_uncertainty_mean':float(normalized.mean()),'nominal_penalty_mean':float((.25*normalized).mean()),'nominal_penalty_p95':float(np.quantile(.25*normalized,.95)),'disagreement_actual_pixel_increment_mean':float((disagreement-baseline).mean()),'generic_actual_pixel_increment_mean':float((generic-baseline).mean()),'disagreement_saturated_pixel_fraction':float((disagreement>=1).mean()),'generic_saturated_pixel_fraction':float((generic>=1).mean())});del pending[stamp]
        if len(pending)>100:pending.pop(next(iter(pending)))
    if not frames:raise ValueError('No matched predictive output frames')
    means={k:float(np.average([f[k] for f in frames],weights=[f['pixels'] for f in frames])) for k in frames[0] if k not in ['stamp_ns','pixels','nominal_penalty_p95']}
    write_json(ROOT/'results/derived/limitations_resolution_2026_09_08/same_frame_penalty.json',{'scope':'Exact same-prediction pixel-space counterfactuals for one prespecified development episode; not a projection/fusion or navigation counterfactual','record_sha256':digest(episode/'finished.json'),'frames':frames,'pixel_weighted_means':means,'unmatched_pending_frames':len(pending)});print(means)
if __name__=='__main__':main()

#!/usr/bin/env python3
"""Verify prospective costmap headers against the recorded simulation clock."""
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import numpy as np
from rcn.supplementary import write_json, digest


def inspect_bag(path):
    import rosbag2_py
    from rclpy.serialization import deserialize_message
    from rosidl_runtime_py.utilities import get_message
    reader=rosbag2_py.SequentialReader()
    reader.open(rosbag2_py.StorageOptions(uri=str(path),storage_id='mcap'),rosbag2_py.ConverterOptions('',''))
    types={t.name:t.type for t in reader.get_all_topics_and_types()}
    required=['/clock','/plan','/global_costmap/global_costmap/audit_after','/local_costmap/local_costmap/audit_after']
    if any(t not in types for t in required): raise ValueError('Missing required clock-validation topic')
    reader.set_filter(rosbag2_py.StorageFilter(topics=required))
    classes={t:get_message(types[t]) for t in required}
    clocks=[]; headers={t:[] for t in required[1:]}
    while reader.has_next():
        topic,data,received=reader.read_next(); msg=deserialize_message(data,classes[topic])
        stamp=msg.clock if topic=='/clock' else msg.header.stamp
        entry=(received,stamp.sec+stamp.nanosec*1e-9)
        (clocks if topic=='/clock' else headers[topic]).append(entry)
    if not clocks: raise ValueError('No clock samples')
    clocks=np.asarray(clocks); order=np.argsort(clocks[:,0]);clocks=clocks[order]
    report={}
    for topic,values in headers.items():
        if not values: raise ValueError('Empty stream '+topic)
        values=np.asarray(values)
        # Match closest received /clock sample to tolerate receipt ordering/transport.
        index=np.searchsorted(clocks[:,0],values[:,0]);index=np.clip(index,0,len(clocks)-1)
        prev=np.maximum(index-1,0)
        index=np.where(abs(clocks[prev,0]-values[:,0])<abs(clocks[index,0]-values[:,0]),prev,index)
        error=abs(values[:,1]-clocks[index,1])
        report[topic]={'messages':len(values),'header_seconds_range':[float(values[:,1].min()),float(values[:,1].max())],
                       'max_abs_header_minus_nearest_clock_s':float(error.max()),'p95_abs_difference_s':float(np.quantile(error,.95)),
                       'passes':bool(np.all(values[:,1]>0) and error.max()<1.)}
    return report


def main():
    raw=ROOT/'results/raw/clock_validation_2026_09_08_v2'
    records=[json.loads(s) for s in (raw/'attempts.jsonl').read_text().splitlines()]
    finished=[r for r in records if r['event']=='finished']
    if len(finished)!=2: raise ValueError('Expected two completed fresh episodes')
    results=[]
    for r in finished:
        episode=r['summary']['run_id']
        paths=list((raw/'bags').glob(episode+'*'))
        if len(paths)!=1: raise ValueError(paths)
        streams=inspect_bag(paths[0])
        results.append({'arm':r['arm'],'seed':r['seed'],'episode_id':episode,'terminal_state':r['summary']['terminal_state'],
                        'parameter_readback':r['clock_parameters'],'streams':streams})
    report={'scope':'two clean development episodes; clock repair only','attempt_journal_sha256':digest(raw/'attempts.jsonl'),'episodes':results,
            'all_pass':all(r['parameter_readback']['complete'] and all(s['passes'] for s in r['streams'].values()) for r in results)}
    write_json(ROOT/'results/derived/validation_2026_09_08/clock_validation.json',report)
    if not report['all_pass']:raise SystemExit('Clock validation failed')
    print(json.dumps(report,indent=2))
if __name__=='__main__': main()

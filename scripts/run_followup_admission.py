#!/usr/bin/env python3
"""Finite, resumable admission execution; never overwrite attempted cells."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import subprocess
import threading
ROOT=Path(__file__).resolve().parents[1]


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--workers',type=int,default=3);args=ap.parse_args()
    out=ROOT/'results/raw/followup_development_2026_09_08';snapshot=out/'source_v3'
    cells=[{'arm':'s3_u0','map_id':f'dev_{m}','route_id':f'dev_{m}_r3','shift_family':f,'severity':s,'seed':seed,'full_sensors':m==60000 and f=='clean' and seed==1402} for m in range(60000,60004) for f,s in [('clean',0),('lighting',1),('camera',1)] for seed in [1402,1403]]
    manifest=out/'admission_v2_manifest.json'
    body=json.dumps({'scope':'development baseline admission only','cells':cells},indent=2)+'\n'
    if manifest.exists():
        if manifest.read_text()!=body:raise ValueError('Manifest changed')
    else:manifest.write_text(body)
    stop=threading.Event();lock=threading.Lock();remaining=[]
    for i,cell in enumerate(cells):
        dest=out/'attempts'/f'v2_cell{i:02d}'
        if dest.exists():
            finish=dest/'finished.json'
            if not finish.exists():raise SystemExit(f'Unreconciled attempt {dest}')
            record=json.loads(finish.read_text())
            if record['event']!='finished' or record['summary']['terminal_state']=='invalid':raise SystemExit(f'Failed attempt requires correction: {dest}')
        else:remaining.append((i,cell,dest))
    def worker(worker_id):
        while not stop.is_set():
            with lock:
                if not remaining:return
                i,cell,dest=remaining.pop(0)
            env=os.environ.copy();name=f'followup_dev_w{worker_id}'
            env.update(RCN_WORKER_ID=name,ROS_DOMAIN_ID=str(90+worker_id),GZ_PARTITION=name,ROS_LOG_DIR=str(out/'ros_logs'/name),GZ_HOMEDIR=str(out/'gz_home'/name),MALLOC_MMAP_THRESHOLD_='134217728',MALLOC_ARENA_MAX='4',OPENBLAS_NUM_THREADS='1')
            with (out/f'v2_cell{i:02d}.log').open('x') as log:
                result=subprocess.run(['python3',str(snapshot/'scripts/run_followup_episode.py'),'--cell',json.dumps(cell),'--out',str(dest)],env=env,stdout=log,stderr=subprocess.STDOUT)
            print(i,result.returncode,flush=True)
            if result.returncode:stop.set();return
    with ThreadPoolExecutor(args.workers) as pool:list(pool.map(worker,range(args.workers)))
    if stop.is_set():raise SystemExit('Stopped claims on infrastructure or measurement failure')
if __name__=='__main__':main()

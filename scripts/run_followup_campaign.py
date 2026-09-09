#!/usr/bin/env python3
"""Run the immutable follow-up manifest; preserve every claimed attempt."""
import argparse,json,os,subprocess,threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--workers',type=int,default=6);ap.add_argument('--out',type=Path,required=True);ap.add_argument('--manifest',type=Path,required=True);ap.add_argument('--snapshot',type=Path,required=True);args=ap.parse_args()
    if not 1<=args.workers<=6:raise ValueError('Use 1--6 isolated workers')
    out=args.out.resolve();out.mkdir(parents=True,exist_ok=True);(out/'attempts').mkdir(exist_ok=True);(out/'logs').mkdir(exist_ok=True)
    manifest=json.loads(args.manifest.read_text());cells=manifest['cells'];frozen=out/'manifest.json'
    if frozen.exists() and json.loads(frozen.read_text())!=manifest:raise ValueError('Manifest mismatch')
    if not frozen.exists():frozen.write_text(args.manifest.read_text())
    remaining=[]
    for i,cell in enumerate(cells):
        dest=out/'attempts'/f'cell{i:04d}'
        if dest.exists():
            final=dest/'finished.json'
            if not final.exists():raise SystemExit(f'Unreconciled attempt {dest}')
            record=json.loads(final.read_text())
            if record['cell']!=cell:raise ValueError('Cell identity mismatch')
            if record['event']!='finished' or record['summary']['terminal_state']=='invalid':raise SystemExit(f'Attempt requires explicit reconciliation: {dest}')
        else:remaining.append((i,cell,dest))
    lock=threading.Lock();stop=threading.Event()
    def worker(index):
        env=os.environ.copy();name=f'followup_prospective_w{index}'
        env.update(RCN_WORKER_ID=name,ROS_DOMAIN_ID=str(100+index),GZ_PARTITION=name,ROS_LOG_DIR=str(out/'ros_logs'/name),GZ_HOMEDIR=str(out/'gz_home'/name),MALLOC_MMAP_THRESHOLD_='134217728',MALLOC_ARENA_MAX='4',OPENBLAS_NUM_THREADS='1')
        while not stop.is_set():
            with lock:
                if not remaining:return
                i,cell,dest=remaining.pop(0)
            with (out/'logs'/f'cell{i:04d}.log').open('x') as log:
                code=subprocess.run(['python3',str(args.snapshot.resolve()/'scripts/run_followup_episode.py'),'--cell',json.dumps(cell),'--out',str(dest)],env=env,stdout=log,stderr=subprocess.STDOUT).returncode
            with lock:
                with (out/'completion.jsonl').open('a') as journal:
                    journal.write(json.dumps({'index':i,'returncode':code,'worker':index})+'\n');journal.flush();os.fsync(journal.fileno())
                print(i,code,'unclaimed',len(remaining),flush=True)
            if code:stop.set();return
    with ThreadPoolExecutor(args.workers) as pool:list(pool.map(worker,range(args.workers)))
    if stop.is_set():raise SystemExit('Stopped new claims after failure; retain all in-flight completions')
if __name__=='__main__':main()

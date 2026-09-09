#!/usr/bin/env python3
"""Wait for the finite campaign, then prepare its evidence reports for manuscript integration."""
import json,os,subprocess,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
RAW=ROOT/'results/raw/prospective_followup_2026_09_08'
STATE=RAW/'finalization_state.json'

def state(value):
    temporary=STATE.with_suffix('.tmp.json');temporary.write_text(json.dumps(value,indent=2)+'\n');temporary.replace(STATE)

def main():
    manifest=json.loads((RAW/'manifest.json').read_text());expected=manifest['episodes']
    while True:
        candidates=list((RAW/'attempts').glob('cell*/finished.json'));paths=[];failures=[]
        for path in candidates:
            try:record=json.loads(path.read_text())
            except json.JSONDecodeError:
                if time.time()-path.stat().st_mtime>60:raise RuntimeError(f'Persistently malformed completion record: {path}')
                continue
            paths.append(path)
            if record['event']!='finished' or record.get('summary',{}).get('terminal_state')=='invalid':failures.append(path.parent.name)
        if failures:
            state({'status':'requires_reconciliation','completed_attempts':len(paths),'failed_cells':failures});raise SystemExit('Campaign failure requires explicit reconciliation')
        state({'status':'waiting_for_campaign','completed_attempts':len(paths),'planned':expected})
        if len(paths)==expected:break
        time.sleep(30)
    python=ROOT/'.venv/posterior/bin/python';env=os.environ.copy();env['OPENBLAS_NUM_THREADS']='1'
    for script in ['analysis/31_polya_gamma_report.py','analysis/35_followup_outcomes.py','analysis/36_make_limitations_report.py','analysis/37_plot_followup.py','scripts/verify_limitations_resolution.py']:
        state({'status':'preparing_completed_evidence','script':script,'completed_attempts':expected})
        with (RAW/(Path(script).stem+'.log')).open('a') as log:
            result=subprocess.run([str(python),str(ROOT/script)],cwd=ROOT,env=env,stdout=log,stderr=subprocess.STDOUT)
        if result.returncode:
            state({'status':'reporting_requires_correction','script':script,'returncode':result.returncode});raise SystemExit(script+' failed')
    state({'status':'evidence_ready_for_manuscript_integration','completed_attempts':expected,'remaining':'Integrate manuscript and disclosures, render and visually verify PDF, build final inventories and release checks. Human review deferred.'})
    print('Completed evidence reports ready for manuscript integration',flush=True)
if __name__=='__main__':main()

#!/usr/bin/env python3
"""Fail on incomplete validation, missing traces, inconsistent claims or changed artifacts."""
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import numpy as np
from rcn.supplementary import digest


def main():
    out=ROOT/'results/derived/validation_2026_09_08'
    def read(path):return json.loads(path.read_text(),parse_constant=lambda x:(_ for _ in ()).throw(ValueError(x)))
    report=read(out/'posterior_validation.json');clock=read(out/'clock_validation.json')
    assert report['original_data_sha256']==digest(ROOT/'results/derived/confirmatory/episodes.parquet')
    assert len(report['paired_simulations'])==10
    assert [p['replicate'] for p in report['paired_simulations']]==list(range(10))
    fits=list(report['fits'].values())+[p['nuts'] for p in report['paired_simulations']]
    assert len(fits)==13
    extra=[f[k] for f in report.get('sampling_fallbacks',{}).values() for k in ['initial','dense']]
    fits=list({f['label']:f for f in fits+extra}.values())
    for fit in fits:
        assert fit['density_max_abs_error']<1e-8
        for i,d in enumerate(fit['attempts']):
            with np.load(out/f"{fit['label']}_attempt{i}.npz") as trace:
                for name in ['beta','log_sd','raw']:
                    assert trace[name].shape[:2]==(4,d['draws_per_chain'])
                    assert trace[name].dtype==np.float64 and np.isfinite(trace[name]).all()
                assert int(trace['diverging'].sum())==d['divergences']
            accepted=d['max_rank_rhat']<1.01 and min(d['min_bulk_ess'],d['min_tail_ess'])>=400 and d['divergences']==0 and d['tree_depth_hits']==0
            assert accepted==d['accepted']
        assert (fit['status']=='fit')==fit['attempts'][-1]['accepted']
        ci=fit['quadrature']['20']['h2_interval']
        assert fit['h2_original_rule_pass']==(fit['status']=='fit' and ci[2]<0 and ci[1]<=-.05)
    assert clock['all_pass'] and len(clock['episodes'])==2
    for e in clock['episodes']:
        assert e['seed']==1302 and e['terminal_state']=='success'
        nodes=e['parameter_readback']['nodes']
        assert len(nodes)==16 and all(n['use_sim_time'] for n in nodes)
        assert {'global_costmap/global_costmap','local_costmap/local_costmap'} <= {n['node'] for n in nodes}
        assert all(s['passes'] and s['messages']>0 for s in e['streams'].values())
    assert digest(ROOT/'results/raw/clock_validation_2026_09_08_v2/attempts.jsonl')==clock['attempt_journal_sha256']
    for inventory in out.glob('clock_validation_*_inventory.json'):
        for p,item in read(inventory).items():
            path=ROOT/p
            assert path.stat().st_size==item['bytes'],p
            assert digest(path)==item['sha256'],p
    for p,h in read(out/'validation_inventory.json')['files'].items():assert digest(ROOT/p)==h,p
    for path in out.glob('*.json'):read(path)
    assert (ROOT/'paper/posterior-clock-validation.md').exists()
    print('Validation verified: 13 posterior fits with retained attempts, 10 paired simulations, two clock-corrected episodes, intact hashes')
if __name__=='__main__':main()

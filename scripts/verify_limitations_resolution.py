#!/usr/bin/env python3
"""Verify completed computational and prospective evidence before reviewer handoff."""
import argparse,json,sys
from collections import Counter,defaultdict
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import numpy as np
from rcn.supplementary import digest

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--computational-only',action='store_true');args=ap.parse_args();d=ROOT/'results/derived/limitations_resolution_2026_09_08';pg=d/'polya_gamma'
    labels=[f'original_fe{i}' for i in [1,2,4]]+[f'simulation_{i:02d}' for i in range(10)]
    for label in labels:
        report=json.loads((pg/(label+'.json')).read_text());diag=report['diagnostics']
        assert report['status']=='fit' and diag['max_rank_rhat']<1.01 and min(diag['min_bulk_ess'],diag['min_tail_ess'])>=400,label
        for chain in range(4):
            trace=np.load(pg/f'{label}_chain{chain}.npz');assert len(trace['samples'])==report['draws_per_chain']
            assert trace['samples'].dtype==np.float64 and np.isfinite(trace['samples']).all() and np.isfinite(trace['log_samples']).all()
            if 'metadata' in trace:
                meta=json.loads(str(trace['metadata']));assert meta['iterations']==len(trace['samples'])+meta['warmup']
    assert json.loads((pg/'independent_agreement.json').read_text())['passed']
    for file in ['development_admission.json','development_geometry_preservation.json','design/development_recheck.json']:
        record=json.loads((d/file).read_text());assert record.get('passed',record.get('admitted')) is True,file
    geometry=json.loads((d/'protected_geometry_v3.json').read_text());assert geometry['all_feasible'] and geometry['scenarios']==864
    manifest=json.loads((d/'prospective_manifest.json').read_text());assert manifest['episodes']==2592 and manifest['maps']==48
    for path,expected in manifest['source_hashes'].items():assert digest(ROOT/path)==expected,path
    relocations=json.loads((d/'route_artifact_relocation.json').read_text())['files']
    frozen=ROOT/'results/raw/prospective_followup_2026_09_08/source'
    mapping_file=frozen/'snapshot_source_paths.json'
    reverse={v:k for k,v in json.loads(mapping_file.read_text()).items()} if mapping_file.exists() else {}
    for path,expected in manifest['layout_hashes'].items():
        current=ROOT/relocations.get(path,{}).get('current_path',path)
        assert digest(current)==expected and digest(frozen/reverse.get(path,path))==expected,path
    assert len({(c['map_id'],c['route_id'],c['shift_family'],c['seed'],c['arm']) for c in manifest['cells']})==2592
    if args.computational_only:print('Computational, development and frozen-input checks passed; prospective completion not asserted');return
    outcomes=json.loads((d/'prospective_outcomes.json').read_text());assert outcomes['status']=='complete' and outcomes['valid_episodes']==2592
    raw=ROOT/'results/raw/prospective_followup_2026_09_08';run_ids=set()
    assert digest(raw/'manifest.json')==digest(d/'prospective_manifest.json')==outcomes['manifest_sha256']
    journal=[json.loads(line) for line in (raw/'completion.jsonl').read_text().splitlines()]
    assert len(journal)==2592 and {row['index'] for row in journal}==set(range(2592))
    assert all(row['returncode']==0 for row in journal)
    assert len(list((raw/'attempts').glob('cell*/started.json')))==2592
    assert len(list((raw/'attempts').glob('cell*/finished.json')))==2592
    terminals=Counter();arm_counts=Counter();collisions={}
    for i,cell in enumerate(manifest['cells']):
        directory=raw/'attempts'/f'cell{i:04d}';record=json.loads((directory/'finished.json').read_text());assert record['cell']==cell and record['event']=='finished'
        assert record['recording_complete'] and not record['source']['dirty']
        for field in ['map_id','route_id','shift_family','severity','seed']:assert record['summary'][field]==cell[field],(i,field)
        assert record['summary']['terminal_state']!='invalid';run_id=record['summary']['run_id'];assert run_id not in run_ids;run_ids.add(run_id)
        terminals[(cell['arm'],record['summary']['terminal_state'])]+=1;arm_counts[cell['arm']]+=1
        collisions[(cell['map_id'],cell['route_id'],cell['shift_family'],cell['seed'],cell['arm'])]=int(record['summary']['collision'])
        clock=json.loads((directory/'clock_parameters.json').read_text());assert clock['complete']
        assert len(clock['nodes'])==len({n['node'] for n in clock['nodes']})==16
        assert all(n['use_sim_time'] is True for n in clock['nodes'])
        measurement=json.loads((directory/'measurements.json').read_text());assert measurement['status']=='measured'
        assert measurement['analysis_sha256']==digest(frozen/'analysis/32_followup_measurements.py')
        assert not measurement['missing_topics'] and measurement['mcap_bytes']>0
        assert digest(directory/'bags'/run_id/'metadata.yaml')==measurement['metadata_sha256']
    assert dict(terminals)=={(r['arm'],r['terminal_state']):r['episodes'] for r in outcomes['terminal_outcomes']}
    for row in outcomes['arm_outcomes']:
        assert row['episodes']==arm_counts[row['arm']]==864
        assert row['collisions']==terminals[(row['arm'],'collision')]
        assert row['successes']==terminals[(row['arm'],'success')]
    by_map=defaultdict(list)
    for key,value in collisions.items():
        if key[-1]=='s3_u025':by_map[key[0]].append(value-collisions[(*key[:-1],'s3_u0')])
    means=np.array([np.mean(values) for values in by_map.values()]);assert len(means)==48
    from scipy.stats import t
    estimate=float(means.mean());half_width=float(t.ppf(.975,47)*np.std(means,ddof=1)/np.sqrt(48))
    primary=outcomes['comparisons'][0]['primary_interval']
    np.testing.assert_allclose(primary['interval'],[estimate-half_width,estimate,estimate+half_width],rtol=0,atol=1e-12)
    assert primary['threshold_pass']==bool(estimate<=-.05 and estimate+half_width<0)
    print('All 13 independent posterior fits, development evidence and 2,592 prospective episodes verified')
if __name__=='__main__':main()

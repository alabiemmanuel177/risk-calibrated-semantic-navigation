#!/usr/bin/env python3
"""Reconcile prospective outcomes and paired behavior without altering raw evidence."""
import argparse,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import numpy as np
import pandas as pd
from scipy.spatial import cKDTree
from rcn.supplementary import write_json,digest
from rcn.followup_statistics import paired_map_interval


def path_distance(a,b):
    if not a or not b:return None
    a,b=np.asarray(a),np.asarray(b)
    distances=np.r_[cKDTree(a).query(b)[0],cKDTree(b).query(a)[0]]
    return float(np.quantile(distances,.95))


def metrics(measurement):
    result={k:measurement[k] for k in ['mean_recorded_odom_speed','mean_recorded_commanded_speed','hazard_circle_clearance_m']}
    for name,g in measurement['costmaps'].items():
        result[name+'_final_mean_soft_cost']=g['final_soft_cost_sum']/g['final_cells'] if g['final_cells'] else None
        result[name+'_plan_mean_soft_cost']=g['plan_soft_cost_sum']/g['plan_cells'] if g['plan_cells'] else None
    for name,g in measurement['projected_risk_grids'].items():
        result[name.split('/')[-1]+'_mean_known_risk']=g['risk_sum']/100/g['known_cells'] if g['known_cells'] else None
    return result


def summarize(values):
    x=np.asarray([v for v in values if v is not None],dtype=float);x=x[np.isfinite(x)]
    return {'n':len(x),'mean':float(x.mean()) if len(x) else None,'median':float(np.median(x)) if len(x) else None,'range':[float(x.min()),float(x.max())] if len(x) else None}


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--raw',type=Path,default=ROOT/'results/raw/prospective_followup_2026_09_08');ap.add_argument('--allow-incomplete',action='store_true');args=ap.parse_args()
    manifest=json.loads((args.raw/'manifest.json').read_text());rows=[];records={};problems=[];run_ids=set()
    for i,cell in enumerate(manifest['cells']):
        directory=args.raw/'attempts'/f'cell{i:04d}';final=directory/'finished.json'
        if not final.exists():continue
        record=json.loads(final.read_text())
        if record['cell']!=cell:raise ValueError('Cell mismatch')
        summary=record.get('summary')
        if not summary or record['event']!='finished' or summary['terminal_state']=='invalid':problems.append({'index':i,'reason':record.get('error',summary.get('invalid_reason') if summary else 'missing summary')});continue
        if summary['run_id'] in run_ids:raise ValueError('Duplicate episode ID')
        run_ids.add(summary['run_id'])
        measurement=json.loads((directory/'measurements.json').read_text());clock=json.loads((directory/'clock_parameters.json').read_text())
        if measurement['status']!='measured' or not clock['complete']:raise ValueError('Invalid evidence')
        row=cell|summary|metrics(measurement)|{'index':i};rows.append(row);records[i]=measurement
    complete=len(rows)==manifest['episodes'] and not problems
    if not complete and not args.allow_incomplete:raise SystemExit(f'Campaign incomplete: {len(rows)}/{manifest["episodes"]}, {len(problems)} invalid')
    report={'status':'complete' if complete else 'incomplete','planned_episodes':manifest['episodes'],'valid_episodes':len(rows),'invalid_attempts':problems,'manifest_sha256':digest(args.raw/'manifest.json'),'scope':'Separate prospective simulated arm comparison; does not replace frozen H2 or establish physical-robot transfer','comparisons':[]}
    known={(r['map_id'],r['route_id'],r['shift_family'],r['seed'],r['arm']):float(r['collision']) for r in rows}
    bounds={}
    for cell in manifest['cells']:
        if cell['arm']!='s3_u0':continue
        key=(cell['map_id'],cell['route_id'],cell['shift_family'],cell['seed'])
        treatment=known.get((*key,'s3_u025'));control=known.get((*key,'s3_u0'))
        bounds.setdefault(cell['map_id'],[]).append([(0 if treatment is None else treatment)-(1 if control is None else control),(1 if treatment is None else treatment)-(0 if control is None else control)])
    map_bounds=[np.mean(v,axis=0) for v in bounds.values()]
    report['primary_missing_outcome_bounds']=np.mean(map_bounds,axis=0).tolist()
    report['missing_bound_scope']='Logical bounds on the realized equal-map contrast, assigning every unknown binary outcome its best/worst value; not population uncertainty intervals'
    frame=pd.DataFrame(rows)
    if len(frame):
        keys=['map_id','route_id','shift_family','severity','seed']
        report['arm_outcomes']=[{'arm':arm,'episodes':len(g),'collisions':int(g.collision.sum()),'successes':int(g.success.sum()),'maps':g.map_id.nunique()} for arm,g in frame.groupby('arm')]
        report['terminal_outcomes']=[{'arm':arm,'terminal_state':state,'episodes':len(g)} for (arm,state),g in frame.groupby(['arm','terminal_state'])]
        report['condition_outcomes']=[{'arm':arm,'family':family,'episodes':len(g),'collisions':int(g.collision.sum())} for (arm,family),g in frame.groupby(['arm','shift_family'])]
        report['recording_diagnostics']={
            'header_clock_p95_gap_s':summarize([m['clock_alignment']['p95_nearest_clock_gap_s'] for m in records.values()]),
            'outside_recorded_clock_window_headers':sum(m['clock_alignment']['outside_recorded_clock_window'] for m in records.values()),
            'scope':'Per-episode in-window header alignment; old latched headers outside the recorded clock window are counted separately.'}
        report['fusion_by_arm']=[]
        for arm,group in frame.groupby('arm'):
            for costmap in ['global_costmap','local_costmap']:
                measurements=[records[int(i)]['costmaps'][costmap] for i in group['index']]
                totals={key:sum(m[key] for m in measurements) for key in [
                    'paired_fusion_frames','aligned_final_frames','semantic_raised_cells',
                    'semantic_raised_cells_final_above_semantic',
                    'semantic_raised_cells_final_equal_semantic',
                    'semantic_raised_cells_final_below_semantic']}
                matched=sum(totals['semantic_raised_cells_final_'+kind+'_semantic'] for kind in ['above','equal','below'])
                report['fusion_by_arm'].append({'arm':arm,'costmap':costmap,**totals,
                    'matched_semantic_raised_cell_observations':matched,
                    'matched_at_or_above_semantic_fraction':(totals['semantic_raised_cells_final_above_semantic']+totals['semantic_raised_cells_final_equal_semantic'])/matched if matched else None})
        report['fusion_scope']='Repeated cell-frame observations, not independent cells or isolated uncertainty penalties. Semantic raises include the baseline semantic contribution. Final matching covers only matched frames; inflation can impose equal or greater costs independently.'
        for treatment,control in [('s3_u025','s3_u0'),('s3_generic','s3_u0'),('s3_u025','s3_generic')]:
            pairs=frame[frame.arm==treatment].merge(frame[frame.arm==control],on=keys,suffixes=('_t','_c'),validate='one_to_one')
            if not len(pairs):continue
            delta=pairs.collision_t.astype(float)-pairs.collision_c.astype(float);map_delta=delta.groupby(pairs.map_id).mean()
            comparison={'contrast':f'{treatment} minus {control}','complete_pairs':len(pairs),'maps':len(map_delta),'collision_improvements':int((delta<0).sum()),'collision_worsenings':int((delta>0).sum()),'map_collision_differences':map_delta.to_dict(),'mean_map_collision_difference':float(map_delta.mean()),'behavior':{}}
            if treatment=='s3_u025' and control=='s3_u0' and complete:
                comparison['primary_interval']=paired_map_interval(map_delta.to_numpy())
            comparison['trajectory_symmetric_p95_distance_m']=summarize([path_distance(records[int(r.index_t)]['ground_truth_trajectory_xy'],records[int(r.index_c)]['ground_truth_trajectory_xy']) for r in pairs.itertuples()])
            both=pairs.success_t & pairs.success_c
            for metric in ['path_length_m','duration_s','spl','minimum_clearance_m',*metrics(records[int(pairs.iloc[0].index_t)]).keys()]:
                a=pd.to_numeric(pairs[metric+'_t'],errors='coerce');b=pd.to_numeric(pairs[metric+'_c'],errors='coerce')
                comparison['behavior'][metric]={'all_complete_pairs':summarize((a-b).tolist()),'both_successful':summarize((a[both]-b[both]).tolist())}
            report['comparisons'].append(comparison)
    report['interpretation_limits']='Secondary behavior summaries are descriptive, not multiplicity-controlled tests. Path length and duration in failed episodes are truncated by termination; both-successful comparisons condition on outcome. Sensor clearance is LiDAR-based; hazard-circle clearance is a geometric proxy. Costmap averages depend on recording duration and observed cells.'
    write_json(ROOT/'results/derived/limitations_resolution_2026_09_08/prospective_outcomes.json',report);print(report['status'],len(rows),flush=True)
if __name__=='__main__':main()

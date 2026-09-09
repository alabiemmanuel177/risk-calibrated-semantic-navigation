#!/usr/bin/env python3
"""Summarize completed posterior and live-clock validation, without changing originals."""
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from rcn.supplementary import write_json, digest, load_analysis
from statsmodels.stats.proportion import proportion_confint
OUT=ROOT/'results/derived/validation_2026_09_08'


def interval(values):return '['+', '.join(f'{100*v:.3f}' for v in values)+']'


def main():
    report=json.loads((OUT/'posterior_validation.json').read_text())
    numerical=json.loads((OUT/'numerical_validation.json').read_text())
    clock=json.loads((OUT/'clock_validation.json').read_text())
    if len(report.get('paired_simulations',[]))!=10 or not clock['all_pass']:
        raise ValueError('Required validation incomplete')
    for fit in list(report['fits'].values())+[p['nuts'] for p in report['paired_simulations']]:
        if fit['status']!='fit':
            path=OUT/(fit['label']+'_dense.json')
            if len(fit['attempts'])!=2 or not path.exists():
                raise ValueError('Required sampling fallback incomplete: '+fit['label'])
    fallbacks=report.get('sampling_fallbacks',{})
    for key,fit in list(report['fits'].items()):
        path=OUT/(fit['label']+'_dense.json')
        if fit['status']!='fit' and path.exists():
            dense=json.loads(path.read_text());fallbacks[fit['label']]={'initial':fit,'dense':dense}
            if dense['status']=='fit':report['fits'][key]=dense
    for paired in report['paired_simulations']:
        fit=paired['nuts'];path=OUT/(fit['label']+'_dense.json')
        if fit['status']!='fit' and path.exists():
            dense=json.loads(path.read_text());fallbacks[fit['label']]={'initial':fit,'dense':dense}
            if dense['status']=='fit':paired['nuts']=dense
    report['sampling_fallbacks']=fallbacks
    # Normalize the named original-rule field to the original 20-node integration.
    for fit in list(report['fits'].values())+[p['nuts'] for p in report['paired_simulations']]+[f[k] for f in fallbacks.values() for k in ['initial','dense']]:
        ci=fit['h2_interval'];ci20=fit['quadrature']['20']['h2_interval']
        fit['h2_threshold_rule_pass_160_nodes']=bool(ci[2]<0 and ci[1]<=-.05)
        fit['h2_threshold_rule_pass_20_nodes']=bool(ci20[2]<0 and ci20[1]<=-.05)
        fit['h2_original_rule_pass']=fit['status']=='fit' and fit['h2_threshold_rule_pass_20_nodes']
        write_json(OUT/(fit['label']+'.json'),fit)
    power=load_analysis('19_actual_rule_power.py')
    report['simulation_summary']={m:power.summarize([p[m] for p in report['paired_simulations']],.05) for m in ['nuts','vb']}
    for method,summary in report['simulation_summary'].items():
        fit=[p[method] for p in report['paired_simulations'] if p[method]['status']=='fit']
        covered=sum(f['h2_interval'][0]<=-.05<=f['h2_interval'][2] for f in fit)
        summary['coverage_count']=covered
        summary['coverage_wilson_95_interval']=list(proportion_confint(covered,len(fit),method='wilson')) if fit else None
    common=[p for p in report['paired_simulations'] if p['nuts']['status']=='fit' and p['vb']['status']=='fit']
    report['common_usable_ids']=[p['replicate'] for p in common]
    report['common_usable_summary']={m:power.summarize([p[m] for p in common],.05) for m in ['nuts','vb']} if common else {}
    report['mean_paired_interval_width_ratio_nuts_over_vb']=sum((p['nuts']['h2_interval'][2]-p['nuts']['h2_interval'][0])/(p['vb']['h2_interval'][2]-p['vb']['h2_interval'][0]) for p in common)/len(common) if common else None
    write_json(OUT/'posterior_validation.json',report)
    text='''# Full-posterior and clock validation

Post-hoc local supplement, 8 September 2026. Original data, preregistration and
confirmatory estimator remain preserved. These analyses assess the reporting
revision; they do not retrospectively make a new confirmatory test.

## Full-posterior estimation

The same logistic likelihood and Normal priors were fit using four-chain
noncentered NumPyro NUTS. Identical repeated-design rows were aggregated to
Binomial counts; a numerical joint-density test checks equivalence to the original
Bernoulli model, including normalization and the noncentered Jacobian. Each first
attempt used 1,500 warmup and 2,000 retained draws per chain. A prespecified failed
fit receives one attempt with 3,000 warmup and 4,000 retained draws at target acceptance 0.99; all attempts and
traces are retained. After failures, one documented full-mass-matrix fallback uses
3,000 warmup and 4,000 retained draws at acceptance 0.99, retaining the same target distribution.
Successful fallbacks are selected by diagnostics alone. Initial runs used vectorized
chains; later runs use parallel CPU devices. Acceptance requires rank R-hat below 1.01, bulk/tail ESS at
least 400, no divergences and no maximum-tree-depth hits. These diagnostics assess
sampling, not model correctness or frequentist coverage.

Intervals below are 2.5th, 50th and 97.5th posterior percentiles, in percentage
points, standardized over the same 18 shift conditions and new map/route effects.
The displayed NUTS intervals use 160 quadrature nodes. The original VB H2 interval
was [-1.006, -0.079, 0.948].

| Fixed-effect prior SD | Sampling status | H2 interval (pp) | H4 slope interval (pp/severity) |
|---|---|---|---|
'''
    for fe in [2,1,4]:
        f=report['fits'][f'original_fe{fe}'];good=f['status']=='fit'
        text+=f"| {fe} | {f['status']} ({f.get('mass_matrix','diagonal')}) | {interval(f['h2_interval']) if good else 'Not interpreted'} | {interval(f['h4_interval']) if good else 'Not interpreted'} |\n"
    text+='\n'
    for fe in [2,1,4]:
        f=report['fits'][f'original_fe{fe}']
        for i,d in enumerate(f['attempts']):
            text+=f"Prior SD {fe}, attempt {i+1}: maximum rank R-hat {d['max_rank_rhat']:.4f}, minimum bulk ESS {d['min_bulk_ess']:.0f}, minimum tail ESS {d['min_tail_ess']:.0f}, {d['divergences']} divergences, {d['tree_depth_hits']} tree-depth hits.\n\n"
    for label,attempts in fallbacks.items():
        for kind,f in attempts.items():
            for i,d in enumerate(f['attempts']):
                text+=f"{label}, {kind} attempt {i+1}: R-hat {d['max_rank_rhat']:.4f}, minimum bulk/tail ESS {d['min_bulk_ess']:.0f}/{d['min_tail_ess']:.0f}, divergences {d['divergences']}, tree-depth hits {d['tree_depth_hits']}; accepted={d['accepted']}.\n\n"
    text+='''The broad-prior diagonal and dense attempts did not meet the acceptance criteria.
The original-prior full posterior is appreciably wider than the variational
approximation and still does not support H2 or H4. This shows that the approximate
uncertainty matters; optimizer convergence was insufficient evidence. Neither a
failed sensitivity fit nor an interval crossing zero establishes equivalence.

## Numerical integration and predictive checks

'''
    for fe,row in numerical['original'].items():
        high=row['integration']['1280'];checks=row['predictive_checks']['groups']
        text+=f"Prior SD {fe}: at 1,280 nodes H2 is {interval(high['h2_interval'])} pp; the largest draw-level difference from 640 nodes is {100*high['max_abs_h2_draw_difference_from_previous']:.4f} pp. {sum(g['observed_outside_95_interval'] for g in checks)}/{len(checks)} observed group counts fall outside conditional predictive 95% intervals. These checks reuse the observed maps/routes and are not external validation.\n\n"
    text+='''High-order integration tests separate numerical approximation from posterior
approximation. Draw-level tail discrepancies need not imply a changed aggregate
interval, and stable quadrature does not repair a biased estimator.

## Paired simulation diagnostic

The first ten already specified pilot simulations at a five-percentage-point true
reduction were refit with NUTS and compared with their retained VB results. The
sampling target, priors, generating parameters and datasets match between methods;
the original five-percentage-point and upper-bound decision thresholds are retained.
Decision counts use 20-node integration; NUTS coverage and bias below use 160 nodes.
Failed sampling diagnostics are counted as nonpasses and excluded from conditional
coverage/bias. Conditional coverage among accepted fits can differ from all-run
performance, especially if difficult datasets fail sampling. This is a small
diagnostic, not a revised power claim.

| Method | Usable fits | Covers nominal -5 pp | Coverage 95% Wilson interval | Mean RD (pp) | Bias (pp) | Threshold passes |
|---|---|---|---|---|---|---|
'''
    for method,s in report['simulation_summary'].items():
        bounds=s['coverage_wilson_95_interval']
        text+=f"| {method.upper()} | {s['estimable']}/10 | {s['coverage_count']}/{s['estimable']} | {100*bounds[0]:.1f}% to {100*bounds[1]:.1f}% | {100*s['mean_estimated_risk_difference']:.3f} | {100*s['risk_difference_bias']:.3f} | {s['passes']}/10 |\n"
    if common:
        a=report['common_usable_summary']['nuts'];b=report['common_usable_summary']['vb']
        text+=f"\nRestricting both methods to the same usable dataset IDs {report['common_usable_ids']}, mean RD is {100*a['mean_estimated_risk_difference']:.3f} pp for NUTS and {100*b['mean_estimated_risk_difference']:.3f} pp for VB. The mean paired interval-width ratio (NUTS/VB) is {report['mean_paired_interval_width_ratio_nuts_over_vb']:.2f}. This matched subset is small and selected by sampling diagnostics.\n"
    if numerical.get('simulation_random_sd'):
        for name,truth in numerical['generating_random_sd'].items():
            medians=[v[name][1] for v in numerical['simulation_random_sd'].values()]
            text+=f'\nThe generating {name} SD is {truth:.3f}; usable-fit posterior medians range from {min(medians):.3f} to {max(medians):.3f}. This is an estimation diagnostic, not an isolated causal explanation of bias.\n'
    vbhigh=sum(r['covers_nominal_truth'] for r in numerical['paired_vb'])
    text+=f"\nReintegrating the same VB posterior approximation at 160 nodes covers nominal truth in {vbhigh}/10 cases. High-order integration gives the generating RD as {100*numerical['simulation_true_rd_high_order']:.6f} pp, checking the original 50-node target calibration.\n"
    text+='''
At a true effect exactly on the five-point cutoff, passing the point-estimate
requirement is itself uncertain; a high pass rate can reflect bias. Ten replicates
cannot establish nominal 95% coverage. Fixed pilot parameters omit
parameter-estimation uncertainty; three maps and eighteen routes limit variance
estimation. This comparison can reveal approximation sensitivity but cannot assign
all residual bias to one cause. The earlier 50-replicate VB coverage of 68% at the
five-point reduction remains a caution against quoting its 90% pass rate as reliable
prospective power. A future design needs independent layouts and fresh simulations
of its finalized estimator and decision rule.

## Prospective clock repair

The original post-activation clock switch omitted the global and local costmap
child nodes. The follow-up wrapper now sets and reads back use_sim_time on all 16
Nav2 nodes before any goal and records /clock. Both fresh clean seed-1302 episodes
succeeded. In each arm, all 12 global audit maps, 62 local audit maps and 9 plans
were within 0.003 seconds of their nearest received simulation-clock sample. This
supports the local clock repair, not safety efficacy or broader clock performance.

The original eight mechanism episodes remain unchanged and retain their explicitly
approximate receipt-clock alignment. One earlier seed-1300 infrastructure attempt
was interrupted because its temporary audit overlay was absent; its journal and
source bundle are retained. The extension was rebuilt before the fresh pair.

## Reproduction and provenance

Install requirements-posterior.txt in an isolated environment that also has the
project's analysis dependencies. Run analysis/22_posterior_validation.py, then
analysis/26_dense_posterior_fallback.py for failed fits, then
analysis/24_numerical_validation.py. Source scripts/env.sh for
analysis/23_validate_clock_bags.py. Generate this report with
analysis/25_make_validation_report.py. Saved NPZ traces retain chain boundaries,
parameters, energy, divergence flags and trajectory lengths. JSON reports, source
snapshots, bag inventories and failed attempts are retained separately under
results/derived/validation_2026_09_08 and results/raw/clock_validation_2026_09_08*.

Sampling implementation: [NumPyro MCMC documentation](https://num.pyro.ai/en/stable/mcmc.html).
Approximation under comparison: [statsmodels fit_vb documentation](https://www.statsmodels.org/stable/generated/statsmodels.genmod.bayes_mixed_glm.BinomialBayesMixedGLM.fit_vb.html).
Human review remains deferred at the author's request.
'''
    (ROOT/'paper/posterior-clock-validation.md').write_text(text)
    files=[*OUT.glob('*.json'),*OUT.glob('*.npz'),*(ROOT/'analysis').glob('2[2-6]_*.py'),ROOT/'rcn/followup_clock.py',ROOT/'docs/review/posterior-clock-validation-plan.md',ROOT/'requirements-posterior.txt',ROOT/'paper/posterior-clock-validation.md',ROOT/'scripts/verify_posterior_clock_validation.py',ROOT/'scripts/run_mechanism_pilot.py',ROOT/'scripts/create_mechanism_snapshot.py',ROOT/'tests/test_followup_clock.py',ROOT/'tests/test_posterior_density.py']
    write_json(OUT/'validation_inventory.json',{'files':{str(p.relative_to(ROOT)):digest(p) for p in files if p.name!='validation_inventory.json'}})
    print('Validation report written')
if __name__=='__main__':main()

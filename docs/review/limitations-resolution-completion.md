# Limitation-resolution evidence and reproduction

The separate prospective campaign completed on 9 September 2026: 2,592 valid
recordings, 48 new maps, 864 matched scenarios and three fixed ensemble arms.
There were no invalid, excluded or replaced protected attempts. Valid recordings
include unsuccessful navigation; all terminal outcomes remain in the analysis.
The original confirmatory results and preregistration are preserved separately.

## Resolution of the six requested improvements

| Concern | Completed response | Evidence |
|---|---|---|
| Collisions concentrated in novelty and too few maps | Original concentration made explicit; added 48 independent layouts with development-admitted low hazards and intermediate difficulty | `paper/manuscript.md` sections 4.9 and 6; `prospective_manifest.json`, `development_admission.json`, three retained geometry audits |
| Proxy power misinterpreted | Withdrew 84.18% actual-criterion power claim; ran actual-rule stress checks and separate design-based simulations with an exact practical-benefit rule | Original supplements; `design/` and `design/development_recheck.json` |
| Invalid BH inputs | Withdrew unsupported FDR interpretation; retained H3's unadjusted interval finding; specified one primary prospective contrast | `corrected_navigation_reporting.json` in the earlier supplementary directory; prospective manifest |
| Weak posterior diagnostics | Independent Pólya–Gamma computation passed diagnostics for all 13 fits; NUTS agreement, predictive checks, prior and quadrature sensitivity, exact checkpoint continuation checked | `polya_gamma/validation_summary.json`, `independent_agreement.json`, all final and failed traces |
| Ensemble/calibration/disagreement confounded | Held ensemble, temperature and scaling fixed; compared lambda 0, lambda 0.25 and a uniform generic-cost control | Frozen runtime bundle, configs, 2,592 per-attempt records |
| Raw disagreement mistaken for deployed insignificance | Exact same-frame pixel counterfactuals; projected risk, semantic fusion, final costs, recent-plan exposure, speeds, trajectories and clearance recorded and analyzed | `same_frame_penalty.json`, `prospective_outcomes.json`, complete MCAP recordings and supplement tables |

New derived evidence is under `results/derived/limitations_resolution_2026_09_08/`.
The development and prospective raw directories are
`results/raw/followup_development_2026_09_08/` and
`results/raw/prospective_followup_2026_09_08/`.

## Findings and remaining scope limits

The primary disagreement-minus-zero collision difference is +1.736 percentage
points (95% Student-t working interval +0.002 to +3.470). Disagreement produced
194 collisions versus 179 without the penalty, out of 864 episodes each; the generic
control produced 215. The five-point practical-benefit criterion was not met.
The lower interval bound is barely above zero and does not support a broad harm claim.
Costs and behavior changed, so an inactive deployed penalty is not the explanation.

All three original-data prior settings and ten simulated datasets now have usable
independent posterior fits. Prior sensitivity and simulation bias remain: coverage
is 7/10 despite 10/10 criterion passes. These checks do not establish reliable power
or universal posterior calibration.

Physical-robot transfer, other architectures/planners, and broad naturalistic hazard
coverage remain explicit boundaries of this completed simulation study. They are not
experiments represented as completed. The 90-second video and original figures 1-6
describe the original campaign; the revised manuscript and Figure 7 include the new
study. New artifacts remain local and unpublished; the existing DOI is unchanged.

## Reproduce and verify

Use an isolated Python environment with `requirements-followup.txt`. Source
`scripts/env.sh` for ROS-dependent checks. The exact analysis environment is recorded
in `analysis_environment.json`; the ROS/runtime environment and shared-library hashes
are in the prospective raw directory. The archived runtime snapshot commit is
`368eb083f2bc902c89da2dc002dd32aab8f88a15`, with a self-contained source Git bundle.
Protected route files were relocated in the working tree to `configs/followup/routes`
to preserve original G6 file discovery; hashes and original runtime paths are recorded
in `route_artifact_relocation.json`.

To regenerate reports from completed evidence before sealing an inventory:

```bash
.venv/posterior/bin/python analysis/30_sampler_agreement.py
.venv/posterior/bin/python analysis/31_polya_gamma_report.py
.venv/posterior/bin/python analysis/35_followup_outcomes.py
.venv/posterior/bin/python analysis/36_make_limitations_report.py
.venv/posterior/bin/python analysis/37_plot_followup.py
.venv/posterior/bin/python scripts/verify_limitations_resolution.py
```

For a fresh sampler reproduction in a separate copy of the evidence, use
`analysis/29_polya_gamma_validation.py --all --draws 32000`, then
`--label original_fe4 --draws 128000`. Initial 8,000-draw and failed Hamiltonian
attempts are historical evidence and must remain retained. A lower draw request does
not justify overwriting a completed chain. Do not rerun live episodes into the sealed
raw directory: the runner deliberately refuses to overwrite attempted cells.

`scripts/inventory_limitations_resolution.py` seals raw/derived evidence only after
complete reconciliation; `--verify` recomputes its hashes and detects file-set changes.
The separate `publication_inventory.json` binds final source and publication files
to that evidence inventory. Regeneration should use a separate copy so the sealed
evidence remains verifiable.

## Final validation

The final suite passed all 280 tests. The complete follow-up verifier reconciled
2,592 journal entries and unique attempts, all terminal counts, frozen inputs, bag
metadata, 16 simulation-time parameters per episode, and all 13 posterior fits.
It independently reconstructed the primary map-level interval from raw outcomes.
Both earlier supplementary verifiers passed again, preserving original frozen inputs
and the retained failed sampling attempts. The Week 12 release checks passed.

The revised PDF has 24 pages. Every final rendered page was visually inspected;
no clipping, overlap or missing figures was found, and no extracted word bounds lie
outside the page. Historical supplements have explicit stage notices while their
source files remain unchanged. Portfolio local links and image targets resolve.
`final_verification.json` records these checks and the final PDF checksum.

The evidence inventory contains 125,529 files totaling 13,173,608,056 bytes, including
raw bags, per-attempt logs, source bundles, runtime binaries and retained sampler
attempts. It deliberately excludes mutable supervisor status, top-level reporting
logs, Git internals, caches and symlinks. Verify it with the command above. The
separate publication inventory binds source and dissemination artifacts to this
evidence inventory; verify it with
`python3 scripts/inventory_followup_publication.py --verify`.

Human review has not been performed or solicited during this work. The six agreed
pre-review improvements are complete within the stated simulation-study scope.

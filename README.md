# Better Calibration Without Demonstrated Safety Gains: Risk-Calibrated Semantic Navigation Under Distribution Shift

A robot should not treat every semantic prediction as equally trustworthy. This study
converts calibrated perception uncertainty into navigation cost and tests whether that
intervention improves closed-loop behavior under distribution shift.

Full protocol: [`docs/protocol.md`](docs/protocol.md). Read it before writing code.
Long-running campaign recovery and operator controls: [`docs/operations.md`](docs/operations.md).

The experimental gates are complete. The Week 12 publication package is available as a
[technical preprint](paper/risk-calibrated-semantic-navigation.pdf),
[portfolio case study](portfolio/index.html), [90-second demo](paper/video/risk_calibrated_nav_demo_90s.mp4),
and [tiered release specification](release/README.md). The source repository is published
at [GitHub](https://github.com/alabiemmanuel177/risk-calibrated-semantic-navigation);
the confirmatory core dataset is archived at
[Zenodo DOI 10.5281/zenodo.22181941](https://doi.org/10.5281/zenodo.22181941).
The supplied second-round anonymous review recommends **Accept**; see the
[review disposition](docs/review/review-disposition.md). Editorial acceptance is not
recorded. See the
[publication checklist](release/RELEASE_CHECKLIST.md).

**Human review:** the [review guide](docs/review/reviewer-packet.md),
[downloadable packet](release/human-review-2026-09-09.zip),
[blank feedback form](docs/review/human-review-form.md) and
[invitation draft](docs/review/review-invitation.md) are prepared. The packet includes
all 2,592 follow-up episode summaries and a standalone arithmetic verifier. A supplied
anonymous review recommended Minor Revision; the [response](docs/review/response-to-reviewer.md)
adds exact paired sensitivities, a map bootstrap, aggregate failures and mechanism
clarification. The supplied second-round review now recommends Accept; editorial acceptance is not claimed. See the
[data availability guide](release/human-review/README.md) for what is in GitHub and
what still requires access to the local raw archive.

## Status

| Gate | Description | State |
| --- | --- | --- |
| G0 | Environment: fresh setup launches a headless smoke test | PASSED 2026-08-24 |
| G1 | Baseline: S0 >= 90% success on clean validation routes | PASSED 2026-08-24: 17/18 (94.4%); legacy collision values are not evidence |
| G2 | Logging: every run has complete provenance and terminal state | PASSED 2026-08-25 under measurement v2: 57/57 treatment rows exact, complete and schema-valid; collision endpoint exercised |
| G3 | Perception: model beats trivial baseline, calibration evaluable | PASSED; five-member paired Gazebo mIoU 0.7777 vs 0.0658 baseline; S3 ECE 0.0572 -> 0.0450 and NLL 0.3548 -> 0.3129 |
| G4 | Integration: risk cost monotonic, hard obstacle safety preserved | PASSED 2026-08-24 (live): dual-frame grids at 10.72 Hz; correct global/local consumers; committed S3 development route succeeded without collision |
| G5 | Pilot: campaign runs unattended, analysis detects injected fixtures | PASSED 2026-08-27: all 3,648 v1.25 rows complete, unique, schema-valid and exclusion-reconciled; exact journal/process audit passed |
| G6 | Confirmatory freeze: manifest and analysis plan timestamped | PASSED 2026-08-27: protocol v2.0, 6,840-row manifest, models, thresholds, exclusions and analysis code hash-locked before protected execution |
| G7 | Release: independent rerun regenerates key result table | PASSED 2026-08-30: clean-clone H1-H4 JSON and all key-table artifacts byte-identical; v2.2 execution deviation disclosed |

Update this table only when the gate's evidence exists. Do not advance on optimism.

## Confirmatory result

The manifest-scoped campaign produced 6,840/6,840 unique schema-valid rows. Twenty
prespecified infrastructure-invalid rows are reconciled to the append-only ledger, so
6,820 rows enter analysis. H1 calibration passes and H3 meets its unadjusted clean-SPL interval criterion; H2's
5-point collision-reduction claim and H4's severity-slope claim do not pass. The
balanced replacement, originally eligible, and execution-integrity sensitivity sets
agree on every hypothesis decision.

The post-campaign audit also found three journal-proven automatic reexecutions after an
unclean shutdown made the first writes non-durable. Surviving result coverage is exact,
but execution-attempt exact once is not. Protocol v2.2 preserves that evidence and
drops the three affected matched strata across all systems as a mandatory sensitivity.
The teardown audit also records post-snapshot nonzero process exits in 442 runs (mostly
the known Gazebo bridge allocator defect); no valid row has a pre-snapshot process
death, and these defects are retained rather than reclassified.

## Quick start

```bash
./scripts/setup_workstation.sh     # installs Gazebo Harmonic, Nav2, ros_gz (needs sudo)
make build                         # colcon build
make smoke                         # one headless S0 episode, writes results/derived/smoke.parquet
make manifest CAMPAIGN=shift_validation_v1_6  # precision-safe treatment check
./scripts/freeze_config.sh shift_validation_v1_6
make campaign MANIFEST=manifests/shift_validation_v1_6.csv WORKERS=3 DOMAIN_BASE=60
# After validation evidence freezes all six families:
make manifest CAMPAIGN=pilot_v1_6  # corrected 3,648-episode development/validation pilot
make campaign MANIFEST=manifests/pilot_v1_6.csv WORKERS=3 DOMAIN_BASE=60
make validate                      # check logs for missing/duplicate runs
make analyse                       # regenerate every table and figure
make inventory                     # checksum the external release dataset
make publication-assets            # publication figures and exact 90-second video
make week12-verify                 # validate every local Week 12 deliverable
```

## System variants

| ID | System | Uncertainty use |
| --- | --- | --- |
| S0 | Classical Nav2, LiDAR occupancy only | none |
| S1 | Semantic Nav2, expected hazard from raw class probabilities | uncalibrated |
| S2 | Semantic Nav2, temperature-scaled | calibrated cost, no ensemble |
| S3 | Risk-calibrated semantic navigation | calibrated + ensemble disagreement adds cost |
| S4 | Withdrawn before G6 | no distinct recovery controller was admitted; absent from confirmatory manifest |

All variants share identical maps, routes, velocity limits, localisation, planner family
and controller family. Only the prespecified treatment component changes.

## Non-negotiables

1. Simulator ground truth is evaluation-only. It never reaches the planner.
2. Temperature and risk weights are fit on validation maps only.
3. `data/test/` is never used for tuning. See the warning file in that directory.
4. No episode is manually rerun or deleted. Invalid episodes follow the frozen rules in
   the protocol, section 10, and are recorded in `results/exclusions.log`. The three
   automatic recovery reexecutions discovered post-campaign are disclosed by protocol
   v2.2 and are never represented as execution-level exact once.
5. Every result row resolves to a committed config hash and model checkpoint hash.

`make analyse` is hard-scoped to `manifests/confirmatory.csv`; it must never pool raw
rows from eligibility, smoke, aborted, pilot, and confirmatory campaigns. The completed
v1.25 pilot rows use measurement contract 2.0. Release validation must apply the v2
schema defaults to those historical rows rather than retroactively requiring v3-only
H1 and teardown fields.

## Reproduce the release

The 6,840 immutable summaries, per-run process logs and retained MCAP bags are release
data, not Git source. Place the released `results/` tree at the repository root (or
override the `CONFIRMATORY_*` Make variables). Its content must match
`results/derived/confirmatory/release_data_inventory.json`.

```bash
python3 -m pip install --user --break-system-packages --upgrade \
  -r requirements-analysis.lock.txt
make analyse
```

`make analyse` first checks the exact analysis environment, complete manifest coverage,
schema, exclusions, scheduling journal, teardown ordering, and retained-bag policy. It
then runs the frozen H1 and H2-H4 analyses for the balanced replacement set, the
originally eligible sensitivity set, and the v2.2 matched-stratum execution-integrity
sensitivity, followed by every release table and figure. It
never invokes the obsolete pre-G6 model runner.

For G7, run the command in a clean clone and compare it with the reference output:

```bash
python3 scripts/verify_release_reproduction.py \
  --reference /path/to/reference/results/derived/confirmatory \
  --candidate results/derived/confirmatory \
  --out results/derived/confirmatory/independent_reproduction.json
```

The verifier requires byte-identical H1-H4 JSON and key-result tables. Paths and file
timestamps are not treated as evidence.

## Publication claims

The revised interpretation is bounded: H1 calibration is supported and H3 meets its
unadjusted ratio-of-median-clean-SPL interval criterion. The original secondary FDR
claim is withdrawn because its BH inputs were not validated p-values. H2 collision
reduction and H4 severity interaction remain unsupported. All 834 collisions occurred
in novelty; the other five shifted families had zero recorded collisions. Better component calibration did **not** establish safer navigation. See the
[literature and novelty review](paper/literature-review.md), [matched case studies](paper/case-studies.md),
and [complete research disclosures](paper/disclosures.md).

The scope is simulation-only: three protected Gazebo maps and a lightweight
diagonal-Gaussian pixel classifier. The work demonstrates a frozen experimental and systems
pipeline, not production-grade semantic perception or physical-robot safety.

## Reporting revision and supplementary work (8 September 2026)

The [revision record](docs/release_amendment_v3_0.md) corrects the power interpretation,
secondary multiplicity claim, method descriptions, and explanation of disagreement.
Original confirmatory files remain historical, reproducible artifacts; their BH fields
are not endorsed as valid adjusted p-values by this revision.

Run `make supplementary` for separate descriptive tables, corrected reporting, and
prior/predictive/estimation checks. Run `make supplementary-power` for the finite
pilot-only actual-rule simulation. See [the supplement](paper/supplementary-review.md)
and [the development mechanism extension](extensions/research1_mechanism_audit/README.md).
The [full-posterior and clock validation](paper/posterior-clock-validation.md) adds
NUTS sampling diagnostics, paired simulation checks, numerical integration sensitivity,
and two fresh clock-corrected development episodes. Its optional dependencies are
isolated in `requirements-posterior.txt`; the original estimator remains archived.

The additional [limitation-resolution study](docs/review/remaining-limitations-plan.md)
has completed independent posterior estimation for all 13 planned fits. Convergence
does not remove the observed prior sensitivity or simulated coverage concern. Its
separately frozen 48-map comparison completed all 2,592 episodes without invalid or
replaced attempts. Disagreement produced 194/864 collisions versus 179/864 without
the penalty: +1.736 percentage points (95% working interval +0.002 to +3.470), failing
the frozen benefit criterion. Costs and behavior changed without demonstrated safety
benefit. See [the completed supplement](paper/limitations-resolution.md) and
[the evidence and reproduction map](docs/review/limitations-resolution-completion.md).
Use `requirements-followup.txt` for the isolated analysis environment. The supplied second-round anonymous review recommends Accept;
its disposition is recorded in `docs/review/review-disposition.md`. This source revision includes the paper and compact
follow-up evidence; the full new raw-data archive has not been externally deposited.

This local revision has not updated the existing external dataset or release archives.

## Downstream landmark-perception boundary

Research 1 provides RGB-D streams, TF, Gazebo environments, maps, routes, and Nav2. The
separately versioned [landmark-perception bridge](docs/landmark-perception-bridge.md) now
adds an opt-in `semantic-observation/v1` RGB-D producer, stable entity/region identifiers,
confidence-bearing map poses and covariance, and route-linked development/validation
catalogues. It is not part of the frozen Research 1 experiment. Live capture and genuine
human review are still required before Research 3 may freeze landmark calibration.

## Layout

```
docs/          protocol, preregistration, data dictionary, dated lab notes
docker/        reproducible environment
src/           ROS 2 packages
configs/       system variants, shift families, routes
manifests/     immutable experiment manifests
analysis/      numbered pipeline, validation/audit -> frozen inference -> release
tests/         unit tests and metric fixtures
results/       raw summaries and derived tables
data/          development / validation / test splits
```

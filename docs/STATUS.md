# Status and handoff

## Second-round review, 9 September 2026

The supplied anonymous second-round review recommends **Accept**, with all first-round
concerns resolved and no further substantive revision requested. See the
[review disposition](review/review-disposition.md). This records the supplied
recommendation, not editorial acceptance. Manuscript and analyses remain unchanged.
The records below describe earlier stages.

## Reviewer response, 9 September 2026

The supplied anonymous review recommends Minor Revision. The text is preserved in
`docs/review/received/`; identity and venue provenance are not independently verified.
The response adds exact map/scenario sign-flip checks, exact empirical map bootstrap,
aggregate terminal failures, stack-specific mechanism discussion and pinned review
dependencies. See [the response](review/response-to-reviewer.md). Implemented changes
await reassessment; no reviewer acceptance or publication decision is recorded.
The prior preparation/status paragraphs below describe earlier stages.

## Human-review preparation, 9 September 2026

The [review packet](review/reviewer-packet.md), blank form, invitation draft and
downloadable attachment are prepared for the author to send. A compact 2,592-row
episode table supports a GitHub-only arithmetic check without ROS or raw bags.
The source revision contains the completed paper and compact evidence; raw recordings
and posterior traces remain locally retained, with availability disclosed.
No independent human review, reviewer contact or venue submission has occurred.
Earlier local-stage inventory and publication statements below are historical;
see [the version boundaries](../release/human-review/README.md).

## Additional limitation-resolution study (complete locally, 9 September 2026)

The independent sampler, design simulations, baseline admission and separately frozen
2,592-episode, 48-map follow-up are complete. All protected attempts have valid evidence,
with no invalid, excluded or replaced attempts. Disagreement produced 194/864 collisions
versus 179/864 without its penalty; the primary difference was +1.736 percentage points
(95% working interval +0.002 to +3.470), failing the benefit criterion. Measured costs
and behavior changed. All 13 posterior fits pass sampling diagnostics, but prior
sensitivity and simulation coverage concerns remain. See the
[completed supplement](../paper/limitations-resolution.md) and
[completion and reproduction record](review/limitations-resolution-completion.md).
Earlier statements below describe prior release and validation stages. Human review
remains the next stage, and the new artifacts are local and unpublished. All 280 tests,
the complete evidence verifier and prior-result preservation checks pass; the revised
24-page PDF has been visually inspected. Checksums bind the retained evidence and
final source/publication files. No reviewer has been contacted.

**8 September reporting revision:** see [amendment 3.0](release_amendment_v3_0.md).
The secondary FDR claim is withdrawn; H3 retains its unadjusted interval result.
The earlier gate history below describes the archived release. New supplementary
diagnostics, eight development mechanism episodes, full-posterior validation and
two fresh clock-corrected episodes are separate from that campaign. See
[the validation report](../paper/posterior-clock-validation.md). Reviewer work is deferred
in this historical validation stage; the additional work is recorded above.

Historical release status, 2026-08-31. The protected confirmatory campaign and G7 release sequence
are complete. The archive has 6,840/6,840 unique schema-valid rows, 20 reconciled
infrastructure-invalid rows and 6,820 analyzed rows. Clean-clone regeneration produced
byte-identical H1-H4 JSON and key-result tables. Protocol v2.2 discloses three
journal-proven automatic reexecutions after non-durable pre-reboot writes; surviving
result coverage is exact, but execution-attempt exact once is false for those keys.

Read this with `docs/protocol.md` (the research plan) and the dated files in
`docs/lab-notes/` (what actually happened, including every dead end).

## Week 12 dissemination status

| Deliverable | State |
| --- | --- |
| Technical report/preprint | COMPLETE LOCALLY: Markdown and revised PDF in `paper/`. |
| Literature review and novelty | COMPLETE CURRENT DRAFT: primary-source citations checked 8 September 2026; bounded benchmark/evaluation claim. |
| Figures and qualitative cases | COMPLETE: original six publication assets and cases, plus Figure 7 for the 48-map follow-up. |
| Repository and external dataset | COMPLETE: source is public on GitHub; the verified 142.6 MB core dataset is public at DOI `10.5281/zenodo.22181941`. The optional 1.01 TB MCAP corpus remains a separate non-required artifact. |
| 90-second demonstration video | COMPLETE: exact 90.0-second captioned MP4 plus storyboard and narration. |
| Portfolio case study | COMPLETE LOCALLY: responsive, accessible static site in `portfolio/`. |
| Limitations, ethics, AI and reproducibility | COMPLETE in `paper/disclosures.md` and manuscript. |
| External/supervisor review | PACKET READY; REVIEW PENDING: requires a named reviewer and authorization/contact route. |

The study is complete as an experiment and locally complete as a dissemination package.
Research 1 should be called **source-and-data published and publication-ready**, but not
externally reviewed or preprint-submitted until those remaining items are resolved. Run
`make week12-verify` before and after any editorial revision.

## Downstream integration boundary

Persistent landmark instances remain outside the completed Research 1 experiment. The
separately versioned [`semantic-observation/v1` landmark-perception
bridge](landmark-perception-bridge.md) is now implemented as an opt-in extension: nine
non-protected scene catalogues, nine matching semantic-route catalogues, 14 Research 3
routes, and 98 stable instances. The RGB-D producer supplies confidence-bearing map poses
and covariance without consuming Gazebo segmentation truth. Real live capture and human
review remain required for Research 3 calibration; this does not reopen a Research 1 gate.

---

## Where the study is

| Gate | State |
| --- | --- |
| G0 environment | PASSED. Gazebo Sim 8.11.0 Harmonic, Nav2 1.3.12, all 7 packages build. |
| G1 baseline | PASSED. S0 completed 17/18 clean validation episodes (94.4%; gate requires at least 90%). The remaining route passed on rerun. |
| G2 logging | PASSED under measurement v2. All 57 v1.6 treatment rows are exact, complete and schema-valid; the full-body collision endpoint fired on novelty severity 3. |
| G3 perception | PASSED (paired Gazebo). Five-member model mIoU 0.7777 vs 0.0658 trivial baseline; S3 ECE 0.0572 -> 0.0450 and NLL 0.3548 -> 0.3129. |
| G4 integration | PASSED (live). Dual-frame risk grids sustained 10.72 Hz with correct Nav2 consumers; committed S3 development motion check succeeded without collision. |
| G5 pilot | PASSED. `pilot_v1_25` completed 3,648/3,648 immutable rows; all keys, UUIDs, schema rows, exclusions and journal events reconcile. Terminal states: 3,133 success, 299 collision, 110 planner failure, 84 false arrival, 17 invalid and 5 timeout. |
| G6 confirmatory freeze | PASSED. Protocol v2.0 and manifest SHA `6de6fb3a4538...` freeze 6,840 rows, measurement v3, H1-H4, power, exclusions and two route analysis sets. The corrective six-worker smoke passed 6/6 before protected execution. |
| G7 release | PASSED 2026-08-30. Exact dependencies and 249 tests pass; manifest-scoped clean-clone regeneration produced byte-identical H1-H4 JSON and all key-table artifacts. The v2.2 three-key execution deviation is explicit. |

G0-G7 have evidence. The complete v1.25 pilot uses measurement contract 2.0 and remains
immutable. Measurement contract 3.0 is prospective for the protected campaign because
it adds same-frame raw/calibrated sufficient statistics required by H1 plus explicit
snapshot-before-teardown provenance; it does not retroactively alter pilot rows.

The protocol-v1.3 pre-pilot shift-treatment check completed all 57 immutable S3 cells across the
three validation maps passed treatment-integrity validation with 45 successes, 12
ground-truth false arrivals, zero collisions and zero infrastructure-invalid episodes.
All six severity families are now frozen. See
`results/derived/shift_validation.json`. It is superseded for campaign admission because
v1.4 changes novelty geometry and adds evaluation labels; treatment integrity must be
rerun on development/validation only. The first v1.4 rerun wrote 57/57 rows, but a
wedged AMDGPU renderer made the last 16 `val_02` cells infrastructure-invalid. It is
retired intact; no row from that unbalanced partial set is admission evidence.

---

## What works, verified

- **Simulation.** `ros2 launch simulation_worlds sim.launch.py world:=<id>` brings up
  Gazebo headless with the study robot and the ros_gz bridge. Verified rates: `/scan`
  10.0 Hz, `/camera/image` 10.0 Hz at 640x480, `/imu` 200 Hz, `/odom` 27.5 Hz,
  `/ground_truth_pose` 27.5 Hz.
- **Odometry fidelity.** Open-loop 1.5 m drive: ground truth and odometry agree to
  0.000 m.
- **Map/world agreement.** `scripts/check_map_matches_scan.py` ray-casts the static map
  from the ground-truth pose and compares against the live lidar. `val_00` 97.2% of
  beams within 0.15 m; `dev_00` 93.1%. The generated maps are *better* than the stock
  one.
- **Map generation.** `scripts/make_maps.py --split <split> --count N` emits the Gazebo
  world, the occupancy grid and stratified routes with Dijkstra shortest paths, from one
  seeded layout. All twelve planned layouts are 100% connected at the robot radius.
- **Episode pipeline.** `run_episode` orchestrates sim, Nav2, bag-before-goal, terminal
  detection and one immutable row. Refuses on a dirty tree, refuses on a dirty machine,
  refuses to write a self-inconsistent row.
- **S0 on `dev_00`.** 6/6 success, SPL 0.79-0.98, seed-to-seed spread under 0.02 SPL.
- **S0 on validation.** At commit `1391288`, 17/18 success, zero collisions, median
  successful SPL 0.900 and mean localisation error 0.020-0.094 m. The sole failure was
  a goal-tolerance-boundary `false_arrival` on `val_00_r5`; its bag-recorded rerun
  succeeded with SPL 0.888. Every validation route has now completed cleanly.

---

## G1 resolution

The 0/18 result was an episode-orchestration defect, not a planner/controller or map
geometry failure. `run_episode` launched `sim.launch.py` without `world:=<map_id>`, so
Gazebo silently used the launch default `dev_00` while Nav2 loaded `val_00`, `val_01`
or `val_02`. The correct map and world agreed when checked manually, but the episode
pipeline never selected that world.

Retained bags showed the sequence clearly: a global plan existed, AMCL began at the
correct seeded pose, then its error grew as scans from `dev_00` were matched against a
validation map. NavFn eventually replanned from the wrong pose and failed, or Nav2
declared arrival far from the ground-truth goal. The old `val_02` clearances of
0.04-0.10 m were also measurements in the wrong world and were not evidence that MPPI
could not execute the generated geometry.

Fixed in `1391288` by making world selection explicit and adding a map-ID consistency
guard plus regression tests. No Nav2 parameters, robot limits, maps, routes or generator
parameters changed. The corrected 18-episode batch produced 17 successes, one boundary
false arrival and zero collisions; the one failed route succeeded on rerun.

---

## G3-G5 evidence and boundary

- **G3 perception.** At committed capture revision `7d709cf`, the replacement pipeline
  collected 60 development and 30 validation scenes from frozen `dev_01`-`dev_05` and
  `val_00`-`val_02`. All 90 native 640 x 480 RGB/depth/semantic frames contain all six
  classes and have 0 ns maximum synchronization delta. The three-member model reached
  mIoU 0.7775 versus 0.0658 trivial baseline. Temperature 1.6614911575890858, fitted
  only on validation scenes 0-14, improved untouched scenes 15-29 from ECE 0.0587 to
  0.0445 and NLL 0.3698 to 0.3198. Machine-readable evidence is in
  `results/derived/semantic_gazebo_dataset.json` and
  `results/derived/perception_g3_gazebo.json`; see `docs/semantic-dataset-card.md`.
- **G4 integration.** The native Nav2 layer consumes frame-specific semantic risk
  grids, rejects malformed or frame-mismatched inputs, smooths observations, maps risk
  monotonically into cost, and fuses by maximum. The new live node consumes only RGB,
  depth, camera intrinsics and TF; it publishes classes, confidence, uncertainty, a
  `map` risk grid for the global costmap and an `odom` grid for the local costmap. It
  resolves S1-S4 ablations explicitly and folds normalized ensemble disagreement into
  risk exactly once. At clean commit `e16227c`, the graph validator sustained all five
  outputs at 10.72 Hz, confirmed `global_costmap` consumes only the `map` grid and
  `local_costmap` only the `odom` grid, and found no ground-truth input. A clean S3
  `dev_00_r0` motion episode then succeeded in 8.507 s without collision, with SPL 1.0,
  0.1453 m minimum clearance and clean teardown. See
  `results/derived/live_semantic_smoke.json` and
  `results/derived/live_navigation_smoke.json`.
- **G5 pilot.** `scripts/run_component_pilot.py` completed 180 unique S1-S3 cells across
  clean and three camera-shift severities. The validator confirms complete finite
  metrics and risk invariants. Its self-test injects both a duplicate and a hard-safety
  violation and rejects them.

These are engineering acceptance checks, not confirmatory research results. G3 uses
paired Gazebo RGB-D observations, but its data-only worlds contain staged primitive
props. G4 now exercises the live RGB-D-to-risk-grid path under motion. The G5 campaign
still did not drive the robot, so the balanced live-navigation pilot remains the final
engineering gap before G6.

## Map split preparation

- All planned layouts now exist: six development, three validation and three protected
  test maps. The eight newly generated maps each contain six stratified route candidates.
- `scripts/validate_map_splits.py` verifies map IDs, unique routes, endpoint clearance,
  reachability, recomputed shortest paths, exact generated-world/map raster agreement,
  and recorded hashes without running or reading navigation outcomes.
- SHA-256 fingerprints are recorded for all twelve maps. `dev_00` and all three
  validation maps are frozen because their routes were already S0-clean verified.
- The 48 new candidates were each run once with clean S0 at commit `cacba81`: 45
  succeeded, three ended in `false_arrival`, and none collided. No failed protected
  episode was rerun and no treatment system was executed.
- `dev_01`, `dev_03`, `dev_04`, `test_00` and `test_02` are now frozen. `dev_02`,
  `dev_05` and `test_01` remain unfrozen because `dev_02_r2`, `dev_05_r2` and
  `test_01_r3` respectively failed eligibility. Minimal evidence is recorded in
  `results/derived/route_eligibility.json`.
- Protocol v1.1 predeclares one finite deterministic replacement for each failure. The
  seeds, generator and system hashes, candidate geometry, pass threshold and stopping
  rule are fixed in `configs/routes/replacements_v1_1.yaml`. At committed revision
  `ae85012`, all three replacements passed their one allowed clean-S0 attempt without
  collision. `dev_02`, `dev_05` and `test_01` are now frozen; all twelve maps are frozen.
- The balanced replacement set contains 30 new development and 18 protected routes.
  The original-only sensitivity set preserves 28 and 17 respectively. Exact IDs are in
  `results/derived/route_analysis_sets_v1_1.json`; original failures remain in
  `results/derived/route_eligibility.json`.

---

## Reproducing the current state

```bash
cd ~/risk-calibrated-nav
source scripts/env.sh          # required before any ros2 or gz command

make test                      # 153 Python tests at the v1.4 amendment boundary
colcon build --symlink-install # all 7 packages
colcon test --packages-select risk_costmap_layer
colcon test-result --test-result-base build/risk_costmap_layer
python3 analysis/01_validate_logs.py --results results/raw

# regenerate paired Gazebo G3 evidence (capture requires a clean committed tree)
python3 scripts/make_gazebo_semantic_scenes.py --split development --scenes 60
python3 scripts/make_gazebo_semantic_scenes.py --split validation --scenes 30
python3 scripts/capture_gazebo_semantic.py \
  --manifest data/semantic_gazebo/development/manifest.json
python3 scripts/capture_gazebo_semantic.py \
  --manifest data/semantic_gazebo/validation/manifest.json
python3 scripts/validate_gazebo_semantic_dataset.py
python3 analysis/06_evaluate_perception.py

# regenerate and validate the G5 component pilot
python3 scripts/run_component_pilot.py
python3 analysis/07_validate_component_pilot.py --inject-self-test

# one episode
python3 -m experiment_controller.run_episode \
  --system configs/systems/s0.yaml \
  --map data/validation/val_01 --route val_01_r1 \
  --shift clean --severity 0 --seed 0 --out results/raw --record-bag

# all six routes on one validation map
for r in 0 1 2 3 4 5; do
  python3 -m experiment_controller.run_episode \
    --system configs/systems/s0.yaml \
    --map data/validation/val_01 --route "val_01_r${r}" \
    --shift clean --severity 0 --seed 0 --out results/raw
done

# map/world agreement, against a live sim
python3 scripts/check_map_matches_scan.py --map data/validation/val_01/map.yaml
```

Episodes must run from a clean git tree. They refuse otherwise, deliberately: a result
that cannot be traced to a commit is not evidence.

---

## Environment notes specific to this machine

- Loopback carries no `MULTICAST` flag, so Gazebo Transport and CycloneDDS discovery are
  pinned to loopback unicast in `scripts/env.sh` and `configs/dds/cyclonedds.xml`.
  Without sourcing `scripts/env.sh`, no ROS or Gazebo topic is visible to any process.
- `net.core.rmem_max` was raised to 16 MB by `scripts/tune_kernel_buffers.sh`, persisted
  in `/etc/sysctl.d/60-ros2-large-messages.conf`. Without it the camera silently
  delivers about one frame in ten seconds while every small topic looks healthy.
- GPU is AMD with ROCm 7.2.3. Torch is not installed; the G3 engineering model uses
  NumPy/SciPy. If the final protocol model uses Torch, install from the ROCm wheel index,
  not the default CUDA wheels.
- `$HOME` is at 93%, 128 GB free. Bags cost roughly 3.3 MB per episode.
  `results/bags` is already 1.3 GB from debugging and can be deleted.

---

## Post-G7 handoff

The study gates are complete. Preserve the external raw summaries, process logs and
retained bags against `results/derived/confirmatory/release_data_inventory.json`. Any
paper or portfolio claim must report H1 and H3 as supported, H2 and H4 as unsupported,
and the v2.2 execution-integrity deviation. No further confirmatory rerun, replacement,
threshold change or protected-data tuning is permitted.

The campaign audit retains 442 runs with post-snapshot nonzero teardown exits, mostly
the known Gazebo bridge allocator defect. It found zero valid rows with a pre-snapshot
process death. These are disclosed teardown defects, not silently cleaned logs.

Three isolated workers previously measured approximately 281 episodes/hour while using
about 26% CPU, 9 GiB memory and 3-39% GPU. Protocol v1.5 returns to that topology because
the measurement-v2 six-worker treatment run wedged AMDGPU and cascaded 16 invalid rows.
The new fail-stop circuit breaker prevents another cascade.

The required v1.5 three-worker semantic health smoke passed at clean commit `7219f7a`:
3/3 unique S3 development episodes succeeded with complete measurement-v2 perception
telemetry, zero collisions or invalid rows, empty post-run domains and zero orphans.
Evidence is in `results/derived/three_worker_semantic_smoke_v1_5.json`.

The required v1.7 worst-case six-worker S3 smoke passed at clean commit `6360ddd`:
6/6 unique development episodes succeeded with complete measurement-v2 perception and
LiDAR telemetry, zero collisions or invalid rows, empty post-run domains and zero
orphans. Transient bags were isolated on the Samsung SATA SSD and the supervisor
completed at an observed 545 episodes/hour. Evidence is in
`results/derived/six_worker_ssd_smoke_v1_7.json`. At that admission boundary, the
corrected pilot retained its first 85 immutable rows and had 3,563 manifest keys
remaining.

The admitted six-worker topology then completed 91 additional immutable rows at about
470 episodes/hour before a clean user-requested pause. The corrected pilot now has 176
completed rows and 3,472 remaining. Protocol v1.8 predeclares one final eight-worker
worst-case smoke with fixed seeds 950-957 and domains 60-67. It admits eight workers
only if all semantic, isolation and cleanup checks pass and throughput exceeds the
v1.7 smoke's 545 episodes/hour; otherwise the pilot falls back to six. The smoke cannot
be repeated and no further concurrency tuning is permitted before G6.

The one allowed v1.8 smoke passed at clean commit `41229ba`: 8/8 balanced worst-case S3
development episodes succeeded, all exact and schema-valid with complete measurement-v2
perception and LiDAR telemetry. It produced zero invalids or renderer errors, left all
domains 60-67 empty with zero orphans, and completed at 581 episodes/hour, above the
frozen >545 threshold. Eight workers are admitted for the remaining 3,472 pilot keys;
no further concurrency amendment is permitted. Evidence is in
`results/derived/eight_worker_ssd_smoke_v1_8.json`.

The admitted v1.8 pilot then fail-stopped at 400/3,648 immutable rows. Nav2 rejected an
internal `follow_path` goal after its 20 ms acknowledgement deadline, while the
controller accepted that exact goal 6.174 ms later. The resulting 0.205-second episode
had no complete semantic frame and was correctly recorded as `logging_failure`; it is
never rerun. An earlier six-worker row showed the same false timeout with acknowledgement
14.356 ms late, so worker fallback alone is not a repair. Protocol v1.9 raises only this
control-plane deadline to 500 ms, retires all 400 v1.6 rows as engineering evidence and
requires a fresh balanced pilot after a new development smoke.

The required v1.9 repaired smoke passed at clean commit `fabbc83`: all eight balanced
worst-case S3 cells succeeded at 603 episodes/hour with exact schema-valid rows,
complete measurement-v2 perception/LiDAR telemetry, zero invalids, zero occurrences of
the original `follow_path` acknowledgement-timeout message, empty domains 60-67 and
zero orphans. Evidence is in `results/derived/action_ack_smoke_v1_9.json`. The fresh
`pilot_v1_9` contains exactly the same 3,648 cells as v1.6 except for campaign identity.

The v1.9 pilot then fail-stopped at 456 rows when an action server that was discoverable
but lifecycle-inactive rejected a goal. Protocol v1.10 preserves 455 valid rows and the
one immutable invalid row, adds an explicit `bt_navigator` ACTIVE-state gate before
logging/dispatch, and follows the user's direction to resume with six workers after a
new six-way development smoke. No failed key is rerun and no experimental setting is
changed. Evidence is in `results/derived/pilot_v1_9_lifecycle_failure.json`.

The one allowed v1.10 lifecycle-readiness smoke passed at clean commit `403be29`:
6/6 fixed S3 development cells succeeded on domains 60-65, all rows were exact and
schema-valid with measurement-v2 perception and positive scan telemetry, and neither
known Nav2 failure signature occurred. The run left no retained bags, ROS-domain nodes
or simulator/campaign orphans. The six-worker topology is admitted for the 3,192
incomplete `pilot_v1_9` keys. Evidence is in
`results/derived/lifecycle_six_worker_smoke_v1_10.json`.

The resumed campaign reached 559 exact unique keys before the host's prior boot ended
uncleanly at 2026-08-25T21:35:14.737264Z. Five raw planner-failure rows overlap the
frozen 15-second crash window and contain synchronized control-plane timeout messages;
they are preserved, never rerun and append-only classified as `external_interruption`.
One interrupted worker wrote no row. Protocol v1.11 preserves 553 analysable rows and
3,089 incomplete keys without changing the system or six-worker topology. Evidence is
in `results/derived/pilot_v1_9_host_crash.json`.

The one allowed v1.11 post-reboot smoke passed at clean commit `3943d83`: all six
fixed S3 cells succeeded with exact schema-valid measurement-v2 rows and positive scan
counts. No Nav2 acknowledgement-timeout or lifecycle-rejection signature occurred;
domains 60-65, processes and the transient-bag root were clean after the run. Evidence
is in `results/derived/post_reboot_six_worker_smoke_v1_11.json`.

The admitted resumption then added 155 immutable rows and fail-stopped at 714/3,648
when one `planner_server` process received SIGSEGV before Nav2 activation or goal
dispatch. Its apport stack is in the rclcpp simulated-time `/clock` callback at
`rcl_set_ros_time_override`; there was no OOM, GPU fault or navigation motion. The raw
invalid row and append-only exclusion are preserved and its key is never rerun. The
other completed keys remain unique. Protocol v1.11 therefore admits unchanged
six-worker resumption of only the 2,934 incomplete keys. Evidence is in
`results/derived/pilot_v1_9_planner_process_failure.json`.

An unchanged restart added 303 further immutable rows and then fail-stopped at
1,017/3,648 when `smoother_server` received the same SIGSEGV during lifecycle
configuration. The core contains both sides of the race: the `/clock` thread invoked
`_rcl_timer_time_jump` with `timer->impl == NULL`, while the main thread was inside
`rcl_action_server_init -> rcl_timer_init2`. Jazzy registers that jump callback before
assigning `timer->impl`, and the C action-server path bypasses rclcpp's clock mutex.

Protocol v1.12 therefore launches Nav2 temporarily with simulated time disabled,
requires all twelve pinned lifecycle nodes to report `ACTIVE`, then enables
`use_sim_time=true` on all fourteen Nav2 processes before AMCL convergence, logging or
goal dispatch. No experimental episode runs on wall time, and no system, model,
controller, threshold, map, route, treatment or concurrency setting changes. The two
crash rows remain separate immutable invalids and neither key is rerun. Resumption of
the 2,631 incomplete keys is conditional on one fixed six-worker S3 development smoke
with seeds 990-995. Evidence is in
`results/derived/pilot_v1_9_sim_time_startup_race.json`.

The frozen smoke then ran every declared cell exactly once. All six rows were unique,
schema-valid successes with complete measurement-v2 perception telemetry and positive
scan counts. No pre-goal process death, SIGSEGV, lifecycle rejection or action
acknowledgement timeout appeared. Domains 60-65, matching worker processes and the
external transient-bag root were empty after cleanup. The one-attempt smoke therefore
admits six-worker resumption of only the 2,631 incomplete pilot keys. Evidence is in
`results/derived/startup_race_six_worker_smoke_v1_12.json`.

The v1.13 host-admission condition was later satisfied after the unrelated
`swebench-auto.service` and `swebench-auto-n200.service` workloads and their managed
containers were stopped. Five one-minute samples passed at load1 5.62, 2.56, 1.49,
1.20 and 1.65, with zero harness/study processes, managed containers or active launcher
services. The one allowed six-worker recovery smoke then ran all six fixed cells exactly
once. Seed 1004 succeeded with complete measurement-v2 telemetry and 352 scans; seeds
1000-1003 and 1005 were immutable pre-goal invalids because `/clock` delivered zero
messages while every other mandatory camera, scan, odometry, IMU and ground-truth
stream passed. Every bridge logged successful `/clock` bridge construction and no bridge
error, so the retained evidence supports a parallel clock-transport/startup failure but
does not prove its lowest-level cause. Cleanup left zero study processes, zero running
containers and an empty transient-bag root. The frozen admission rule therefore failed:
no smoke cell may be repeated or replaced and `pilot_v1_9` remains stopped. Evidence is
in `results/derived/host_recovery_pairing_smoke_v1_13.json`.

The missing-clock failure was then reproduced in a development-only six-simulator A/B
diagnosis: the inherited caller environment failed 1/6 clocks despite healthy scan;
the repository's frozen middleware settings passed 6/6. `run_campaign` now pins the
four shared middleware settings for each worker rather than trusting its parent shell.
A polluted-environment regression failed before the fix and passes after it; a fresh
live check through the fixed function passed all six clocks and scans. Protocol v1.14
therefore permits one new, separately locked admission smoke before a zero-reuse fresh
pilot. Evidence is in `results/derived/clock_transport_diagnosis_v1_14.json`.

The separately committed v1.14 smoke then ran all six fixed cells exactly once at
commit `a7d8de0`. All six were unique schema-valid successes with measurement-v2
perception fields complete, scan counts 588-1,142, and no clock, semantic-output,
lifecycle or action-acknowledgement failure. Cleanup emptied domains 60-65, matching
processes and the transient bag root. Two `collision_monitor` processes nevertheless
received SIGSEGV after the supervisor sent teardown SIGINT following their immutable
success rows. Although this is the previously documented teardown-only Nav2 defect,
the v1.14 lock says `forbid_process_death=true` without an exception. Applied literally,
admission fails: preserve the six rows, do not rerun or replace a cell, and do not start
`pilot_v1_14`. Evidence is in
`results/derived/worker_transport_smoke_v1_14.json`.

The v1.5 treatment run then demonstrated the fail-stop guard: after 20 immutable,
non-invalid rows, the next child measured a positive sub-0.00005 m LiDAR return that
four-decimal serialization converted to zero. The schema rejected it and the supervisor
made no further claims beyond already-running siblings. Protocol v1.6 preserves that
partial run and stores raw LiDAR range without lossy rounding.

The full v1.6 treatment validation subsequently passed: 57/57 exact unique rows, zero
invalids, complete perception and clearance telemetry, deterministic generated-world
hashes, correct dynamic actor counts, and physical identity of clean/camera worlds after
removing evaluation-only label plugins. Terminal states were 42 success, 12 false
arrival, 2 planner failure and 1 measured novelty-severity-3 collision. Evidence is in
`results/derived/shift_validation_v1_6.json`.

The corrected pilot paused cleanly after 85 immutable rows for the approved v1.7
execution amendment. Six-worker resumption is conditional on a worst-case S3 smoke with
bag writes moved from the saturated NVMe to the idle SATA SSD. No completed key will be
rerun.

The required three-worker smoke passed at commit `874c8b0`: three concurrent
development episodes completed successfully in 33.411 s (323 effective episodes/hour),
with zero collisions, invalid rows, post-run nodes or orphan processes. Worker-specific
ROS and Gazebo log roots were present. Evidence is in
`results/derived/parallel_worker_smoke.json`; the pilot lock must now be replaced before
resumption.

The protocol-v1.3 six-worker smoke passed at commit `65c0db5`: six concurrent
development episodes completed successfully in 34.779 s (621 effective episodes/hour),
with zero collisions, invalid rows, post-run nodes or orphan processes. All six
worker-specific ROS and Gazebo roots were present. Evidence is in
`results/derived/six_worker_smoke.json`; the pilot lock must now be replaced before the
corrected v1.4 campaign may reuse the worker topology only after its new measurement
smokes pass; the old remaining rows are permanently abandoned.

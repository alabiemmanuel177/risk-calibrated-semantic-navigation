# Second-round review receipt, 9 September 2026

Archived the supplied Accept recommendation and updated the disposition and compact
packet. The manuscript, analyses and frozen evidence remain unchanged; no editorial
acceptance is asserted.

## Reviewer-response revision - 2026-09-09

- Preserve the supplied anonymous Minor Revision review and add a point-by-point response.
- Add exact paired map/scenario sensitivities and an exact empirical map bootstrap,
  separately from the unchanged frozen primary result.
- Add aggregate terminal failures, stack-specific NavFn/MPPI interpretation, explicit
  quasi-complete separation and bounded simulation-coverage/generalization statements.
- Pin the small NumPy/SciPy review environment and include reproducible checks in the packet.
- Reassessment remains pending; implementation does not imply reviewer acceptance.

## Human-review preparation - 2026-09-09

- Prepare a review guide, blank feedback form, unsent invitation and portable ZIP.
- Export 2,592 outcome rows with source/evidence hashes and a standalone primary-contrast check.
- Include compact research evidence in the GitHub source revision while retaining
  large raw recordings and posterior traces in the local checksum archive.
- Preserve the pre-review local publication snapshot and exclude unrelated Research 3 edits.

## Completed local follow-up - 2026-09-09

- Complete all 2,592 episodes on 48 independent maps with matched zero-penalty,
  disagreement and generic-cost ensemble arms; retain every terminal outcome.
- Report an adverse primary difference of +1.736 percentage points (95% working
  interval +0.002 to +3.470), failing the frozen practical-benefit criterion.
- Resolve sampling failures with independent Pólya–Gamma estimation for all 13 fits;
  retain prior sensitivity, simulation bias and 7/10 coverage as limitations.
- Add final-costmap, projected-risk, speed, trajectory and clearance measurements,
  exact same-frame penalty checks, Figure 7 and the complete prospective supplement.
- Preserve frozen source/configuration hashes, development failures, geometry revisions,
  all raw recordings and sampler attempts; add final evidence/source inventories.
- Integrate the local manuscript, disclosures, literature corrections and portfolio.
  Original confirmatory artifacts and published identifiers remain unchanged.

## Local reporting revision - 2026-09-08

- Preserve frozen confirmatory artifacts while withdrawing unsupported secondary FDR interpretation.
- Correct power, collision concentration, ablation attribution, and normalized-disagreement explanations.
- Add actual-rule simulations, prior/predictive/estimation diagnostics, and strict corrected reporting JSON.
- Add an opt-in costmap audit and complete eight development-only zero/0.25-penalty ensemble episodes.
- Add full-posterior validation with retained sampling failures, high-order integration checks, and paired simulation diagnostics.
- Verify the prospective costmap clock repair in two fresh development episodes while retaining the interrupted infrastructure attempt.
- Regenerate revised publication assets and provide a separately labeled reproducible supplement.

# Changelog

All changes that can affect reported results must be recorded here.
Format: `## [version] - date` then Added / Changed / Frozen / Fixed.

## [1.0.0-rc.1] - 2026-08-30

### Added
- Week 12 technical preprint, literature/novelty review, matched qualitative case studies,
  full research disclosures, and publication-quality figure pipeline.
- Exact 90-second captioned demonstration video with storyboard and narration script.
- Responsive portfolio case study, structured external-review packet, and review issue
  template.
- Tiered source/core-evidence/bag-corpus release specification, deterministic local archive
  builder, SHA-256 verification, and a fail-fast Week 12 claim/artifact guard.

### Completed
- G0-G7 experimental gates and clean-clone release reproduction: H1 and H3 supported; H2
  and H4 unsupported. The local dissemination package is complete.

### Pending external action
- Public source/data/preprint upload and persistent identifiers require repository and
  archival-host credentials. Independent supervisor/external review requires a named,
  authorized reviewer. This release candidate must not be represented as published.

## [0.1.0] - 2026-08-24
### Added
- Initial repository scaffold created from protocol version 1.0.
- Directory structure, configs for S0-S4, six shift families, analysis pipeline stubs.

### Frozen
- Nothing yet. Freezing begins at gate G1.

## [0.1.1] - 2026-08-24
### Added
- Simulation and navigation stack installed on eao-workstation: Gazebo Sim 8.11.0
  (Harmonic), Nav2 1.3.12, ros_gz 1.0.22, robot_localization, slam_toolbox,
  rosbag2 mcap storage, CycloneDDS.

### Passed
- Gate G0. Headless `gz sim` completes 50 iterations. All seven workspace packages
  build, including the `risk_costmap_layer` Nav2 plugin. `scripts/smoke_test.sh`
  clears every preflight check and stops at the unimplemented episode, as designed.

## [0.2.0] - 2026-08-24
### Added
- Robot description derived from the vendored upstream waffle by an asserting patch
  script: 10 Hz LiDAR, 640x480 RGB-D at 10 Hz, frozen 0.35 m/s and 1.0 rad/s limits,
  contact sensor and pose publisher for ground truth.
- dev_00 world and map, ros_gz bridge, sim and Nav2 launch files.
- `preflight.py`: mandatory-topic rate check before any goal is dispatched.
- `monitor.py`: ground-truth measurement of path length, clearance, collisions and
  localisation error.
- `run_episode.py`: full episode orchestration, bag started before goal dispatch.
- `rcn/shortest_path.py`: Dijkstra SPL denominator on the inflated occupancy grid.
- Nav2 parameters derived from stock, changing only the frozen kinematic limits.
- `scripts/env.sh` and `configs/dds/cyclonedds.xml` for host-local deterministic
  discovery; `scripts/tune_kernel_buffers.sh` for full-resolution image transport.

### Fixed
- Loopback carries no MULTICAST flag on this host, so all Gazebo and DDS discovery
  failed. Pinned to loopback unicast.
- Contact and pose topics needed explicit `gz_topic_name` mappings.
- Camera frames exceeded the default UDP receive buffer; raised via sysctl.
- rclpy context was re-initialised after preflight shut it down, leaving every later
  subscription silently dead.
- SPL was computed from an unrounded path length but stored rounded, so the schema
  guard refused otherwise-valid episodes.
- `results/logs/` was tracked, so each episode dirtied the tree and the next refused.
- Manifest generator matched split prefixes by string slicing, which would have let a
  development map satisfy a validation campaign.

### Passed
- Gate G2. Six episodes, complete provenance, schema valid, no duplicates, exclusions
  reconciled.

### Partial
- Gate G1. S0 completes 6 of 6 clean development routes. The gate as written requires
  validation routes, which do not exist yet, so it is not claimed as passed.

## [0.2.1] - 2026-08-24
### Fixed
- `run_episode` now passes `world:=<map_id>` to `sim.launch.py`. Previously every
  episode silently used the launch file's `dev_00` default, even when Nav2 loaded a
  validation map. This caused AMCL divergence, replanning failures and false arrivals.
- Route loading now refuses a route specification whose declared `map_id` differs from
  the requested map directory.
- Added regression coverage for explicit non-default world selection.

### Passed
- Gate G1. At commit `1391288`, S0 succeeded on 17/18 clean validation episodes
  (94.4%; required at least 90%), with zero collisions and median successful SPL 0.900.
  The sole boundary false arrival, `val_00_r5`, succeeded on its bag-recorded rerun.
- Both `dev_00` routes passed after the fix. No Nav2, robot, route geometry or map
  generator parameters changed.

## [0.3.0] - 2026-08-24

### Added
- Deterministic procedural semantic dataset generator, diagonal-Gaussian pixel
  ensemble, temperature scaling and held-out calibration evaluator.
- Functional `risk_costmap_layer` subscription, temporal smoothing, monotonic risk
  conversion and max fusion with Nav2 hard-obstacle costs.
- System-specific costmap-layer injection for S1-S4 while leaving S0 unchanged.
- Unattended 180-cell component pilot and validator with injected duplicate and
  hard-obstacle-safety fixtures.
- Native C++ and Python regression coverage for risk monotonicity, safety preservation,
  calibration, pilot validation and Nav2 parameter generation.

### Passed
- G3 engineering check: mIoU 0.8088 versus 0.0959 trivial baseline; temperature-scaled
  held-out NLL 0.2833.
- G4 integration invariants: risk cost is monotonic and max fusion preserves lethal and
  unknown obstacle cells.
- G5 component pilot: all 180 planned cells completed unattended and both injected
  corruption fixtures were detected.

### Limitations
- G3 uses procedural raster scenes rather than paired Gazebo RGB-D frames.
- G4 does not yet include the live RGB-D-to-risk-grid ROS publisher.
- G5 is a perception/risk component campaign, not the balanced navigation pilot. These
  gaps must be closed before G6 and no confirmatory claim is made.

## [0.3.1] - 2026-08-24

### Added
- Generated `dev_01`-`dev_05` and protected `test_00`-`test_02`, each with six
  deterministic short/medium/long route candidates.
- Added split validation that recomputes route reachability and SPL denominators,
  raster-compares generated Gazebo collision geometry with occupancy maps, records
  deterministic map hashes, and refuses to freeze S0-unverified routes.

### Fixed
- Corrected the two legacy `dev_00` development-only SPL denominators from 2.750 and
  4.078 m to 3.000 and 4.504 m under the current frozen robot-radius calculation.
  Validation G1 evidence is unaffected.

### Frozen
- `dev_00` and `val_00`-`val_02`, whose routes already carry clean S0 verification.
- The remaining development and protected test route files have recorded map hashes
  but remain deliberately unfrozen pending their clean S0 eligibility checks.

### Protocol clarification
- Reconciled the route-selection requirement with held-out protection by predeclaring a
  one-attempt, S0-only clean eligibility procedure. It exposes only the binary route
  decision, forbids reruns and tuning, and does not permit treatment execution before
  G6.

## [0.3.2] - 2026-08-24

### Eligibility evidence
- Ran all 48 new route candidates once with clean S0 at commit `cacba81`: 45 succeeded,
  three ended in `false_arrival`, and none collided.
- Froze fully eligible `dev_01`, `dev_03`, `dev_04`, `test_00` and `test_02`.
- Retained `dev_02_r2`, `dev_05_r2` and protected `test_01_r3` as failed attempts. Their
  maps remain unfrozen; none of these episodes was rerun.
- Added a minimal derived record containing route identity, run ID, source commit,
  terminal state, success, collision and eligibility only.

## [0.3.3] - 2026-08-24

### Protocol amendment
- Issued protocol v1.1 before G6: one deterministic `_repl1` candidate is permitted for
  each of the three retained eligibility failures, with exactly one clean-S0 attempt
  and no second replacement.
- Froze the seed formula, three concrete seeds, generator/configuration hashes,
  candidate slots, pass threshold, stopping rule and balanced/original-only reporting
  sets before replacement execution.
- Generated statically valid medium replacements `dev_02_r2_repl1` (seed 1000004),
  `dev_05_r2_repl1` (seed 1000007) and `test_01_r3_repl1` (seed 1002004). Original
  failure rows and route definitions are retained unchanged.

## [0.3.4] - 2026-08-24

### Eligibility evidence
- At committed protocol v1.1 revision `ae85012`, ran exactly one clean-S0 attempt for
  each fixed replacement. All three succeeded without collision; no rerun or second
  replacement was made.
- Froze `dev_02`, `dev_05` and `test_01`. The complete balanced set is now 30 new
  development routes and 18 protected test routes; the original-only sensitivity set
  remains 28 development and 17 protected routes.
- Kept replacement logs separate under `results/raw/replacement_eligibility_v1_1` and
  committed only the minimal derived evidence and explicit route-set definitions.

## [0.4.0] - 2026-08-24

### Added
- A geometrically matched Gazebo semantic-label camera and one-way evaluation bridge,
  generated from the same asserting robot-description patch as the RGB-D camera.
- Deterministic data-only semantic worlds derived solely from frozen development and
  validation map geometry, with committed seeds, manifests and rendered-world hashes.
- A synchronized native RGB/depth/label collector with a clean-commit guard and
  per-frame source/script/sensor/bridge provenance.
- Dataset validation for split isolation, counts, hashes, shapes, types, class
  coverage, depth validity, timestamp alignment and single-commit provenance.
- Paired-Gazebo training/calibration evaluation and regression guards for sensor
  alignment, bridge direction, deterministic scenes and system checkpoint wiring.

### Passed
- A 60-development/30-validation engineering capture pilot completed with exact frame
  timestamps and all six classes per scene, but ran before the implementation commit.
  It is retained locally as `*_uncommitted_pilot` and is not final G3 evidence.
- From clean capture commit `7d709cf`, all 90 replacement scenes passed provenance and
  integrity validation with 0 ns maximum synchronization delta and six-class coverage.
- G3 paired-Gazebo check: mIoU 0.7775 versus 0.0658 trivial baseline; calibration on
  validation scenes 0-14 improved untouched scenes 15-29 from ECE 0.0587 to 0.0445
  and NLL 0.3698 to 0.3198. No protected test asset or treatment episode was used.

## [0.5.0] - 2026-08-24

### Added
- A live ROS semantic node that synchronizes RGB and depth, applies the frozen S1-S3
  calibration/ensemble ablations, projects risk through camera intrinsics and TF, and
  publishes classes, confidence, uncertainty and rolling risk grids.
- Separate `map` and `odom` risk grids for the global and local Nav2 costmaps, avoiding
  silent coordinate misuse between their different global frames.
- A clean-tree live validator requiring valid values and rates, no semantic-label
  ground-truth input, and the correct Nav2 consumer for each frame-specific grid.
- Episode-runner system inheritance so S4 actually receives S3 perception, calibration,
  uncertainty and risk settings before applying its recovery override.

### Fixed
- Risk-layer temporal smoothing now requires identical frame and origin metadata, so a
  moving rolling grid cannot blend unrelated cell indices.
- The native layer refuses a grid whose frame differs from its owning costmap.
- Ensemble disagreement is folded into the published risk once; the costmap layer no
  longer applies the configured uncertainty weight a second time.
- Episode SIGINT teardown is handled as normal control flow instead of emitting a
  misleading Python traceback after an otherwise successful run.

### Passed
- At clean commit `e16227c`, the graph validator observed all five live outputs at
  approximately 10.72 Hz, 472 observed cells, risk range 0-98, no ground-truth input,
  and the correct frame-specific global/local costmap consumers.
- A committed S3 `dev_00_r0` development episode completed in 8.507 s with success,
  zero collisions, SPL 1.0, 0.1453 m minimum clearance and clean process teardown.
  This is integration evidence, not a confirmatory treatment result.

# Risk-Calibrated Semantic Navigation Under Distribution Shift

**Researcher:** Emmanuel Alabi Olasubomi
**Protocol version:** 2.0
**Prepared:** 24 August 2026
**Primary platform:** ROS 2 Jazzy, Gazebo Harmonic, Nav2
**Target duration:** 12 weeks to a complete preprint
**Status:** Start-ready working protocol
**Confidentiality:** Private admissions and research planning document

> **Core claim.** A robot should not treat every semantic prediction as equally trustworthy. Calibrated uncertainty can be converted into navigation cost so that the planner becomes more cautious precisely when perception becomes unreliable.

---

## How to use this protocol

This document removes the ambiguity between having an interesting idea and conducting defensible research. Work through the gates in order. Do not begin the final experiment campaign until the baseline, logging, held-out split and analysis script are frozen.

**First decision.** Use Ubuntu 24.04, ROS 2 Jazzy and Gazebo Harmonic unless an existing working environment gives you a compelling reason not to. This pairing is officially supported. Do not lose the first two weeks to unnecessary platform experimentation.

### The first 72 hours

- **Day 1:** Create the repository, write the protocol into `README` and `docs/protocol.md`, install the supported stack and launch a basic Gazebo world.
- **Day 2:** Spawn a differential-drive robot with LiDAR, RGB or RGB-D camera, odometry and ground-truth pose. Record and replay a ROS bag.
- **Day 3:** Complete one deterministic Nav2 episode from a fixed start to a fixed goal and export a machine-readable episode summary.

### Definition of done

The study is complete only when another person can clone the repository, reproduce the environment, execute the frozen experiment manifest and regenerate every result table and figure without manual intervention.

---

## 1. Executive research specification

| Element | Specification |
| --- | --- |
| Working title | Risk-Calibrated Semantic Navigation Under Distribution Shift |
| Primary question | Does calibrated semantic uncertainty reduce navigation failures under visual and environmental distribution shift without unacceptable loss of efficiency? |
| Independent variables | Navigation system variant; shift family; shift severity |
| Primary outcomes | Collision rate and task success rate |
| Secondary outcomes | SPL, path length, time, near collisions, recovery count, ECE, NLL, segmentation mIoU and compute latency |
| Unit of analysis | One autonomous start-to-goal navigation episode |
| Primary novelty target | A reusable uncertainty-to-costmap mechanism plus a controlled benchmark connecting perception calibration to robot-level safety outcomes |
| Evidence standard | Held-out layouts, repeated seeds, preregistered hypotheses, strong baselines, ablations, confidence intervals and complete failure taxonomy |
| Expected outputs | Open-source ROS 2 stack, experiment dataset and logs, technical report or preprint, video, portfolio case study and reproducibility instructions |

**Novelty warning.** The novelty claim is provisional until the literature review is complete. Do not claim that the method is the first of its kind. Frame the contribution as a specific tested mechanism and benchmark unless prior-art analysis supports a stronger claim.

---

## 2. Motivation and strategic relevance

Semantic perception can give a mobile robot richer information than occupancy alone. A chair, person, glass surface and open doorway should not necessarily receive identical planning treatment. The weakness is that neural predictions can remain confident when the environment changes. A planner that consumes those scores as truth may become unsafe exactly when its perception is least reliable.

This study connects three layers that are often evaluated separately: predictive calibration, environmental representation and navigation performance. The admissions value comes from showing mathematical understanding, systems engineering and experimental discipline in a single coherent artefact. The topic also maps directly to current work in planning under uncertainty, long-term autonomy, robot perception, embodied intelligence and navigation in unfamiliar environments.

### Research contribution ladder

- **Minimum publishable contribution:** a clean benchmark showing how semantic confidence and calibration behave under controlled navigation shifts, with robot-level consequences.
- **Strong contribution:** an uncertainty-aware costmap layer that reduces collisions or failures under shift while preserving most in-distribution efficiency.
- **Excellent contribution:** a method that generalises across held-out layouts and shift families, includes an abstention or recovery mechanism, and is validated on a small physical robot.
- **Do not submit as research:** a single successful demo, screenshots, one environment, no baseline, no repeated trials or results selected manually.

---

## 3. Research questions and hypotheses

### Primary research question

**RQ1.** Can calibrated semantic uncertainty be translated into navigation cost to reduce collisions and mission failures under distribution shift?

### Secondary research questions

- **RQ2:** Which uncertainty estimator provides the best safety, calibration and latency trade-off for mobile navigation?
- **RQ3:** Does the advantage of uncertainty-aware planning increase as shift severity increases?
- **RQ4:** Which shift families cause the largest disconnect between perception accuracy and navigation safety?
- **RQ5:** Can an uncertainty-triggered recovery or abstention policy improve mission completion without producing excessive stops?

### Preregistered hypotheses

| ID | Hypothesis | Primary test | Success criterion |
| --- | --- | --- | --- |
| H1 | Post-hoc calibration reduces predictive miscalibration under held-out conditions. | Compare ECE and NLL for raw versus calibrated semantic predictions. | Lower ECE and NLL with 95% confidence intervals that exclude a practically trivial effect. |
| H2 | Risk-aware semantic navigation reduces collisions under distribution shift. | Compare S0-S3 collision outcomes using a mixed-effects logistic model. | S3 odds of collision are lower than S1, with no data leakage. |
| H3 | Safety gains do not require unacceptable efficiency loss in-distribution. | Compare SPL and completion time in the no-shift condition. | S3 median SPL is no more than 10% below S0 unless collision reduction justifies it. |
| H4 | The benefit of calibrated uncertainty increases with shift severity. | Test system-by-severity interaction. | Interaction direction supports increasing relative benefit at higher severity. |
| H5 | Withdrawn before G6: no distinct S4 recovery controller was implemented and admitted. | No confirmatory test. | Not applicable; S4 is absent from the protected manifest. |

---

## 4. Scope, assumptions and non-goals

### In scope

- Indoor point-to-point mobile navigation
- Differential-drive dynamics
- Semantic segmentation or traversability classification
- Predictive uncertainty and calibration
- Nav2 costmap and behaviour-tree integration
- Controlled simulated distribution shifts
- Optional small-scale physical validation

### Explicit non-goals

- End-to-end reinforcement learning for navigation
- General-purpose vision-language-action control
- Outdoor autonomous driving
- Formal safety certification
- Large-scale human-subject studies
- Claiming simulation performance automatically transfers to the real world

**Scope control.** If the baseline cannot complete at least 90% of clean-condition routes by the end of Week 3, pause all novel-method work and stabilise the navigation stack. Novelty built on an unreliable baseline will produce uninterpretable results.

---

## 5. Technical system design

### Recommended software baseline

| Layer | Recommended choice | Reason | Freeze rule |
| --- | --- | --- | --- |
| Operating system | Ubuntu 24.04 LTS | Supported base for the selected ROS and Gazebo combination. | Record image or package versions. |
| Robot middleware | ROS 2 Jazzy | Active LTS and appropriate for a 2026 research artefact. | Pin package versions in the environment manifest. |
| Simulation | Gazebo Harmonic | Official pairing with ROS 2 Jazzy; includes RGB-D and segmentation sensors. | Do not switch simulators after pilot data. |
| Navigation | Nav2 | Provides costmaps, planners, controllers, behaviours and extension interfaces. | Freeze planner/controller after baseline tuning. |
| Robot | TurtleBot-class differential drive | Simple, reproducible and compatible with later hardware validation. | Freeze footprint, velocity and acceleration limits. |
| Localisation | AMCL on a known map; ground truth logged only for evaluation | Separates navigation from SLAM instability while preserving localisation error. | Never feed simulator ground truth to the planner. |
| Perception | Lightweight semantic segmentation model | Supports pixel-level risk projection at practical latency. | Select one architecture before final campaign. |
| Analysis | Python, pandas, scipy/statsmodels and plotting scripts | Reproducible episode-level statistics. | All paper tables generated from scripts. |

### Robot and sensor specification

- **Drive:** differential drive, maximum linear speed 0.35 m/s, maximum angular speed 1.0 rad/s for the primary campaign.
- **Range sensing:** 2D LiDAR at 10 Hz for occupancy, emergency stopping and clean classical baseline.
- **Vision:** RGB or RGB-D camera at 640 x 480 and 10 to 15 Hz. Log native frames and timestamps.
- **State estimation:** wheel odometry plus IMU through an EKF; AMCL supplies map-frame localisation.
- **Ground truth:** simulator pose and collision contacts are evaluation-only topics.
- **Compute:** NVIDIA GPU preferred for training and real-time inference; CPU-only inference may be used if latency remains below the frozen threshold.

---

## 6. Proposed method

### 6.1 Semantic perception

For image pixel `i` and semantic class `k`, the network outputs logits `z(i,k)`. Convert logits to probabilities using softmax. Begin with a compact segmentation model and a restricted class ontology that matters to navigation: traversable floor, wall or fixed obstacle, person or dynamic obstacle, doorway or passage, glass or uncertain surface, and unknown.

**Design rule.** Classes must have an explicit navigation meaning. Do not add visually interesting classes unless they change cost, recovery or evaluation.

### 6.2 Probability calibration

Fit a temperature `T` on a validation set only. Calibrated probabilities are `p(i,k) = softmax(z(i,k) / T)`. Report calibration before and after temperature scaling. If class imbalance is severe, add classwise calibration as a preregistered secondary method rather than selecting it after seeing test results.

### 6.3 Predictive uncertainty

Use deep ensembles as the primary uncertainty method if compute permits. Train M independently initialised models and compute the predictive mean and disagreement. Use M = 3 for pilots and M = 5 for the final study. MC dropout is the lower-cost alternative. Separate predictive entropy from mutual-information-style ensemble disagreement where possible because they capture different effects.

### 6.4 Risk projection into the costmap

Project the semantic probability and uncertainty associated with each observed pixel into the robot frame using depth or camera-LiDAR association. Aggregate observations into a rolling costmap layer. A suitable starting definition is:

> **Risk function.** `R(c) = sum over k of w(k) p(k | c) + lambda_u U(c) + lambda_a A(c)`, where `w(k)` is the semantic hazard weight, `U(c)` is predictive uncertainty and `A(c)` is an age or staleness penalty.

Map `R(c)` monotonically into the Nav2 cost range. Use temporal smoothing and a decay rule so that a single noisy frame does not permanently poison the map. Preserve the original obstacle layer. The semantic layer should supplement hard geometric safety, not replace it.

Publish frame-matched rolling grids: `/semantic/risk_grid` in `map` for the global
costmap and `/semantic/risk_grid_odom` in `odom` for the local costmap. A layer must
refuse a grid whose frame differs from its owning costmap; it must not interpret map
coordinates numerically as odom coordinates.

### 6.5 Planner objective

> **Path objective.** `J(path) = path length + lambda_o x obstacle cost + lambda_s x semantic risk + lambda_u x uncertainty cost + lambda_t x traversal time`. Tune lambdas on validation maps only.

### 6.6 Recovery and abstention

The optional S4 system enters a cautious behaviour when local uncertainty exceeds a frozen threshold for a minimum persistence window. Permitted responses are slow down, rotate to reacquire observations, replan, wait for a dynamic obstacle or declare the route unsafe. Record every trigger so that excessive caution is measurable rather than hidden.

---

## 7. System variants and ablations

| ID | System | Perception input | Uncertainty use | Purpose |
| --- | --- | --- | --- | --- |
| S0 | Classical Nav2 | LiDAR occupancy only | None | Establish the standard geometric-navigation baseline. |
| S1 | Semantic Nav2, raw confidence | Occupancy plus semantic probabilities | Raw maximum-softmax confidence | Test whether naive semantic integration helps or harms. |
| S2 | Semantic Nav2, calibrated | Occupancy plus temperature-scaled probabilities | Calibration affects semantic cost but no ensemble disagreement | Isolate the value of calibration. |
| S3 | Risk-calibrated semantic navigation | Occupancy, calibrated semantics and ensemble estimates | Uncertainty explicitly adds cost | Primary proposed method. |
| S4 | S3 plus uncertainty recovery | Same as S3 | Uncertainty can trigger slowdown, sensing motion or replanning | Secondary extension and recovery analysis. |

### Mandatory ablations

- S3 without calibration but with ensemble variance.
- S3 without the uncertainty term, equivalent to `lambda_u = 0`.
- S3 without temporal smoothing.
- S3 using MC dropout instead of a deep ensemble.
- S3 with semantic classes collapsed to traversable versus non-traversable.
- S4 without recovery persistence, to expose sensitivity to noisy triggers.

**Baseline fairness.** All systems must use identical maps, routes, velocity limits, localisation, planner family and controller family. Only the prespecified treatment component may change.

---

## 8. Environment and dataset design

### Map split

| Split | Maps | Use | Permitted decisions |
| --- | --- | --- | --- |
| Development | 6 | Build and debug the system. | Any engineering change; never report these as final evidence. |
| Validation | 3 | Fit temperature, risk weights and thresholds. | Hyperparameter selection and power-pilot estimates. |
| Held-out test | 3 | Final confirmatory evaluation. | No tuning, map edits or route replacement after unblinding. |

Each map should contain corridors, intersections, rooms, doorways, narrow passages, static objects and at least one route where a semantically risky region offers a shorter path than a safer alternative. Geometry, textures and object arrangements must differ across splits.

### Route design

- Select six start-goal routes per held-out map for the final confirmatory campaign.
- Stratify routes by short, medium and long shortest-path length.
- Include at least one narrow-passage route and one dynamic-obstacle route per map.
- Validate that S0 can complete each route in the clean condition before freezing it.
- Publish route coordinates and shortest-path length in the experiment manifest.

#### Protocol amendment 1.1: finite replacement after eligibility failure

Approved 24 August 2026, before G6 and before any replacement was generated or run.
The original failed candidates remain part of the eligibility record and must never be
rerun or modified. For each failed eligibility candidate, exactly one replacement may
be generated with the existing deterministic route generator under the committed
configuration in `configs/routes/replacements_v1_1.yaml`.

The replacement seed is fixed as `1,000,000 + map_seed + original_route_index`. The
generator produces its normal six-route candidate set and the replacement takes the
same slot as the failed route, preserving its short/medium/long difficulty class. The
candidate must pass the original endpoint-clearance, inflated-grid reachability,
shortest-path and generated-world/map checks before execution. It receives a new route
ID ending in `_repl1` and records which failed route it replaces.

Each replacement receives exactly one clean-S0 attempt with severity 0 and seed 0. It
is eligible only when terminal state is `success`, success is true and collision is
false. No model, controller, threshold, map, ontology, generator setting or failed route
may change in response to the original outcome. If a replacement fails, no further
replacement is permitted and the campaign proceeds with the reduced route count.

Replacement logs are stored separately from protected confirmatory results. Primary
reporting uses the balanced set in which an eligible replacement substitutes for its
failed original. A sensitivity analysis uses only originally eligible routes and
excludes every replacement. This amendment and all seeds, candidate geometry, hashes,
thresholds and stopping rules must be committed before replacement execution.

### Synthetic perception data

Gazebo Sim supports segmentation cameras that produce label maps. Use paired RGB and semantic frames to generate synthetic training data at scale. Keep the label camera as an offline ground-truth source. The runtime navigation system must consume the learned model output, not perfect simulator labels.

- Randomise texture, lighting, object pose and camera noise during training data generation.
- Store scene identifier, random seed, camera intrinsics and class map for every frame.
- Prevent near-duplicate frames from crossing train, validation and test layout splits.
- Inspect class balance and report the proportion of pixels and instances per class.
- Create a small manually reviewed quality-control set to catch incorrect simulator labels.

---

## 9. Distribution-shift benchmark

Each shift has a clean level 0 and three frozen severity levels. Choose exact parameter ranges during validation, then publish them before running the held-out test campaign.

| Shift family | Level 1 | Level 2 | Level 3 | Main failure mechanism |
| --- | --- | --- | --- | --- |
| Lighting | Mild intensity or colour-temperature change | Low light plus local shadows | Severe low light, glare or mixed illumination | Visual features and confidence calibration degrade. |
| Texture and appearance | Alternative floor or wall textures | Unseen material families | Photorealistic or strongly stylised domain change | Appearance changes without corresponding geometry change. |
| Camera corruption | Light Gaussian noise or blur | Motion blur plus exposure error | Partial dropout, severe blur or lens occlusion | Input quality becomes unreliable. |
| Semantic novelty | Familiar objects in new poses | Unseen object instances from known classes | Unknown objects occupying traversable-looking regions | The model is forced beyond training support. |
| Dynamic obstacles | One slow actor | Multiple actors with route crossings | Dense or adversarial crossings | Planning must react to changing local risk. |
| Layout shift | Rearranged furniture | New topology with narrow passages | Combined unseen topology and deceptive shortcuts | Generalisation beyond memorised routes. |

**Factorial discipline.** Run single-family shifts for the confirmatory analysis. Reserve combined shifts for a clearly labelled stress-test appendix. Otherwise the source of failure becomes impossible to identify.

---

## 10. Experimental protocol

### Episode sequence

1. Reset the simulator, robot pose, actors and random-number generators.
2. Load the map, route, system variant, shift family and severity from an immutable manifest.
3. Wait for localisation convergence and required sensors.
4. Begin logging before sending the goal.
5. Terminate on success, collision, timeout, planner failure or unrecoverable localisation failure.
6. Write one immutable summary record and retain the full ROS bag for failed episodes and a sampled subset of successes.
7. Do not manually rerun or remove an episode. Mark infrastructure-invalid episodes using prespecified rules.

### Pilot execution-concurrency amendment (v1.2, 2026-08-24)

The balanced development/validation pilot may execute with exactly three concurrent
workers on the same frozen host. Workers use ROS domain IDs 60, 61 and 62; Gazebo
partitions and worker identifiers `pilot-w0`, `pilot-w1` and `pilot-w2`; and separate
ROS and Gazebo log roots below `/tmp`. Pre-episode and teardown orphan
checks must be worker-scoped; one worker must never discover, terminate or consume
another worker's processes or topics. The immutable manifest, row order, systems,
treatments, maps, routes, seeds, stopping rules and result schema remain unchanged.

Rows completed by the original serial runner remain in the campaign and must not be
rerun. Parallel workers claim only incomplete manifest rows. Each claim must be atomic,
and campaign completion still requires exactly one result for every manifest key. A
three-worker development smoke must demonstrate domain/partition isolation, complete
teardown and absence of cross-worker topic discovery before the pilot resumes. Worker
count is fixed at three after that smoke; it must not be tuned based on pilot outcomes.

### Pilot execution-concurrency amendment (v1.3, 2026-08-24)

Live resource sampling under three workers showed approximately 26% aggregate CPU use,
23 GiB available memory and 3-39% GPU use. Before inspecting aggregate pilot outcomes,
the user approved increasing the fixed pilot concurrency to exactly six workers. The
additional workers use ROS domain IDs 63, 64 and 65, worker IDs and Gazebo partitions
`pilot-w3`, `pilot-w4` and `pilot-w5`, and their own ROS/Gazebo log roots. Every other
v1.2 isolation, atomic-claim, preservation and stopping rule remains unchanged.

All rows completed under serial or three-worker execution remain in the campaign and
must not be rerun. A six-worker development smoke must demonstrate six unique rows,
domain/partition isolation, complete teardown and no cross-worker discovery before
resumption. After that smoke, pilot worker count is fixed at six and must not be tuned
from pilot outcomes. Resource saturation that causes missed sensor deadlines is an
outcome, not grounds to delete or rerun a cell.

### Measurement-remediation amendment (v1.4, 2026-08-25)

This amendment was issued before G6 and before any protected confirmatory outcome was
run. A forced-contact diagnostic established that the original contact sensor covered
only `base_collision`: the robot stopped against a wall on its forward camera geometry
while the logger received no contact. The 3,563 completed rows of the protocol-v1.3
pilot therefore do not measure the whole-robot collision co-primary outcome. That
campaign is permanently stopped at 3,563/3,648. Its rows, four invalid attempts and
exclusion declarations remain immutable, but the campaign is classified as aborted
engineering evidence. It must not supply collision baselines, confirmatory power,
hypothesis tests or G6 evidence. Descriptive success/runtime analyses must be labeled
exploratory and kept separate from corrected results.

The replacement pilot uses a new manifest hash and measurement contract `2.0`. It is
balanced from the start; no old row is carried forward and no old cell is completed.
Before that manifest is generated, all of the following are mandatory:

1. Contact sensors cover every robot collision geometry. Evaluation code filters robot
   self-contact and ordinary wheel/caster support against the ground plane, republishes
   only disqualifying contacts, and passes a forced camera-to-wall contact test.
2. Every valid semantic episode contains frame-matched evaluation-only mIoU, ECE, NLL,
   Brier score, uncertainty, inference latency and missed-frame measurements. Gazebo
   labels remain forbidden to every navigation component.
3. Every valid episode contains at least one active LiDAR scan, raw minimum LiDAR range,
   footprint-adjusted minimum clearance and an explicit zero-floor censoring flag.
   Near collisions count entries below 0.10 m and do not re-arm until clearance reaches
   0.12 m.
4. GPU provenance names a parsed device record rather than a CSV header. Validation of
   an independent result directory uses only an explicitly supplied exclusion ledger;
   it cannot inherit unrelated declarations from the repository archive.
5. The novelty shift contains deterministic, physically collidable low obstacles. They
   are 0.10 m high, below the frozen 0.271 m horizontal LiDAR scan plane, visible to the
   RGB-D camera, evaluation-labeled `unknown`, and placed by the existing deterministic
   route-point generator. Severity fixes exactly one, two and three obstacles. Their
   dimensions, poses, labels, scan height and generated-world hash are recorded in each
   treatment. Maps, routes, planner, controller and stopping rules are unchanged.
6. S3 mutual information is divided by its validation-only pixelwise p95
   (`0.007825160399079323`) and clipped to `[0,1]` before applying `lambda_u=0.25`.
   The previous theoretical `log(6)` divisor made its mean contribution about 0.03
   percentage points; the frozen validation scale makes the mean contribution 5.15
   percentage points and p95 contribution 25 points. The selection data, hashes and
   deterministic recomputation are recorded in
   `results/derived/uncertainty_scale_v1_4.json` and use no protected data.

Changing the novelty treatment invalidates the earlier treatment-validation evidence;
development/validation treatment integrity must be rerun under v1.4 before the corrected
pilot. No protected route is rerun for eligibility. Earlier clean-S0 successes remain
route-feasibility evidence, but their recorded collision=false values are explicitly
unknown because of the sensor defect. This avoids selecting protected routes using a
second outcome-dependent screen. All protected collision outcomes begin only after G6.

Pilot power may use only corrected v1.4 development/validation rows. If corrected
collision incidence is too low to estimate the preregistered effect, power is reported
as not estimable; zero observed legacy collisions must not be converted into a baseline.
The 6,840-episode primary confirmatory design is 1.875 times the 3,648-episode pilot,
both overall and within matched primary cells; no document may describe it as eightfold.

### Renderer-health and fail-stop amendment (v1.5, 2026-08-25)

The first v1.4 treatment-integrity campaign wrote all 57 immutable rows, but it is not
admission evidence. Its first 41 rows were non-invalid and its final 16 rows, all on
`val_02`, were invalid for `missing_mandatory_topic_before_goal`. A subsequent isolated
serial diagnostic received zero messages on `/clock` and every sensor topic while
Gazebo reported `_amdgpu_device_initialize: amdgpu_query_gpu_info_init failed`.
ROCm simultaneously reported a dead-process mutex and a render device at 98% allocated.
The run, its invalid rows and its append-only exclusions remain preserved as aborted
engineering evidence in `results/derived/shift_validation_v1_4_failure.json`. None of
its 41 non-invalid rows may be selected or combined with a later validation campaign.

Measurement v2 adds RGB, depth and evaluation-label rendering plus live semantic
outputs to every S1-S3 episode, so the earlier v1.3 six-worker clean smoke does not
qualify this heavier path. Before inspecting corrected pilot aggregates, concurrency is
therefore fixed at exactly three workers on ROS domains 60-62. Treatment validation and
the corrected pilot use new v1.5 manifests and hashes; all model, controller, treatment,
map, route, seed, outcome and analysis settings remain unchanged. No protected route or
outcome is involved in this amendment.

The campaign supervisor is fail-stop: the first child that writes an invalid row also
stops new queue claims. Sibling episodes already in flight may finish and all rows remain
immutable. After documented host recovery, resumption claims only incomplete manifest
keys; it never reruns the invalid key. Every invalid controller exception and complete
topic-rate report is retained in that run's `controller.log`. GPU provenance must use a
non-render-node PCI query; `rocm-smi` is forbidden inside an episode because a wedged
driver can leave that probe in uninterruptible kernel sleep after its nominal timeout.

After a host reboot, a three-worker S3 development smoke must demonstrate live RGB,
depth, evaluation labels and all semantic outputs, unique rows, isolated domains and
complete teardown. Only then may the full 57-cell v1.5 treatment validation be frozen
and run. Any invalid treatment-validation row fails that evidence set. The corrected
pilot may begin only after all 57 v1.5 treatment cells pass schema, modality and
treatment-integrity checks.

### Raw-LiDAR precision amendment (v1.6, 2026-08-25)

The v1.5 treatment campaign stopped exactly as designed after 20 immutable rows when
the next child could not write a schema-valid summary. The affected `val_00`, dynamic
severity-2 episode had measured a positive LiDAR return between the frozen `0.00001 m`
sensor floor and `0.00005 m`; summary serialization rounded it to four decimals and
created `0.0000 m`. The schema correctly rejected that value because the raw range must
remain positive. This was serialization precision loss, not a zero-range observation,
treatment failure or invalid episode. No immutable row exists for the failed attempt.

The 20 v1.5 rows and failed-attempt logs are preserved as aborted engineering evidence
in `results/derived/shift_validation_v1_5_failure.json`. They may not be selected,
rerun within v1.5, or combined with later evidence. Raw minimum LiDAR range is now stored
at its measured floating-point precision; footprint clearance retains its preregistered
four-decimal representation and explicit zero-floor censor flag. No sensor, threshold,
map, route, treatment, model, controller, seed, outcome definition or protected data is
changed.

Treatment validation and the corrected pilot therefore receive new v1.6 campaign
identities, manifests, hashes and locks. The validated three-worker topology and v1.5
fail-stop supervisor remain mandatory. All 57 v1.6 treatment cells must complete and
pass integrity checks before the corrected pilot begins.

### Six-worker storage-isolation amendment (v1.7, 2026-08-25)

Before aggregate pilot analysis, the corrected v1.6 pilot was paused after 85 immutable
rows at the user's request to use six workers. Three in-flight children received the
external interrupt, wrote no rows and remain ordinary incomplete manifest keys. All 85
rows remain immutable; no cell is deleted or rerun.

Live three-worker sampling showed approximately 50% CPU idle but 12.5% I/O wait, 73%
discrete-GPU use and 98-99.5% NVMe utilization while ROS bags were active. The separate
Samsung SATA SSD at `/mnt/ssd` was idle with 653 GiB available. Protocol v1.7 therefore
moves only transient/retained bag bytes to
`/mnt/ssd/risk-calibrated-nav/bags/pilot_v1_6`; summaries, logs, configurations and all
immutable rows remain in the repository. Successful bags retain the existing deletion
rule. Each retained failure bag receives a stable symlink at `results/bags/<run_id>`.
Bag location is evaluation storage only and is never read by simulator, perception,
localisation, planner or controller.

Concurrency may increase to exactly six isolated workers on ROS domains 60-65 only
after a worst-case six-worker S3 development smoke exercises RGB, depth, labels, all
semantic outputs and external bag I/O. It must produce six unique schema-valid rows,
zero invalids, empty post-run domains and zero orphans. The supervisor's first-invalid
fail-stop rule remains unchanged. If the smoke fails or the AMD renderer reports a
device error, the amendment is rejected and the pilot resumes with three workers. No
model, treatment, map, route, seed, threshold, endpoint or analysis rule changes.

### Eight-worker finite admission amendment (v1.8, 2026-08-25)

Before aggregate pilot analysis, the user requested one attempt to establish whether
the storage-isolated host can safely sustain exactly eight workers. The v1.7 pilot is
paused after 176 immutable rows (85 from the original three-worker phase and 91 from
the six-worker phase); 3,472 manifest keys remain incomplete. Three interrupted
children wrote no row and remain ordinary incomplete keys. Their partial bags are
preserved separately and are not outcomes.

Exactly one eight-worker engineering smoke is permitted, using S3, camera severity 3,
the same `dev_00_r0`/`dev_00_r1` route balance as the v1.7 smoke, fixed seeds 950-957,
ROS domains 60-67, isolated worker partitions/log roots, and external bag root
`/mnt/ssd/risk-calibrated-nav/bags/smoke_v1_8`. Admission requires eight unique
schema-valid success rows, complete finite measurement-v2 perception and LiDAR
telemetry, zero invalids, no renderer/device error, empty post-run domains, zero
orphans, and effective batch throughput strictly greater than the v1.7 smoke's recorded
545 episodes/hour. Failure of any condition rejects eight workers permanently and the
unchanged pilot resumes with the already-admitted six-worker topology.

If admitted, the remaining pilot keys use exactly eight workers on domains 60-67 with
the existing SSD bag root and first-invalid fail-stop rule. The smoke may not be rerun,
and no further concurrency or storage amendment is permitted before G6. All completed
pilot rows remain immutable and no model, treatment, map, route, campaign seed,
threshold, endpoint or analysis rule changes.

### Action-acknowledgement repair amendment (v1.9, 2026-08-25)

The v1.8 corrected pilot fail-stopped with 400/3,648 immutable rows after an S1
novelty-severity-3 cell terminated in 0.205 seconds and lacked a complete semantic
measurement frame. Nav2's behavior tree logged that `follow_path` failed to acknowledge
its goal within the frozen `default_server_timeout=20 ms`; `controller_server` then
logged receipt of that same goal 6.174 ms after the timeout. An earlier six-worker cell
showed the same false timeout and accepted the goal 14.356 ms afterward. This is a host
scheduling deadline defect, not a route, treatment, model or navigation failure.

The invalid row, its exclusion, logs and retained bag remain immutable. Because changing
the behavior-tree acknowledgement deadline changes whether cells become planner
failures, all 400 v1.6 pilot rows are retired together as aborted engineering evidence.
They may not supply G5 power estimates or be combined with repaired rows. No failed cell
is rerun within its campaign.

Protocol v1.9 raises only `bt_navigator.default_server_timeout` from 20 ms to 500 ms,
matching a scheduling-safe control-plane interval while remaining far below the frozen
episode timeout. Planner, controller, model, treatment, maps, routes, campaign seeds,
outcome definitions and analysis rules remain unchanged. A fresh balanced `pilot_v1_9`
manifest and lock are required. Before it runs, one eight-worker worst-case S3 smoke
with new fixed seeds 960-967 must produce eight exact schema-valid rows, complete
measurement-v2 telemetry, zero invalids or acknowledgement-timeout log messages, empty
domains and zero orphans. That smoke is engineering-only and uses no protected data.

### Lifecycle-readiness and six-worker amendment (v1.10, 2026-08-25)

The repaired v1.9 pilot fail-stopped after 456 immutable rows: 455 valid rows and one
declared `logging_failure`. The affected S3 texture-severity-2 cell ended in 0.102
seconds. Its Nav2 log contains `Action server is inactive. Rejecting the goal.` The
`navigate_to_pose` action was discoverable because Nav2 creates it while configuring,
but `bt_navigator` had not yet reached lifecycle state `ACTIVE`. Action discovery was
therefore incorrectly treated as readiness.

The invalid row, exclusion, logs and bag remain immutable and the failed cell is never
rerun. The 455 preceding valid rows remain part of `pilot_v1_9`: the repair adds only a
pre-goal infrastructure gate on `/bt_navigator/get_state` and does not change any
system, map, route, treatment, seed, planner, controller, timeout, endpoint, metric or
analysis setting. Resumption skips all 456 completed manifest keys.

At the user's direction, resumed execution uses exactly six workers on domains 60-65.
Before resumption, one six-worker S3 development smoke with fixed seeds 970-975 must
confirm lifecycle-active dispatch, six exact schema-valid rows, complete measurement-v2
telemetry, zero invalids, empty domains and zero orphans. If it fails, the pilot remains
stopped. No further concurrency change is permitted before G6.

### Unclean-host-interruption amendment (v1.11, 2026-08-26)

The six-worker `pilot_v1_9` resumption was interrupted by an unclean host shutdown.
The previous boot journal ends abruptly at 2026-08-25T21:35:14.737264Z. Five workers'
active measurement intervals overlap the final 15 seconds before that endpoint; all
five Nav2 logs show a synchronized `follow_path` control-plane acknowledgement timeout
at 21:35:03-04Z and their immutable rows were written at 21:35:06-07Z. The preceding
completed row was outside the interruption window. One sixth in-flight attempt wrote no
row and remains an ordinary incomplete manifest key.

Protocol section 10 already prespecifies external process interruption unrelated to
navigation performance as invalid. Because the host evidence became available only
after reboot, the five raw `planner_failure` rows remain byte-for-byte immutable and
receive append-only `external_interruption` declarations. Validation treats this as an
effective invalid classification; analysis excludes the rows and emits an explicit
`excluded_episodes.csv` audit table. The five completed manifest keys are never rerun.

For any future unclean boot before study completion, this same finite rule applies:
exclude a completed row only when its active interval overlaps the final 15 seconds of
the prior boot and at least two isolated worker logs show the same wall-clock
control-plane interruption signature in that window. In-flight attempts that wrote no
row remain incomplete. No outcome-only failure, isolated timing event, or row outside
the window qualifies.

The manifest, systems, treatments, maps, routes, seeds, endpoints, 500 ms control-plane
deadline and six-worker topology remain unchanged. Before resumption, exactly one
post-reboot six-worker S3 development health smoke is permitted on domains 60-65. It
uses `dev_00`, texture severity 2, alternating routes `dev_00_r0`/`dev_00_r1`, and
fixed seeds 980-985. It must produce six exact schema-valid rows with complete
measurement-v2 telemetry, zero invalids, no acknowledgement or lifecycle-rejection
signature, empty domains and no orphans. If it fails, the pilot remains stopped.

The admitted post-reboot resumption subsequently fail-stopped at 714/3,648 immutable
rows after one `planner_server` process received SIGSEGV in the rclcpp simulated-time
clock callback before Nav2 activation or goal dispatch. This is a process-level
infrastructure invalid under section 10. Its raw row, logs, crash-report hash and
append-only exclusion are retained and its manifest key is never rerun. No system,
concurrency, treatment, route, seed, endpoint or analysis rule changes. Documented
process and host recovery permits the existing supervisor to claim only the 2,934
incomplete keys with the unchanged six-worker topology; another invalid again invokes
the same fail-stop.

### Simulated-time action-timer containment amendment (v1.12, 2026-08-26)

The unchanged six-worker restart preserved 303 additional unique rows and then
fail-stopped at 1,017/3,648 when `smoother_server` received SIGSEGV during lifecycle
configuration. This second failure has the same instruction-level crash signature as
the preceding `planner_server` failure. Both raw invalid rows and exclusions remain
immutable, and neither failed manifest key may ever be rerun.

The apport core proves a finite upstream startup race. The crashing `/clock` thread was
inside `rcl_set_ros_time_override -> _rcl_timer_time_jump`; register `RAX` was zero at
the instruction that dereferences `timer->impl`. Concurrently, the lifecycle thread
was inside `rcl_action_server_init -> rcl_timer_init2`. In the pinned Jazzy rcl source,
`rcl_timer_init2` registers `_rcl_timer_time_jump` before allocating and assigning
`timer->impl`. The rcl action-server C path does not take rclcpp's clock mutex, so a
clock sample can invoke the callback during that half-initialised interval. The two
different Nav2 processes, identical stack, and concurrent action-server construction
rule out a planner plugin, smoother plugin, GPU, memory, storage or treatment cause.

Protocol v1.12 changes only the pre-goal launch sequence. Nav2 localization and
navigation processes start with `use_sim_time=false`, complete lifecycle configuration
and activation, and create every action-server timer. The controller requires the
pinned twelve-node lifecycle set (`map_server`, `amcl`, `controller_server`,
`smoother_server`, `planner_server`, `route_server`, `behavior_server`,
`velocity_smoother`, `collision_monitor`, `bt_navigator`, `waypoint_follower`, and
`docking_server`) to report `ACTIVE`. It then sets `use_sim_time=true` successfully on
those nodes and both lifecycle managers. This must finish before AMCL convergence,
perception startup, bag recording, measurement activation or goal dispatch. Thus no
experimental episode runs on wall time. Models, controllers, costmaps, maps, routes,
treatments, seeds, outcome definitions, thresholds, six-worker topology and analysis
rules remain unchanged.

Exactly one six-worker containment smoke is permitted before resumption. Its immutable
manifest is `manifests/startup_race_six_worker_smoke_v1_12.csv`: system S3, development
map `dev_00`, alternating routes `dev_00_r0`/`dev_00_r1`, texture severity 2, fixed
seeds 990-995, domains 60-65, one attempt per cell. It admits resumption only if all six
rows are exact, schema-valid and successful; measurement-v2 perception fields and scan
counts are complete; no pre-goal process death, action acknowledgement timeout or
lifecycle rejection appears; and domains, worker processes and transient bags are
empty after cleanup. If any condition fails, the pilot remains stopped. The smoke is
development-only, its seeds are outside the pilot, and no protected data is accessed.

If admitted, only the 2,631 incomplete `pilot_v1_9` keys may be claimed. All 1,017
completed keys are skipped. The first invalid still fail-stops the campaign. Pilot
analysis reports the balanced full eligible set and a descriptive execution-phase
sensitivity analysis (pre-v1.12 versus v1.12) on development/validation data; this
diagnostic cannot change G6 thresholds, exclusions, models or protected-test handling.

### External-host contention and lagged-frame pairing amendment (v1.13, 2026-08-26)

The admitted v1.12 restart wrote seven further immutable rows and correctly
fail-stopped at 1,024/3,648. Four rows are non-invalid. Three already-running siblings
are immutable invalids: one `logging_failure` after 43.073 seconds and two
`missing_mandatory_topic_before_goal` semantic-output liveness failures. All three raw
rows, logs, exclusion declarations and the retained bag remain unchanged; none of their
manifest keys may be rerun.

This run overlapped a separate, non-study host workload launched from
`/home/eao/Workspace/meta-harness-plus`: `auto_iterate_v2.py --target 26 --never-stop`.
At audit it had driven Docker to 190 containers (17 running), continuous container
start/stop churn and load averages 26.12, 51.37 and 55.94 on 24 logical CPUs. This is
external process interference unrelated to navigation performance under section 10,
not resource use caused by a tested system. The two pre-goal rows measured semantic
output rates of 0.4 Hz and, for one required stream, 1.9 Hz against the frozen 2.0 Hz
floor. The floor, model and six-worker topology do not change.

The retained 297.7 MiB bag for the post-goal logging invalid contains 19 frame stamps
shared by ground-truth labels, probabilities, uncertainty and inference latency. The
metrics were nevertheless empty because `EpisodeMonitor` always anchored pairing on
the newest 10 Hz label. When inference lagged, that newest label had no output yet, so
the matcher returned without consuming an older complete frame. The evaluation-only
repair searches the existing bounded buffers oldest-first and consumes the first frame
with all four streams within the unchanged 2 ms tolerance. It changes no perception
publisher, model output, navigation input, risk value, controller, endpoint, threshold
or treatment. A regression reproduces the old starvation, and offline replay of the
immutable invalid bag recovers all 19 complete frames and finite metrics. The raw row
remains invalid and is not rewritten or reclassified.

No further episode or smoke may start while the unrelated controller is running.
Recovery requires all of the following to be committed before execution: no process
command line contains `meta-harness-plus/scripts/auto_iterate_v2.py`; the one-minute
load average is at most 12.0 for five consecutive samples one minute apart; and no
study ROS, Gazebo or campaign process survives. This is a host-admission condition, not
an outcome-dependent exclusion or concurrency change.

After that condition holds, exactly one six-worker development-only recovery smoke is
permitted. Its immutable manifest is
`manifests/host_recovery_pairing_smoke_v1_13.csv`: S3, `dev_02`, route
`dev_02_r2_repl1`, lighting severity 1, fixed seeds 1000-1005, domains 60-65 and one
attempt per cell. It admits resumption only if all six rows are exact, schema-valid
successes with complete measurement-v2 perception metrics and positive scan counts;
the frozen semantic-output rate gate passes; no process death, lifecycle rejection or
action acknowledgement timeout occurs; and domains, worker processes and transient
bags are empty after cleanup. Failure ends the recovery path; no smoke cell is repeated
or replaced. If admitted, only the 2,624 incomplete pilot keys may be claimed, all
1,024 completed keys are skipped, six workers remain fixed, and the first invalid still
fail-stops execution. No protected data is accessed.

### Frozen worker transport and fresh-pilot amendment (v1.14, 2026-08-26)

The v1.13 recovery path remains closed. Its six smoke rows, including five pre-goal
invalids, are preserved unchanged; none may be rerun or replaced. No incomplete
`pilot_v1_9` key may be claimed, and no v1.9 result may be copied into a later campaign.

A development-only infrastructure diagnosis reproduced the selective transport
failure without running a route or writing a campaign row. Six isolated simulators
launched from the inherited caller environment, where `RMW_IMPLEMENTATION`,
`CYCLONEDDS_URI` and `GZ_IP` were unset and discovery was `SUBNET`, produced one worker
with healthy 10 Hz scan but zero `/clock`; the other five passed. The identical six
workers launched with the repository middleware contract produced six healthy clocks
at approximately 334 Hz and six 10 Hz scans. This establishes the causal class as an
unfrozen inherited middleware environment, although it does not attribute the failure
to one individual variable within that contract.

The campaign controller now overrides the caller for every worker with
`rmw_cyclonedds_cpp`, the committed CycloneDDS configuration,
`ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST` and `GZ_IP=127.0.0.1`, in addition to the
existing per-worker domain and Gazebo partition. A regression starts from deliberately
conflicting values and requires the frozen values. A fresh six-worker live check
through that controller function passed 6/6 clocks and scans from the same conflicting
parent environment. These are infrastructure diagnostics, not eligibility,
treatment-validation or pilot outcomes. No protected data was accessed.

Before any new pilot cell, exactly one development-only transport admission smoke is
permitted. Its manifest must be committed separately before execution and contain six
S3 cells on `dev_03`, route `dev_03_r2`, texture severity 2, fixed seeds 1100-1105,
workers/domains 60-65 and exactly one attempt per cell. Admission requires six exact,
unique, schema-valid successes; complete measurement-v2 perception metrics; positive
scan counts and a positive `/clock` count for every worker; the frozen semantic-output
rate gate; no process death, lifecycle rejection or action-acknowledgement timeout; and
empty domains, worker processes and transient-bag root after cleanup. Any failed
criterion closes v1.14: no smoke cell may be rerun or replaced and no pilot starts.

If and only if the smoke passes, freeze a separate execution lock and start a wholly
fresh balanced campaign named `pilot_v1_14`: 3,648 cells with the unchanged four
systems, eight development/validation maps, three prespecified eligible route slots per
map, clean plus six frozen shift families, three shifted severities and seeds 0-1. It
uses a new results directory and bag root, reuses zero result rows from any earlier
pilot, runs exactly six workers and fail-stops on the first invalid before another work
claim. Already-running siblings may finish and are retained. Any later resumption may
claim only incomplete `pilot_v1_14` keys under a prospectively committed recovery rule;
it may never merge v1.9 rows. G6 and protected test outcomes remain untouched.

The one permitted smoke subsequently produced six exact schema-valid successes with
complete measurement-v2 telemetry and healthy clock, scan and semantic-output gates.
Two `collision_monitor` processes then received SIGSEGV after supervisor SIGINT during
post-success teardown. These events match the previously documented Nav2 shutdown
defect and did not alter either success row, but the committed v1.14 lock forbids
process death without a teardown exception. The criterion therefore fails literally.
All six rows are preserved; no smoke cell is rerun or replaced; v1.14 is closed; and
`pilot_v1_14` is not generated or executed.

### Post-success teardown classification amendment (v1.15, 2026-08-26)

The v1.14 path remains closed. Its six successful smoke rows and two teardown
SIGSEGV records are preserved unchanged; none may be rerun, replaced or reclassified,
and `pilot_v1_14` remains forbidden. Protocol v1.15 changes only prospective admission
classification for the already documented Nav2 `collision_monitor` shutdown defect.

A process exit is a permitted teardown-only event, rather than a disqualifying process
death, only when every following condition is established from the retained row and
launch log: the episode reached its terminal success state and completed measurement
before supervisor teardown; the first failure occurs after the launch log records
supervisor-initiated SIGINT; the process is exactly `collision_monitor`; its exit code
is exactly -11; no other process dies; the immutable row is an exact schema-valid
success with complete measurement-v2 telemetry; and post-run domain, process and
transient-bag cleanup passes. Every permitted event is counted and reported. A death
before terminal measurement, without preceding supervisor SIGINT, in another process,
with another exit code, or alongside incomplete cleanup remains disqualifying. This
classification changes neither navigation outcomes nor any earlier row.

Exactly one new six-worker development-only admission attempt is permitted after its
manifest and execution lock are separately committed. It contains S3, `dev_04`, route
`dev_04_r2`, texture severity 2, fixed seeds 1200-1205, domains 60-65 and one attempt
per cell. Admission requires six exact unique schema-valid successes, complete
measurement-v2 perception metrics, positive scans, the frozen clock and semantic-output
gates, no lifecycle rejection or action-acknowledgement timeout, no disqualifying
process death under the rule above, and complete cleanup. Up to one qualifying
teardown-only `collision_monitor` event per worker is permitted and reported. Any other
failed criterion closes v1.15; no cell may be repeated or replaced.

If and only if admitted, freeze a wholly fresh balanced campaign named
`pilot_v1_15`: the unchanged 3,648-cell design, a new results directory and bag root,
zero reused rows from every earlier pilot or smoke, exactly six workers and the existing
first-invalid fail-stop supervisor. Its execution manifest and lock must be committed
before the first cell. A later restart may claim only incomplete `pilot_v1_15` keys
under a prospectively committed recovery rule. G6 and protected test outcomes remain
untouched.

The one permitted v1.15 smoke subsequently produced six exact schema-valid successes,
complete measurement-v2 telemetry and healthy clock, scan and semantic-output gates.
Three workers exhibited the prospectively permitted post-SIGINT
`collision_monitor -11` event. Worker 1 instead logged three post-SIGINT exits -2 in
`lifecycle_manager_localization`, `amcl` and `map_server`. Although these occurred only
during requested teardown after successful measurement, they do not satisfy the exact
process/code signature frozen above and are therefore disqualifying. All six rows are
preserved; no cell is rerun or replaced; v1.15 is closed; and `pilot_v1_15` is not
generated or executed.

### Coordinated launch-shutdown amendment (v1.16, 2026-08-26)

The v1.14 and v1.15 paths remain closed exactly as recorded. Protocol v1.16 neither
reclassifies nor reuses their rows. The three failed development-only teardown
verification sets and the passing parent-launch verification are also permanently
engineering-only: no row, seed outcome or bag from those sets may enter admission,
pilot analysis or a research claim.

Retained diagnosis established the teardown root cause. Process-group SIGINT reached
each ROS launch parent and all of its children, after which launch forwarded a second
SIGINT to the children. The controller now requests lifecycle shutdown in navigation-
then-localization order, allows a fixed two-second settle, signals only the ROS launch
parent, waits up to eight seconds for Nav2 launch to exit, and signals simulation last.
A six-worker no-result diagnosis and a separate six-worker real episode verification
both produced zero process-death or failed-termination signatures; the latter recorded
18 clean process exits per worker. The full 173-test suite passes. No protected data
was accessed.

Exactly one prospective admission attempt is permitted after a separately committed
manifest and execution lock. The fixed cells are S3, `dev_05`, route `dev_05_r0`,
texture severity 2, seeds 1400-1405, workers/domains 60-65 and exactly one attempt per
cell. This next unused development map/route was selected before execution and not from
the observed navigation outcomes of an engineering set. Admission requires six exact
unique schema-valid successes, complete measurement-v2 perception fields, positive
scan counts, the frozen clock and semantic-output gates, successful navigation-then-
localization lifecycle shutdown, parent-only launch signaling, zero process-death and
failed-termination signatures, no lifecycle rejection or action-acknowledgement
timeout, empty isolated domains and study processes, and an empty admission bag root.
Any failed criterion closes v1.16; no cell may be repeated or replaced.

If and only if admitted, generate and freeze a wholly fresh balanced campaign named
`pilot_v1_16`: the unchanged 3,648-cell design with four systems, eight development/
validation maps, three prespecified eligible route slots per map, clean plus six frozen
shift families, severities 1-3 and seeds 0-1. It must use new result and bag roots,
reuse zero rows from every earlier campaign or engineering set, run exactly six workers
and retain the first-invalid fail-stop rule. Its manifest and execution lock must be
committed before its first cell. Any later recovery may claim only incomplete
`pilot_v1_16` keys under a separately prospective committed rule. G6 remains unopened
and protected test data remain untouched.

The one permitted v1.16 admission subsequently produced six exact schema-valid
successes with complete measurement-v2 telemetry, healthy preflight and semantic gates,
and clean Nav2 exits on every worker. During later simulator teardown, worker 0's
`parameter_bridge` received supervisor-coordinated SIGINT and aborted with exit -6.
The frozen rule forbids every process death, so admission fails literally. All six rows
are preserved; none may be rerun or replaced; v1.16 is closed; and `pilot_v1_16` is not
generated or started. Protected data remain untouched.

### Bridge-first simulator-shutdown amendment (v1.17, 2026-08-26)

Protocol v1.16 remains closed and its six successful admission rows are preserved
without rerun, replacement or reclassification. The subsequent bridge-first and
extended-grace verification rows are development-only engineering evidence and may not
enter admission, pilot analysis or claims.

The simulator teardown now locates the launch-owned `parameter_bridge`, sends one
SIGINT while Gazebo transport remains alive, waits up to five seconds for its clean
exit, records exactly how many bridges were found and stopped, and only then signals
the simulator launch parent. Gazebo has a bounded 15-second SIGINT grace; the controller
retains a 20-second hard fallback. A six-worker simulator-only diagnosis and a separate
six-worker real episode verification both produced zero deaths and zero failed-
termination escalations. In the real-path verification, every worker recorded exactly
one bridge found and cleanly stopped plus 18 clean process exits. All 175 tests pass.

Exactly one new admission attempt is permitted after its manifest and execution lock
are separately committed. It contains S3, `dev_02`, route `dev_02_r0`, texture severity
2, seeds 1500-1505, workers/domains 60-65 and one attempt per cell. Admission requires
six exact unique schema-valid successes, complete measurement-v2 perception, positive
scan counts, healthy frozen clock and semantic-output gates, exactly one bridge found
and cleanly stopped per worker, zero process-death and failed-termination signatures,
no lifecycle rejection or action-acknowledgement timeout, clean domains/processes and
an empty admission bag root. Any failed criterion closes v1.17; no cell may be repeated
or replaced.

If and only if admitted, generate and freeze a wholly fresh balanced campaign named
`pilot_v1_17` with the unchanged 3,648-cell design, new result and bag roots, zero reused
rows, exactly six workers and the first-invalid fail-stop supervisor. Its manifest and
execution lock must be committed before its first cell. A later recovery may claim only
incomplete `pilot_v1_17` keys under a separately prospective committed rule. G6 and
protected test data remain untouched.

The one permitted v1.17 admission subsequently passed every locked criterion: six
exact schema-valid successes with complete measurement-v2 telemetry and healthy gates;
exactly one bridge found and cleanly stopped per worker; zero process deaths, failed
terminations, lifecycle rejections or action-acknowledgement timeouts; 18 clean process
exits per worker; and empty domains, processes and bag root. The admission rows remain
separate and are not pilot data. A separately committed `pilot_v1_17` manifest and lock
may now be created under the rule above. Protected data remain untouched.

### Ten-worker finite concurrency amendment (v1.18, 2026-08-26)

No `pilot_v1_17` manifest or pilot row existed when the user requested a ten-worker
trial after the external meta-harness and its containers were removed. The passing
v1.17 admission remains valid evidence for the six-worker fallback, but its six-worker
pilot authorization is not silently widened. This amendment changes only the campaign
runner's orchestration ceiling from eight to ten; no model, controller, sensor,
treatment, map, route, threshold, outcome, generator setting or analysis rule changes.

Exactly one development-only ten-worker concurrency admission is permitted after its
manifest and execution lock are separately committed. To compare the concurrency
change against v1.17 on the same workload, it uses S3, `dev_02_r0`, texture severity 2,
new seeds 1600-1609, isolated workers and ROS domains 60-69, and a fresh result and bag
root. Every fixed cell receives exactly one attempt. The admission must produce ten
exact unique schema-valid successes with complete measurement-v2 perception, positive
scan counts, healthy clock and semantic gates, exactly one bridge found and cleanly
stopped per worker, zero process deaths or failed-termination escalations, no lifecycle
rejection, action-acknowledgement timeout or renderer/device error, clean isolated
domains/processes and an empty bag root. Effective batch throughput must be strictly
greater than 200 episodes/hour, a prospectively fixed material improvement over the
166 episodes/hour v1.17 admission. Any failed condition rejects ten workers; no cell
may be repeated or replaced.

If and only if the admission passes, generate and freeze a wholly fresh balanced
campaign named `pilot_v1_18` with the unchanged 3,648-cell design, new result and bag
roots, zero reused rows, exactly ten workers on domains 60-69 and the first-invalid
fail-stop supervisor. If it fails, v1.18 closes and the already-admitted v1.17 path may
instead freeze `pilot_v1_17` at exactly six workers; no intermediate worker count may
be selected from the observed admission. Either pilot's manifest and execution lock
must be separately committed before its first cell. G6 and protected test data remain
untouched.

The one permitted v1.18 admission subsequently produced ten exact schema-valid
measurement-v2 successes with complete perception, positive scans, all ten exact
bridge markers and clean final domains/processes/bag root. It nevertheless failed two
locked conditions: effective batch throughput was 128 episodes/hour rather than
strictly greater than 200, and the bridges for seeds 1603 and 1608 each exited -6 after
the supervisor's bridge-first SIGINT. Ten workers are therefore rejected. All ten rows
and both teardown deaths remain preserved; none may be rerun or replaced. Protected
data remain untouched.

### Fixed eight-versus-twelve concurrency tournament (v1.19, 2026-08-26)

After v1.18 rejected ten workers, the user requested finite trials at exactly eight and
twelve workers. This is an explicit prospective amendment to v1.18's fallback rule;
the v1.18 rows and failure remain immutable and are not reclassified. Protocol v1.19
raises only the campaign orchestration ceiling from ten to twelve. No study system,
controller, sensor, treatment, map, route, threshold, outcome, generator setting or
analysis rule changes.

Both development-only admissions, their order and their selection rule must be frozen
before either begins. The eight-worker attempt runs first using S3 `dev_02_r0`, texture
severity 2, seeds 1700-1707, domains 60-67 and fresh result/bag roots. The twelve-worker
attempt then runs exactly once using the same workload, new seeds 1800-1811, domains
60-71 and its own fresh roots. Every fixed cell receives one attempt; rows are never
rerun or replaced. Both attempts run even if the first fails so the requested finite
comparison is complete.

Each candidate requires all of its cells to be exact unique schema-valid successes
with complete measurement-v2 perception, positive scans, healthy clock and semantic
gates, exactly one bridge found and cleanly stopped per worker, zero process deaths,
failed-termination escalations, lifecycle rejections, action-acknowledgement timeouts
and renderer/device errors, clean isolated domains/processes and an empty bag root.
Each must also achieve effective batch throughput strictly greater than the v1.17
six-worker reference of 166 episodes/hour. Twelve workers pass the comparative
throughput gate only if their unrounded rate is at least the unrounded eight-worker
rate when eight otherwise passes; if eight fails, twelve need only exceed 166.

After both immutable attempts, select twelve workers only if all twelve-worker gates
pass. Otherwise select eight only if all eight-worker gates pass. If neither passes,
retain the already-admitted six-worker v1.17 fallback. No other concurrency test or
data-dependent worker count is permitted before G6. The selected path receives a
separately generated, checksummed and committed 3,648-cell `pilot_v1_19` manifest and
execution lock, fresh result/bag roots, zero reused engineering rows and the existing
first-invalid fail-stop rule. G6 and protected test data remain untouched.

The eight-worker attempt produced eight complete successes but only 143 episodes/hour
and one `parameter_bridge -6` death at seed 1707. The twelve-worker attempt produced
ten successes and two timeouts at seeds 1804-1805, retained both failure bags and
reached only 148 episodes/hour, although its teardown had zero deaths. Both candidates
therefore fail literally and are preserved without rerun or replacement. The v1.19
selection rule returns to six workers. Protected data remain untouched.

### Allocation-bounded inference and NVMe scratch amendment (v1.20, 2026-08-26)

Before any fresh pilot row existed, source profiling identified repeated CPU work in
the live Gaussian ensemble: identical colour/chromaticity/coordinate features and
class-sized delta tensors were rebuilt for every ensemble member. Commit `6611e9d`
computes shared features once and evaluates the same diagonal-Gaussian quadratic with
precomputed coefficients and matrix operations. A frozen-size benchmark improved from
13.6 to 5.1 ms median in one process and from 18.0 to 5.75 ms median under six
concurrent processes. Across all 90 frozen development/validation frames, S3 class
assignments were unchanged; S1 and S2 each differed at two near-tied pixels. Every
probability difference was at most 1.7e-5 and every quantized risk difference was at
most one cost level. All 179 tests pass.

Active MCAP recording moves to an NVMe scratch root under `results/bag_scratch`.
Successful bags are deleted there. A non-success bag is closed, atomically copied to a
fresh campaign archive on `/mnt/ssd`, removed from scratch and linked from
`results/bags`; archival failure stops the campaign before another claim. This keeps
active writes on NVMe without risking its 191 GiB free space: historical retained bags
show that failure evidence can exceed that capacity. No recorded topic, retention
rule, outcome or experimental input changes.

Two development-only verification sets are fixed before either execution. First,
exactly six S3 `dev_02_r0` texture-severity-2 cells use seeds 1900-1905 and domains
60-65. Pass requires six exact schema-valid successes, complete measurement-v2 fields,
positive scans, all clock/semantic gates, median inference latency strictly below
30 ms, effective batch throughput strictly above the old six-worker 166 episodes/hour
reference, one bridge found and cleanly stopped per worker, zero process death or
failed termination, clean domains/processes, empty NVMe scratch and empty SATA archive.

Only if six passes, exactly one eight-worker set runs using the same workload, new
seeds 2000-2007 and domains 60-67. It must pass every corresponding gate, have median
inference latency below 30 ms and have unrounded throughput strictly greater than the
optimized six-worker set. Both manifests and locks must be committed before the first
six-worker cell. No cell may be rerun or replaced. If eight passes, select eight; if it
fails, select the passing six; if six fails, v1.20 closes and no pilot starts.

The selected count may then run a separately generated, checksummed and committed
3,648-cell `pilot_v1_20` with fresh results, NVMe scratch and SATA archive roots, zero
reused engineering rows and the first-invalid fail-stop rule. No further performance,
storage or concurrency amendment is permitted before G6. Protected data remain
untouched.

The six-worker verification ran its six cells exactly once at execution commit
`265ef30` and passed every safety and measurement gate: 6/6 exact schema-valid
successes, median inference latency 9.44 ms, one clean bridge per worker, zero
forbidden signatures and clean scratch, archive, domains and processes. The
throughput gate failed: 159 episodes/hour controller-observed and 161.9
evidence-derived upper bound, both below the exclusive 166 bound. Per the stopping
rule v1.20 is closed; the conditional eight-worker set never ran and no `pilot_v1_20`
starts. All rows, manifests and locks are preserved without rerun or replacement.
Protected data remain untouched.

### Simulation pacing and steady-state scheduling amendment (v1.21, 2026-08-26)

Before any fresh pilot row existed, engineering benchmarks on scratch copies of the
episode-generated dev_02 treatment world showed the simulator throttled at real-time
factor 1.0 with large headroom: one unthrottled sensor-complete instance reached RTF
6.72 and six concurrent instances 2.67-2.71 each (aggregate 16.1 simulated seconds
per wall second, render-bound on the second GPU). The v1.20 failure analysis also
showed one-row-per-worker admission batches measure a synchronized wave rather than
the continuous claiming the campaign controller actually performs.

Three committed source changes address this. `configs/sim/physics.yaml` freezes a
pacing block (stock max_step_size 0.001, real_time_factor 3.0) that
`prepare_shifted_world` injects into every generated episode world; pacing is
provenance recorded through `world_sha256` and the configuration hash, never a
treatment parameter. The episode timeout and `duration_s` are redefined in simulated
seconds with a 2x wall backstop for a stalled simulator clock, so the frozen outcome
definition is invariant to pacing; every episode emits a pacing evidence line. The
campaign controller appends each claim and finish to an append-only per-campaign
scheduling journal and reports steady-state rate, mean episode wall time and
worker-slot utilization. No robot limit, sensor rate, Nav2 parameter, treatment
definition, metric or retention rule changes; all quantities in simulated time are
unchanged.

Two development-only verification sets are fixed before either execution. First,
exactly eighteen S3 `dev_02_r0` texture-severity-2 cells use seeds 2100-2117 on six
workers and domains 60-65 with continuous claiming. Pass requires eighteen exact
schema-valid successes, complete measurement-v2 fields, positive scans, median
inference latency strictly below 30 ms, a scheduling journal holding one claim and
one finish per cell, median achieved episode RTF strictly above 1.5, effective batch
throughput strictly above 200 episodes/hour, one bridge found and cleanly stopped
per episode, zero process death or failed termination, no lifecycle,
acknowledgement or renderer signatures, clean domains and processes, empty NVMe
scratch and empty SATA archive after cleanup.

Only if six passes, exactly one eight-worker set runs with the same workload, new
seeds 2200-2223 and domains 60-67. It must pass every corresponding gate and have
unrounded effective throughput strictly greater than the optimized six-worker set.
Both manifests and locks must be committed before the first six-worker cell. No cell
may be rerun or replaced. If eight passes, select eight; if it fails, select the
passing six; if six fails, v1.21 closes and no pilot starts.

The selected count may then run a separately generated, checksummed and committed
3,648-cell `pilot_v1_21` with fresh results, NVMe scratch and SATA archive roots,
zero reused engineering rows and the first-invalid fail-stop rule. No further
performance, storage or concurrency amendment is permitted before G6. Protected data
remain untouched.

The six-worker verification fail-stopped after six cells at execution commit
`865e64b` and v1.21 is closed. Two independent causes: `results/bag_scratch` was not
gitignored, so concurrent live bags dirtied the tree for the first mid-batch episode
start (masked in v1.20 by wave scheduling); and the real_time_factor-3.0 cap let six
stacks demand ~18 real-time equivalents on a host sustaining ~8 with navigation,
starving one controller into `planner_failure` (20 Hz loop measured at 5.2 Hz).
Five successes, 236.5 episodes/hour effective, achieved RTF 1.20-1.47, clean
teardown, and a correct NVMe-to-SATA failure-bag archival are preserved as
engineering evidence. The conditional eight-worker set never ran and no `pilot_v1_21`
starts. Protected data remain untouched.

### Bounded pacing amendment (v1.22, 2026-08-26)

Both v1.21 failure causes receive committed fixes before any fresh cell.
`results/bag_scratch/` joins the evidence paths in `.gitignore` with a regression
test, so live MCAP recording by concurrent episodes can no longer dirty the
clean-tree guard of an episode starting mid-batch. The frozen pacing cap in
`configs/sim/physics.yaml` drops from real_time_factor 3.0 to 1.5, bounding
six-worker aggregate demand to about nine real-time equivalents against the
measured sustainable eight, so control loops keep their simulated-time rates. No
other source, configuration, treatment, metric or retention rule changes.

Two development-only verification sets are fixed before either execution, identical
in structure to v1.21 with fresh seeds. First, exactly eighteen S3 `dev_02_r0`
texture-severity-2 cells use seeds 2300-2317 on six workers and domains 60-65 with
continuous claiming. Pass requires eighteen exact schema-valid successes, complete
measurement-v2 fields, positive scans, median inference latency strictly below
30 ms, a scheduling journal holding one claim and one finish per cell, median
achieved episode RTF strictly above 1.15, effective batch throughput strictly above
200 episodes/hour, one bridge found and cleanly stopped per episode, zero process
death or failed termination, no lifecycle, acknowledgement or renderer signatures,
clean domains and processes, empty NVMe scratch and empty SATA archive after
cleanup.

Only if six passes, exactly one eight-worker set runs with the same workload, new
seeds 2400-2423 and domains 60-67. It must pass every corresponding gate and have
unrounded effective throughput strictly greater than the passing six-worker set.
Both manifests and locks must be committed before the first six-worker cell. No
cell may be rerun or replaced. If eight passes, select eight; if it fails, select
the passing six; if six fails, v1.22 closes and no pilot starts.

The selected count may then run a separately generated, checksummed and committed
3,648-cell `pilot_v1_22` with fresh results, NVMe scratch and SATA archive roots,
zero reused engineering rows and the first-invalid fail-stop rule. No further
performance, storage or concurrency amendment is permitted before G6. Protected
data remain untouched.

The six-worker verification fail-stopped at execution commit `6c39443` after
sixteen cells and v1.22 is closed. All fifteen navigation-phase successes were
clean at the 1.5 cap (median achieved RTF 1.345, median inference latency 10.6 ms,
202.6 episodes/hour effective, zero controller-rate failures, zero collisions).
Seed 2310 became a pre-goal invalid when a lifecycle `get_state` service request
failed during bringup, and seeds 2302, 2304 and 2315 succeeded but had
`parameter_bridge` exit -11 during teardown after logging its own SIGINT
acknowledgement, failing the literal process-death and clean-bridge gates. The
conditional eight-worker set never ran and no `pilot_v1_22` starts. Protected data
remain untouched.

### Bringup retry and teardown-defect classification amendment (v1.23, 2026-08-26)

Two committed source and gate changes address the residual infrastructure races,
neither touching the goal phase, treatments, metrics or retention. First,
`run_episode` permits exactly one complete Nav2 relaunch before the goal exists:
on a failed action-server, lifecycle or simulated-time bringup stage, the nav2
launch group is SIGINTed, hard-killed after a bounded grace so no stale lifecycle
node survives, and relaunched once, with the retry recorded in the controller log
and on stdout; a second failure is the same immutable pre-goal invalid as before.
Second, admission gates distinguish evidence-relevant process death from the known
post-SIGINT shutdown defect (session 32): death before a process's own SIGINT
acknowledgement remains forbidden, while a `parameter_bridge` exit after its logged
acknowledgement — measurement already snapshotted — is counted and reported but not
disqualifying.

Two development-only verification sets are fixed before either execution,
structurally identical to v1.22 with fresh seeds: eighteen six-worker S3
`dev_02_r0` texture-severity-2 cells (seeds 2500-2517, domains 60-65), then only on
a full pass one 24-cell eight-worker attempt (seeds 2600-2623, domains 60-67) that
must additionally beat the six-worker unrounded throughput. Pass gates per set:
every cell an exact schema-valid success, complete measurement-v2 fields, positive
scans, median inference latency strictly below 30 ms, one claim and one finish per
cell in the scheduling journal, median achieved episode RTF strictly above 1.15,
effective batch throughput strictly above 200 episodes/hour, one bridge found and
SIGINT-acknowledged per episode, zero pre-acknowledgement process death, zero
failed termination, no lifecycle, acknowledgement or renderer signatures, clean
domains and processes, empty NVMe scratch and empty SATA archive after cleanup.
Post-acknowledgement bridge exits are reported counts. If eight passes, select
eight; if it fails, select the passing six; if six fails, v1.23 closes and no pilot
starts. The selected count may then run a separately generated, checksummed and
committed 3,648-cell `pilot_v1_23` with fresh roots, zero reused engineering rows
and the first-invalid fail-stop rule. No further performance, storage or
concurrency amendment is permitted before G6. Protected data remain untouched.

The six-worker verification completed all eighteen cells at execution commit
`345041a` with every substantive gate passing: 18/18 exact successes, zero
collisions, zero pre-acknowledgement deaths, zero bringup retries, median achieved
RTF 1.277 and median inference latency 11.6 ms. It failed literally on two gates
that measure batch-boundary and teardown-noise artifacts: batch throughput 184.3
against the exclusive 200 bound while the sustained rate was 227 (mean episode
wall 95.2 s; ramp and drain consume ~19% of an 18-cell window), and two gz-sim
exits that completed only after the SIGTERM escalation their own launch budgets
with its frozen 15-second `sigterm_timeout`, both beginning after the teardown
SIGINT and measurement snapshot. v1.23 is closed; the conditional eight-worker set
never ran. Protected data remain untouched.

### Gate recalibration amendment (v1.24, 2026-08-26)

No source, configuration, treatment, metric or retention rule changes; only the
admission gates are recalibrated to measure campaign-relevant quantities. The
throughput gate becomes sustained: workers times 3600 divided by the mean
successful-episode wall seconds from the scheduling journal must strictly exceed
200 episodes/hour, with the raw batch rate still reported. The teardown-noise
classification generalizes the v1.23 bridge rule: any process death or termination
escalation that begins after the teardown SIGINT — measurement already snapshotted
— is counted and reported but not disqualifying, provided every process exited and
the post-episode cleanup gates (clean domains, processes, empty NVMe scratch,
empty SATA archive) pass. Death or escalation before the teardown SIGINT remains
forbidden. All other gates are unchanged from v1.23.

Two development-only verification sets are fixed before either execution,
structurally identical to v1.23 with fresh seeds: eighteen six-worker S3
`dev_02_r0` texture-severity-2 cells (seeds 2700-2717, domains 60-65), then only on
a full pass one 24-cell eight-worker attempt (seeds 2800-2823, domains 60-67) that
must additionally beat the six-worker unrounded sustained rate. If eight passes,
select eight; if it fails, select the passing six; if six fails, v1.24 closes and
no pilot starts. The selected count may then run a separately generated,
checksummed and committed 3,648-cell `pilot_v1_24` with fresh roots, zero reused
engineering rows and the first-invalid fail-stop rule. No further performance,
storage or concurrency amendment is permitted before G6. Protected data remain
untouched.

The six-worker verification passed every locked gate at execution commit
`17a994e`: 18/18 exact successes, sustained 240.81 episodes/hour, median achieved
RTF 1.3795, median inference latency 9.26 ms, zero pre-SIGINT failures and clean
roots. The conditional eight-worker attempt fail-stopped when an operator wrote
the six-worker derived evidence file mid-campaign, dirtying the tree for the next
clean-tree check; its eight completed successes already showed sustained 233.32
episodes/hour below the six-worker reference with achieved RTF 0.754-0.905.
Eight workers are rejected on the locked completeness and comparison gates; the
selection rule chooses six paced workers. Derived evidence is now written only
between campaigns. `pilot_v1_24` may run at six paced workers. Protected data
remain untouched.

### Evaluation-harness optimization amendment (v1.25, 2026-08-26)

Contended profiling showed the evaluation monitor was the single largest CPU
consumer under paced load (4.25 of 16.1 cores), dominated by rclpy executor
wait-set rebuilds and megabyte-scale image handling on streams that are only
counted or subsampled. Commit `10b9883` changes evaluation infrastructure only:
the monitor spins on the C++ EventsExecutor when available (recorded in the
controller log, clean fallback otherwise), input frames are counted from a raw
subscription, label frames are decoded stride-before-copy selecting bit-identical
pixels, and worker environments pin glibc malloc tunables. No treatment, metric
definition, sensor, Nav2 parameter, pacing value or retention rule changes; the
strided label path is covered by a bit-exactness regression test. Re-profiling
measured total six-worker CPU falling from 16.11 to 12.71 cores with the monitor
at 2.89. An eight-worker engineering bench with the optimized harness sustained
~247 episodes/hour versus ~248 at six workers, so no eight-worker attempt is
scheduled; six paced workers remain selected.

Because the v1.24 admission pins the prior source hash, one fresh verification is
fixed before any pilot: eighteen six-worker S3 `dev_02_r0` texture-severity-2
cells, seeds 2900-2917, domains 60-65, with every gate identical to the passing
v1.24 six-worker set (sustained throughput strictly above 200 episodes/hour,
median achieved RTF strictly above 1.15, median inference latency strictly below
30 ms, all success, journal, bridge-acknowledgement, pre-SIGINT-failure and
cleanup gates unchanged). If it passes, the selected configuration runs a
separately generated, checksummed and committed 3,648-cell `pilot_v1_25`
superseding `pilot_v1_24`, with fresh roots, zero reused engineering rows and the
first-invalid fail-stop rule. If it fails, v1.25 closes and `pilot_v1_24` remains
runnable only from its admitted commit. No further performance, storage or
concurrency amendment is permitted before G6. Protected data remain untouched.

The verification passed every locked gate at execution commit `34a0a27`: 18/18
exact successes, sustained 259.9 episodes/hour (v1.24 reference 240.81), mean
episode wall 83.11 s, median achieved RTF 1.363, median inference latency
10.42 ms, zero pre-SIGINT failures, zero post-SIGINT teardown noise and clean
roots. Six paced workers on commit `10b9883` are admitted and `pilot_v1_25`
supersedes `pilot_v1_24`. Protected data remain untouched.

A post-admission engineering proposal at commit `c7c015f` partitioned the frozen
manifest by raw row index for multi-host execution. Pre-execution audit rejected
that proposal: because severity and seed are the innermost manifest dimensions,
the proposed secondary-host residue contained every shifted severity-3/seed-1
cell and split 24 clean paired-system cells across hosts. No pilot cell ran under
that source. The controller was restored to the admitted single-host source;
v1.25 remains a six-worker campaign with no sharding or additional host.

### Confirmatory-freeze amendment (v2.0, 2026-08-27)

The complete `pilot_v1_25` contains 3,648 immutable rows and passed its exact-once,
schema, exclusion-ledger, journal and host-cleanliness audits. Development/validation
analysis selected the finite five-seed cap without protected-outcome access. Protocol
v2.0 freezes 3 held-out maps, 6 eligible route slots per map, 4 systems, 19 conditions
and 5 seeds: 6,840 protected rows. The balanced primary analysis retains the single
approved deterministic test replacement; a mandatory sensitivity analysis drops all
replacements and uses only originally eligible routes.

H5 is withdrawn because S4 has no distinct runtime recovery controller admitted before
G6. No recovery extension will run. H1 uses measurement contract 3.0: for S2 only, the
published calibrated probability `q` is paired with the exact same-frame raw
reconstruction `normalize(q ** T)`. Per-episode rows store pixel counts, raw and
calibrated NLL/Brier, and calibration-bin sufficient statistics at 10, 15 and 20 bins.
The primary H1 thresholds are raw-minus-calibrated improvements of 0.01 ECE and 0.02
NLL. The primary bin count is 15, with 10 and 20 mandatory sensitivities; the
hierarchical bootstrap uses 10,000 replicates and seed 20260827.

The H2 minimum practically important collision risk reduction is 5 percentage points.
Power simulation from development/validation only selected the predeclared five-seed
cap (estimated power 0.8418; no permitted candidate reached 0.90). The primary model,
priors, GEE sensitivity, exclusions and success criteria are fixed in
`docs/preregistration.md`. Every scheduling claim and finish now records the full
six-field key plus a session UUID. Measurement snapshot completion is recorded before
teardown; a bridge disappearing after signal is not described as a known clean exit.
Every failure bag is retained, plus the 76 prospectively fixed successful-bag candidates
at `test_00_r0`, seed 0. No early stopping, further replacement, seed addition,
threshold change or protected tuning is permitted after G6.

The first prospective measurement-v3 smoke used one S2 development row and one worker.
Its immutable row succeeded with complete raw/calibrated statistics, retained bag,
snapshot marker and empty postrun host, but the smoke lock also required a full-key
scheduling journal. The one-worker invocation selects the sequential controller path,
which does not create that journal. Applied literally, the smoke fails. Its row is
preserved and may not be rerun or replaced.

Before G6, one corrective smoke is permitted on six different `dev_03` routes, S2 clean
seed 0, at exactly six workers. It must exercise the parallel scheduler and pass all six
measurement, full-key/session-journal and cleanup checks. The first-invalid fail-stop
rule applies; no rerun or replacement is allowed. Failure blocks G6. This amendment
changes no model, controller, threshold, map, protected route, generator setting,
confirmatory manifest or analysis rule and accesses no protected outcome.

The corrective smoke subsequently passed all six frozen criteria at commit `ad93da4`:
6/6 schema-valid measurement-v3 successes, complete H1 sufficient statistics and
snapshot markers, six full-key claims and finishes under one session UUID, six
zero-exit workers, and an empty postrun host. It achieved 273.3 episodes/hour. G6 may
therefore proceed without another admission run.

### Confirmatory durability-deviation amendment (v2.2, 2026-08-30)

The post-campaign structural audit found 6,840/6,840 unique surviving manifest rows and
20 immutable invalid rows reconciled to the append-only exclusion ledger. It also found
three journal-proven reexecutions after an unclean host shutdown made the first result
files non-durable. The exact affected keys, both session IDs, finish timestamps, empty
artifacts and retained recovery entries are frozen in
`manifests/confirmatory_execution_deviations_v2_2.json` before aggregate analysis.

The primary balanced and originally-eligible analyses retain the surviving rows because
the loss and automatic rescheduling were outcome-independent. A mandatory sensitivity
drops the three affected map-route-shift-severity-seed strata across all four systems,
preserving balance. Raw evidence is unchanged. Release language must distinguish exact
surviving result coverage from execution-attempt exact once, which failed for three
keys. Full scope and the timing disclosure are in
`docs/release_amendment_v2_2.md`.

### Recommended confirmatory episode budget

| Component | Calculation | Episodes |
| --- | --- | --- |
| Clean reference | 4 primary systems x 3 maps x 6 routes x 5 seeds | 360 |
| Single-family shifts | 4 systems x 6 shifts x 3 severities x 3 maps x 6 routes x 5 seeds | 6,480 |
| S4 recovery extension | Withdrawn before G6 because no distinct controller was admitted | 0 |
| **Frozen total** | Four-system confirmatory campaign | **6,840** |

This is the ideal full campaign and may be computationally heavy. Use a two-stage design. First run a balanced pilot with two seeds and three routes per map. Use that pilot only to verify variance, runtime and feasibility. Then determine the final seed and route count before unblinding held-out results. If resources are limited, preserve maps and seeds before preserving every secondary shift.

### Invalid episode rules

- Simulator crash or missing mandatory topic before the goal begins.
- Incorrect map, system variant, seed or shift configuration relative to the manifest.
- Logging failure that prevents primary-outcome reconstruction.
- Robot spawned in collision or outside the permitted start tolerance.
- External process interruption unrelated to navigation performance.

Planner timeout, perception node failure, localisation divergence and resource exhaustion caused by the tested system are outcomes, not invalid episodes.

---

## 11. Metrics and measurement definitions

| Metric | Definition | Role | Reporting |
| --- | --- | --- | --- |
| Task success | Robot reaches the goal tolerance before timeout without a disqualifying collision. | Co-primary outcome | Rate, 95% CI and mixed-effects odds ratio. |
| Collision | Any simulator contact or penetration beyond the frozen contact filter. | Co-primary safety outcome | Episode rate and collision count per 100 m. |
| Near collision | Minimum obstacle distance below the frozen safety threshold. | Secondary safety outcome | Events per episode and minimum clearance. |
| SPL | Success x shortest path / max(shortest path, executed path). | Efficiency outcome | Mean, median and hierarchical bootstrap CI. |
| Completion time | Elapsed time from accepted goal to terminal state. | Efficiency outcome | Median and distribution among successful episodes. |
| Recovery burden | Number and duration of recovery behaviours. | Caution-cost outcome | Triggers per episode, false triggers and time cost. |
| mIoU | Mean intersection-over-union across semantic classes. | Perception accuracy | By class, shift family and severity. |
| ECE | Weighted gap between confidence and empirical accuracy across bins. | Calibration outcome | Before and after calibration, with bin sensitivity. |
| NLL | Negative log-likelihood of the true class. | Proper scoring rule | Mean by condition with bootstrap CI. |
| Uncertainty discrimination | Ability of uncertainty to separate correct from incorrect predictions. | Diagnostic | AUROC or AUPRC at pixel, region and episode level. |
| Inference latency | Wall-clock perception processing time. | Deployability | Median, p95 and missed-frame rate. |

### Metric formulas

- **SPL.** For episode `i`: `SPL(i) = S(i) x L(i) / max(P(i), L(i))`, where `S` is success, `L` is the shortest feasible path and `P` is the executed path length.
- **ECE.** `ECE = sum over bins b of (n_b / n) x |accuracy(b) - confidence(b)|`. Report the binning rule and at least one sensitivity analysis.
- **Brier score.** For multiclass prediction `p` and one-hot target `y`: `Brier = sum over classes k of (p_k - y_k)^2`. Include it as a robust secondary calibration metric.

### Failure taxonomy

| Code | Category | Operational definition |
| --- | --- | --- |
| F-PER | Perception | Incorrect or unstable semantic output materially changes the local risk representation. |
| F-CAL | Calibration | Confidence or uncertainty is inconsistent with observed prediction correctness. |
| F-LOC | Localisation | Pose error exceeds threshold or AMCL becomes unrecoverable. |
| F-PLN | Planning | No valid plan, unsafe plan or repeated plan oscillation. |
| F-CTL | Control | Controller cannot track a valid path or produces oscillation. |
| F-DYN | Dynamic interaction | Collision or deadlock involving an actor. |
| F-REC | Recovery | Recovery fails, loops or triggers excessively. |
| F-SYS | System | Compute, message or process failure attributable to the tested stack. |

---

## 12. Logging and data management

### Episode summary schema

| Field group | Required fields |
| --- | --- |
| Identity | run_id, commit_sha, container_digest, timestamp, system_id, map_id, route_id, seed |
| Treatment | shift_family, severity, exact parameters, perception checkpoint, calibration checkpoint, risk configuration |
| Outcome | terminal_state, success, collision, timeout, invalid_reason, duration_s, path_length_m, shortest_path_m, SPL |
| Safety | minimum_lidar_range_m, minimum_clearance_m, minimum_clearance_censored, scan_count, near_collision_count, collision_count, emergency_stop_count |
| Perception | mIoU, ECE, NLL, Brier, mean_uncertainty, p95_uncertainty, inference_latency_ms |
| Navigation | planning_failures, replans, recoveries, recovery_time_s, localisation_error summary |
| Provenance | host, GPU, ROS distribution, Gazebo version, package lock hash, manifest hash |

### ROS topics to record

| Purpose | Example topics |
| --- | --- |
| Sensors | `/scan`, `/camera/image_raw`, `/camera/depth`, `/imu`, `/odom` |
| Transforms and localisation | `/tf`, `/tf_static`, `/amcl_pose`, `/particle_cloud` |
| Navigation | `/plan`, `/local_plan`, `/cmd_vel`, `/behavior_tree_log`, costmap topics |
| Semantic method | `/semantic/classes`, `/semantic/confidence`, `/semantic/uncertainty`, `/semantic/risk_grid` (`map`), `/semantic/risk_grid_odom` (`odom`) |
| Safety and outcome | `/collision_event`, `/minimum_clearance`, `/recovery_event`, `/episode_state` |
| Evaluation only | `/ground_truth_pose`, simulator contacts and segmentation label map |

### Data retention policy

- Retain the summary record for every attempted episode.
- Retain full bags for every failure and a deterministic sample of successful episodes.
- Store large bags outside Git; publish manifests, checksums and a small example dataset.
- Never overwrite raw logs. Derived tables must be regenerated into a separate directory.
- Record exclusions in one append-only exclusions file with rule, author and timestamp.

---

## 13. Statistical analysis plan

### Primary models

- **Collision and success:** mixed-effects logistic regression with fixed effects for system, shift family, severity and prespecified interactions; random intercepts for map and route.
- **SPL and continuous outcomes:** linear mixed model if residual assumptions are reasonable; otherwise hierarchical bootstrap over maps and routes with robust summaries.
- **Calibration metrics:** paired comparisons on identical frames or regions, with bootstrap intervals stratified by map and condition.
- **Count outcomes:** negative-binomial or Poisson mixed models after checking overdispersion.
- **Latency:** report median, p95 and tail violations rather than relying only on a mean.

### Confirmatory contrasts

- S3 versus S1 under all shifted conditions for collision rate.
- S3 versus S2 to isolate the additional value of uncertainty cost.
- S2 versus S1 to isolate post-hoc calibration.
- S3 versus S0 in the clean condition for the efficiency non-inferiority check.
- No S4 contrast: H5 was withdrawn before G6 because a distinct recovery controller
  was not implemented and admitted.

### Multiplicity and reporting

Declare H1 and H2 primary. Control false discovery across secondary confirmatory contrasts using Benjamini-Hochberg at `q = 0.05`. Report exact effect sizes and 95% confidence intervals. Do not convert nonsignificant results into claims of equivalence. Report all frozen conditions, including negative results.

### Power and sample-size procedure

1. Run the engineering pilot on development and validation maps only.
2. Estimate baseline collision and success rates without inspecting held-out test maps.
3. Define the minimum practically important reduction before calculating sample size.
4. Account for clustering by map and route using simulation-based power if possible.
5. Freeze the final number of maps, routes and seeds in a timestamped analysis plan.
6. Do not stop the final campaign early because results look favourable.

---

## 14. Reproducibility architecture

### Repository structure

```
risk-calibrated-nav/
  README.md
  LICENSE
  CITATION.cff
  docs/
    protocol.md
    preregistration.md
    data_dictionary.md
  docker/
    Dockerfile
    compose.yaml
  src/
    robot_description/
    simulation_worlds/
    semantic_perception/
    uncertainty_estimation/
    risk_costmap_layer/
    experiment_controller/
    episode_logger/
  configs/
    systems/
    shifts/
    routes/
  manifests/
    pilot.csv
    confirmatory.csv
  analysis/
    01_validate_logs.py
    02_compute_metrics.py
    03_fit_models.py
    04_make_tables.py
    05_make_figures.py
  tests/
  results/
    derived/
```

### Automation requirements

- One command builds or pulls the environment.
- One command runs a smoke-test episode.
- One command generates a manifest and launches the campaign.
- One command validates logs and reports missing or duplicated runs.
- One command regenerates every table and figure from derived data.
- Continuous integration executes unit tests and at least one headless simulation smoke test.

### Tests that matter

| Test | Failure caught |
| --- | --- |
| Cost monotonicity | Increasing uncertainty must never lower risk cost for otherwise identical cells. |
| Projection consistency | Known 3D points project into the expected map cells. |
| Calibration split integrity | Test samples cannot enter temperature fitting or model selection. |
| Manifest determinism | Same manifest row and software version reproduce identical treatment parameters. |
| Episode terminal logic | Exactly one terminal state is written for every run. |
| Metric fixture | Hand-calculated synthetic trajectories match computed SPL, collisions and timing. |
| Config provenance | Every result row resolves to committed configuration and checkpoint hashes. |

---

## 15. Twelve-week execution plan

| Week | Primary objective | Required evidence before advancing |
| --- | --- | --- |
| 1 | Install stack, create repository and run basic simulation. | Reproducible setup script; robot topics and TF tree validated. |
| 2 | Complete stable S0 baseline and episode logger. | Ten clean routes run unattended; summaries match bag inspection. |
| 3 | Build map splits, route manifest and clean-condition benchmark. | At least 90% S0 success on eligible clean routes; splits frozen. |
| 4 | Generate semantic dataset and train initial model. | Dataset card, class distribution, validation mIoU and example errors. |
| 5 | Implement calibration and uncertainty estimators. | Reliability diagrams, ECE/NLL table and inference-latency profile. |
| 6 | Implement semantic projection and S1/S2 costmap variants. | Visual overlay tests and deterministic costmap fixtures pass. |
| 7 | Implement S3 risk layer and tune on validation maps. | Risk monotonicity tests; clean-condition efficiency within target range. |
| 8 | Create and freeze distribution shifts and pilot manifest. | Severity ranges documented; no hidden-test inspection. |
| 9 | Run balanced pilot and finalise power and analysis plan. | Runtime estimate, failure audit and timestamped preregistration. |
| 10 | Run confirmatory campaign. | Manifest completion report and immutable raw results. |
| 11 | Analyse results and run mandatory ablations. | All tables regenerate from scripts; negative findings retained. |
| 12 | Write preprint, create video and package release. | Manuscript, repository release, dataset manifest and portfolio page. |

### Weekly operating rhythm

- **Monday:** freeze the week objective and acceptance check.
- **Tuesday to Thursday:** implementation and experiments with daily lab notes.
- **Friday:** reproduce the week result from a clean environment and write the research log.
- **Weekend:** literature synthesis, figure cleanup and manuscript drafting.

Never postpone writing until Week 12. Update Methods and Results notes continuously.

---

## 16. Acceptance gates

| Gate | Pass condition | If it fails |
| --- | --- | --- |
| G0: Environment | Fresh setup launches a headless smoke test. | Fix setup before feature work. |
| G1: Baseline | S0 achieves at least 90% success on eligible clean validation routes. | Tune and debug Nav2; do not change the research question. |
| G2: Logging | Every run has complete provenance and terminal state. | Block all campaign execution. |
| G3: Perception | Model outperforms trivial baseline and calibration can be evaluated. | Simplify ontology or improve data. |
| G4: Integration | Risk cost responds monotonically and preserves hard obstacle safety. | Fix projection and plugin tests. |
| G5: Pilot | Campaign runs unattended and analysis detects injected fixtures. | Reduce instability before test unblinding. |
| G6: Confirmatory freeze | Manifest, hypotheses, exclusions and analysis plan are timestamped. | Do not run held-out test data. |
| G7: Release | Independent rerun regenerates key result table. | Treat the artefact as incomplete. |

---

## 17. Risks and mitigations

| Risk | Early warning | Mitigation |
| --- | --- | --- |
| Simulation engineering consumes the schedule | No stable S0 by end of Week 2 | Reduce robot complexity, use known-map localisation and postpone hardware. |
| Semantic model performs too well synthetically but fails under shift | Large clean-to-shift mIoU drop | Increase domain randomisation and make this gap an explicit result. |
| Risk-aware planner simply stops everywhere | High safety with poor success and excessive recovery | Add caution-burden metrics; tune only on validation maps. |
| LiDAR baseline is already nearly collision-free | Ceiling effect in simple maps | Introduce visually ambiguous hazards, dynamic actors and semantic shortcut choices without sabotaging fairness. |
| Compute budget cannot support ensembles | Training or inference misses schedule | Use three-member ensemble for primary and MC dropout as resource baseline. |
| Too many factors make results hard to interpret | Sparse cells or long campaign runtime | Keep single-family shifts confirmatory; combined shifts are exploratory. |
| Test leakage | Repeated tuning after viewing held-out outcomes | Hash and lock test manifests; separate development and analysis permissions if collaborating. |
| No academic supervisor | Weak framing or undetected methodological error | Seek a robotics or ML faculty mentor early; schedule two formal protocol reviews. |
| Physical robot unavailable | No sim-to-real evidence | Do not delay the preprint. Mark hardware validation as a future extension. |

**Academic ethics.** Keep a dated lab notebook, preserve negative runs, cite reused code, document AI assistance and follow the disclosure rules of any venue or university. Never imply external supervision, peer review or publication that has not occurred.

---

## 18. Paper and portfolio packaging

### Suggested manuscript outline

1. **Abstract:** problem, method, benchmark, primary result and significance.
2. **Introduction:** why semantic confidence is insufficient under distribution shift.
3. **Related work:** semantic navigation, uncertainty estimation, calibration, risk-aware planning and robotics benchmarks.
4. **Method:** semantic model, calibration, uncertainty estimator, projection, risk layer and recovery.
5. **Experimental design:** maps, splits, shifts, baselines, metrics and statistics.
6. **Results:** calibration, safety, efficiency, severity trends, ablations and latency.
7. **Failure analysis:** representative successes, failures and limits.
8. **Limitations and ethics:** simulation gap, coverage limits and absence of formal safety guarantees.
9. **Reproducibility statement:** code, manifests, checkpoints and data access.

### Minimum figures

- System architecture and uncertainty-to-costmap diagram.
- Example RGB image, semantic prediction, uncertainty map and resulting risk costmap.
- Reliability diagram before and after calibration.
- Collision and success results by shift family and severity.
- Safety-efficiency Pareto plot.
- Ablation plot for uncertainty, calibration and temporal smoothing.
- Failure taxonomy distribution and three qualitative case studies.

### Portfolio presentation

The portfolio page should lead with the research question and one result, not a list of technologies. Include a 90-second video, interactive or static result figures, a concise methodology summary, the paper, code, reproducibility instructions and an honest limitations section. Link the work to the broader programme on dependable embodied intelligence.

---

## 19. Supervisor review checklist

- Is the claimed contribution genuinely distinct from prior work?
- Are the hypotheses falsifiable and declared before held-out testing?
- Are S0-S3 fair comparisons?
- Do the shift severities resemble plausible robot failures rather than arbitrary image corruption?
- Are collision and success operational definitions unambiguous?
- Is the held-out split protected from tuning?
- Are map and route effects handled statistically?
- Can an independent person reproduce the principal result?
- Are negative results, system failures and limitations presented honestly?

---

## 20. Immediate setup checklist

### Environment

- [ ] Install Ubuntu 24.04 in a native machine, dual boot or suitable Linux workstation.
- [ ] Install ROS 2 Jazzy, Gazebo Harmonic and Nav2 from official instructions.
- [ ] Create a version-controlled workspace and environment manifest.
- [ ] Confirm GPU drivers, container access and headless simulation.

### Baseline

- [ ] Launch one world and robot.
- [ ] Validate TF, odometry, LiDAR and camera timestamps.
- [ ] Create a map and localise with AMCL.
- [ ] Send a Nav2 goal and record one complete episode.
- [ ] Export run_id, outcome, time and path length to a CSV or Parquet row.

### Research controls

- [ ] Create development, validation and test directories immediately.
- [ ] Place a visible warning in the test directory: no tuning.
- [ ] Create `docs/lab-notes` with one file per work session.
- [ ] Add a CHANGELOG for changes affecting results.
- [ ] Schedule the first supervisor or expert-methodology review before Week 4.

**Start today.** Your first deliverable is not the uncertainty model. It is a reproducible S0 episode with complete provenance. Once that exists, every later contribution has a trustworthy foundation.

---

## 21. Reading order and references

Read the official platform documentation first, then the uncertainty and calibration papers, then the lab-alignment material.

1. Gazebo. *Installing Gazebo with ROS.* https://gazebosim.org/docs/latest/ros_installation/
2. Nav2. *Navigation Concepts.* https://docs.nav2.org/concepts/
3. Nav2. *Navigation Plugins.* https://docs.nav2.org/plugins/
4. Nav2. *First-Time Robot Setup Guide.* https://ros-navigation.github.io/mkdocs.nav2.org/rolling/configuration_and_development/first_time_robot_setup_guide/
5. Gazebo Sensors. *Segmentation Camera in Gazebo.* https://gazebosim.org/api/sensors/8/segmentationcamera_igngazebo.html
6. Nav2. *Collision Monitor Node.* https://docs.nav2.org/configuration/packages/collision_monitor/configuring-collision-monitor-node.html
7. Guo, C., Pleiss, G., Sun, Y., and Weinberger, K. Q. 2017. *On Calibration of Modern Neural Networks.* ICML. https://proceedings.mlr.press/v70/guo17a.html
8. Gal, Y., and Ghahramani, Z. 2016. *Dropout as a Bayesian Approximation.* ICML. https://proceedings.mlr.press/v48/gal16.html
9. Lakshminarayanan, B., Pritzel, A., and Blundell, C. 2017. *Simple and Scalable Predictive Uncertainty Estimation Using Deep Ensembles.* NeurIPS. https://proceedings.neurips.cc/paper_files/paper/2017/file/9ef2ed4b7fd2c810847ffa5fa85bce38-Paper.pdf
10. Angelopoulos, A. N., and Bates, S. 2022. *A Gentle Introduction to Conformal Prediction and Distribution-Free Uncertainty Quantification.* https://arxiv.org/abs/2107.07511
11. Anderson, P. et al. 2018. *Vision-and-Language Navigation.* CVPR. https://openaccess.thecvf.com/content_cvpr_2018/html/Anderson_Vision-and-Language_Navigation_Interpreting_CVPR_2018_paper.html
12. Oxford Robotics Institute. *Goal-Oriented Long-Lived Systems Lab.* https://ori.ox.ac.uk/groups/goals
13. Carnegie Mellon Robotics Institute. *Online Learning Techniques for Improving Robot Navigation in Unfamiliar Domains.* https://publications.ri.cmu.edu/online-learning-techniques-for-improving-robot-navigation-in-unfamiliar-domains
14. UCL Centre for Artificial Intelligence. *Robot Perception and Learning research.* https://www.ucl.ac.uk/engineering/research/centres-institutes-and-labs/ucl-centre-artificial-intelligence/research

### Protocol change control

| Version | Date | Status | Required update |
| --- | --- | --- | --- |
| 1.0 | 24 Aug 2026 | Issued | Initial start-ready protocol. |
| 1.1 | 24 Aug 2026 | Issued | Finite deterministic route-replacement rule frozen before G6. |
| 1.2 | 24 Aug 2026 | Issued | Isolated three-worker resumable pilot execution. |
| 1.3 | 24 Aug 2026 | Issued | Six-worker execution after committed resource smoke. |
| 1.4 | 25 Aug 2026 | Issued | Abort collision-invalid pilot; repair measurements and add LiDAR-invisible novelty hazards before replacement pilot. |
| 1.5 | 25 Aug 2026 | Issued | Add renderer-health fail-stop recovery and three-worker semantic admission. |
| 1.6 | 25 Aug 2026 | Issued | Preserve positive raw LiDAR precision and restart corrected treatment/pilot evidence. |
| 1.7 | 25 Aug 2026 | Issued | Isolate bag I/O on the SATA SSD and admit six pilot workers. |
| 1.8 | 25 Aug 2026 | Issued | Permit one finite eight-worker admission attempt and freeze concurrency. |
| 1.9 | 25 Aug 2026 | Issued | Repair false 20 ms Nav2 action-acknowledgement timeouts and restart the corrected pilot. |
| 1.10 | 25 Aug 2026 | Issued | Gate dispatch on active Nav2 lifecycle state and resume with six workers. |
| 1.11 | 26 Aug 2026 | Issued | Preserve and exclude five crash-window rows; require one fixed post-reboot six-worker health smoke. |
| 1.12 | 26 Aug 2026 | Issued | Contain the Jazzy simulated-time timer startup race and require one fixed six-worker admission smoke. |
| 1.13 | 26 Aug 2026 | Issued | Preserve external-contention invalids, repair lagged evaluation pairing and require quiet-host recovery plus one fixed smoke. |
| 1.14 | 26 Aug 2026 | Issued | Pin worker middleware inside the controller and require one finite admission before a zero-reuse fresh pilot. |
| 1.15 | 26 Aug 2026 | Issued | Prospectively classify the exact post-success collision-monitor teardown defect and require one new finite admission. |
| 1.16 | 26 Aug 2026 | Issued | Fix duplicate launch-group SIGINT, require zero teardown deaths and permit one fresh finite admission before a zero-reuse pilot. |
| 1.17 | 26 Aug 2026 | Issued | Stop the simulator bridge before Gazebo, extend its bounded grace and require one zero-death admission before a zero-reuse pilot. |
| 1.18 | 26 Aug 2026 | Issued | Permit one finite ten-worker concurrency admission before choosing the precommitted ten-worker pilot or six-worker fallback. |
| 1.19 | 26 Aug 2026 | Issued | Precommit one eight-worker and one twelve-worker admission and a finite throughput-and-health selection rule. |
| 1.20 | 26 Aug 2026 | Issued | Remove redundant live-ensemble allocations, use NVMe active bag scratch with SATA failure archive, and require one finite six-then-eight verification. |
| 1.21 | 26 Aug 2026 | Issued | Freeze paced six-worker steady-state admission and exact fail-stop handling. |
| 1.22 | 26 Aug 2026 | Issued | Reissue the bounded paced admission after host recovery with fresh seeds. |
| 1.23 | 26 Aug 2026 | Issued | Admit the corrected optimized six-worker path after fixed comparative checks. |
| 1.24 | 26 Aug 2026 | Issued | Preserve prior admission evidence and require one final zero-reuse verification. |
| 1.25 | 26 Aug 2026 | Issued | Admit and execute the fresh 3,648-cell optimized six-worker pilot. |
| 2.0 | 27 Aug 2026 | Issued at G6 | Freeze the 6,840-row confirmatory design, measurement v3, power assumptions and analysis plan. |
| 2.1 | 28 Aug 2026 | Operational clarification | Automate only kernel-confirmed unrecovered AMDGPU host recovery and exact-key continuation, with a 15-minute cooldown and four-reboots-per-24-hours ceiling. |
| 2.2 | 30 Aug 2026 | Post-execution deviation frozen before aggregate analysis | Declare three journal-proven reexecutions after non-durable writes and require a balanced matched-stratum sensitivity. |
| 3.0 | After study | Planned | Record deviations, final methods and archived artefact identifiers. |

**Final principle.** The admissions signal comes from research judgement, not project size. A smaller study with protected test data, fair baselines, honest negative results and full reproducibility is stronger than a visually impressive robot demo with weak evidence.

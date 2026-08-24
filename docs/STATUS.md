# Status and handoff

Last updated: 2026-08-24, after 17 commits.
Working tree clean, 89 tests passing.

Read this with `docs/protocol.md` (the research plan) and the dated files in
`docs/lab-notes/` (what actually happened, including every dead end).

---

## Where the study is

| Gate | State |
| --- | --- |
| G0 environment | PASSED. Gazebo Sim 8.11.0 Harmonic, Nav2 1.3.12, all 7 packages build. |
| G1 baseline | **FAILING.** S0 completes 6/6 clean routes on `dev_00` but 0/18 on the generated validation maps. This is the blocker. |
| G2 logging | PASSED. Complete provenance, schema validation, duplicate detection, exclusion reconciliation. |
| G3 perception | Not started. No segmentation model exists; torch is deliberately not installed. |
| G4 integration | Not started. `risk_costmap_layer` builds and registers with pluginlib but `updateCosts` is a stub. |
| G5 pilot | Not started. |
| G6 confirmatory freeze | Not started. |
| G7 release | Not started. |

Nothing beyond G2 has been attempted, by design: the protocol says do not build the
novel method on an unstable baseline.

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

---

## The blocker, precisely

S0 fails 18/18 on `val_00`, `val_01`, `val_02`: 15 `planner_failure`, 3 `false_arrival`.

Ruled out by direct measurement, do not re-investigate:

- Map does not match world. Ray-cast agreement is 97%.
- Wheel slip or odometry drift. Exact to 0.000 m over 1.5 m.
- Lidar self-hits or spurious near-zero returns. Minimum beam 1.50 m, zero beams under
  0.30 m.
- Goal unreachable in principle. Offline Dijkstra finds the failing `val_01` goal at
  6.59 m from the robot pose, at both 0.22 m and 0.30 m inflation.
- Map not reaching Nav2. `/map` publishes 280x220 at 0.05 m, origin (-7.00, -5.50),
  9.3% occupied, matching the generated grid exactly.
- Nav2 bringup deadlock. Fixed in dbbd51b; bringup is now reliable.

Strongest remaining lead, from the final run: every `val_02` route reports minimum
clearance of 0.04-0.10 m. The robot is repeatedly driving to within centimetres of
obstacles on that map. That points at the gap between what NavFn can *plan* and what
MPPI can *execute*: route endpoints and connectivity are validated against the planner's
inscribed radius, but nothing validates that the controller can actually track the
resulting path through the tighter parts of these layouts.

### The next diagnostic, not yet run

Record `/global_costmap/costmap`, `/plan`, `/local_plan` and `/cmd_vel` for one failing
episode and look at where the global plan dies, rather than inferring it from logs.
`run_episode --record-bag` already captures these topics; the bag is retained on failure
under `results/bags/<run_id>`. Nothing has replayed one yet.

Two plausible outcomes, both cheap to act on:

1. The global plan never exists, in which case the costmap has obstacles the static map
   does not, and the obstacle layer is the place to look.
2. The global plan exists and the controller cannot follow it, in which case the
   geometry is too tight for MPPI at the frozen limits and the generator parameters
   (`min_room_m`, `door_w`, obstacle count) need widening, with `dev_00` re-verified
   afterwards so the two splits stay comparable.

Do NOT resolve this by loosening the S0 baseline's Nav2 parameters. S0 must remain a
standard configuration or the entire comparison against S1-S4 is worthless.

---

## Reproducing the current state

```bash
cd ~/risk-calibrated-nav
source scripts/env.sh          # required before any ros2 or gz command

make test                      # 89 tests
python3 analysis/01_validate_logs.py --results results/raw

# one episode
python3 -m experiment_controller.run_episode \
  --system configs/systems/s0.yaml \
  --map data/validation/val_01 --route val_01_r1 \
  --shift clean --severity 0 --seed 0 --out results/raw --record-bag

# the 18-episode validation batch
bash /tmp/valrun2.sh           # writes /tmp/val_out.txt, touches /tmp/val_done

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
- GPU is AMD with ROCm 7.2.3. Torch is not installed. When it is needed for G3, use the
  ROCm wheel index, not the default CUDA wheels.
- `$HOME` is at 93%, 128 GB free. Bags cost roughly 3.3 MB per episode.
  `results/bags` is already 1.3 GB from debugging and can be deleted.

---

## Work remaining before the protocol's Week 3

1. Close G1 on validation maps.
2. Generate `dev_01`-`dev_05` and `test_00`-`test_02`
   (`scripts/make_maps.py --split development --count 5 --start-index 1`, and the same
   for `test`). One command each; the generator is done.
3. Freeze the splits and set `frozen: true` plus `map_hash` in the route files.
4. Then G3 onwards, which is where the actual research contribution starts.

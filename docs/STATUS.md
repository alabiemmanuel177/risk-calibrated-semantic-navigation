# Status and handoff

Last updated: 2026-08-24, following G1 closure.
Working tree clean, 92 tests passing.

Read this with `docs/protocol.md` (the research plan) and the dated files in
`docs/lab-notes/` (what actually happened, including every dead end).

---

## Where the study is

| Gate | State |
| --- | --- |
| G0 environment | PASSED. Gazebo Sim 8.11.0 Harmonic, Nav2 1.3.12, all 7 packages build. |
| G1 baseline | PASSED. S0 completed 17/18 clean validation episodes (94.4%; gate requires at least 90%). The remaining route passed on rerun. |
| G2 logging | PASSED. Complete provenance, schema validation, duplicate detection, exclusion reconciliation. |
| G3 perception | Not started. No segmentation model exists; torch is deliberately not installed. |
| G4 integration | Not started. `risk_costmap_layer` builds and registers with pluginlib but `updateCosts` is a stub. |
| G5 pilot | Not started. |
| G6 confirmatory freeze | Not started. |
| G7 release | Not started. |

G0-G2 are now passed. Nothing beyond G2 has been attempted yet, by design.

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

## Reproducing the current state

```bash
cd ~/risk-calibrated-nav
source scripts/env.sh          # required before any ros2 or gz command

make test                      # 92 tests
python3 analysis/01_validate_logs.py --results results/raw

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
- GPU is AMD with ROCm 7.2.3. Torch is not installed. When it is needed for G3, use the
  ROCm wheel index, not the default CUDA wheels.
- `$HOME` is at 93%, 128 GB free. Bags cost roughly 3.3 MB per episode.
  `results/bags` is already 1.3 GB from debugging and can be deleted.

---

## Work remaining before the protocol's Week 3

1. Generate `dev_01`-`dev_05` and `test_00`-`test_02`
   (`scripts/make_maps.py --split development --count 5 --start-index 1`, and the same
   for `test`). One command each; the generator is done.
2. Verify eligible clean routes, then freeze the splits and set `frozen: true` plus
   `map_hash` in the route files.
3. Then G3 onwards, which is where the actual research contribution starts.

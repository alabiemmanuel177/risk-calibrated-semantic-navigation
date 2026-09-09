# Development mechanism audit

This optional extension is outside frozen Research 1. It compares the same calibrated
five-member ensemble with lambda_u=0 and lambda_u=0.25. The configurations inherit
all S3 settings; only the uncertainty weight and descriptive arm metadata differ.
Both keep schema `system_id: S3`; identify arms using config hashes and journal metadata.

`AuditLayer` subclasses the original risk layer, invokes its fusion once, and publishes
raw uint8 costmaps immediately before and after that call. The two messages share a
timestamp and geometry. This is pre-inflation semantic-stage influence, not a final
counterfactual planner result. Full arrays include untouched cells as zero differences.
Unknown, inscribed, and lethal values retain their original Nav2 meanings.

Run from the repository with ROS installed:

```bash
source scripts/env.sh
colcon --log-base /tmp/rcn-audit-build/log build \
  --base-paths extensions/research1_mechanism_audit \
  --build-base /tmp/rcn-audit-build/build --install-base /tmp/rcn-audit-build/install
python3 scripts/create_mechanism_snapshot.py --out /tmp/rcn-mechanism-snapshot
set +u
source /tmp/rcn-audit-build/install/setup.bash
export PYTHONPATH="/tmp/rcn-mechanism-snapshot/src/semantic_perception:/tmp/rcn-mechanism-snapshot/src/episode_logger:/tmp/rcn-mechanism-snapshot/src/experiment_controller:/tmp/rcn-mechanism-snapshot:${PYTHONPATH:-}"
export ROS_LOG_DIR=/tmp/rcn-mechanism-logs
export GZ_HOMEDIR=/tmp/rcn-mechanism-gz
python3 /tmp/rcn-mechanism-snapshot/scripts/run_mechanism_pilot.py \
  --out "$PWD/results/raw/mechanism_2026_09_08"
python3 analysis/20_mechanism_bags.py
```

The runner refuses an already-attempted journal and a dirty source snapshot. Snapshot
creation makes a new local Git repository; it does not commit or alter the user's
working branch. Do not repeat these keys after outcomes are inspected. A later study
needs a separately recorded plan and output identity.

The finite plan contains eight episodes: dev_00_r0, clean and novelty severity 1,
seeds 1200/1201, both arms, alternating order by seed. Stop on infrastructure failure.
Keep every bag, including successes. The wrapper fixes the historical recording-topic
mismatch by recording the actual RGB/depth topics and camera intrinsics, along with
audit grids, commands, plans, and semantic outputs. It never feeds evaluation labels
or ground-truth pose to the planner.

`analysis/20_mechanism_bags.py` validates that fusion never lowers cost or changes
reserved values, measures raised cost cells and recent global-plan exposure, and
summarizes speed commands and odometry over the full bag window. It reports paired
episode path length, duration, SPL, and censored clearance differences. Bag-window
speeds include startup/teardown; episode duration/path metrics use the original monitor.
Plan exposure is a diagnostic, not evidence that a particular update caused a replan.

## Prospective clock validation

The original controller's post-activation clock switch omitted the costmap child
nodes. The prospective wrapper now installs `rcn/followup_clock.py`, which extends the
parameter-node list and requires successful Boolean readback on all 16 nodes before
a goal in both modes. `--clock-validation` selects only two new clean seed-1302
episodes, one per arm. It records `/clock`. The archived eight-episode source bundle
retains the historical clock behavior; the current wrapper defaults to the repair.
See `docs/review/posterior-clock-validation-plan.md` for the retained interrupted
seed-1300 attempt and replacement rationale. Use `set -e` before setup commands so
an absent audit overlay cannot silently continue into a run.

Run `analysis/23_validate_clock_bags.py` with the ROS environment sourced to verify
the new bags. The check requires both audit streams and plans, nonzero stamps,
and less than one second difference from the nearest received `/clock` sample.
This validates the correction locally; it is not a new safety comparison.

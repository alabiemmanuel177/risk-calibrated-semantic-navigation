#!/usr/bin/env bash
# Gate G0. One headless S0 episode from a fixed start to a fixed goal, fully logged.
# This is the first real deliverable of the study. Not the uncertainty model.
set -eo pipefail
cd "$(dirname "$0")/.."

# ROS setup scripts reference unset variables, so `set -u` must be off while sourcing.
set +u
source /opt/ros/jazzy/setup.bash
[ -f install/setup.bash ] && source install/setup.bash
set -u

export GZ_SIM_HEADLESS=1
export RMW_IMPLEMENTATION=${RMW_IMPLEMENTATION:-rmw_cyclonedds_cpp}

echo "== preflight =="
command -v gz >/dev/null || { echo "FAIL: gz not installed. Run make setup."; exit 1; }
ros2 pkg prefix nav2_bringup >/dev/null 2>&1 || { echo "FAIL: nav2 not installed. Run make setup."; exit 1; }
ros2 pkg prefix experiment_controller >/dev/null 2>&1 || { echo "FAIL: workspace not built. Run make build."; exit 1; }

echo "== running one S0 episode =="
python3 -m experiment_controller.run_episode \
  --system configs/systems/s0.yaml \
  --map data/development/dev_00 \
  --route dev_00_r0 \
  --shift clean --severity 0 \
  --seed 0 \
  --out results/raw \
  --record-bag

echo
echo "== result =="
python3 analysis/01_validate_logs.py --results results/raw --expect 1
echo "G0 smoke test complete. Record the outcome in docs/lab-notes/."

#!/usr/bin/env bash
# Source this before anything that touches ROS or Gazebo.
#   source scripts/env.sh
#
# Everything here exists to make the middleware deterministic and host-local. See
# configs/dds/cyclonedds.xml for why.

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

set +u
source /opt/ros/jazzy/setup.bash
[ -f "$REPO/install/setup.bash" ] && source "$REPO/install/setup.bash"
set -u

# --- middleware ---
export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp
export CYCLONEDDS_URI="file://$REPO/configs/dds/cyclonedds.xml"
export ROS_DOMAIN_ID=42
# Discovery is governed by configs/dds/cyclonedds.xml, not by ROS_LOCALHOST_ONLY,
# which is deprecated in Jazzy.
export ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST

# --- Gazebo transport ---
# lo carries no MULTICAST flag on this host, so gz transport discovery must be pinned.
export GZ_IP=127.0.0.1
export GZ_PARTITION=rcn

# --- simulation ---
export GZ_SIM_RESOURCE_PATH="/opt/ros/jazzy/share/nav2_minimal_tb3_sim/models:/opt/ros/jazzy/share:${GZ_SIM_RESOURCE_PATH:-}"
export GZ_SIM_HEADLESS=1

# --- determinism ---
export PYTHONHASHSEED=0

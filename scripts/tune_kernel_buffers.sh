#!/usr/bin/env bash
# Raise the UDP socket buffer ceiling so full-resolution camera frames survive DDS.
# Requires sudo. Run once per machine; the sysctl.d file makes it persist across reboots.
#
# Why this is needed:
#   640x480 RGB   =   921,600 bytes per frame
#   640x480 32FC1 = 1,228,800 bytes per frame
#   Ubuntu default net.core.rmem_max = 212,992 bytes
#
# Below the threshold the failure is silent and asymmetric: /scan, /odom and /imu look
# perfectly healthy while the camera delivers roughly one frame in ten seconds. That
# would surface much later as an inexplicable perception result, so it is fixed here.
set -euo pipefail

TARGET=16777216   # 16 MB

echo "current:"
sysctl net.core.rmem_max net.core.rmem_default net.core.wmem_max 2>/dev/null | sed 's/^/  /'

sudo tee /etc/sysctl.d/60-ros2-large-messages.conf >/dev/null <<CONF
# Raised for ROS 2 / CycloneDDS full-resolution image transport.
# See risk-calibrated-nav/scripts/tune_kernel_buffers.sh
net.core.rmem_max = ${TARGET}
net.core.rmem_default = ${TARGET}
net.core.wmem_max = ${TARGET}
net.core.wmem_default = ${TARGET}
CONF

sudo sysctl -q --system

echo
echo "after:"
sysctl net.core.rmem_max net.core.rmem_default net.core.wmem_max 2>/dev/null | sed 's/^/  /'
echo
echo "Persisted in /etc/sysctl.d/60-ros2-large-messages.conf."
echo "Verify with: ros2 run experiment_controller preflight --duration 8 --with-perception"

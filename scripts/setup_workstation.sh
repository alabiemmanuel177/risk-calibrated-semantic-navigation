#!/usr/bin/env bash
# Installs the simulation and navigation stack on Ubuntu 24.04 with ROS 2 Jazzy.
# Requires sudo. Run once, then `make build`.
set -euo pipefail

if ! grep -q "24.04" /etc/os-release; then
  echo "This protocol targets Ubuntu 24.04. Found:"; grep PRETTY /etc/os-release; exit 1
fi
if [ ! -d /opt/ros/jazzy ]; then
  echo "ROS 2 Jazzy not found at /opt/ros/jazzy. Install it first."; exit 1
fi

FREE_GB=$(df -BG --output=avail "$HOME" | tail -1 | tr -dc '0-9')
if [ "$FREE_GB" -lt 200 ]; then
  echo "WARNING: only ${FREE_GB}G free on \$HOME."
  echo "A full confirmatory campaign with retained bags will need substantially more."
  echo "Plan bag storage on a separate volume before gate G5. Continuing in 5s."
  sleep 5
fi

sudo apt-get update

# Gazebo Harmonic, the official pairing for ROS 2 Jazzy
sudo apt-get install -y curl lsb-release gnupg
sudo curl -sSL https://packages.osrfoundation.org/gazebo.gpg \
  -o /usr/share/keyrings/pkgs-osrf-archive-keyring.gpg
echo "deb [arch=$(dpkg --print-architecture) signed-by=/usr/share/keyrings/pkgs-osrf-archive-keyring.gpg] http://packages.osrfoundation.org/gazebo/ubuntu-stable $(lsb_release -cs) main" \
  | sudo tee /etc/apt/sources.list.d/gazebo-stable.list >/dev/null
sudo apt-get update
sudo apt-get install -y gz-harmonic

# ROS 2 integration, navigation, localisation, tooling
sudo apt-get install -y \
  ros-jazzy-ros-gz \
  ros-jazzy-navigation2 ros-jazzy-nav2-bringup \
  ros-jazzy-robot-localization \
  ros-jazzy-slam-toolbox \
  ros-jazzy-rosbag2-storage-mcap \
  ros-jazzy-rmw-cyclonedds-cpp \
  ros-jazzy-turtlebot3-gazebo ros-jazzy-turtlebot3-description \
  python3-colcon-common-extensions python3-vcstool python3-rosdep

# Analysis stack
python3 -m pip install --user --break-system-packages \
  numpy pandas pyarrow scipy statsmodels matplotlib pyyaml pytest

echo
echo "Installed. Verify with:"
echo "  gz sim --versions"
echo "  ros2 pkg list | grep -c nav2"
echo
echo "GPU note: this workstation has AMD hardware with ROCm at /opt/rocm."
echo "Install PyTorch from the ROCm index, not the default CUDA wheels:"
echo "  python3 -m pip install --user --break-system-packages \\"
echo "    torch torchvision --index-url https://download.pytorch.org/whl/rocm6.2"
echo "Then confirm: python3 -c 'import torch; print(torch.cuda.is_available())'"
echo "(torch.cuda.is_available() reports True on a working ROCm build.)"

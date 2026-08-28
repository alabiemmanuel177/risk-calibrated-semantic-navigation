# Reproducible environment for the study. The container digest is recorded in every
# episode summary row.
FROM ros:jazzy-ros-base-noble

SHELL ["/bin/bash", "-c"]
ENV DEBIAN_FRONTEND=noninteractive

RUN apt-get update && apt-get install -y --no-install-recommends \
      curl gnupg lsb-release ca-certificates \
 && curl -sSL https://packages.osrfoundation.org/gazebo.gpg \
      -o /usr/share/keyrings/pkgs-osrf-archive-keyring.gpg \
 && echo "deb [arch=amd64 signed-by=/usr/share/keyrings/pkgs-osrf-archive-keyring.gpg] http://packages.osrfoundation.org/gazebo/ubuntu-stable noble main" \
      > /etc/apt/sources.list.d/gazebo-stable.list \
 && apt-get update && apt-get install -y --no-install-recommends \
      gz-harmonic \
      ros-jazzy-ros-gz \
      ros-jazzy-navigation2 ros-jazzy-nav2-bringup \
      ros-jazzy-robot-localization \
      ros-jazzy-rosbag2-storage-mcap \
      ros-jazzy-rmw-cyclonedds-cpp \
      python3-colcon-common-extensions python3-pip \
 && rm -rf /var/lib/apt/lists/*

COPY requirements-analysis.lock.txt /tmp/requirements-analysis.lock.txt
RUN python3 -m pip install --break-system-packages --no-cache-dir \
      -r /tmp/requirements-analysis.lock.txt pytest==7.4.4

ENV RMW_IMPLEMENTATION=rmw_cyclonedds_cpp
ENV GZ_SIM_HEADLESS=1
WORKDIR /ws
COPY . /ws
RUN source /opt/ros/jazzy/setup.bash && colcon build --symlink-install || true
CMD ["/bin/bash"]

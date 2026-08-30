# Research 3 landmark-perception bridge

This opt-in ROS 2 package publishes Research 3
`language_nav_interfaces/msg/SemanticObservation` messages from RGB-D detections in
derivative Gazebo worlds. It is not part of the frozen Research 1 campaign workspace and
does not alter its maps, worlds, systems, results, or seven-package build.

The detector recognizes deliberately coded simulation landmark panels from RGB, obtains
range from depth, transforms the detection into `map`, and associates it to the nearest
compatible entity in the immutable scene catalogue. Gazebo segmentation labels are not
subscribed to or consumed. This is a lightweight simulation bridge, not production-grade
instance perception.

## Build over Research 3 interfaces

```bash
source /opt/ros/jazzy/setup.zsh
source /home/eao/risk-calibrated-nav/install/local_setup.zsh
source /home/eao/lusn-robot-navigation/ros_ws/install/local_setup.zsh
cd /home/eao/risk-calibrated-nav
colcon build --base-paths extensions/research3_landmark_bridge --symlink-install
source install/local_setup.zsh
```

## Run

Generate a derivative world without touching the base world:

```bash
python3 scripts/make_landmark_world.py \
  --scene configs/landmark_bridge/scenes/dev_01.yaml \
  --output /tmp/dev_01-landmarks.sdf
```

Launch Research 1 Gazebo with that absolute `world_path`, then run:

```bash
ros2 run research3_landmark_bridge landmark_observation_node --ros-args \
  -p scene:=/home/eao/risk-calibrated-nav/configs/landmark_bridge/scenes/dev_01.yaml \
  -p review_log:=/home/eao/risk-calibrated-nav/data/landmark_bridge/dev_01-review.jsonl
```

The node publishes reliable messages on `/semantic_observations`. If no frozen
calibration artifact is supplied, confidence remains explicitly uncalibrated and the node
logs a warning. Protected test catalogues are intentionally absent.

The optional `review_log` is create-once and contains pending tasks, not labels. Follow
[`data/landmark_bridge/README.md`](../../data/landmark_bridge/README.md) to obtain genuine
human-reviewed development/validation samples and freeze calibration in Research 3.

# Changelog

All changes that can affect reported results must be recorded here.
Format: `## [version] - date` then Added / Changed / Frozen / Fixed.

## [0.1.0] - 2026-08-24
### Added
- Initial repository scaffold created from protocol version 1.0.
- Directory structure, configs for S0-S4, six shift families, analysis pipeline stubs.

### Frozen
- Nothing yet. Freezing begins at gate G1.

## [0.1.1] - 2026-08-24
### Added
- Simulation and navigation stack installed on eao-workstation: Gazebo Sim 8.11.0
  (Harmonic), Nav2 1.3.12, ros_gz 1.0.22, robot_localization, slam_toolbox,
  rosbag2 mcap storage, CycloneDDS.

### Passed
- Gate G0. Headless `gz sim` completes 50 iterations. All seven workspace packages
  build, including the `risk_costmap_layer` Nav2 plugin. `scripts/smoke_test.sh`
  clears every preflight check and stops at the unimplemented episode, as designed.

## [0.2.0] - 2026-08-24
### Added
- Robot description derived from the vendored upstream waffle by an asserting patch
  script: 10 Hz LiDAR, 640x480 RGB-D at 10 Hz, frozen 0.35 m/s and 1.0 rad/s limits,
  contact sensor and pose publisher for ground truth.
- dev_00 world and map, ros_gz bridge, sim and Nav2 launch files.
- `preflight.py`: mandatory-topic rate check before any goal is dispatched.
- `monitor.py`: ground-truth measurement of path length, clearance, collisions and
  localisation error.
- `run_episode.py`: full episode orchestration, bag started before goal dispatch.
- `rcn/shortest_path.py`: Dijkstra SPL denominator on the inflated occupancy grid.
- Nav2 parameters derived from stock, changing only the frozen kinematic limits.
- `scripts/env.sh` and `configs/dds/cyclonedds.xml` for host-local deterministic
  discovery; `scripts/tune_kernel_buffers.sh` for full-resolution image transport.

### Fixed
- Loopback carries no MULTICAST flag on this host, so all Gazebo and DDS discovery
  failed. Pinned to loopback unicast.
- Contact and pose topics needed explicit `gz_topic_name` mappings.
- Camera frames exceeded the default UDP receive buffer; raised via sysctl.
- rclpy context was re-initialised after preflight shut it down, leaving every later
  subscription silently dead.
- SPL was computed from an unrounded path length but stored rounded, so the schema
  guard refused otherwise-valid episodes.
- `results/logs/` was tracked, so each episode dirtied the tree and the next refused.
- Manifest generator matched split prefixes by string slicing, which would have let a
  development map satisfy a validation campaign.

### Passed
- Gate G2. Six episodes, complete provenance, schema valid, no duplicates, exclusions
  reconciled.

### Partial
- Gate G1. S0 completes 6 of 6 clean development routes. The gate as written requires
  validation routes, which do not exist yet, so it is not claimed as passed.

## [0.2.1] - 2026-08-24
### Fixed
- `run_episode` now passes `world:=<map_id>` to `sim.launch.py`. Previously every
  episode silently used the launch file's `dev_00` default, even when Nav2 loaded a
  validation map. This caused AMCL divergence, replanning failures and false arrivals.
- Route loading now refuses a route specification whose declared `map_id` differs from
  the requested map directory.
- Added regression coverage for explicit non-default world selection.

### Passed
- Gate G1. At commit `1391288`, S0 succeeded on 17/18 clean validation episodes
  (94.4%; required at least 90%), with zero collisions and median successful SPL 0.900.
  The sole boundary false arrival, `val_00_r5`, succeeded on its bag-recorded rerun.
- Both `dev_00` routes passed after the fix. No Nav2, robot, route geometry or map
  generator parameters changed.

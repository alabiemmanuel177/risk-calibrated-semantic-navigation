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

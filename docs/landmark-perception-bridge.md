# Landmark-perception bridge boundary

Status: **PLANNED DOWNSTREAM WORKSTREAM; NOT A MISSING RESEARCH 1 DELIVERABLE**

Research 1 provides the reusable embodied-navigation substrate: RGB-D streams, TF,
Gazebo environments, maps, routes, and Nav2 integration. It does not publish persistent
landmark instances. Any study that reasons over named chairs, signs, doors, or entrances
therefore needs a new landmark-perception producer, implemented either as an explicit
Research 1 extension or as a separately versioned bridge.

## Required bridge outputs

The bridge must:

- publish chair, sign, door, and entrance observations under the
  `semantic-observation/v1` contract;
- assign stable `entity_id` values to landmark instances and stable `region_id` values to
  mapped regions;
- provide a class label, calibrated confidence, pose, reference frame, and pose covariance
  for every observation;
- ship semantic catalogues that map regions and landmark instances to the applicable
  Research 1 route identifiers; and
- provide human-labelled development and held-out validation detections for training and
  calibration assessment.

The catalogue is the source of truth for identity. Detection order, process restarts, and
repeat observations must not silently create new identifiers for the same catalogued
entity. Poses must be resolvable through the recorded TF tree, and covariance must use the
same declared frame as the pose.

## Acceptance boundary

Before a downstream campaign consumes the bridge:

1. validate every message against `semantic-observation/v1`;
2. demonstrate stable entity and region assignments across repeated route executions;
3. verify catalogue coverage and route mappings for every admitted route;
4. report detection and confidence-calibration performance on held-out validation labels;
5. freeze the producer, catalogue, thresholds, model, and calibration procedure before any
   protected evaluation; and
6. version bridge evidence separately from the immutable Research 1 confirmatory archive.

Building this bridge does not reopen Research 1, change its completed gates, or upgrade its
simulation evidence into production-grade semantic perception or physical-robot safety.

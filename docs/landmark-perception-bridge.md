# Landmark-perception bridge boundary

Status: **BRIDGE SOFTWARE AND NON-PROTECTED CATALOGUES IMPLEMENTED; LIVE HUMAN-LABELLED
CALIBRATION EVIDENCE PENDING**

Research 1 provides the reusable embodied-navigation substrate: RGB-D streams, TF,
Gazebo environments, maps, routes, and Nav2 integration. It does not publish persistent
landmark instances. Any study that reasons over named chairs, signs, doors, or entrances
therefore needs a new landmark-perception producer. That producer is now implemented as
the opt-in `extensions/research3_landmark_bridge` package. It remains separately versioned
from the frozen Research 1 campaign workspace.

## Required bridge outputs

The implemented bridge:

- publish chair, sign, door, and entrance observations under the
  `semantic-observation/v1` contract;
- assign stable `entity_id` values to landmark instances and stable `region_id` values to
  mapped regions;
- provides a class label, confidence, pose, reference frame, and pose covariance for every
  observation, and accepts a frozen Research 3 temperature-calibration artifact;
- ship semantic catalogues that map regions and landmark instances to the applicable
  Research 1 route identifiers; and
- writes create-once development/validation review tasks and refuses to convert them into
  calibration samples without explicit human-verification provenance.

Nine scene catalogues and nine matching semantic-route catalogues cover 14 Research 3
development/validation routes and 98 stable landmark instances. No protected test route or
catalogue is included. The derivative-world generator adds visual-only props and never
edits Research 1's frozen worlds or occupancy maps. The RGB-D detector does not consume
Gazebo segmentation truth.

Run `make research3-handoff` to regenerate and validate the catalogues. Build and runtime
instructions are in `extensions/research3_landmark_bridge/README.md`; the human review
workflow is in `data/landmark_bridge/README.md`.

The catalogue is the source of truth for identity. Detection order, process restarts, and
repeat observations must not silently create new identifiers for the same catalogued
entity. Poses must be resolvable through the recorded TF tree, and covariance must use the
same declared frame as the pose.

## Acceptance boundary

Before a downstream evidence campaign consumes the bridge:

1. validate every message against `semantic-observation/v1`;
2. demonstrate stable entity and region assignments across repeated route executions;
3. verify catalogue coverage and route mappings for every admitted route;
4. report detection and confidence-calibration performance on held-out validation labels;
5. freeze the producer, catalogue, thresholds, model, and calibration procedure before any
   protected evaluation; and
6. version bridge evidence separately from the immutable Research 1 confirmatory archive.

Building this bridge does not reopen Research 1, change its completed gates, or upgrade its
simulation evidence into production-grade semantic perception or physical-robot safety.
It is not a missing Research 1 deliverable.

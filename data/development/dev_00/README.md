# dev_00

Development map. Any engineering change is permitted here. Never reported as final
evidence.

Geometry and occupancy grid derive from the `tb3_sandbox` assets shipped with
`nav2_minimal_tb3_sim` and `nav2_bringup` (Apache-2.0). Using a map whose occupancy
grid is already consistent with its simulation world removes a whole class of Week 1
localisation bugs that have nothing to do with the research question.

Validation and held-out test maps must NOT reuse this geometry.

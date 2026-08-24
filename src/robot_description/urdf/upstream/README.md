# Upstream vendoring

`gz_waffle.sdf.xacro.orig` is an unmodified copy of the file shipped by
`nav2_minimal_tb3_sim` (Apache-2.0, Open Source Robotics Foundation / Open Navigation).

It is vendored so that the deltas applied by `patch_waffle.py` are auditable as a plain
diff, and so an upstream package update cannot silently change the robot underneath a
running study. `UPSTREAM.sha256` pins the version this study was built against.

Regenerate with: `python3 src/robot_description/urdf/patch_waffle.py`

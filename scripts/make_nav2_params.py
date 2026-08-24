#!/usr/bin/env python3
"""Derive the study's Nav2 parameters from the stock nav2_bringup file.

Only the frozen kinematic limits are changed. Every other value is left at the upstream
default deliberately: S0 is the baseline that S1-S4 are measured against, so it must be
a standard Nav2 configuration rather than one hand-tuned by the author. Quietly
detuning the baseline is the easiest way to manufacture an improvement that is not real.

Each edit asserts, so an upstream parameter rename fails loudly rather than leaving the
robot running at limits the protocol does not specify.
"""
from __future__ import annotations

import hashlib
import pathlib
import re
import sys

SRC = pathlib.Path("/opt/ros/jazzy/share/nav2_bringup/params/nav2_params.yaml")
DST = pathlib.Path("configs/nav2/nav2_common.yaml")
PIN = pathlib.Path("configs/nav2/UPSTREAM.sha256")

# (pattern, replacement, description). All are frozen limits from
# robot_description/config/limits.yaml.
EDITS = [
    (r"^      vx_max: 0\.5$", "      vx_max: 0.35", "MPPI forward velocity"),
    (r"^      wz_max: 1\.9$", "      wz_max: 1.0", "MPPI yaw rate"),
    (r"^    max_velocity: \[0\.5, 0\.0, 2\.0\]$",
     "    max_velocity: [0.35, 0.0, 1.0]", "velocity smoother upper"),
    (r"^    min_velocity: \[-0\.5, 0\.0, -2\.0\]$",
     "    min_velocity: [-0.35, 0.0, -1.0]", "velocity smoother lower"),
]

HEADER = """# Nav2 parameters for the study. GENERATED FILE.
#
# Produced by scripts/make_nav2_params.py from the stock nav2_bringup parameters.
# Regenerate rather than editing by hand.
#
# Stack in use: NavFn global planner, MPPI local controller, AMCL localisation on a
# known map, StaticLayer + ObstacleLayer/VoxelLayer + InflationLayer costmaps.
#
# The ONLY deltas from upstream are the frozen kinematic limits:
#   MPPI vx_max 0.5 -> 0.35, wz_max 1.9 -> 1.0
#   velocity smoother [0.5, 0, 2.0] -> [0.35, 0, 1.0]
#
# Everything else is upstream default on purpose. S0 must be a standard Nav2
# configuration, not one tuned by the author, or the comparison is worthless.
#
# The semantic risk layer is NOT here. S1-S4 add it through configs/systems/*.yaml.
"""


def main() -> int:
    if not SRC.exists():
        raise SystemExit(f"missing upstream params at {SRC}")
    text = SRC.read_text()
    PIN.parent.mkdir(parents=True, exist_ok=True)
    PIN.write_text(hashlib.sha256(text.encode()).hexdigest() + "\n")

    for pattern, repl, what in EDITS:
        text, n = re.subn(pattern, repl, text, flags=re.MULTILINE)
        if n != 1:
            raise SystemExit(
                f"PARAM PATCH FAILED [{what}]: expected 1 match for {pattern!r}, got {n}.\n"
                "Upstream Nav2 parameters changed. Review before continuing."
            )
        print(f"  ok  {what}")

    DST.write_text(HEADER + text)
    print(f"wrote {DST}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

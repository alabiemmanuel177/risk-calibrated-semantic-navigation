#!/usr/bin/env python3
"""Create a derivative Research 3 landmark world without editing the base world."""
from __future__ import annotations

import argparse
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from rcn.landmark_bridge import inject_landmark_models, load_landmark_scene  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scene", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    scene = load_landmark_scene(args.scene)
    plain = ROOT / "src" / "simulation_worlds" / "worlds" / f"{scene.map_id}.sdf"
    xacro = plain.with_suffix(".sdf.xacro")
    cleanup: Path | None = None
    if plain.is_file():
        base = plain
    elif xacro.is_file():
        with tempfile.NamedTemporaryFile(suffix=".sdf", delete=False) as handle:
            cleanup = Path(handle.name)
        completed = subprocess.run(
            ["xacro", str(xacro), "headless:=true"], check=True, text=True,
            capture_output=True,
        )
        cleanup.write_text(completed.stdout)
        base = cleanup
    else:
        raise FileNotFoundError(f"no base world for {scene.map_id}")
    try:
        inject_landmark_models(base, scene, args.output)
    finally:
        if cleanup is not None:
            cleanup.unlink(missing_ok=True)
    print(args.output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

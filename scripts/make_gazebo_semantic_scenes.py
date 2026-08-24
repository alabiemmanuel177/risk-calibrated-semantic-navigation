#!/usr/bin/env python3
"""Generate deterministic data-only semantic scenes on frozen dev/validation maps."""
from __future__ import annotations

import argparse
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from rcn.semantic_scenes import write_manifest  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--split", required=True, choices=("development", "validation"))
    parser.add_argument("--scenes", required=True, type=int)
    parser.add_argument("--out", type=pathlib.Path, default=ROOT / "data" / "semantic_gazebo")
    args = parser.parse_args()
    if args.scenes < 1:
        raise SystemExit("--scenes must be positive")
    path = write_manifest(ROOT, args.split, args.scenes, args.out)
    print(f"wrote {path}: {args.scenes} deterministic scenes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""Validate generated maps/routes, record hashes, and refuse premature freezing."""
from __future__ import annotations

import argparse
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from rcn.map_freeze import (  # noqa: E402
    update_freeze_fields, validate_route_spec, validate_world_matches_map,
)

EXPECTED = {"development": 6, "validation": 3, "test": 3}
PREFIX = {"development": "dev", "validation": "val", "test": "test"}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--split", action="append", choices=EXPECTED, dest="splits",
        help="split to check; repeat as needed (default: all)",
    )
    parser.add_argument("--write-hashes", action="store_true")
    parser.add_argument(
        "--freeze", action="store_true",
        help="also set frozen=true; refuses unless every route is S0-clean verified",
    )
    args = parser.parse_args()
    splits = args.splits or list(EXPECTED)
    failed = False

    for split in splits:
        prefix = PREFIX[split]
        for index in range(EXPECTED[split]):
            map_id = f"{prefix}_{index:02d}"
            map_dir = ROOT / "data" / split / map_id
            route_path = ROOT / "configs" / "routes" / f"{map_id}.yaml"
            missing = [path for path in (map_dir / "map.yaml", map_dir / "map.pgm", route_path)
                       if not path.is_file()]
            if missing:
                failed = True
                print(f"FAIL {map_id}: missing {', '.join(str(p.relative_to(ROOT)) for p in missing)}")
                continue
            errors = validate_route_spec(route_path, map_dir)
            world_path = ROOT / "src" / "simulation_worlds" / "worlds" / f"{map_id}.sdf"
            if world_path.is_file():
                errors.extend(validate_world_matches_map(world_path, map_dir))
            if errors:
                failed = True
                for error in errors:
                    print(f"FAIL {map_id}: {error}")
                continue
            if args.write_hashes or args.freeze:
                try:
                    update_freeze_fields(route_path, map_dir, freeze=args.freeze)
                except ValueError as exc:
                    failed = True
                    print(f"FAIL {map_id}: {exc}")
                    continue
            print(f"PASS {map_id}: static map and routes valid")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())

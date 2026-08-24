#!/usr/bin/env python3
"""Materialise the three protocol-v1.1 deterministic replacement candidates."""
from __future__ import annotations

import copy
import hashlib
import json
import pathlib
import sys

import yaml

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from rcn.map_freeze import map_hash, validate_route_spec  # noqa: E402
from scripts.make_maps import propose_routes  # noqa: E402

CONFIG = ROOT / "configs" / "routes" / "replacements_v1_1.yaml"


def file_hash(relative: str) -> str:
    return hashlib.sha256((ROOT / relative).read_bytes()).hexdigest()


def main() -> int:
    amendment = yaml.safe_load(CONFIG.read_text())
    generator = amendment["generator"]
    frozen = amendment["frozen_system"]
    checks = {
        "scripts/make_maps.py": generator["implementation_sha256"],
        frozen["system_config"]: frozen["system_config_sha256"],
        "configs/nav2/nav2_common.yaml": frozen["nav2_config_sha256"],
        "configs/ontology.yaml": frozen["ontology_sha256"],
    }
    for relative, expected in checks.items():
        actual = file_hash(relative)
        if actual != expected:
            raise SystemExit(f"{relative}: hash {actual} != frozen {expected}")

    for entry in amendment["replacements"]:
        expected_seed = 1_000_000 + entry["map_seed"] + entry["original_route_index"]
        if entry["replacement_seed"] != expected_seed:
            raise SystemExit(f"{entry['replacement_route_id']}: replacement seed mismatch")
        map_dir = ROOT / "data" / entry["split"] / entry["map_id"]
        if map_hash(map_dir) != entry["map_hash"]:
            raise SystemExit(f"{entry['map_id']}: map hash changed")
        route_path = ROOT / "configs" / "routes" / f"{entry['map_id']}.yaml"
        spec = yaml.safe_load(route_path.read_text())
        original = next(
            route for route in spec["routes"]
            if route["route_id"] == entry["failed_route_id"]
        )
        original_snapshot = copy.deepcopy(original)
        if original.get("s0_clean_verified") or original.get("s0_clean_terminal_state") == "success":
            raise SystemExit(f"{entry['failed_route_id']}: original is not a retained failure")
        replacements = spec.setdefault("replacement_routes", [])
        if any(route["route_id"] == entry["replacement_route_id"] for route in replacements):
            raise SystemExit(f"{entry['replacement_route_id']}: candidate already exists")

        generated = propose_routes(
            map_dir / "map.yaml", generator["n_routes"], entry["replacement_seed"]
        )
        candidate = generated[entry["candidate_slot"]]
        if candidate["length_class"] != entry["required_length_class"]:
            raise SystemExit(f"{entry['replacement_route_id']}: difficulty class changed")
        if candidate["start"] == original["start"] and candidate["goal"] == original["goal"]:
            raise SystemExit(f"{entry['replacement_route_id']}: duplicates failed geometry")
        candidate["route_id"] = entry["replacement_route_id"]
        candidate["replaces_route_id"] = entry["failed_route_id"]
        candidate["replacement_protocol_version"] = "1.1"
        candidate["replacement_seed"] = entry["replacement_seed"]
        candidate["replacement_generator_slot"] = entry["candidate_slot"]
        replacements.append(candidate)
        if original != original_snapshot:
            raise SystemExit(f"{entry['failed_route_id']}: original route was modified")
        route_path.write_text(yaml.safe_dump(spec, sort_keys=False))

        errors = validate_route_spec(route_path, map_dir)
        if errors:
            raise SystemExit(f"{entry['replacement_route_id']}: static validation failed: {errors}")
        canonical = json.dumps(candidate, sort_keys=True, separators=(",", ":"))
        entry["candidate_route_sha256"] = hashlib.sha256(canonical.encode()).hexdigest()
        entry["candidate"] = candidate
        print(
            f"{candidate['route_id']}: seed={entry['replacement_seed']} "
            f"class={candidate['length_class']} shortest={candidate['shortest_path_m']:.3f}m"
        )

    CONFIG.write_text(yaml.safe_dump(amendment, sort_keys=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

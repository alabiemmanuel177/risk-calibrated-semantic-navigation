import pathlib

import pytest

from rcn.layout import generate
from rcn.map_freeze import (
    map_hash, update_freeze_fields, validate_route_spec, validate_world_matches_map,
)
from rcn.world_writer import write_map, write_world


def test_map_hash_changes_with_map_content(tmp_path):
    map_dir = tmp_path / "map_00"
    write_map(generate("map_00", seed=7), map_dir)
    before = map_hash(map_dir)
    (map_dir / "map.pgm").write_bytes((map_dir / "map.pgm").read_bytes() + b"changed")
    assert map_hash(map_dir) != before


def test_generated_world_raster_matches_map(tmp_path):
    layout = generate("map_00", seed=7)
    map_dir = tmp_path / "map_00"
    write_map(layout, map_dir)
    world = write_world(layout, tmp_path / "map_00.sdf")
    assert validate_world_matches_map(world, map_dir) == []


def test_world_map_validator_detects_changed_grid(tmp_path):
    layout = generate("map_00", seed=7)
    map_dir = tmp_path / "map_00"
    write_map(layout, map_dir)
    world = write_world(layout, tmp_path / "map_00.sdf")
    pgm = map_dir / "map.pgm"
    content = bytearray(pgm.read_bytes())
    first_pixel = content.index(b"\n255\n") + len(b"\n255\n")
    content[first_pixel] = 254  # punch a free cell into the occupied outer boundary
    pgm.write_bytes(content)
    assert validate_world_matches_map(world, map_dir)


def test_freeze_refuses_unverified_routes(tmp_path):
    map_dir = tmp_path / "map_00"
    write_map(generate("map_00", seed=7), map_dir)
    route_path = tmp_path / "map_00.yaml"
    route_path.write_text(
        "map_id: map_00\nmap_hash: null\nfrozen: false\n"
        "routes:\n- route_id: map_00_r0\n  s0_clean_verified: false\n"
    )
    with pytest.raises(ValueError, match="S0-unverified"):
        update_freeze_fields(route_path, map_dir, freeze=True)
    assert "frozen: false" in route_path.read_text()


def test_record_hash_does_not_claim_frozen(tmp_path):
    map_dir = tmp_path / "map_00"
    write_map(generate("map_00", seed=7), map_dir)
    route_path = tmp_path / "map_00.yaml"
    route_path.write_text("map_id: map_00\nmap_hash: null\nfrozen: false\nroutes: []\n")
    update_freeze_fields(route_path, map_dir)
    text = route_path.read_text()
    assert map_hash(map_dir) in text
    assert "frozen: false" in text


def test_workspace_generated_routes_are_static_valid():
    root = pathlib.Path(__file__).resolve().parents[1]
    for split, prefix, count in (
        ("development", "dev", 6), ("validation", "val", 3), ("test", "test", 3)
    ):
        for index in range(count):
            map_id = f"{prefix}_{index:02d}"
            errors = validate_route_spec(
                root / "configs" / "routes" / f"{map_id}.yaml",
                root / "data" / split / map_id,
            )
            assert not errors, f"{map_id}: {errors}"

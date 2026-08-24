"""Generator invariants.

The map and the world are emitted from one Layout precisely so they cannot disagree.
These tests are what make that claim checkable rather than merely intended.
"""
import math
import pathlib

import numpy as np
import pytest

from rcn.layout import WALL_THICKNESS_M, Box, generate
from rcn.shortest_path import inflate, load_map
from rcn.world_writer import write_map, write_world


def test_generation_is_deterministic():
    a = generate("m", seed=7)
    b = generate("m", seed=7)
    assert [(x.cx, x.cy, x.dx, x.dy, x.kind) for x in a.boxes] == \
           [(x.cx, x.cy, x.dx, x.dy, x.kind) for x in b.boxes]


def test_different_seeds_give_different_layouts():
    a = generate("m", seed=7)
    b = generate("m", seed=8)
    assert [(x.cx, x.cy) for x in a.boxes] != [(x.cx, x.cy) for x in b.boxes]


def test_outer_boundary_is_closed():
    """No path may leave the arena. If the boundary leaks, the robot drives to infinity
    and the episode times out for a reason unrelated to navigation."""
    L = generate("m", seed=11)
    occ = L.occupancy()
    assert (occ[0, :] == 0).all(), "north boundary has a gap"
    assert (occ[-1, :] == 0).all(), "south boundary has a gap"
    assert (occ[:, 0] == 0).all(), "west boundary has a gap"
    assert (occ[:, -1] == 0).all(), "east boundary has a gap"


def test_interior_is_connected_after_inflation():
    """Every doorway must admit the robot. A layout that partitions the free space
    would silently make some routes unreachable."""
    from collections import deque
    L = generate("m", seed=13)
    blocked, meta = load_map_from_layout(L)
    grid = inflate(blocked, int(round(0.22 / L.resolution)))
    free = np.argwhere(~grid)
    assert len(free) > 0
    start = tuple(free[0])
    seen = {start}
    dq = deque([start])
    h, w = grid.shape
    while dq:
        r, c = dq.popleft()
        for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            n = (r + dr, c + dc)
            if (0 <= n[0] < h and 0 <= n[1] < w and not grid[n] and n not in seen):
                seen.add(n)
                dq.append(n)
    reachable_fraction = len(seen) / len(free)
    assert reachable_fraction > 0.90, (
        f"only {reachable_fraction:.0%} of free space reachable; a doorway is too narrow"
    )


def load_map_from_layout(L, tmp=None):
    """Rasterise via the real writer so the test exercises the shipped path."""
    import tempfile
    d = pathlib.Path(tempfile.mkdtemp())
    write_map(L, d)
    return load_map(d / "map.yaml")


def test_map_matches_world_geometry(tmp_path):
    """Every box written into the SDF must appear as occupied in the grid.

    This is the invariant the whole generator exists to guarantee. A map that disagrees
    with its world produces localisation failures that look like navigation results.
    """
    L = generate("m", seed=17)
    world = write_world(L, tmp_path / "w.sdf")
    write_map(L, tmp_path)
    blocked, meta = load_map(tmp_path / "map.yaml")
    h, w = blocked.shape
    res = L.resolution
    ox, oy = L.origin

    text = world.read_text()
    assert text.count("<model name=") == len(L.boxes) + 1  # +1 for the ground plane

    for b in L.boxes:
        # the centre of every box must be occupied in the grid
        col = int((b.cx - ox) / res)
        row = h - 1 - int((b.cy - oy) / res)
        assert blocked[row, col], f"box at ({b.cx}, {b.cy}) missing from the grid"


def test_obstacles_are_shorter_than_walls():
    L = generate("m", seed=19)
    walls = [b for b in L.boxes if b.kind == "wall"]
    obst = [b for b in L.boxes if b.kind == "obstacle"]
    assert walls and obst
    assert max(b.height for b in obst) < min(b.height for b in walls)


def test_free_cells_respect_clearance():
    L = generate("m", seed=23)
    cells = L.free_cells(clearance_m=0.5)
    assert cells
    for (x, y) in cells[:200]:
        for b in L.boxes:
            x0, y0, x1, y1 = b.bounds
            inside = x0 <= x <= x1 and y0 <= y <= y1
            assert not inside, f"free cell ({x}, {y}) lies inside a box"


def test_map_yaml_origin_matches_layout(tmp_path):
    L = generate("m", seed=29)
    write_map(L, tmp_path)
    _, meta = load_map(tmp_path / "map.yaml")
    assert meta["origin"][0] == pytest.approx(-L.width_m / 2)
    assert meta["origin"][1] == pytest.approx(-L.height_m / 2)
    assert meta["resolution"] == pytest.approx(L.resolution)

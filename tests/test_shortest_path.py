"""Shortest-path fixtures on hand-computable grids.

This value is the SPL denominator, so an error here shifts the headline efficiency
result for every system at once and would not look obviously wrong in a plot.
"""
import math
import pathlib
import struct

import pytest

from rcn.shortest_path import inflate, load_map, shortest_path_m, world_to_cell


def write_map(tmp_path, occupancy_rows, resolution=0.1, origin=(0.0, 0.0)):
    """occupancy_rows: list of strings, '#' blocked and '.' free, row 0 is the top."""
    h, w = len(occupancy_rows), len(occupancy_rows[0])
    pixels = bytearray()
    for row in occupancy_rows:
        for ch in row:
            pixels.append(0 if ch == "#" else 254)
    pgm = tmp_path / "m.pgm"
    pgm.write_bytes(b"P5\n%d %d\n255\n" % (w, h) + bytes(pixels))
    yml = tmp_path / "m.yaml"
    yml.write_text(
        f"image: m.pgm\nresolution: {resolution}\n"
        f"origin: [{origin[0]}, {origin[1]}, 0.0]\n"
        "negate: 0\noccupied_thresh: 0.65\nfree_thresh: 0.196\n"
    )
    return yml


def test_straight_corridor_length(tmp_path):
    # 1 x 10 free corridor at 0.1 m per cell. Start at one end, goal at the other.
    yml = write_map(tmp_path, ["." * 10])
    d = shortest_path_m(yml, (0.05, 0.05), (0.95, 0.05),
                        robot_radius_m=0.0, goal_tolerance_m=0.0)
    assert d == pytest.approx(0.9, abs=1e-6)


def test_goal_tolerance_shortens_the_denominator(tmp_path):
    yml = write_map(tmp_path, ["." * 10])
    far = shortest_path_m(yml, (0.05, 0.05), (0.95, 0.05),
                          robot_radius_m=0.0, goal_tolerance_m=0.0)
    near = shortest_path_m(yml, (0.05, 0.05), (0.95, 0.05),
                           robot_radius_m=0.0, goal_tolerance_m=0.2)
    assert near < far
    assert near == pytest.approx(0.7, abs=1e-6)


def test_diagonal_costs_sqrt_two(tmp_path):
    yml = write_map(tmp_path, ["...", "...", "..."])
    d = shortest_path_m(yml, (0.05, 0.05), (0.25, 0.25),
                        robot_radius_m=0.0, goal_tolerance_m=0.0)
    assert d == pytest.approx(0.2 * math.sqrt(2), abs=1e-6)


def test_wall_forces_a_detour(tmp_path):
    # Wall down column 2 for every row except the bottom one. Start and goal sit on the
    # top row, so the only route is down, around and back up.
    rows = [
        "..#..",
        "..#..",
        "..#..",
        "..#..",
        ".....",
    ]
    yml = write_map(tmp_path, rows)
    straight = 0.4          # what the distance would be with no wall
    d = shortest_path_m(yml, (0.05, 0.45), (0.45, 0.45),
                        robot_radius_m=0.0, goal_tolerance_m=0.0)
    assert d > straight, "the wall must force a longer path than the straight line"


def test_unreachable_goal_raises(tmp_path):
    rows = ["..#..", "..#..", "..#.."]
    yml = write_map(tmp_path, rows)
    with pytest.raises(ValueError, match="unreachable"):
        shortest_path_m(yml, (0.05, 0.05), (0.45, 0.05),
                        robot_radius_m=0.0, goal_tolerance_m=0.0)


def test_start_inside_obstacle_raises(tmp_path):
    yml = write_map(tmp_path, ["#....."])
    with pytest.raises(ValueError, match="start"):
        shortest_path_m(yml, (0.05, 0.05), (0.45, 0.05),
                        robot_radius_m=0.0, goal_tolerance_m=0.0)


def test_inflation_can_close_a_gap(tmp_path):
    # A one-cell gap disappears once the robot radius is inflated in.
    rows = ["..#..", "..#..", ".....", "..#..", "..#.."]
    yml = write_map(tmp_path, rows)
    blocked, meta = load_map(yml)
    assert not inflate(blocked, 0)[2, 2]
    assert inflate(blocked, 1)[2, 2]


def test_world_to_cell_row_flip(tmp_path):
    yml = write_map(tmp_path, ["....", "....", "...."])
    _, meta = load_map(yml)
    # y increases upward in world coords, but PGM row 0 is the top of the image.
    top = world_to_cell(0.05, 0.25, meta, height=3)
    bottom = world_to_cell(0.05, 0.05, meta, height=3)
    assert top[0] < bottom[0]

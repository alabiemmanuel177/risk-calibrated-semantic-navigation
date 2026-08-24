"""Shortest feasible path on an occupancy grid.

This is the denominator of SPL, so it decides the headline efficiency number for every
system in the study. It must be computed on the map, not estimated by eye. A guessed
straight-line distance silently caps SPL at 1.0 and hides exactly the detours the metric
exists to expose.

The path is measured to the goal *region*, not the goal point, because Nav2 legitimately
stops anywhere within `goal_tolerance_m`. Measuring to the point would charge every
system a fixed penalty equal to the tolerance and make SPL uncomparable across routes
with different tolerances.
"""
from __future__ import annotations

import heapq
import math
import pathlib

import numpy as np
import yaml

SQRT2 = math.sqrt(2.0)
# 8-connected neighbourhood: (di, dj, step cost in cells)
NEIGHBOURS = [
    (-1, 0, 1.0), (1, 0, 1.0), (0, -1, 1.0), (0, 1, 1.0),
    (-1, -1, SQRT2), (-1, 1, SQRT2), (1, -1, SQRT2), (1, 1, SQRT2),
]


def load_map(map_yaml: str | pathlib.Path) -> tuple[np.ndarray, dict]:
    """Return (occupancy array, metadata). Occupancy is True where blocked."""
    map_yaml = pathlib.Path(map_yaml)
    meta = yaml.safe_load(map_yaml.read_text())
    img_path = map_yaml.parent / meta["image"]
    grid = _read_pgm(img_path)

    # ROS map convention: pixel value near 255 is free, near 0 is occupied, unless
    # `negate` is set. Thresholds are fractions of the 0-1 normalised value.
    norm = grid.astype(np.float64) / 255.0
    if int(meta.get("negate", 0)):
        norm = 1.0 - norm
    occupancy = 1.0 - norm                      # 1.0 = definitely occupied
    blocked = occupancy > float(meta.get("occupied_thresh", 0.65))
    unknown = (occupancy > float(meta.get("free_thresh", 0.196))) & ~blocked
    # Unknown space is not traversable for the purpose of a shortest-path denominator.
    return blocked | unknown, meta


def _read_pgm(path: pathlib.Path) -> np.ndarray:
    """Minimal binary PGM (P5) reader, so the study does not depend on an image library."""
    data = path.read_bytes()
    if not data.startswith(b"P5"):
        raise ValueError(f"{path} is not a binary PGM (P5)")
    fields, idx = [], 2
    while len(fields) < 3:
        while idx < len(data) and data[idx : idx + 1].isspace():
            idx += 1
        if data[idx : idx + 1] == b"#":
            while data[idx : idx + 1] not in (b"\n", b""):
                idx += 1
            continue
        start = idx
        while idx < len(data) and not data[idx : idx + 1].isspace():
            idx += 1
        fields.append(int(data[start:idx]))
    idx += 1
    width, height, maxval = fields
    if maxval > 255:
        raise ValueError("16-bit PGM not supported")
    pixels = np.frombuffer(data[idx : idx + width * height], dtype=np.uint8)
    return pixels.reshape(height, width)


def inflate(blocked: np.ndarray, radius_cells: int) -> np.ndarray:
    """Grow obstacles by the robot radius so the path is feasible for a real footprint.

    Uses a binary dilation with a disk structuring element. The obvious implementation,
    a Python loop stamping a disk around every occupied cell, is correct but costs
    seconds per call; layout generation calls this once per candidate obstacle, which
    made map generation take minutes instead of moments.
    """
    if radius_cells <= 0:
        return blocked.copy()
    r = int(radius_cells)
    yy, xx = np.ogrid[-r:r + 1, -r:r + 1]
    disk = (yy * yy + xx * xx) <= r * r
    try:
        from scipy.ndimage import binary_dilation
        return binary_dilation(blocked, structure=disk)
    except ImportError:      # pragma: no cover - scipy is a declared dependency
        out = blocked.copy()
        h, w = blocked.shape
        for y, x in zip(*np.nonzero(blocked)):
            y0, y1 = max(0, y - r), min(h, y + r + 1)
            x0, x1 = max(0, x - r), min(w, x + r + 1)
            sub = disk[y0 - (y - r):y1 - (y - r), x0 - (x - r):x1 - (x - r)]
            out[y0:y1, x0:x1] |= sub
        return out


def world_to_cell(x: float, y: float, meta: dict, height: int) -> tuple[int, int]:
    res = float(meta["resolution"])
    ox, oy = float(meta["origin"][0]), float(meta["origin"][1])
    col = int((x - ox) / res)
    row = height - 1 - int((y - oy) / res)      # PGM row 0 is the top of the map
    return row, col


def shortest_path_m(
    map_yaml: str | pathlib.Path,
    start_xy: tuple[float, float],
    goal_xy: tuple[float, float],
    robot_radius_m: float = 0.22,
    goal_tolerance_m: float = 0.25,
) -> float:
    """Dijkstra on the inflated grid, from start to the goal tolerance region.

    Returns metres. Raises if either endpoint is inside an obstacle or the goal is
    unreachable, both of which are route definition errors that must not reach a
    campaign.
    """
    blocked, meta = load_map(map_yaml)
    h, w = blocked.shape
    res = float(meta["resolution"])
    grid = inflate(blocked, int(math.ceil(robot_radius_m / res)))

    sr, sc = world_to_cell(*start_xy, meta, h)
    gr, gc = world_to_cell(*goal_xy, meta, h)
    for name, (r, c) in (("start", (sr, sc)), ("goal", (gr, gc))):
        if not (0 <= r < h and 0 <= c < w):
            raise ValueError(f"{name} {(r, c)} is outside the map")
        if grid[r, c]:
            raise ValueError(
                f"{name} at {start_xy if name == 'start' else goal_xy} lies inside an "
                f"inflated obstacle. Fix the route, do not shrink the robot."
            )

    tol_cells = goal_tolerance_m / res
    dist = np.full((h, w), np.inf)
    dist[sr, sc] = 0.0
    pq = [(0.0, sr, sc)]
    while pq:
        d, r, c = heapq.heappop(pq)
        if d > dist[r, c]:
            continue
        if math.hypot(r - gr, c - gc) <= tol_cells:
            return float(d * res)
        for dr, dc, step in NEIGHBOURS:
            nr, nc = r + dr, c + dc
            if not (0 <= nr < h and 0 <= nc < w) or grid[nr, nc]:
                continue
            nd = d + step
            if nd < dist[nr, nc]:
                dist[nr, nc] = nd
                heapq.heappush(pq, (nd, nr, nc))
    raise ValueError("goal is unreachable from start on the inflated grid")


def dijkstra_field(
    grid: np.ndarray, start_rc: tuple[int, int], resolution: float
) -> np.ndarray:
    """Distance in metres from `start_rc` to every reachable cell. Unreachable is inf.

    One field answers "how far is everything from here", which is what route proposal
    needs. Running a separate search per candidate goal would be the same computation
    repeated once per goal.
    """
    h, w = grid.shape
    dist = np.full((h, w), np.inf)
    sr, sc = start_rc
    if grid[sr, sc]:
        return dist
    dist[sr, sc] = 0.0
    pq = [(0.0, sr, sc)]
    while pq:
        d, r, c = heapq.heappop(pq)
        if d > dist[r, c]:
            continue
        for dr, dc, step in NEIGHBOURS:
            nr, nc = r + dr, c + dc
            if not (0 <= nr < h and 0 <= nc < w) or grid[nr, nc]:
                continue
            nd = d + step
            if nd < dist[nr, nc]:
                dist[nr, nc] = nd
                heapq.heappush(pq, (nd, nr, nc))
    return dist * resolution


def cell_to_world(r: int, c: int, meta: dict, height: int) -> tuple[float, float]:
    res = float(meta["resolution"])
    ox, oy = float(meta["origin"][0]), float(meta["origin"][1])
    x = ox + (c + 0.5) * res
    y = oy + (height - 1 - r + 0.5) * res
    return (round(x, 3), round(y, 3))

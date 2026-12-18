"""
ofxManifold -- independent oracle for "do two regions share area?" (round 3B-6c-1).

Used by reference_manifold.py (floor plan) and reference_levels.py (each level).

The C++ decides by edge crossings, strictly-inside vertices and midpoints, and
ear centroids (ringsOverlap). This does none of that: it SAMPLES. A fine grid
over the bounding box of both rings, and the rings overlap when some sample is
inside both by more than MARGIN from both boundaries. Inside is a winding
number in double precision; the boundary distance is a point-to-segment
distance. Touching leaves no sample inside both by that margin, so it is not
overlap, as the C++ defines it. A sliver thinner than a grid cell can be missed;
no case here is that thin (the thinnest is 0.01 against a cell of 0.0033).
"""

from __future__ import annotations

from dataclasses import dataclass

Ring = list[tuple[float, float]]

GRID = 240          # samples a side, over both rings' bounding box
MARGIN = 1e-4


def _winding(ring: Ring, px: float, py: float) -> int:
    w = 0
    n = len(ring)
    for i in range(n):
        x0, y0 = ring[i]
        x1, y1 = ring[(i + 1) % n]
        cross = (x1 - x0) * (py - y0) - (px - x0) * (y1 - y0)
        if y0 <= py < y1 and cross > 0:
            w += 1
        elif y1 <= py < y0 and cross < 0:
            w -= 1
    return w


def _edge_distance(ring: Ring, px: float, py: float) -> float:
    best = float("inf")
    n = len(ring)
    for i in range(n):
        x0, y0 = ring[i]
        x1, y1 = ring[(i + 1) % n]
        dx, dy = x1 - x0, y1 - y0
        len2 = dx * dx + dy * dy
        t = 0.0 if len2 == 0 else ((px - x0) * dx + (py - y0) * dy) / len2
        t = max(0.0, min(1.0, t))
        best = min(best, ((px - (x0 + t * dx)) ** 2
                          + (py - (y0 + t * dy)) ** 2) ** 0.5)
    return best


def _deep(ring: Ring, px: float, py: float) -> bool:
    return _winding(ring, px, py) != 0 and _edge_distance(ring, px, py) > MARGIN


def overlap(a: Ring, b: Ring) -> bool:
    xs = [p[0] for p in a + b]
    ys = [p[1] for p in a + b]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    for i in range(GRID):
        px = x0 + (x1 - x0) * (i + 0.5) / GRID
        for j in range(GRID):
            py = y0 + (y1 - y0) * (j + 0.5) / GRID
            if _deep(a, px, py) and _deep(b, px, py):
                return True
    return False


def shares_area(a: Ring, b: Ring) -> bool:
    """The same question as overlap(), asked fast enough to put after every
    editor step: samples only the part of the two bounding boxes they share
    (finer than overlap() over the same count), and none at all when that part
    is no thicker than two margins -- no sample could be deep in both."""
    x0 = max(min(p[0] for p in a), min(p[0] for p in b))
    x1 = min(max(p[0] for p in a), max(p[0] for p in b))
    y0 = max(min(p[1] for p in a), min(p[1] for p in b))
    y1 = min(max(p[1] for p in a), max(p[1] for p in b))
    if x1 - x0 <= 2 * MARGIN or y1 - y0 <= 2 * MARGIN:
        return False
    for i in range(GRID):
        px = x0 + (x1 - x0) * (i + 0.5) / GRID
        for j in range(GRID):
            py = y0 + (y1 - y0) * (j + 0.5) / GRID
            if _deep(a, px, py) and _deep(b, px, py):
                return True
    return False


def strictly_inside(ring: Ring, p: tuple[float, float]) -> bool:
    """Inside the ring and more than MARGIN from its boundary: a point on an
    edge or a corner is not."""
    return _deep(ring, p[0], p[1])


def rect(x0: float, y0: float, x1: float, y1: float) -> Ring:
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


@dataclass(frozen=True)
class Case:
    name: str
    a: Ring
    b: Ring
    overlaps: bool      # known by hand; the oracle must agree


L_SHAPE = [(0.1, 0.1), (0.9, 0.1), (0.9, 0.4), (0.4, 0.4), (0.4, 0.9), (0.1, 0.9)]
CASES: tuple[Case, ...] = tuple(Case(*c) for c in [
    ("apart", rect(0.1, 0.1, 0.4, 0.4), rect(0.6, 0.1, 0.9, 0.4), False),
    ("shared_edge", rect(0.1, 0.1, 0.4, 0.4), rect(0.4, 0.1, 0.7, 0.4), False),
    ("shared_corner", rect(0.1, 0.1, 0.4, 0.4), rect(0.4, 0.4, 0.7, 0.7), False),
    ("edges_along", rect(0.1, 0.1, 0.5, 0.5), rect(0.5, 0.3, 0.9, 0.7), False),
    ("node_on_edge", rect(0.1, 0.1, 0.5, 0.5),
     [(0.5, 0.3), (0.8, 0.2), (0.8, 0.4)], False),
    ("small_inside_big", rect(0.1, 0.1, 0.9, 0.9), rect(0.4, 0.4, 0.6, 0.6), True),
    ("triangle_on_edges", rect(0.2, 0.2, 0.8, 0.8),
     [(0.5, 0.2), (0.8, 0.5), (0.2, 0.6)], True),
    ("identical", rect(0.2, 0.2, 0.8, 0.8), rect(0.2, 0.2, 0.8, 0.8), True),
    ("squares_crossing", rect(0.1, 0.1, 0.5, 0.5), rect(0.3, 0.3, 0.7, 0.7), True),
    ("plus", rect(0.1, 0.4, 0.9, 0.6), rect(0.4, 0.1, 0.6, 0.9), True),
    ("long_cross", rect(0.0, 0.2, 0.8, 0.4), rect(0.5, 0.0, 0.7, 0.8), True),
    ("surrounding", [(0.05, 0.05), (0.95, 0.05), (0.5, 0.95)],
     [(0.5, 0.3), (0.65, 0.45), (0.5, 0.6), (0.35, 0.45)], True),
    ("clockwise", rect(0.1, 0.1, 0.5, 0.5)[::-1], rect(0.3, 0.3, 0.7, 0.7), True),
    ("sliver", rect(0.1, 0.1, 0.5, 0.5), rect(0.49, 0.2, 0.9, 0.4), True),
    ("L_square_touching", L_SHAPE, rect(0.4, 0.4, 0.8, 0.8), False),
    ("L_square_overlapping", L_SHAPE, rect(0.3, 0.3, 0.7, 0.7), True),
    ("L_square_in_notch", L_SHAPE, rect(0.5, 0.5, 0.8, 0.8), False),
    # 3B-6c-2b: neighbours that share a corner whose coordinates float cannot
    # hold exactly. The edges meeting there must read as touching, not crossing.
    # The first pair is shape_level step 20 (a shared diagonal).
    ("inexact_shared_diagonal",
     [(0.18811881, 0.18811881), (0.81188119, 0.17252475), (0.95, 0.9)],
     [(0.18811881, 0.18811881), (0.95, 0.9), (0.18811881, 0.81188119)], False),
    ("inexact_shared_corner",
     [(0.37, 0.41), (0.83, 0.17), (0.91, 0.62)],
     [(0.37, 0.41), (0.91, 0.62), (0.29, 0.93)], False),
])


def verify() -> None:
    """The oracle must agree with every hand answer, and be symmetric."""
    for c in CASES:
        assert overlap(c.a, c.b) == c.overlaps, f"oracle disagrees: {c.name}"
        assert overlap(c.b, c.a) == c.overlaps, f"oracle not symmetric: {c.name}"
        assert shares_area(c.a, c.b) == c.overlaps, f"shares_area: {c.name}"
        assert shares_area(c.b, c.a) == c.overlaps, f"shares_area flipped: {c.name}"

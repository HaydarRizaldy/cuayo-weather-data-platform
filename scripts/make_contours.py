"""Draw the decorative weather-map lines used as CSS masks on the dashboard.

Writes dashboard/static/map/{page,hero}.svg. The shapes are made up (seeded noise), not BMKG data.
Run by hand only when the artwork should change: uv run python scripts/make_contours.py
"""

import math
import random
from pathlib import Path

OUT = Path(__file__).parents[1] / "dashboard" / "static" / "map"
STEP = 20  # grid cell in px

rng = random.Random(7)
LATTICE = [[rng.random() for _ in range(64)] for _ in range(64)]


def noise(x, y):
    xi, yi = math.floor(x), math.floor(y)
    u, v = x - xi, y - yi
    u, v = u * u * (3 - 2 * u), v * v * (3 - 2 * v)

    def at(i, j):
        return LATTICE[(yi + j) % 64][(xi + i) % 64]

    top = at(0, 0) * (1 - u) + at(1, 0) * u
    return top * (1 - v) + (at(0, 1) * (1 - u) + at(1, 1) * u) * v


def page_field(x, y):
    return noise(x / 330 + 3, y / 330 + 8) + 0.35 * noise(x / 150, y / 150 + 20)


# Highs of the hero map; the colour spots in CuayoHero.svelte sit on the same centres.
HIGHS = [(640, 60, 190, 1.0), (440, 330, 150, 0.7), (900, 350, 170, 0.85)]


def hero_field(x, y):
    x, y = x + 90 * (noise(x / 170, y / 170) - 0.5), y + 90 * (noise(x / 170 + 9, y / 170) - 0.5)
    return sum(
        h * math.exp(-((x - cx) ** 2 + (y - cy) ** 2) / (2 * r * r)) for cx, cy, r, h in HIGHS
    )


def contour(grid, level):
    """Marching squares; returns polylines in px."""
    links, points = {}, {}

    def cross(a, b):
        va, vb = grid[a[1]][a[0]], grid[b[1]][b[0]]
        if (va > level) == (vb > level):
            return None
        t = (level - va) / (vb - va)
        points[(a, b)] = ((a[0] + t * (b[0] - a[0])) * STEP, (a[1] + t * (b[1] - a[1])) * STEP)
        return (a, b)

    for j in range(len(grid) - 1):
        for i in range(len(grid[0]) - 1):
            p, q, r, s = (i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)
            hits = [e for e in (cross(p, q), cross(q, r), cross(s, r), cross(p, s)) if e]
            for a, b in zip(hits[::2], hits[1::2], strict=True):
                links.setdefault(a, []).append(b)
                links.setdefault(b, []).append(a)

    lines = []
    # Open lines first (they start at an edge with one neighbour), then closed rings.
    for start in sorted(links, key=lambda e: len(links[e])):
        if not links[start]:
            continue
        line, here = [points[start]], start
        while links[here]:
            nxt = links[here].pop()
            links[nxt].remove(here)
            line.append(points[nxt])
            here = nxt
        lines.append(line)
    return lines


def path(line):
    """Smooth curve through the midpoints of the polyline."""
    d = f"M{line[0][0]:.0f} {line[0][1]:.0f}"
    for (x, y), (x2, y2) in zip(line[1:], line[2:], strict=False):
        d += f"Q{x:.0f} {y:.0f} {(x + x2) / 2:.0f} {(y + y2) / 2:.0f}"
    return d + f"L{line[-1][0]:.0f} {line[-1][1]:.0f}"


def draw(name, field, width, height, levels, stroke):
    grid = [
        [field(i * STEP, j * STEP) for i in range(width // STEP + 1)]
        for j in range(height // STEP + 1)
    ]
    d = "".join(path(ln) for lv in levels for ln in contour(grid, lv) if len(ln) > 5)
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}">'
        f'<path d="{d}" fill="none" stroke="#000" stroke-width="{stroke}"/></svg>\n'
    )
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{name}.svg").write_text(svg)
    print(name, len(svg), "bytes")


if __name__ == "__main__":
    draw("page", page_field, 1600, 1000, [0.2 + 0.07 * i for i in range(16)], 1.2)
    draw("hero", hero_field, 1000, 420, [0.08 + 0.075 * i for i in range(24)], 1.4)

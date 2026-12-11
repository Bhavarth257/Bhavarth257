"""The banner: three robots map a building whose walls spell BHAVARTH KOKANE.

    python scripts/banner.py

The robots drive fixed loops. At every time step each one casts lidar rays into the
grid, and every cell appears in the SVG at the moment a ray first reached it. Beside the
surname someone is waving for help; once they are fully seen, a green lock closes on them.
"""

import math

import numpy as np

from common import THEMES, keyframes, n, save

CELL = 6
W, H = 140, 56
LIDAR_RANGE = 17        # cells
RAYS = 420
WALL_DEPTH = 3          # a ray marks this many cells of the wall it hits
SPEED = 16              # cells per second while exploring
PATROL_SLOWDOWN = 3.2   # later laps are calmer
STEP = 0.12             # seconds between scans
ROBOT_RADIUS = 1.2

GLYPHS = {  # 11 x 17 cells, drawn as polygons or boxes (x0, y0, x1, y1)
    "B": [(0, 0, 3, 17), (3, 0, 9, 3), (3, 7, 9, 10), (3, 14, 9, 17), (8, 1, 11, 8), (8, 9, 11, 16)],
    "H": [(0, 0, 3, 17), (8, 0, 11, 17), (3, 7, 8, 10)],
    "A": [(0, 2, 3, 17), (8, 2, 11, 17), (2, 0, 9, 3), (3, 9, 8, 12)],
    "R": [(0, 0, 3, 17), (3, 0, 9, 3), (3, 7, 9, 10), (8, 1, 11, 9), (7, 10, 10, 12), (8, 12, 11, 17)],
    "T": [(0, 0, 11, 3), (4, 3, 7, 17)],
    "K": [(0, 0, 3, 17), (3, 7, 6, 10), (5, 5, 8, 8), (5, 9, 8, 12), (7, 3, 10, 6), (7, 11, 10, 14),
          (8, 0, 11, 4), (8, 13, 11, 17)],
    "O": [(0, 1, 3, 16), (8, 1, 11, 16), (1, 0, 10, 3), (1, 14, 10, 17)],
    "N": [(0, 0, 3, 17), (8, 0, 11, 17), (3, 3, 5, 8), (4, 6, 7, 11), (6, 9, 8, 14)],
    "E": [(0, 0, 3, 17), (3, 0, 11, 3), (3, 7, 10, 10), (3, 14, 11, 17)],
    "V": [(0, 0, 3, 9), (8, 0, 11, 9), (1, 8, 4, 13), (7, 8, 10, 13), (2, 12, 5, 15), (6, 12, 9, 15),
          (3, 14, 8, 17)],
}

PERSON = [(5, 0, 8, 4), (4, 5, 9, 11), (0, 0, 2, 6), (1, 5, 4, 7), (9, 5, 12, 7), (11, 6, 13, 11),
          (4, 11, 6, 17), (7, 11, 9, 17)]  # one arm up, one down
PERSON_AT = (109, 31)

LOOPS = {  # waypoints in cells; each robot drives its loop for ever, in its own lane
    "r1": [(40, 26.7), (8, 26.7), (8, 6), (70, 6), (70, 26.7)],
    "r2": [(10, 50), (100, 50), (100, 29.3), (25, 29.3), (25, 50)],
    "r3": [(125, 50), (125, 26.7), (132, 26.7), (132, 6), (85, 6), (85, 26.7), (106, 26.7), (106, 50)],
}


def build_world():
    wall = np.zeros((H, W), bool)
    wall[3:53, 3:137] = True
    wall[4:52, 4:136] = False
    letters = np.zeros_like(wall)
    for word, top in (("BHAVARTH", 8), ("KOKANE", 31)):
        for i, char in enumerate(word):
            left = 12 + 15 * i
            for x0, y0, x1, y1 in GLYPHS[char]:
                letters[top + y0:top + y1, left + x0:left + x1] = True
    person = np.zeros_like(wall)
    for x0, y0, x1, y1 in PERSON:
        person[PERSON_AT[1] + y0:PERSON_AT[1] + y1, PERSON_AT[0] + x0:PERSON_AT[0] + x1] = True
    return wall | letters | person, letters | person, person


def smooth_loop(points):
    """Round the corners, then space the points evenly along the loop."""
    p = np.array(points, float)
    rounded = []
    for i, corner in enumerate(p):
        for other, order in ((p[i - 1], 1), (p[(i + 1) % len(p)], -1)):
            gap = other - corner
            length = np.hypot(*gap)
            rounded.append((corner + gap / length * min(4, length / 2), order, i))
    dense = []
    for i, corner in enumerate(p):
        start, end = rounded[2 * i][0], rounded[2 * i + 1][0]
        for t in np.linspace(0, 1, 9):
            dense.append((1 - t) ** 2 * start + 2 * t * (1 - t) * corner + t ** 2 * end)
    dense = np.array(dense + dense[:1])
    along = np.r_[0, np.cumsum(np.hypot(*np.diff(dense, axis=0).T))]
    count = int(along[-1] / 1.5)
    even = np.linspace(0, along[-1], count + 1)
    return np.c_[np.interp(even, along, dense[:, 0]), np.interp(even, along, dense[:, 1])], along[-1]


def explore(wall, loops):
    """Time at which each cell is first seen; infinity if it never is."""
    seen = np.full(wall.shape, np.inf)
    longest = max(length for _, length in loops.values()) / SPEED
    angles = np.linspace(0, 2 * math.pi, RAYS, endpoint=False)
    for t in np.arange(0, longest, STEP):
        for path, length in loops.values():
            at = (t * SPEED / length) % 1 * (len(path) - 1)
            i = int(at)
            x, y = path[i] + (path[i + 1] - path[i]) * (at - i)
            for a in angles + t:
                dx, dy, inside = math.cos(a), math.sin(a), 0
                for r in np.arange(0, LIDAR_RANGE, 0.5):
                    cx, cy = int(x + dx * r), int(y + dy * r)
                    if not (0 <= cx < W and 0 <= cy < H):
                        break
                    if wall[cy, cx]:
                        inside += 0.5
                    elif inside:
                        break
                    if inside > WALL_DEPTH:
                        break
                    # the map fills outwards a little after the robot arrives
                    seen[cy, cx] = min(seen[cy, cx], t + r * 0.012)
    return seen


def cells_path(mask):
    """Merge each row's neighbouring cells into one rectangle."""
    d = []
    for y, row in enumerate(mask):
        edges = np.flatnonzero(np.diff(np.r_[0, row.astype(int), 0]))
        for x0, x1 in zip(edges[::2], edges[1::2]):
            d.append(f"M{x0 * CELL} {y * CELL}h{(x1 - x0) * CELL}v{CELL}h-{(x1 - x0) * CELL}z")
    return "".join(d)


def drive_frames(path):
    frames, heading = [], None
    for i in range(0, len(path), 2):
        i = min(i, len(path) - 1)
        step = path[(i + 1) % (len(path) - 1)] - path[i % (len(path) - 1)]
        angle = math.degrees(math.atan2(step[1], step[0]))
        if heading is not None:  # never spin the long way round
            angle = heading + (angle - heading + 180) % 360 - 180
        heading = angle
        frames.append((i / (len(path) - 1),
                       f"transform:translate({n(path[i][0] * CELL)}px,{n(path[i][1] * CELL)}px) rotate({n(angle)}deg)"))
    if frames[-1][0] < 1:
        x, y = path[-1] * CELL
        frames.append((1, f"transform:translate({n(x)}px,{n(y)}px) rotate({n(heading)}deg)"))
    return frames


def robot(name, colour, theme):
    wheels = "".join(f'<rect x="{x}" y="{y}" width="6" height="3" rx="1" fill="{theme["wall"]}"/>'
                     for x in (-7, 1) for y in (-8, 5))
    return (f'<g class="{name}"><circle r="46" fill="url(#g{name})"/>{wheels}'
            f'<rect x="-8" y="-5.5" width="16" height="11" rx="3" fill="{colour}"/>'
            f'<circle cx="3" r="2.6" fill="{theme["free"]}"/></g>')


def lock(time, theme, css):
    """Brackets that close on the person, and a ring that keeps pulsing."""
    css.append(f"@keyframes l{{from{{opacity:0;transform:scale(1.5)}}}}.l{{animation:l .45s ease-out {n(time)}s backwards}}"
               f"@keyframes q{{from{{opacity:.8;transform:scale(.5)}}to{{opacity:0;transform:scale(1.5)}}}}"
               f".q{{opacity:0;animation:q 2.4s ease-out {n(time)}s infinite}}")
    x, y = (PERSON_AT[0] + 6.5) * CELL, (PERSON_AT[1] + 8.5) * CELL
    w, h, arm = 46, 59, 14
    corners = "".join(f"M{sx * w} {sy * (h - arm)}V{sy * h}H{sx * (w - arm)}" for sx in (-1, 1) for sy in (-1, 1))
    return (f'<g transform="translate({n(x)} {n(y)})"><circle class="q" r="46" fill="none" stroke="{theme["r1"]}" stroke-width="2"/>'
            f'<path class="l" d="{corners}" fill="none" stroke="{theme["good"]}" stroke-width="4"/></g>')


def main():
    wall, letters, person = build_world()
    loops = {name: smooth_loop(points) for name, points in LOOPS.items()}
    for name, (path, length) in loops.items():
        ys, xs = np.nonzero(wall)
        gap = min(np.hypot(xs + 0.5 - x, ys + 0.5 - y).min() for x, y in path) - 0.5
        print(f"{name}: lap {length / SPEED:.1f} s, closest wall {gap:.1f} cells")
        assert gap > ROBOT_RADIUS, f"{name} drives through a wall"
    seen = explore(wall, loops)
    hidden = letters & np.isinf(seen)
    print(f"letters seen by lidar: {100 * (1 - hidden.sum() / letters.sum()):.1f} %, "
          f"last one at {seen[letters & ~hidden].max():.1f} s")
    ys, xs = np.nonzero(letters & ~hidden)
    for y, x in zip(*np.nonzero(hidden)):  # deep corners of a letter follow their neighbour
        near = np.hypot(ys - y, xs - x).argmin()
        seen[y, x] = seen[ys[near], xs[near]]
    # the floor a person shadows is clear once they have been seen from all sides
    left, top = PERSON_AT
    around = seen[top - 1:top + 18, left - 1:left + 14]
    around[np.isinf(around)] = seen[person].max()
    print(f"person found at {seen[person].max():.1f} s")

    for mode, theme in THEMES.items():
        css = [".c{animation:s .35s ease-out backwards}@keyframes s{from{opacity:0}}"]
        body = [f'<defs><clipPath id="k"><rect width="{W * CELL}" height="{H * CELL}" rx="8"/></clipPath>']
        for name in loops:
            body.append(f'<radialGradient id="g{name}"><stop offset="0" stop-color="{theme[name]}" stop-opacity=".42"/>'
                        f'<stop offset="1" stop-color="{theme[name]}" stop-opacity="0"/></radialGradient>')
        body.append(f'</defs><g clip-path="url(#k)"><rect width="{W * CELL}" height="{H * CELL}" fill="{theme["unknown"]}"/>')
        free, solid, found = [], [], []
        for k in range(int(seen[np.isfinite(seen)].max() / STEP) + 1):
            now = (seen >= k * STEP) & (seen < (k + 1) * STEP)
            for out, mask in ((free, now & ~wall), (solid, now & wall & ~person), (found, now & person)):
                if mask.any():
                    out.append(f'<path class="c" style="animation-delay:{n(k * STEP)}s" d="{cells_path(mask)}"/>')
        trails, robots = [], []
        for name, (path, length) in loops.items():
            lap = length / SPEED
            css.append(keyframes(f"d{name}", drive_frames(path)))
            x, y = path[0] * CELL
            css.append(f".{name}{{transform:translate({n(x)}px,{n(y)}px);animation:d{name} {n(lap)}s linear,"
                       f"d{name} {n(lap * PATROL_SLOWDOWN)}s linear {n(lap)}s infinite}}"
                       f".t{name}{{stroke-dasharray:1;animation:t {n(lap)}s linear backwards}}")
            d = "M" + "L".join(f"{n(x * CELL)} {n(y * CELL)}" for x, y in path)
            trails.append(f'<path class="t{name}" pathLength="1" d="{d}" stroke="{theme[name]}"/>')
            robots.append(robot(name, theme[name], theme))
        css.append("@keyframes t{from{stroke-dashoffset:1}to{stroke-dashoffset:0}}")
        body.append(f'<g shape-rendering="crispEdges" fill="{theme["free"]}">{"".join(free)}</g>')
        body.append(f'<g fill="none" stroke-width="1.5" opacity=".6">{"".join(trails)}</g>')
        body.append(f'<g shape-rendering="crispEdges" fill="{theme["wall"]}">{"".join(solid)}</g>'
                    f'<g shape-rendering="crispEdges" fill="{theme["r1"]}">{"".join(found)}</g>'
                    f'{lock(seen[person].max() + .3, theme, css)}{"".join(robots)}</g>')
        save("banner", mode, W * CELL, H * CELL,
             "Three robots explore a building and map its walls, which spell Bhavarth Kokane",
             "".join(css), "".join(body))


if __name__ == "__main__":
    main()

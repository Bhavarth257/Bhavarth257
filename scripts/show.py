"""The introduction as a drone light show.

    python scripts/show.py

The same drones spell two lines, draw three robots and land. Between two formations every
drone gets the target that keeps the swarm safe: routes are swapped until no pair would
fly towards each other. The whole swarm turns once around its middle on the way, which
does not change any distance, and the script measures how close two drones ever come.
"""

import math
import random

from common import BACK, RAMP, YELLOW, Scene, blend, ease, n, tone

BLUE, GREEN, PALE = RAMP[1:]
SKY = "#7fd4ff"
W, H = 840, 230
MIDDLE = (420, 98)
LENS = 1300                                  # larger is flatter
UNIT, GAP = 9.6, .64                         # pixels per letter unit, distance between drones in units
HOLDS, MOVES, GROUND = (5, 4.4, 4.6), (3, 3, 2.8, 3.4), .7
SAMPLES = 9                                  # route points per move

LETTERS = {  # width, then strokes as x, y, x, y, ... in a box 6 units high
    "A": (4, [0, 6, 2, 0, 4, 6], [.8, 4, 3.2, 4]), "B": (4, [0, 6, 0, 0, 2.7, 0, 3.8, .8, 3.8, 2.1, 2.7, 2.9, 0, 2.9], [2.7, 2.9, 4, 3.9, 4, 5, 2.8, 6, 0, 6]),
    "D": (4, [0, 0, 0, 6, 2.5, 6, 4, 4.6, 4, 1.4, 2.5, 0, 0, 0]), "H": (4, [0, 0, 0, 6], [4, 0, 4, 6], [0, 3, 4, 3]), "I": (0, [0, 0, 0, 6]),
    "L": (3.4, [0, 0, 0, 6, 3.4, 6]), "M": (4.8, [0, 6, 0, 0, 2.4, 3.4, 4.8, 0, 4.8, 6]),
    "O": (4.2, [1.2, 0, 3, 0, 4.2, 1.3, 4.2, 4.7, 3, 6, 1.2, 6, 0, 4.7, 0, 1.3, 1.2, 0]), "R": (4, [0, 6, 0, 0, 2.8, 0, 4, .9, 4, 2.3, 2.8, 3.2, 0, 3.2], [2, 3.2, 4, 6]),
    "S": (4, [4, 1, 3, 0, 1, 0, 0, 1, 0, 2, 1, 2.9, 3, 3.1, 4, 4, 4, 5, 3, 6, 1, 6, 0, 5]), "T": (4, [0, 0, 4, 0], [2, 0, 2, 6]),
    "U": (4, [0, 0, 0, 4.7, 1.2, 6, 2.8, 6, 4, 4.7, 4, 0]), "V": (4.2, [0, 0, 2.1, 6, 4.2, 0]), "'": (0, [0, 0, 0, 1.3]), ",": (.5, [.5, 5.7, 0, 7]), " ": (1.6,)}


def trace(stroke, gap):
    """Points at even distances along a line of corners."""
    corners = list(zip(stroke[::2], stroke[1::2]))
    along = [0]
    for a, b in zip(corners, corners[1:]):
        along.append(along[-1] + math.dist(a, b))
    count = max(1, round(along[-1] / gap))
    points, i = [], 0
    for k in range(count + 1):
        d = along[-1] * k / count
        while i < len(corners) - 2 and along[i + 1] < d:
            i += 1
        t = (d - along[i]) / (along[i + 1] - along[i])
        points.append(tuple(a + (b - a) * t for a, b in zip(corners[i], corners[i + 1])))
    return points


def spread(points, least):
    """Leave out points that would put two drones too close together."""
    kept = []
    for p in points:
        if all(math.dist(p, q) >= least for q in kept):
            kept.append(p)
    return kept


def words(text):
    total = sum(LETTERS[c][0] + 1.75 for c in text) - 1.75
    x, points = -total / 2, []
    for c in text:
        width, *strokes = LETTERS[c]
        for stroke in strokes:
            points += [((x + a) * UNIT, (b - 3) * UNIT) for a, b in trace(stroke, GAP)]
        x += width + 1.75
    return spread(points, GAP * UNIT * .72)


def circle(x, y, r):
    return [v for i in range(25) for v in (x + r * math.cos(i * math.tau / 24), y + r * math.sin(i * math.tau / 24))]


def robots():
    """A drone, a robotic arm with a cube, and a rover on folding legs."""
    drone = [[-48, -22, 48, 22], [-48, 22, 48, -22], *[circle(a * 52, b * 25, 21) for a in (-1, 1) for b in (-1, 1)], circle(0, 0, 9)]
    arm = [[-52, 46, -14, 46], [-33, 46, -33, 26], circle(-33, 17, 8), [-28, 10, 2, -36], circle(6, -41, 6), [12, -37, 42, -4], [30, 4, 54, 4], [30, 4, 30, 20], [54, 4, 54, 20],
           [35, 24, 49, 24, 49, 40, 35, 40, 35, 24]]
    rover = [[-50, -26, 50, -26, 50, -6, -50, -6, -50, -26], [-38, -6, -56, 12, -40, 30], [38, -6, 56, 12, 40, 30], circle(-38, 33, 14), circle(38, 33, 14), [22, -26, 22, -42, 44, -42, 44, -26], [-34, -26, -34, -50]]
    points = []
    for middle, shape in ((-262, drone), (0, arm), (262, rover)):
        points += [(x * 1.12 + middle, y * 1.12) for stroke in shape for x, y in trace(stroke, 6.6)]
    return spread(points, 5)


def fill_up(points, count, y, wide):
    """Drones that are left over draw a line underneath; just a few make a full stop."""
    rest = count - len(points)
    if rest <= 4:
        end = max(x for x, _ in points) + 13
        return points + [(end + 6.5 * (i % 2), 3 * UNIT - 6.5 * (i // 2)) for i in range(rest)]
    return points + [(wide * (2 * i / max(1, rest - 1) - 1), y) for i in range(rest)]


def safe(start, goals):
    """Hand out goals so that swapping any two would not shorten the squared distances.

    Then no pair ever flies towards each other: their distance cannot drop below about
    70 % of the smaller of the two distances at the start and at the end.
    """
    count = len(start)
    order = sorted(range(count), key=lambda i: goals[i][0])
    goal = [None] * count
    for i, k in zip(sorted(range(count), key=lambda i: start[i][0]), order):
        goal[i] = goals[k]
    changed = True
    while changed:
        changed = False
        for i in range(count):
            for j in range(i + 1, count):
                if sum((a - b) * (c - d) for a, b, c, d in zip(start[i], start[j], goal[i], goal[j])) < -1e-9:
                    goal[i], goal[j] = goal[j], goal[i]
                    changed = True
    return goal


def show():
    rng = random.Random(4)
    first, second, third = words("HI, I'M BHAVARTH"), words("I BUILD ROBOTS"), robots()
    count = max(map(len, (first, second, third)))
    stages = [fill_up(first, count, 5.6 * UNIT, 300), fill_up(second, count, 5.6 * UNIT, 260), fill_up(third, count, 72, 380)]
    across = 44
    pads = [((i % across - (across - 1) / 2) * 17, 104, (i // across) * 17 - 60) for i in range(count)]
    stages = [[(x, y, 0.0) for x, y in stage] for stage in stages] + [pads]
    flights = [stages[0]]
    for stage in stages[1:]:
        flights.append(safe(flights[-1], stage))
    # back to the first line: the loop has to close, so every drone returns to its own place by the safest order
    home = safe(flights[-1], stages[0])

    depth = [rng.uniform(-1, 1) for _ in range(count)]

    def between(a, b, t, calm=False):
        """All positions a share t of the way through a move.

        In the air every drone gets its own depth. Near the ground that depth follows the
        landing rows, so it can only add to the distance between two drones.
        """
        rows = [p[2] + q[2] for p, q in zip(a, b)]
        most = max(map(abs, rows))
        deep = [r / most for r in rows] if most else depth
        s = ease(t)
        bump = math.sin(math.pi * s) * (40 if calm else 170)
        angle = 0 if calm else math.tau * s
        c, d = math.cos(angle), math.sin(angle)
        spots = []
        for (x0, y0, z0), (x1, y1, z1), k in zip(a, b, deep):
            x, y, z = x0 + (x1 - x0) * s, y0 + (y1 - y0) * s, z0 + (z1 - z0) * s + k * bump
            spots.append((x * c + z * d, y, z * c - x * d))
        return spots

    def closest(spots):
        order = sorted(spots)
        best = 1e9
        for i, p in enumerate(order):
            for q in order[i + 1:]:
                if q[0] - p[0] > best:
                    break
                best = min(best, math.dist(p, q))
        return best

    moves = [(flights[0], flights[1], False), (flights[1], flights[2], False), (flights[2], flights[3], True), (flights[3], home, False)]
    nearest = min(closest(between(a, b, k / 30, calm)) for a, b, calm in moves for k in range(31))
    print(f"{count} drones, formations of {len(first)}, {len(second)} and {len(third)} points; two drones are never closer than {nearest:.1f} px")
    assert nearest > 2.5

    # the loop only closes if each drone ends where it began, so the last move hands over to a twin
    cycle = sum(HOLDS) + sum(MOVES) + GROUND
    twin = {p: i for i, p in enumerate(flights[0])}

    def screen(p):
        s = LENS / (LENS + p[2])
        return MIDDLE[0] + p[0] * s, MIDDLE[1] + p[1] * s

    def paint(p, stage):
        """Colour of a drone in a formation."""
        u = min(1, max(0, p[0] / 760 + .5))
        if stage == 0:
            return blend(SKY, GREEN, min(1, u * 1.5)) if u < .67 else blend(GREEN, PALE, (u - .67) * 2)
        if stage == 1:
            return blend(GREEN, YELLOW, min(1, u * 1.25))
        if stage == 2:
            return SKY if p[1] >= 71 else (GREEN if p[0] < -130 else YELLOW if p[0] < 130 else SKY)
        return BLUE

    s = Scene(W, H, *MIDDLE)
    tracks = [[] for _ in range(count)]

    def mark(t, spots, colours=None):
        for i, p in enumerate(spots):
            x, y = screen(p)
            tracks[i].append((t / cycle, f"translate:{x:.0f}px {y:.0f}px" + (f";fill:{colours[i]}" if colours else "")))

    t = 0
    for stage, (a, b, calm) in enumerate(moves):
        hold = HOLDS[stage] if stage < 3 else GROUND
        colours = [paint(p, stage) for p in a]
        # while they hold a formation, a slow wave runs through the swarm
        steps = 3 if stage < 3 else 1
        for k in range(steps + 1):
            wave = 0 if k in (0, steps) else 2.4
            mark(t + hold * k / steps, [(x, y + wave * math.sin(x * .02 + k * 2.2), z) for x, y, z in a], colours if k in (0, steps) else None)
        t += hold
        for k in range(1, SAMPLES):
            mark(t + MOVES[stage] * k / SAMPLES, between(a, b, k / SAMPLES, calm))
        t += MOVES[stage]
    mark(cycle, home, [paint(p, 0) for p in home])

    # night sky, horizon, ground and landing pads
    stars = "".join(f'<circle cx="{rng.uniform(0, W):.0f}" cy="{rng.uniform(0, 150) ** 1.0:.0f}" r="{rng.uniform(.4, 1.1):.1f}" opacity="{rng.uniform(.25, .8):.2f}"/>' for _ in range(90))
    s.defs["dusk"] = f'<linearGradient id="dusk" x2="0" y2="1"><stop stop-color="{BLUE}" stop-opacity="0"/><stop offset="1" stop-color="{GREEN}" stop-opacity=".2"/></linearGradient>'
    level = 182
    ground = "".join(f"M{420 + i * 34:.0f} {level}L{420 + i * 130:.0f} {H}" for i in range(-14, 15)) + "".join(f"M0 {level + v}H{W}" for v in (4, 10, 19, 31, 46))
    city, x = "", 0
    while x < W:
        wide, tall = rng.randint(12, 30), rng.randint(6, 26) + (14 if x < 150 or x > 690 else 0)
        city += f'<path d="M{x} {level}v-{tall}h{wide}v{tall}z" fill="{tone(.12)}"/>'
        for a in range(x + 3, x + wide - 3, 5):
            for b in range(4, tall - 2, 6):
                if rng.random() < .35:
                    city += f'<path d="M{a} {level - b}h1.8v-2.2h-1.8z" fill="{rng.choice((YELLOW, SKY, GREEN))}" opacity=".7"/>'
        x += wide + rng.randint(0, 4)
    s.add(f'<g fill="{SKY}">{stars}</g><path d="M0 70H{W}V{level}H0z" fill="url(#dusk)"/>{city}<path d="M0 {level}H{W}V{H}H0z" fill="{BACK}"/><path d="{ground}" stroke="{tone(.2)}" stroke-width=".9"/><path d="M0 {level}H{W}" stroke="{GREEN}" stroke-opacity=".45"/>')

    drones = ""
    for i, frames in enumerate(tracks):
        s.css.append(f"@keyframes d{i}{{" + "".join(f"{n(p * 100)}%{{{css}}}" for p, css in frames) + "}" + f"#d{i}{{{frames[0][1]};animation:d{i} {n(cycle)}s linear infinite}}")
        drones += f'<use href="#o" id="d{i}"/>'
    s.defs["o"] = '<g id="o"><circle r="5.6" opacity=".2"/><circle r="3.3" opacity=".35"/><circle r="2"/><circle r=".95" fill="#fff" opacity=".85"/></g>'
    s.add(drones)
    # `twin` proves that the loop closes on the same set of places
    assert all(p in twin for p in home)
    s.save("show", "A drone light show: the drones spell Hi, I'm Bhavarth, then I build robots, then draw a drone, a robotic arm and a rover")


if __name__ == "__main__":
    show()

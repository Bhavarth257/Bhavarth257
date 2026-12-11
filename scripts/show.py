"""The introduction as a 3D drone light show.

    python scripts/show.py

The same drones spell two lines, draw three robots and land. Every formation is three
drones deep, and the whole swarm keeps turning: slowly while it holds a picture, once
around between two pictures. Targets are handed out so that no two drones would fly
towards each other, and the script measures how close any two of them come.
"""

import math
import random

from common import BACK, RAMP, YELLOW, Scene, blend, ease, n, tone

BLUE, GREEN, PALE = RAMP[1:]
SKY = "#7fd4ff"
W, H = 840, 250
MIDDLE = (420, 108)
LENS = 880                                   # smaller gives a stronger perspective
UNIT, TALL, GAP = 9.9, 1.28, 8.7             # pixels per letter unit, height stretch, pixels between drones
LAYERS, DEEP = 3, 10                         # rows behind each other, and the distance between them
SWING, TILT = math.radians(25), .3           # how far a picture turns while it is held; view from slightly above
HOLDS, MOVES, GROUND = (5, 4.4, 4.6), (3, 3, 2.8, 3.4), .6
SAMPLES, STILLS = 16, 4                      # route points per move and per held picture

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
            points += trace([(x + v) * UNIT if i % 2 == 0 else (v - 3) * UNIT * TALL for i, v in enumerate(stroke)], GAP)
        x += width + 1.75
    return spread(points, GAP * .72)


def circle(x, y, r):
    return [v for i in range(25) for v in (x + r * math.cos(i * math.tau / 24), y + r * math.sin(i * math.tau / 24))]


def robots():
    """A drone, a robotic arm with a cube, and a rover on folding legs."""
    drone = [[-48, -22, 48, 22], [-48, 22, 48, -22], *[circle(a * 52, b * 25, 21) for a in (-1, 1) for b in (-1, 1)], circle(0, 0, 10)]
    arm = [[-52, 46, -14, 46], [-33, 46, -33, 26], circle(-33, 17, 8), [-28, 10, 2, -36], circle(6, -41, 6), [12, -37, 42, -4], [30, 4, 54, 4], [30, 4, 30, 20], [54, 4, 54, 20],
           [35, 24, 49, 24, 49, 40, 35, 40, 35, 24]]
    rover = [[-50, -26, 50, -26, 50, -6, -50, -6, -50, -26], [-38, -6, -56, 12, -40, 30], [38, -6, 56, 12, 40, 30], circle(-38, 33, 14), circle(38, 33, 14), [22, -26, 22, -42, 44, -42, 44, -26], [-34, -26, -34, -50]]
    points = []
    for middle, shape in ((-262, drone), (0, arm), (262, rover)):
        points += [(x * 1.12 + middle, y * 1.12) for stroke in shape for x, y in trace(stroke, 7.6)]
    return spread(points, 6)


def fill_up(points, count, y, wide):
    """Drones that are left over draw a line underneath; just a few make a full stop."""
    rest = count - len(points)
    if rest <= 4:
        end = max(x for x, _ in points) + 13
        return points + [(end + 6.5 * (i % 2), 3 * UNIT * TALL - 6.5 * (i // 2)) for i in range(rest)]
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
    stages = [fill_up(first, count, 76, 300), fill_up(second, count, 76, 260), fill_up(third, count, 74, 350)]
    across = 40
    pads = [((i % across - (across - 1) / 2) * 17, 104, (i // across) * 34 - 85) for i in range(count)]
    flights = [[(x, y, 0.0) for x, y in stages[0]]]
    for stage in [[(x, y, 0.0) for x, y in stage] for stage in stages[1:]] + [pads]:
        flights.append(safe(flights[-1], stage))
    # every drone looks the same, so the loop closes as long as every place is taken again
    flights.append(safe(flights[-1], flights[0]))
    depth = [rng.uniform(-1, 1) for _ in range(count)]

    def between(a, b, t):
        """Positions a share t of the way through a move, before the swarm is turned.

        In the air every drone gets its own depth. Near the ground that depth follows the
        landing rows, so it can only add to the distance between two drones.
        """
        s = ease(t)
        rows = [p[2] + q[2] for p, q in zip(a, b)]
        most = max(map(abs, rows))
        spread_out = [r / most for r in rows] if most else depth
        bump = math.sin(math.pi * s) * (60 if most else 170)
        return [tuple(u + (v - u) * s for u, v in zip(p, q))[:2] + (p[2] + (q[2] - p[2]) * s + k * bump,) for p, q, k in zip(a, b, spread_out)]

    def closest(spots):
        order = sorted((x, y, z + k * DEEP) for x, y, z in spots for k in range(LAYERS))
        best = 1e9
        for i, p in enumerate(order):
            for q in order[i + 1:]:
                if q[0] - p[0] > best:
                    break
                best = min(best, math.dist(p, q))
        return best

    nearest = min(closest(between(a, b, k / 24)) for a, b in zip(flights, flights[1:]) for k in range(25))
    print(f"{count * LAYERS} drones in {LAYERS} layers, pictures of {len(first)}, {len(second)} and {len(third)} points; two drones are never closer than {nearest:.1f} px")
    assert nearest > 4

    cycle = sum(HOLDS) + sum(MOVES) + GROUND
    calm = 2 * SWING / (sum(HOLDS) / 3)              # turning speed while a picture is held

    def project(p, angle):
        """Turn the swarm around its upright axis and look at it through the lens."""
        x, z = p[0] * math.cos(angle) + p[2] * math.sin(angle), p[2] * math.cos(angle) - p[0] * math.sin(angle)
        s = LENS / (LENS + z)
        return MIDDLE[0] + x * s, MIDDLE[1] + (p[1] - z * TILT * .25) * s

    def paint(p, stage):
        """Colour of a drone in a formation."""
        u = min(1, max(0, p[0] / 760 + .5))
        if stage == 0:
            return blend(SKY, GREEN, min(1, u * 1.5)) if u < .67 else blend(GREEN, PALE, (u - .67) * 2)
        if stage == 1:
            return blend(GREEN, YELLOW, min(1, u * 1.25))
        if stage == 2:
            return SKY if p[1] >= 73 else (GREEN if p[0] < -130 else YELLOW if p[0] < 130 else SKY)
        return BLUE

    tracks, layers = [[] for _ in range(count)], []

    def mark(t, spots, angle, colours=None):
        for i, p in enumerate(spots):
            x, y = project(p, angle)
            tracks[i].append((t / cycle, f"translate:{x:.1f}px {y:.1f}px" + (f";color:{colours[i]}" if colours else "")))
        layers.append((t / cycle, math.sin(angle), math.cos(angle)))

    t = 0
    for stage in range(4):
        a, b = flights[stage], flights[stage + 1]
        hold, colours = HOLDS[stage] if stage < 3 else GROUND, [paint(p, stage) for p in a]
        start, stop = (-SWING, SWING) if stage < 3 else (0, 0)
        for k in range(STILLS + 1 if stage < 3 else 2):
            share = k / (STILLS if stage < 3 else 1)
            mark(t + hold * share, a, start + (stop - start) * share, colours if share in (0, 1) else None)
        t += hold
        # between two pictures the swarm turns on without a jerk: same speed at both ends
        goal = {0: math.tau - SWING, 1: math.tau - SWING, 2: math.tau, 3: math.tau - SWING}[stage]
        speed_in, speed_out = (calm if stage < 3 else 0) * MOVES[stage], (calm if stage != 2 else 0) * MOVES[stage]
        for k in range(1, SAMPLES):
            u = k / SAMPLES
            angle = (2 * u ** 3 - 3 * u * u + 1) * stop + (u ** 3 - 2 * u * u + u) * speed_in + (3 * u * u - 2 * u ** 3) * goal + (u ** 3 - u * u) * speed_out
            mark(t + MOVES[stage] * u, between(a, b, u), angle)
        t += MOVES[stage]
    mark(cycle, flights[4], -SWING, [paint(p, 0) for p in flights[4]])

    s = Scene(W, H, *MIDDLE)
    # night sky, horizon, ground and city: a handful of shapes, because everything is redrawn for every frame
    level = 200
    s.defs["dusk"] = f'<linearGradient id="dusk" x2="0" y2="1"><stop stop-color="{BLUE}" stop-opacity="0"/><stop offset="1" stop-color="{GREEN}" stop-opacity=".2"/></linearGradient>'
    stars = ["".join(f"M{rng.uniform(0, W):.0f} {rng.uniform(0, 165):.0f}h0" for _ in range(amount)) for amount in (55, 30)]
    ground = "".join(f"M{420 + i * 34:.0f} {level}L{420 + i * 130:.0f} {H}" for i in range(-14, 15)) + "".join(f"M0 {level + v}H{W}" for v in (4, 10, 19, 31, 46))
    city, lights, x = "", {YELLOW: "", SKY: "", GREEN: ""}, 0
    while x < W:
        wide, tall = rng.randint(12, 30), rng.randint(6, 26) + (14 if x < 150 or x > 690 else 0)
        city += f"M{x} {level}v-{tall}h{wide}v{tall}z"
        for a in range(x + 3, x + wide - 3, 5):
            for b in range(4, tall - 2, 6):
                if rng.random() < .35:
                    lights[rng.choice(list(lights))] += f"M{a} {level - b}h1.8v-2.2h-1.8z"
        x += wide + rng.randint(0, 4)
    s.add(f'<g stroke="{SKY}" stroke-linecap="round"><path d="{stars[0]}" stroke-width="1.1" opacity=".5"/><path d="{stars[1]}" stroke-width="1.8" opacity=".75"/></g><path d="M0 80H{W}V{level}H0z" fill="url(#dusk)"/><path d="{city}" fill="{tone(.12)}"/>',
          *(f'<path d="{d}" fill="{c}" opacity=".7"/>' for c, d in lights.items()),
          f'<path d="M0 {level}H{W}V{H}H0z" fill="{BACK}"/><path d="{ground}" stroke="{tone(.2)}" stroke-width=".9"/><path d="M0 {level}H{W}" stroke="{GREEN}" stroke-opacity=".45"/>')
    for i, frames in enumerate(tracks):
        s.css.append(f"@keyframes d{i}{{" + "".join(f"{n(p * 100)}%{{{css}}}" for p, css in frames) + "}" + f".d{i}{{{frames[0][1]};animation:d{i} {n(cycle)}s linear infinite}}")
    # the layers only differ by a small shift, so one moving group per layer is enough
    s.css.append("circle{fill:currentColor;stroke:currentColor}")
    for k in range(LAYERS - 1, -1, -1):
        back = k * DEEP
        if k:
            s.animate(f"k{k}", [(p, f"transform:translate({back * side:.1f}px,{-back * ahead * TILT:.1f}px)") for p, side, ahead in layers], cycle)
        look = 'stroke-width="5.4" stroke-opacity=".22"' if not k else f'stroke-width="0" fill-opacity="{.62 - .2 * (k - 1):.2f}"'
        s.add(f'<g class="k{k}" {look}>' + "".join(f'<circle class="d{i}" r="{2.3 if not k else 2}"/>' for i in range(count)) + "</g>")
    s.save("show", "A 3D drone light show: the drones spell Hi, I'm Bhavarth, then I build robots, then draw a drone, a robotic arm and a rover")


if __name__ == "__main__":
    show()

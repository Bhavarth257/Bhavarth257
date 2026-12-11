"""Search-and-rescue drone: a small simulation of one mission.

    python scripts/drone.py

The drone knows the buildings and a drifting GPS position of one person. It plans the
fastest route in 3D with A*, spots a crane that is not on the map and replans around it.
Several people look alike, so it compares how each of them moves with how the GPS moves,
locks on to the match, follows, circles when they stop, then flies home and lands.
"""

import heapq
import math
import random

from common import YELLOW, BACK, RAMP, Scene, limb, line, move, n, tone

BLUE, GREEN, WHITE = RAMP[1:]
RED = "#ff4d6a"                       # an obstacle that was not on the map
W, H = 420, 210
WIDE, DEEP, TOP = 420, 170, 84        # size of the city and the flight ceiling
BLOCK_X, BLOCK_Y = [14 + i * 70 for i in range(6)], [6, 66, 126]
BLOCK_W, BLOCK_D = 46, 38
HEIGHTS = [[26, 50, 20, 44, 30, 40], [44, 66, 70, 34, 0, 26], [0, 30, 58, 22, 36, 14]]  # 0 is an open square
PAD = (37, 145)
CRANE = (9, 9, 64)                    # width, depth, height
STEP, CELL, LEVEL = .05, 5, 8
MARGIN, OVER = 9, 8                   # distance kept from walls and above roofs
FAST, PUSH = 78, 95                   # top speed and acceleration, units per second
CAMERA = 46                           # how far the depth camera sees
STANDOFF, WATCH = 27, 44              # follow distance and height
CIRCLE_TIME, HOLD = 4.6, 1.2

WALKS = [  # (start delay, speed, corners); the first one is the person who called for help
    (0, 12.5, [(206, 115), (270, 115), (272, 92), (311, 88)]),
    (0, 12.5, [(318, 121), (204, 121), (204, 60)]),
    (2, 9, [(345, 118), (345, 56), (300, 54)]),
    (0, 10, [(252, 160), (272, 120), (340, 115), (402, 116)]),
    (1, 8, [(336, 96), (322, 74), (300, 78), (296, 100)]),
]


def buildings():
    return [(x, y, BLOCK_W, BLOCK_D, HEIGHTS[r][c]) for r, y in enumerate(BLOCK_Y) for c, x in enumerate(BLOCK_X) if HEIGHTS[r][c]]


def inside(p, box, side=0, above=0):
    x, y, w, d, h = box
    return x - side < p[0] < x + w + side and y - side < p[1] < y + d + side and p[2] < h + above


def free(p, boxes):
    return not any(inside(p, b, MARGIN, OVER) for b in boxes)


def plan(start, goal, boxes):
    """Fastest way through a 3D grid, shortened to straight clear legs."""
    def cell(p):
        return round(p[0] / CELL), round(p[1] / CELL), max(1, round(p[2] / LEVEL))

    def point(c):
        return c[0] * CELL, c[1] * CELL, c[2] * LEVEL

    first, last = cell(start), cell(goal)
    queue, came, cost, ok = [(0, first)], {first: None}, {first: 0}, {first: True, last: True}
    steps = [(a, b, c) for a in (-1, 0, 1) for b in (-1, 0, 1) for c in (-1, 0, 1) if a or b or c]
    while queue:
        _, here = heapq.heappop(queue)
        if here == last:
            break
        for a, b, c in steps:
            there = here[0] + a, here[1] + b, here[2] + c
            if not (0 <= there[0] <= WIDE / CELL and 0 <= there[1] <= DEEP / CELL and 1 <= there[2] <= TOP / LEVEL):
                continue
            if there not in ok:
                ok[there] = free(point(there), boxes)
            if not ok[there]:
                continue
            total = cost[here] + math.hypot(a * CELL, b * CELL, c * LEVEL * (2.2 if c > 0 else 1.2))  # climbing is slow
            if total < cost.get(there, 1e9):
                cost[there], came[there] = total, here
                heapq.heappush(queue, (total + math.dist(point(there), point(last)), there))
    path, here = [], last
    while here:
        path.append(point(here))
        here = came[here]
    path = [start] + path[::-1][1:-1] + [goal]

    def clear(a, b):
        count = int(math.dist(a, b) / 2) + 1
        return all(free([u + (v - u) * i / count for u, v in zip(a, b)], boxes) for i in range(1, count))

    short, i = [path[0]], 0
    while i < len(path) - 1:
        j = next(k for k in range(len(path) - 1, i, -1) if k == i + 1 or clear(path[i], path[k]))
        short.append(path[j])
        i = j
    return short


def walker(delay, speed, corners):
    """Position of someone walking along these corners at time t."""
    legs = [math.dist(a, b) for a, b in zip(corners, corners[1:])]

    def where(t):
        left = max(0, t - delay) * speed
        for (a, b), length in zip(zip(corners, corners[1:]), legs):
            if left <= length:
                return tuple(u + (v - u) * left / length for u, v in zip(a, b))
            left -= length
        return corners[-1]
    return where, delay + sum(legs) / speed


def steer(p, v, aim, top):
    """Accelerate towards a point without exceeding the limits."""
    gap = [a - b for a, b in zip(aim, p)]
    far = math.hypot(*gap) or 1
    want = [g / far * min(top, far * 3.2) for g in gap]
    change = [a - b for a, b in zip(want, v)]
    size = math.hypot(*change)
    limit = min(1, PUSH * STEP / size) if size else 0
    v = [a + c * limit for a, c in zip(v, change)]
    return [a + b * STEP for a, b in zip(p, v)], v


def mission():
    rng = random.Random(12)
    known = buildings()
    people = [walker(*w) for w in WALKS]
    target, stops = people[0]
    # GPS of the person: a slowly drifting error plus noise, twice a second
    drift, gps = [11.0, -9.0], []
    for i in range(140):
        x, y = target(i * .5)
        drift = [d + rng.gauss(0, .35) for d in drift]
        gps.append((x + drift[0] + rng.gauss(0, .5), y + drift[1] + rng.gauss(0, .5)))

    def fix(t):
        return gps[int(max(0, t) / .5)]

    p, v, t = [*PAD, 2.0], [0, 0, 0], 0
    log, events, routes = [], {}, []

    def route_to(goal, boxes):
        path = plan(tuple(p), goal, boxes)
        routes.append([t, None, path])
        return path[1:]

    way = route_to((*fix(0), WATCH), known)
    # put the crane on the planned route, a bit before half way: nobody told the drone about it
    path = routes[0][2]
    total = sum(math.dist(a, b) for a, b in zip(path, path[1:]))
    left = total * .5
    for a, b in zip(path, path[1:]):
        if left <= math.dist(a, b):
            spot = [u + (w - u) * left / math.dist(a, b) for u, w in zip(a, b)]
            break
        left -= math.dist(a, b)
    crane = (spot[0] - CRANE[0] / 2, spot[1] - CRANE[1] / 2, *CRANE)
    world = known + [crane]
    phase, watched, angle, turned = "wait", 0, 0, 0
    while True:
        here = fix(t)
        if phase == "wait":
            phase = "go" if t > 1 else phase
        elif phase == "go":
            while len(way) > 1 and math.dist(p, way[0]) < 11:
                way.pop(0)
            ahead = [a - b for a, b in zip(way[0], p)]
            speed = math.hypot(*v) or 1
            along = sum(a * b for a, b in zip(ahead, v)) / (math.hypot(*ahead) or 1) / speed
            p, v = steer(p, v, way[0] if len(way) > 1 else (*here, WATCH), FAST * (.35 + .65 * max(0, along) ** 2))
            middle = crane[0] + CRANE[0] / 2, crane[1] + CRANE[1] / 2
            if "crane" not in events and math.dist(p[:2], middle) < CAMERA:
                events["crane"], known = t, world
                routes[-1][1] = t
                way = route_to((*here, WATCH), known)
            if math.dist(p[:2], here) < 50:
                phase, events["arrive"] = "search", t
                routes[-1][1] = t
        elif phase == "search":
            p, v = steer(p, v, (here[0] - 20, here[1] + 12, WATCH + 6), FAST * .5)
            watched += STEP
            # compare everyone's movement over the last seconds with the movement of the GPS
            span = 4
            moved = [a - b for a, b in zip(here, fix(t - span))]
            scores = sorted((math.dist(moved, [a - b for a, b in zip(who(t), who(t - span))]), i) for i, (who, _) in enumerate(people))
            if watched > 1.5 and scores[1][0] - scores[0][0] > 12:
                events["lock"], events["who"], phase = t, scores[0][1], "follow"
                closest = min(range(len(people)), key=lambda i: math.dist(people[i][0](t), here))
                events["nearest"] = closest
        elif phase == "follow":
            x, y = target(t)
            back = math.atan2(p[1] - y, p[0] - x)
            p, v = steer(p, v, (x + STANDOFF * math.cos(back), y + STANDOFF * math.sin(back), WATCH), FAST * .6)
            if t > stops + .3:
                phase, events["stop"], angle = "circle", t, back
        elif phase == "circle":
            turned += STEP
            angle += math.tau * 1.25 * STEP / CIRCLE_TIME
            x, y = target(t)
            p, v = steer(p, v, (x + (STANDOFF + 4) * math.cos(angle + .3), y + (STANDOFF + 4) * math.sin(angle + .3), WATCH), FAST)
            if turned > CIRCLE_TIME:
                phase, events["leave"] = "home", t
                way = route_to((*PAD, 34), known)
        elif phase == "home":
            while len(way) > 1 and math.dist(p, way[0]) < 11:
                way.pop(0)
            ahead = [a - b for a, b in zip(way[0], p)]
            along = sum(a * b for a, b in zip(ahead, v)) / (math.hypot(*ahead) or 1) / (math.hypot(*v) or 1)
            p, v = steer(p, v, way[0], FAST * (.35 + .65 * max(0, along) ** 2))
            if len(way) == 1 and math.dist(p, way[0]) < 3:
                phase, events["land"] = "land", t
                routes[-1][1] = t
        else:
            p, v = steer(p, v, (*PAD, 2), FAST * .35)
            if p[2] < 2.4:
                return log, events, routes, people, fix, crane, t
        log.append((tuple(p), tuple(v), phase))
        t += STEP
        assert t < 60, f"stuck in phase {phase}"


def drone():
    log, events, routes, people, fix, crane, end = mission()
    boxes = buildings()
    world = boxes + [crane]
    cycle = end + HOLD
    gap = min(max(x - p[0], p[0] - x - w, y - p[1], p[1] - y - d, p[2] - h) for p, _, _ in log for x, y, w, d, h in world)
    assert events["who"] == 0, "locked on to the wrong person"
    print(f"mission takes {end:.1f} s: crane seen at {events['crane']:.1f}, locked at {events['lock']:.1f} on person {events['who']} "
          f"(nearest to the GPS was person {events['nearest']}), home at {end:.1f}; closest to a building {gap:.1f} units")

    s = Scene(W, H, 212, 119, .88, turn=.3, tilt=.8)

    def at(x, y, z=0):
        return s.p(x - WIDE / 2, y - DEEP / 2, z)

    def hidden(x, y, z):
        """Is a building between this point and the viewer?"""
        for k in range(2, 60):
            q = x + s.sin * s.up * k * 2, y + s.cos * s.up * k * 2, z + s.flat * k * 2
            if any(inside(q, b) for b in boxes):
                return True
        return False

    def share(t):
        return min(t / cycle, 1)

    def window(name, start, stop, on="opacity:1", off="opacity:0", soft=.012):
        """Visible only between two moments."""
        a, b = share(start), share(stop)
        frames = [(0, off), (a, off), (a + soft, on), (b, on), (min(b + soft, .999), off), (1, off)]
        s.animate(name, frames, cycle, 2)

    fade = cycle - .6
    s.css.append("@keyframes q{from{transform:scale(.2);opacity:1}to{transform:scale(1);opacity:0}}.q{animation:q 2s ease-out infinite}"
                 "@keyframes o{to{transform:rotate(360deg)}}.o{animation:o .4s linear infinite}@keyframes k{50%{opacity:.15}}.k{animation:k 3s ease-in-out infinite}"
                 "@keyframes d{to{stroke-dashoffset:-14}}.d{animation:d .9s linear infinite}")
    s.add(s.grid(-360, 360, -230, 230, 24, .11), s.box(-WIDE / 2, -DEEP / 2, -5, WIDE, DEEP, 5, .1))
    # street markings
    lanes = "".join(line([at(x - 12, 2), at(x - 12, DEEP - 2)]) for x in BLOCK_X[1:]) + "".join(line([at(2, y - 11), at(WIDE - 2, y - 11)]) for y in BLOCK_Y[1:])
    s.add(f'<path d="{lanes}" stroke="{tone(.3)}" stroke-width=".9" stroke-dasharray="4 5"/>')
    for c, r in ((4, 1), (0, 2)):
        x, y = BLOCK_X[c], BLOCK_Y[r]
        s.add(f'<path d="{line([at(x, y), at(x + BLOCK_W, y), at(x + BLOCK_W, y + BLOCK_D), at(x, y + BLOCK_D)], True)}" fill="{tone(.17)}" stroke="{tone(.34)}" stroke-width=".8"/>')
    s.add(f'<g transform="{s.ground(PAD[0] - WIDE / 2, PAD[1] - DEEP / 2)}" fill="none" stroke="{GREEN}" stroke-width="2"><circle r="14"/><path d="M-5-7V7M5-7V7M-5 0H5"/></g>')

    # buildings, with the crane among them in the right order
    rng, window_css = random.Random(6), ""
    for x, y, w, d, h in sorted(world, key=lambda b: s.depth(b[0] + b[2] / 2, b[1] + b[3] / 2)):
        if (x, y, w, d, h) == crane:
            window("z", events["crane"], fade)
            mast = s.box(x - WIDE / 2, y - DEEP / 2, 0, w, d, h, colour=RED)
            jib = s.box(x - WIDE / 2 - 8, y - DEEP / 2 + 3, h - 8, 34, 3, 3, colour=RED)
            a, b = at(x + w / 2, y + d / 2, h / 2)
            s.add(f'<g class="z"><ellipse cx="{n(a)}" cy="{n(b)}" rx="30" ry="42" fill="{s.halo(RED, .4)}"/><g fill-opacity=".75">{mast}</g>{jib}</g>')
            continue
        lit = ""
        for front in (False, True):
            for u in range(1, 5):
                for z in range(6, h - 3, 8):
                    if rng.random() < .45:
                        px, py = at(x + w * u / 5, y + d, z) if front else at(x + w, y + d * u / 5, z)
                        blink = f' class="k" style="animation-delay:-{rng.random() * 3:.1f}s"' if rng.random() < .1 else ""
                        lit += f'<rect x="{px - .9:.1f}" y="{py - 2.6:.1f}" width="1.8" height="2.6" fill="{tone(rng.choice((.5, .65, .85)))}"{blink}/>'
        s.add(s.box(x - WIDE / 2, y - DEEP / 2, 0, w, d, h, .22), lit)

    # routes: each plan is shown until the next one replaces it
    for i, (start, stop, path) in enumerate(routes):
        window(f"r{i}", start, stop)
        dense = [[u + (w - u) * k / 8 for u, w in zip(a, b)] for a, b in zip(path, path[1:]) for k in range(8)] + [path[-1]]
        s.add(f'<g class="r{i}"><path class="d" d="{line([at(*q) for q in dense])}" fill="none" stroke="{WHITE}" stroke-width="1.3" stroke-dasharray="4 3" opacity=".75"/></g>')

    samples = 200
    moments = [i / samples * end for i in range(samples + 1)]
    states = [log[min(len(log) - 1, round(t / STEP))] for t in moments]

    # people: everyone looks the same until the drone has compared their movement with the GPS
    lock = events["lock"]
    figure = '<circle cy="-13" r="2.6"/><path d="M-2.5-9.6h5v5.6h-.5V0H.2v-4.2h-.4V0H-2v-4h-.5z"/>'
    for i, (who, _) in reversed(list(enumerate(people))):  # the target last, so in front
        frames = []
        for t in moments[::2]:
            x, y = who(t)
            frames.append((share(t), move(at(x, y), f";opacity:{.35 if hidden(x, y, 6) else 1}")))
        s.animate(f"w{i}", frames + [(1, frames[-1][1])], cycle, samples // 3)
        window(f"c{i}", events["arrive"], lock, soft=.006)
        body = f'<g fill="{tone(.82)}">{figure}</g><g class="c{i}" transform="translate(0 -7)"><path d="M-8-5v-4h4M8-5v-4h-4M-8 5v4h4M8 5v4h-4" fill="none" stroke="{WHITE}" stroke-width="1.2"/></g>'
        if i == 0:
            window("v", lock, fade)
            s.animate("b", [(0, "transform:scale(2.4)"), (share(lock), "transform:scale(2.4);animation-timing-function:ease-out"), (share(lock) + .02, "transform:none"), (1, "transform:none")], cycle, 2)
            plane = " ".join(s.ground(0, 0).split()[:4]) + " 0 0)"
            body += (f'<g class="v"><circle cy="-6" r="22" fill="{s.halo(YELLOW, .65)}"/><g transform="{plane}"><circle class="q" r="34" fill="none" stroke="{YELLOW}" stroke-width="2"/></g>'
                     f'<g fill="{YELLOW}">{figure}</g><g transform="translate(0 -7)"><g class="b">{s.brackets(11, 11.5, 2)}</g></g></g>')
        s.add(f'<g class="w{i}">{body}</g>')

    # the GPS position, until the camera takes over
    marks = [(share(t), move(at(*fix(t)))) for t in moments[::5]]
    s.animate("g", marks + [(1, marks[-1][1])], cycle, 20)
    window("h", .0, lock)
    plane = " ".join(s.ground(0, 0).split()[:4]) + " 0 0)"
    s.add(f'<g class="g"><g class="h"><g transform="{plane}"><circle r="26" fill="{YELLOW}" fill-opacity=".12" stroke="{YELLOW}" stroke-width="1.2" stroke-dasharray="4 4"/>'
          f'<circle class="q" r="26" fill="none" stroke="{YELLOW}" stroke-width="2"/></g><path d="M0-4L4 0 0 4-4 0z" fill="{YELLOW}"/></g></g>')

    # the drone: shadow on whatever is below, camera view, trail and body
    flight, shadow, look, beam, yaw = [], [], [], [], 0
    for t, (p, v, phase) in zip(moments, states):
        below = max([b[4] for b in world if inside((p[0], p[1], 0), b)] or [0])
        lean = (v[0] * s.cos - v[1] * s.sin) * .16
        flight.append((share(t), move(at(*p)) + f" rotate({n(lean)}deg);opacity:{.4 if hidden(*p) else 1}"))
        shadow.append((share(t), move(at(p[0], p[1], below))))
        if math.hypot(v[0], v[1]) > 8:
            want = math.degrees(math.atan2(v[1], v[0]))
            yaw += ((want - yaw + 180) % 360 - 180) * .5
        look.append((share(t), f"transform:rotate({n(yaw)}deg)"))
        x, y = people[0][0](t)
        beam.append((share(t), limb(at(*p), at(x, y, 5), 100)))
    for name, frames in (("f", flight), ("s", shadow), ("y", look), ("e", beam)):
        s.animate(name, frames + [(1, frames[-1][1])], cycle, samples // 2)
    window("j", lock, events["leave"])
    window("i", 1.1, events["arrive"])
    points = [at(*p) for p, _, _ in states]
    total = sum(math.dist(a, b) for a, b in zip(points, points[1:]))
    tail, gone = .11, 0
    dash = [(0, f"stroke-dashoffset:{tail}")]
    for i in range(1, samples + 1):
        gone += math.dist(points[i - 1], points[i])
        if i % 2 == 0:
            dash.append((share(moments[i]), f"stroke-dashoffset:{tail - gone / total:.4f}"))
    s.css.append(f".t{{stroke-dasharray:{tail} 2}}")
    s.animate("t", dash + [(1, f"stroke-dashoffset:{-1 - tail}")], cycle, samples // 4)
    s.defs["cone"] = (f'<linearGradient id="cone"><stop stop-color="{YELLOW}" stop-opacity=".55"/><stop offset="1" stop-color="{YELLOW}" stop-opacity=".1"/></linearGradient>')
    s.defs["fan"] = f'<radialGradient id="fan" gradientUnits="userSpaceOnUse" r="{CAMERA}"><stop stop-color="{GREEN}" stop-opacity=".55"/><stop offset="1" stop-color="{GREEN}" stop-opacity="0"/></radialGradient>'
    fan = f"M0 0L{n(CAMERA * math.cos(.5))} {n(-CAMERA * math.sin(.5))}A{CAMERA} {CAMERA} 0 0 1 {n(CAMERA * math.cos(.5))} {n(CAMERA * math.sin(.5))}z"
    rotors = "".join(f'<g transform="translate({a} {b})"><circle r="8" fill="{GREEN}" fill-opacity=".3" stroke="{WHITE}"/><path class="o" d="M-7.5 0H7.5" stroke="{WHITE}" stroke-width="1.8"/></g>'
                     for a in (-10.5, 10.5) for b in (-10.5, 10.5))
    s.add(f'<g class="s"><ellipse rx="12" ry="8" fill="{BACK}" opacity=".45"/><ellipse rx="9" ry="6" fill="{s.halo(GREEN, .8)}"/></g>',
          f'<g class="j"><path class="e" d="M0 0L100-13V13z" fill="url(#cone)"/></g>',
          s.glow_line(line(points), GREEN, 1.9, 'class="t" pathLength="1"'),
          f'<g class="f"><g class="i"><g transform="{plane}"><path class="y" d="{fan}" fill="url(#fan)"/></g></g><g transform="scale(.82)"><circle r="24" fill="{s.halo(GREEN, .4)}"/>'
          f'<g transform="{plane}"><g class="y"><path d="M-10.5-10.5L10.5 10.5M10.5-10.5L-10.5 10.5" stroke="{WHITE}" stroke-width="3"/>{rotors}</g></g>'
          f'<ellipse cy="1.5" rx="5" ry="3.8" fill="{BLUE}"/><ellipse cy="-.8" rx="5" ry="3.8" fill="{WHITE}"/></g></g>')
    s.save("drone", "A drone plans a route over a city, avoids an unexpected crane, finds the right person among look-alikes, follows them and flies home")


if __name__ == "__main__":
    drone()

"""Robotic arms: two 6-joint arms pass cubes to each other in mid-air and build a tower.

    python scripts/arm.py

Each arm has a turning base, shoulder, elbow and a three-axis wrist. For every moment the
script works out the six joint angles that put the gripper at the wanted position and
orientation, runs them forwards again to check, and measures how close the arms come.
"""

import math
import re

from common import AMBER, BACK, RAMP, Scene, limb, line, move, n, tone

BLUE, CYAN, WHITE = RAMP[1:]
W, H = 420, 210
SHOULDER, UPPER, FORE, TOOL = 26, 66, 60, 25   # joint height, link lengths, wrist centre to fingertips
CUBE, OPEN = 17, 6                             # cube size, extra gap of an open gripper on each side
STEP = .05
BASES = {"a": (-96, -14), "b": (96, -14)}
SOURCES = [(-52, 41, 25), (-74, 66, -20), (-105, 46, 40), (-33, 70, 8)]  # x, y and how far each cube is turned
TOWER = (62, 46)
MEET = (0, 14, 64)                             # where the cubes change hands
PERIOD, START, HOLD = 4.6, .7, 1.6

DOWN, RIGHT, LEFT = (0, 0, -1), (1, 0, 0), (-1, 0, 0)


# --- small vector helpers -----------------------------------------------------------------

def add(a, b, k=1):
    return tuple(x + k * y for x, y in zip(a, b))


def dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def cross(a, b):
    return a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]


def unit(a):
    size = math.hypot(*a)
    return tuple(x / size for x in a)


def frame(approach, grip):
    """Orientation as three axes: grip direction, the one across it, and the approach direction."""
    z = unit(approach)
    x = unit(add(grip, z, -dot(grip, z)))
    return x, cross(z, x), z


def turn(axis, angle, v):
    """Rotate v around an axis."""
    c, s = math.cos(angle), math.sin(angle)
    return add(add(tuple(c * x for x in v), cross(axis, v), s), axis, dot(axis, v) * (1 - c))


def between(f, g, t):
    """The orientation a share t of the way from f to g, along the shortest turn."""
    columns = [[sum(f[k][i] * g[k][j] for k in range(3)) for j in range(3)] for i in range(3)]  # f[k][i] g[k][j]: g * f^T, transposed
    trace = columns[0][0] + columns[1][1] + columns[2][2]
    angle = math.acos(max(-1, min(1, (trace - 1) / 2)))
    if angle < 1e-6:
        return f
    if angle > math.pi - 1e-4:
        raise ValueError("two orientations are exactly opposite")
    axis = unit((columns[1][2] - columns[2][1], columns[2][0] - columns[0][2], columns[0][1] - columns[1][0]))
    return tuple(turn(axis, angle * t, v) for v in f)


# --- the arm itself -----------------------------------------------------------------------

def joints_for(base, tip, pose):
    """The six joint angles that bring the fingertips to `tip` with this orientation."""
    wrist = add(tip, pose[2], -TOOL)
    x, y, z = wrist[0] - base[0], wrist[1] - base[1], wrist[2] - SHOULDER
    q1, out = math.atan2(y, x), math.hypot(x, y)
    far = math.hypot(out, z)
    if not abs(UPPER - FORE) < far < UPPER + FORE:
        raise ValueError(f"out of reach: {far:.0f}")
    q2 = math.atan2(z, out) + math.acos((UPPER ** 2 + far ** 2 - FORE ** 2) / (2 * UPPER * far))  # elbow up
    q3 = math.acos((UPPER ** 2 + FORE ** 2 - far ** 2) / (2 * UPPER * FORE)) - math.pi
    side = (-math.sin(q1), math.cos(q1), 0)
    along = (math.cos(q1) * math.cos(q2 + q3), math.sin(q1) * math.cos(q2 + q3), math.sin(q2 + q3))
    over = cross(along, side)
    # the wrist: roll about the forearm, bend, roll about the tool
    a, b, c = dot(pose[2], side), dot(pose[2], over), dot(pose[2], along)
    q5 = math.acos(max(-1, min(1, c)))
    q4 = math.atan2(b, a) if q5 > 1e-6 else 0
    bend = turn(along, q4, side)                     # direction the tool leans towards
    hinge = cross(along, bend)
    lean = turn(hinge, q5, bend)
    q6 = math.atan2(dot(cross(lean, pose[0]), pose[2]), dot(lean, pose[0]))
    return q1, q2, q3, q4, q5, q6


def positions(base, q):
    """Run the joint angles forwards: elbow, wrist, fingertips and orientation."""
    q1, q2, q3, q4, q5, q6 = q
    side = (-math.sin(q1), math.cos(q1), 0)

    def reach(angle):
        return math.cos(q1) * math.cos(angle), math.sin(q1) * math.cos(angle), math.sin(angle)
    elbow = add((*base, SHOULDER), reach(q2), UPPER)
    along = reach(q2 + q3)
    wrist = add(elbow, along, FORE)
    bend = turn(along, q4, side)
    hinge = cross(along, bend)
    tool = turn(hinge, q5, along)
    grip = turn(tool, q6, turn(hinge, q5, bend))
    return elbow, wrist, add(wrist, tool, TOOL), (grip, cross(tool, grip), tool)


# --- the job ------------------------------------------------------------------------------

def timetable():
    """Waypoints for both arms: time, position, orientation, gap (0 shut, 1 open), stop here?"""
    a = [(0, (-40, 24, 66), frame(DOWN, (0, 1, 0)), 1, True)]
    b = [(0, (48, 22, 72), frame(DOWN, (0, 1, 0)), 1, True)]
    give, take = frame(RIGHT, (0, 1, 0)), frame(LEFT, (0, 0, 1))  # the two grippers hold different sides
    down = frame(DOWN, (0, 1, 0))
    holds, flashes = [], []
    for k, (x, y, angle) in enumerate(SOURCES):
        t = START + k * PERIOD
        pick = frame(DOWN, (-math.sin(math.radians(angle)), math.cos(math.radians(angle)), 0))
        top = CUBE * (k + .5)
        a += [(t, (x, y, 42), pick, 1, False), (t + .65, (x, y, CUBE / 2), pick, 1, True), (t + .9, (x, y, CUBE / 2), pick, 0, True),
              (t + 1.45, (x, y, 46), pick, 0, False), (t + 2.6, MEET, give, 0, True), (t + 3.2, MEET, give, 0, True),
              (t + 3.4, MEET, give, 1, True), (t + 3.85, add(MEET, (-26, 0, 2)), give, 1, False)]
        b += [(t + 2.15, add(MEET, (34, 0, 4)), take, 1, False), (t + 2.85, MEET, take, 1, True), (t + 3.15, MEET, take, 0, True),
              (t + 3.4, MEET, take, 0, True), (t + 3.95, add(MEET, (30, 12, 14)), between(take, down, .45), 0, False),
              (t + 4.75, (*TOWER, top + 14), down, 0, False), (t + 5.3, (*TOWER, top), down, 0, True), (t + 5.5, (*TOWER, top), down, 1, True),
              (t + 5.95, (*TOWER, top + 18), down, 1, False)]
        holds.append((t + .9, t + 3.2, t + 5.4))  # when arm a takes the cube, when b does, when it is set down
        flashes.append(t + 3.15)
    end = START + len(SOURCES) * PERIOD + 2.3
    a.append((end, a[0][1], a[0][2], 1, True))
    b.append((end, b[0][1], b[0][2], 1, True))
    return a, b, holds, flashes, end


def follow(points):
    """Smooth motion through the waypoints; it only stops where it has to."""
    speeds = []
    for i, (t, p, _, _, stop) in enumerate(points):
        if stop:
            speeds.append((0, 0, 0))
        else:
            (t0, p0, *_), (t1, p1, *_) = points[i - 1], points[i + 1]
            speeds.append(tuple(.8 * (x - y) / (t1 - t0) for x, y in zip(p1, p0)))

    def at(t):
        i = max(0, min(len(points) - 2, next((k for k in range(len(points)) if points[k][0] > t), len(points) - 1) - 1))
        (t0, p0, f0, g0, _), (t1, p1, f1, g1, _) = points[i], points[i + 1]
        length = t1 - t0
        s = max(0, min(1, (t - t0) / length))
        h = (1 + 2 * s) * (1 - s) ** 2, s * (1 - s) ** 2 * length, s * s * (3 - 2 * s), s * s * (s - 1) * length
        place = tuple(h[0] * x + h[1] * u + h[2] * y + h[3] * v for x, u, y, v in zip(p0, speeds[i], p1, speeds[i + 1]))
        ease = s * s * (3 - 2 * s)
        return place, between(f0, f1, ease), g0 + (g1 - g0) * ease
    return at


def simulate():
    a, b, holds, flashes, end = timetable()
    paths = {"a": follow(a), "b": follow(b)}
    count = round(end / STEP)
    arms, cubes, error, reach = {"a": [], "b": []}, [[] for _ in SOURCES], 0, []
    for i in range(count + 1):
        for key in "ab":
            tip, pose, gap = paths[key](i * STEP)
            q = joints_for(BASES[key], tip, pose)
            elbow, wrist, got, axes = positions(BASES[key], q)
            error = max(error, math.dist(got, tip), *(math.dist(u, v) for u, v in zip(axes, pose)))
            arms[key].append((elbow, wrist, tip, pose, gap, q))
    for k, ((x, y, angle), (taken, passed, placed)) in enumerate(zip(SOURCES, holds)):
        r = math.radians(angle)
        here, axes, held = (x, y, CUBE / 2), ((math.cos(r), math.sin(r), 0), (-math.sin(r), math.cos(r), 0), (0, 0, 1)), None
        for i in range(count + 1):
            t = i * STEP
            holder = "a" if taken <= t < passed else "b" if passed <= t < placed else None
            if holder:
                _, _, tip, pose, _, _ = arms[holder][i]
                if held is None or held[0] != holder:  # remember how the cube sits in this gripper
                    held = holder, [[dot(v, p) for p in pose] for v in axes]
                here = tip
                axes = tuple(tuple(sum(c * p[j] for c, p in zip(row, pose)) for j in range(3)) for row in held[1])
            cubes[k].append((here, axes))
    # distance between the two arms, leaving out the grippers that have to meet
    closest = 1e9
    for i in range(count + 1):
        parts = []
        for key in "ab":
            elbow, wrist, *_ = arms[key][i]
            root = (*BASES[key], SHOULDER)
            parts.append([add(p, add(r, p, -1), s / 8) for p, r in ((root, elbow), (elbow, wrist)) for s in range(9)])
        closest = min(closest, min(math.dist(p, r) for p in parts[0] for r in parts[1]))
    return arms, cubes, holds, flashes, end, error, closest


# --- drawing ------------------------------------------------------------------------------

def thin(frames):
    """Drop keyframes that the browser would draw the same way anyway."""
    number = re.compile(r"(-?\d*\.?\d+)(px|deg)?")
    slack = {"px": .22, "deg": .35, "": .004}
    parsed = [(t, number.sub("#", css), [(float(v), slack[u]) for v, u in number.findall(css)]) for t, css in frames]
    keep, i = [0], 0
    while i < len(frames) - 1:
        j = i + 1
        while j + 1 < len(frames):
            (t0, shape0, v0), (t1, shape1, v1) = parsed[i], parsed[j + 1]
            same = shape0 == shape1 and all(
                parsed[k][1] == shape0 and all(abs(x0 + (x1 - x0) * (parsed[k][0] - t0) / (t1 - t0) - x) <= s
                                               for (x0, s), (x1, _), (x, _) in zip(v0, v1, parsed[k][2])) for k in range(i + 1, j + 1))
            if not same:
                break
            j += 1
        keep.append(j)
        i = j
    return [frames[k] for k in keep]


def arm():
    arms, cubes, holds, flashes, end, error, closest = simulate()
    cycle = end + HOLD
    print(f"job takes {end:.1f} s, joint angles reproduce the gripper pose to {error:.1e}, arms stay {closest:.0f} units apart")
    assert error < 1e-6 and closest > 24

    s = Scene(W, H, 210, 136, 1.2, turn=.2, tilt=.64)
    view = s.sin * s.up, s.cos * s.up, s.flat      # direction towards the viewer
    light = unit((-.35, .55, 1))
    fade = cycle - .55

    def share(t):
        return min(t / cycle, 1)

    def flat(v):
        """A direction on screen."""
        return tuple(a - b for a, b in zip(s.p(*v), s.p(0, 0)))

    def play(name, frames, still=0):
        frames = thin(frames)
        s.animate(name, frames + ([(1, frames[-1][1])] if frames[-1][0] < 1 else []), cycle, min(still, len(frames) - 1))

    times = [i * STEP for i in range(len(arms["a"]))]
    s.css.append("@keyframes k{50%{opacity:.35}}.k{animation:k 2.4s ease-in-out infinite}")
    # table, work areas, overhead camera
    s.add(s.grid(-300, 300, -180, 180, 20, .12), s.box(-146, -52, -14, 292, 142, 14, .17), s.grid(-146, 146, -52, 90, 14.6, .23))
    area = [s.p(x, y) for x, y in ((-122, 28), (-20, 28), (-20, 84), (-122, 84))]
    eye = s.p(-70, 20, 128)
    s.defs["eye"] = (f'<linearGradient id="eye" x2="0" y2="1"><stop stop-color="{CYAN}" stop-opacity=".3"/><stop offset="1" stop-color="{CYAN}" stop-opacity=".04"/></linearGradient>')
    s.add(f'<path d="{line(area, True)}" fill="{CYAN}" fill-opacity=".07" stroke="{CYAN}" stroke-opacity=".5" stroke-dasharray="5 4"/>')
    s.add(f'<g transform="{s.ground(*TOWER)}"><circle class="k" r="32" fill="{s.halo(AMBER, .55)}"/><rect x="-12" y="-12" width="24" height="24" rx="2" fill="{AMBER}" fill-opacity=".15" stroke="{AMBER}" stroke-width="1.8"/></g>')

    # shadows on the table
    for k, path in enumerate(cubes):
        play(f"s{k}", [(share(t), move(s.p(p[0], p[1])) + f";opacity:{max(.12, .6 - p[2] / 130):.2f}") for t, (p, _) in zip(times, path)])
    s.add("".join(f'<g class="q{k}"><ellipse class="s{k}" rx="14" ry="9" fill="{BACK}"/></g>' for k in range(len(cubes))))
    for key in "ab":
        play(f"h{key}", [(share(t), move(s.p(m[2][0], m[2][1]))) for t, m in zip(times, arms[key])])
        s.add(f'<ellipse class="h{key}" rx="19" ry="11" fill="{BACK}" opacity=".35"/>')

    # arm bases stand behind everything that moves
    for x, y in BASES.values():
        s.add(s.box(x - 20, y - 20, 0, 40, 40, 6, .34))
        for z in range(6, SHOULDER, 2):
            s.add(f'<circle transform="{s.ground(x, y, z)}" r="{14 if z < 20 else 12}" fill="{tone(.18 + z / 70)}"/>')
    s.add(f'<path d="{line([eye] + area[1:] , True)}" fill="url(#eye)"/><path d="M{n(eye[0])} {n(eye[1])}V-5" stroke="{tone(.45)}" stroke-width="2.6"/>', s.box(-82, 12, 126, 24, 16, 10, .58))

    # grippers: a finger is in front of the cube or behind it, depending on where it points
    fingers = {"back": "", "front": ""}
    links = ""
    s.defs["tube"] = (f'<linearGradient id="tube" x2="0" y2="1"><stop stop-color="{tone(.88)}"/><stop offset=".45" stop-color="{tone(.56)}"/><stop offset="1" stop-color="{tone(.28)}"/></linearGradient>')
    for key in "ab":
        root = s.p(*BASES[key], SHOULDER)
        rows = {name: [] for name in ("u", "f", "t", "e", "w", "p", "x0", "x1", "y0", "y1", "z0", "z1")}
        for t, (elbow, wrist, tip, pose, gap, _) in zip(times, arms[key]):
            at, grip, approach = share(t), pose[0], pose[2]
            palm = add(tip, approach, -13)
            wide = CUBE / 2 + 1.6 + OPEN * gap
            rows["u"].append((at, limb(root, s.p(*elbow), 70)))
            rows["f"].append((at, limb(s.p(*elbow), s.p(*wrist), 70)))
            rows["t"].append((at, limb(s.p(*wrist), s.p(*palm), 20)))
            rows["e"].append((at, move(s.p(*elbow))))
            rows["w"].append((at, move(s.p(*wrist))))
            rows["p"].append((at, limb(s.p(*add(palm, grip, -wide - 2)), s.p(*add(palm, grip, wide + 2)), 30)))
            for i, sign in enumerate((-1, 1)):
                start, stop = add(palm, grip, sign * wide), add(add(tip, approach, 6), grip, sign * wide)
                rows[f"x{i}"].append((at, limb(s.p(*start), s.p(*stop), 20)))
                front = dot(grip, view) * sign > 0
                rows[f"y{i}"].append((at, f"opacity:{int(front)}"))
                rows[f"z{i}"].append((at, f"opacity:{int(not front)}"))
        for name, frames in rows.items():
            play(name + key, frames)
        for i in (0, 1):
            shape = f'<rect class="x{i}{key}" y="-2.4" width="20" height="4.8" rx="1" fill="{{}}" stroke="{BACK}" stroke-width=".6"/>'
            fingers["front"] += f'<g class="y{i}{key}">{shape.format(WHITE)}</g>'
            fingers["back"] += f'<g class="z{i}{key}">{shape.format(tone(.6))}</g>'

        def joint(r):
            return f'<circle r="{r}" fill="{tone(.4)}" stroke="{tone(.82)}" stroke-width="1.3"/><circle r="{n(r * .42)}" fill="{WHITE}"/>'

        links += (f'<g class="t{key}"><rect y="-4.5" width="20" height="9" fill="{tone(.6)}"/></g><g class="p{key}"><rect y="-3" width="30" height="6" rx="2" fill="{tone(.8)}"/></g>'
                  f'<g class="u{key}"><rect y="-8" width="70" height="16" fill="url(#tube)"/></g><g transform="translate({n(root[0])} {n(root[1])})">{joint(11)}</g>'
                  f'<g class="f{key}"><rect y="-6.2" width="70" height="12.4" fill="url(#tube)"/></g><g class="e{key}">{joint(9.5)}</g><g class="w{key}">{joint(7)}</g>')

    # cubes: every face is a flat square placed with its own matrix
    solids = ""
    for k, path in enumerate(cubes):
        body = ""
        for axis in range(3):
            for sign in (-1, 1):
                name = f"{axis}{'n' if sign < 0 else 'p'}{k}"
                place, shade = [], []
                for t, (centre, axes) in zip(times, path):
                    normal = tuple(sign * c for c in axes[axis])
                    u, v = axes[(axis + 1) % 3], axes[(axis + 2) % 3]
                    x, y = s.p(*add(centre, normal, CUBE / 2))
                    (a, b), (c, d) = flat(u), flat(v)
                    seen = int(dot(normal, view) > 0)
                    place.append((share(t), f"opacity:{seen};transform:translate({x:.2f}px,{y:.2f}px) matrix({a:.3f},{b:.3f},{c:.3f},{d:.3f},0,0)"))
                    shade.append((share(t), f"opacity:{.42 + .58 * max(0, dot(normal, light)):.2f}"))
                play("m" + name, place)
                play("n" + name, shade)
                half = CUBE / 2
                mark = f'<path d="M-4.5-4.5h3v3h-3zM1.5-4.5h3v3h-3zM-4.5 1.5h3v3h-3z" fill="{BACK}" opacity=".5"/>'
                body += (f'<g class="m{name}"><rect x="{-half}" y="{-half}" width="{CUBE}" height="{CUBE}" fill="#5a3a08"/><g class="n{name}"><rect x="{-half}" y="{-half}" width="{CUBE}" height="{CUBE}" fill="{AMBER}"/></g>'
                         f'<rect x="{-half}" y="{-half}" width="{CUBE}" height="{CUBE}" fill="none" stroke="#ffe0a0" stroke-width=".7"/>{mark}</g>')
        late = .5 + k * .12
        s.animate(f"q{k}", [(0, "opacity:0"), (share(.1 + k * .1), "opacity:0"), (share(late), "opacity:1"), (share(fade), "opacity:1"), (1, "opacity:0")], cycle, 2)
        solids += f'<g class="q{k}">{body}</g>'
    s.add(fingers["back"], solids, fingers["front"], links)

    # what the camera has picked next, and a flash when a cube changes hands
    for k, ((x, y, _), (taken, _, _)) in enumerate(zip(SOURCES, holds)):
        start = taken - 1.5
        s.animate(f"c{k}", [(0, "opacity:0;transform:scale(1.9)"), (share(max(.05, start)), "opacity:0;transform:scale(1.9)"), (share(max(.1, start) + .3), "opacity:1;transform:none"),
                            (share(taken), "opacity:1;transform:none"), (share(taken + .2), "opacity:0;transform:none"), (1, "opacity:0;transform:none")], cycle, 0)
        a, b = s.p(x, y, CUBE / 2)
        s.add(f'<g transform="translate({n(a)} {n(b)})"><g class="c{k}">{s.brackets(17, 17, 1.8).replace(AMBER, WHITE)}</g></g>')
    x, y = s.p(*MEET)
    ring = [(0, "opacity:0;transform:scale(.3)")]
    for t in flashes:
        ring += [(share(t) - .001, "opacity:0;transform:scale(.3)"), (share(t), "opacity:1;transform:scale(.3)"), (share(t + .7), "opacity:0;transform:scale(1)")]
    s.animate("g", ring + [(1, "opacity:0;transform:scale(.3)")], cycle, 0)
    s.add(f'<g transform="translate({n(x)} {n(y)})"><g class="g"><circle r="34" fill="{s.halo(AMBER, .7)}"/><circle r="32" fill="none" stroke="{AMBER}" stroke-width="2"/></g></g>')
    s.save("arm", "Two six-joint robotic arms work together: one picks up cubes and hands them over in mid-air, the other stacks them into a tower")


if __name__ == "__main__":
    arm()

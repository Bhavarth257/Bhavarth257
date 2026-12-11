"""GNSS Sentinel: a rover drives one lap while the script decides how far to trust its GPS.

    python scripts/gnss.py

Hills and buildings block satellites by line of sight, reflections push the fixes away
from walls, and two faults are injected: a sudden jump and a slow drift. The trust monitor
and the position filter follow the GNSSSentinel repository; the world is smaller.
All lengths are metres and all times are seconds.
"""

import math
import random
from collections import deque

from common import YELLOW, BACK, RAMP, Scene, blend, limb, line, move, n, thin, tone

BLUE, GREEN, WHITE = RAMP[1:]
RED = "#ff4d6a"
W, H = 420, 210
LAP_SHOWN = 25                                   # seconds on screen for one lap
WARM_UP = .25                                    # share of a lap driven before the scene starts
SPEED, DT, FIX = 2.2, .02, .2
WAYPOINTS = [(-46, 20), (-28, 24), (-8, 20), (12, 20), (30, 20), (46, 16), (55, 2), (45, -12), (27, -15), (8, -14), (-8, -8), (-24, -13), (-42, -18), (-56, -8), (-57, 8)]
HILLS = [(-30, -23, 8, 12), (27, -27, 16, 9), (8, -28, 13, 8), (44, -25, 9, 9), (18, -4, 7.5, 5.5), (33, -4, 6, 5), (-72, -10, 12, 9), (-66, 22, 7, 8), (70, 14, 8, 9), (-14, 6, 4, 8), (-44, 2, 3, 7), (72, -22, 10, 10), (-60, -34, 9, 10)]
TOWN = [(4, 6.5, 8, 7, 13), (14.5, 5.5, 9, 8, 18), (26, 6.5, 8, 7, 12), (36, 4.5, 7, 7, 15), (6, 26, 7, 6, 6), (16, 26.5, 8, 6, 8), (27, 26, 7, 6, 5.5), (37, 25, 6, 6, 7)]
SKY = [(20, 62), (55, 34), (95, 48), (130, 25), (170, 40), (205, 66), (240, 30), (275, 52), (315, 28), (345, 44)]  # azimuth, elevation
JUMP, DRIFT = (.055, 11, (5.5, -5.0)), (.70, 34, (.17, .15))  # start (share of the lap), duration, size (m, or m/s)


# --- the world ----------------------------------------------------------------------------

def height(x, y):
    return sum(h * math.exp(-((x - a) ** 2 + (y - b) ** 2) / (2 * r * r)) for a, b, h, r in HILLS)


def building(x, y):
    return next((h for a, b, w, d, h in TOWN if a < x < a + w and b < y < b + d), 0)


def trail():
    """A smooth closed curve through the waypoints, one point every half metre."""
    points, count = [], len(WAYPOINTS)
    for i in range(count):
        p = [WAYPOINTS[(i + k) % count] for k in (-1, 0, 1, 2)]
        for j in range(60):
            t = j / 60
            points.append(tuple(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3) for a, b, c, d in zip(*p)))
    along = [0]
    for a, b in zip(points, points[1:] + points[:1]):
        along.append(along[-1] + math.dist(a, b))
    points.append(points[0])
    even, i, steps = [], 0, round(along[-1] / .5)
    for k in range(steps):
        d = k / steps * along[-1]
        while along[i + 1] < d:
            i += 1
        t = (d - along[i]) / (along[i + 1] - along[i])
        even.append(tuple(a + (b - a) * t for a, b in zip(points[i], points[i + 1])))
    return even, along[-1]


def blocked(x, y, azimuth, elevation):
    """Does terrain or a building stand between the antenna and this satellite?"""
    z0 = height(x, y) + 1.2
    dx, dy, climb = math.sin(azimuth), math.cos(azimuth), math.tan(elevation)
    r = 1.5
    while r < 45:
        a, b = x + dx * r, y + dy * r
        if height(a, b) + building(a, b) > z0 + climb * r:
            return True
        r += 1
    return False


def hdop(directions):
    """Horizontal dilution of precision from the satellite geometry."""
    if len(directions) < 4:
        return 9
    rows = [[math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e), 1] for a, e in directions]
    m = [[sum(r[i] * r[j] for r in rows) for j in range(4)] + [float(i == j) for j in range(4)] for i in range(4)]
    for i in range(4):
        best = max(range(i, 4), key=lambda k: abs(m[k][i]))
        m[i], m[best] = m[best], m[i]
        if abs(m[i][i]) < 1e-9:
            return 9
        m[i] = [v / m[i][i] for v in m[i]]
        for k in range(4):
            if k != i:
                m[k] = [a - m[k][i] * b for a, b in zip(m[k], m[i])]
    return min(9, math.sqrt(m[0][4] + m[1][5]))


# --- the trust monitor and the filter -----------------------------------------------------

def clamp(v, low=0.0, high=1.0):
    return max(low, min(high, v))


def drive():
    rng = random.Random(7)
    path, length = trail()
    lap = length / SPEED
    start = -WARM_UP * lap

    def place(t):
        d = (t * SPEED / length % 1) * len(path)
        i = int(d)
        a, b = path[i % len(path)], path[(i + 1) % len(path)]
        return a[0] + (b[0] - a[0]) * (d - i), a[1] + (b[1] - a[1]) * (d - i)

    def course(t):
        a, b = place(t - .4), place(t + .4)
        return math.atan2(b[1] - a[1], b[0] - a[0])

    t = start
    x, y = place(t)
    heading, spread, bias, scale = course(t), .5, 0.0, 1.0
    odo = [0.0, 0.0]                              # position from wheels and gyro alone, for the displacement check
    slow = [0.0, 0.0]
    trust, smooth, evidence, agree = .9, 0.0, 0.0, 0.0
    mean, mean_speed = [0.0, 0.0], 0.0
    history, log, next_fix, last = deque(maxlen=11), [], t, course(t)
    while t < lap:
        # wheels and gyro, 50 times a second
        now = course(t + DT)
        turn = (now - last + math.pi) % math.tau - math.pi
        last = now
        speed = SPEED * 1.015 + rng.gauss(0, .03)
        heading += turn + (math.radians(.06) - bias) * DT + rng.gauss(0, .01) * math.sqrt(DT) * .15
        step = speed / scale * DT
        x, y = x + step * math.cos(heading), y + step * math.sin(heading)
        odo = [odo[0] + step * math.cos(heading), odo[1] + step * math.sin(heading)]
        spread += .012 * DT
        t += DT
        if t < next_fix:
            continue
        next_fix += FIX
        # the receiver: satellites, geometry, noise, reflections and faults
        tx, ty = place(t)
        sky = [(math.radians(a + t * .02), math.radians(e)) for a, e in SKY]
        seen = [not blocked(tx, ty, a, e) for a, e in sky]
        good = [s for s, ok in zip(sky, seen) if ok]
        dop = hdop(good)
        strength = sum(31 + 16 * math.sin(e) for _, e in good) / max(1, len(good))
        slow = [v * (1 - FIX / 15) + rng.gauss(0, .3 * dop * math.sqrt(2 * FIX / 15)) for v in slow]
        push = [0.0, 0.0]
        for (a, e), ok in zip(sky, seen):
            if not ok:
                push = [push[0] - math.sin(a) * .62, push[1] - math.cos(a) * .62]
        size = math.hypot(*push)
        if size > 2.8:
            push = [v * 2.8 / size for v in push]
        fault, extra, pull = None, [0.0, 0.0], [0.0, 0.0]
        for name, (at, long, amount) in (("jump", JUMP), ("drift", DRIFT)):
            since = t - at * lap
            if 0 <= since < long:
                fault = name
                extra = list(amount) if name == "jump" else [v * since for v in amount]
                pull = [0.0, 0.0] if name == "jump" else list(amount)
        fix = [p + a + b + c + rng.gauss(0, .16 * dop) for p, a, b, c in zip((tx, ty), slow, push, extra)]
        angle = course(t)
        rate = [SPEED * math.cos(angle) + pull[0] + rng.gauss(0, .06 * dop), SPEED * math.sin(angle) + pull[1] + rng.gauss(0, .06 * dop)]
        # 1. residuals: does GPS agree with how the rover is moving?
        wheel = [speed / scale * math.cos(heading), speed / scale * math.sin(heading)]
        noise = .35 * dop
        history.append((fix, list(odo)))
        (old, was) = history[0]
        moved = math.hypot(*((f - o) - (p - q) for f, o, p, q in zip(fix, old, odo, was))) / (noise * 1.5)
        velocity = math.hypot(*(a - b for a, b in zip(rate, wheel))) / (.13 * dop)
        ahead = math.dist(fix, (x, y)) / math.sqrt(spread + noise ** 2 * 2)
        # 2. fast term, slow term and receiver quality
        smooth = .6 * smooth + .4 * max(moved, velocity, ahead)
        fast = clamp((smooth - 3) / 3)
        mean = [.96 * m + .04 * (a - b) for m, a, b in zip(mean, rate, wheel)]
        mean_speed = .96 * mean_speed + .04 * (math.hypot(*rate) - speed / scale)
        if t - start > 15:
            z = max(math.hypot(*mean) / .034, abs(mean_speed) / .03)
            evidence = clamp(evidence + z - 1.9, 0, 24)
        creeping = clamp(evidence / 12)
        quality = (clamp((len(good) - 4) / 5) * clamp((4 - dop) / 3) * clamp((strength - 24) / 16)) ** (1 / 3)
        # 3. and 4. target trust; fall fast, recover slowly
        target = (1 - max(fast, creeping)) * (.35 + .65 * quality)
        agree = agree + FIX if fast < .05 and creeping < .05 else 0
        if target < trust:
            trust += .7 * (target - trust)
        elif agree > 2.5:
            trust += .05 * (target - trust)
        # 5. the filter leans on GPS as far as it is trusted
        used = len(good) >= 4 and trust >= .2 and fast <= .5
        if used:
            gain = spread / (spread + noise ** 2 / max(trust, .05))
            x, y = x + gain * (fix[0] - x), y + gain * (fix[1] - y)
            spread *= 1 - gain
            if trust > .6:
                off = (math.atan2(rate[1], rate[0]) - heading + math.pi) % math.tau - math.pi
                heading += .03 * off
                bias -= .0004 * off
                scale += .002 * (speed / max(.5, math.hypot(*rate)) - scale)
        if t >= 0:
            log.append(dict(t=t, true=(tx, ty), angle=angle, fix=tuple(fix), est=(x, y), trust=trust, seen=seen, used=used, fault=fault))
    return log, lap, path


def gnss():
    log, lap, path = drive()

    def rmse(key):
        return math.sqrt(sum(math.dist(r[key], r["true"]) ** 2 for r in log) / len(log))
    raw, ours = rmse("fix"), rmse("est")
    worst = [max(math.dist(r[key], r["true"]) for r in log) for key in ("fix", "est")]
    print(f"one lap of {lap:.0f} s: error {ours:.2f} m against {raw:.2f} m for raw GPS (worst {worst[1]:.1f} and {worst[0]:.1f} m), "
          f"{min(sum(r['seen']) for r in log)} to {max(sum(r['seen']) for r in log)} satellites, GPS left out {100 * sum(not r['used'] for r in log) / len(log):.0f} % of the time")
    assert ours < raw / 1.5

    s = Scene(W, H, 212, 106, 2.95, turn=.12, tilt=.7)
    cycle = LAP_SHOWN
    tall = 1.15                                   # heights are drawn slightly exaggerated

    def at(x, y, z=0):
        return s.p(x, y, height(x, y) * tall + z)

    def share(t):
        return min(.9999, t / lap)

    def hidden(x, y, z=1):
        z += height(x, y) * tall
        for k in range(2, 50):
            a, b, c = x + s.sin * s.up * k * .8, y + s.cos * s.up * k * .8, z + s.flat * k * .8
            if height(a, b) * tall > c or building(a, b) * tall + height(a, b) * tall > c and building(a, b):
                return True
        return False

    # terrain as ridge lines, each hiding what is behind it, with the buildings in between
    rows, parts = [y * 2.3 for y in range(-20, 20)], []
    for y in rows:
        xs = [x * 3 for x in range(-27, 28)]
        top = [height(x, y) for x in xs]
        points = [s.p(x, y, z * tall) for x, z in zip(xs, top)]
        peak = min(1, max(top) / 15)
        strip = points + [(a, b + 30) for a, b in reversed(points[::2])]  # just enough to cover the row behind
        parts.append((y, f'<path d="{line(strip, True)}" fill="{blend(BACK, tone(.17), .25 + .75 * peak)}" stroke="{tone(.2 + .28 * peak)}" stroke-width=".9"/>'))
    rng = random.Random(5)
    for x, y, w, d, h in TOWN:
        base = height(x + w / 2, y + d) * tall
        lit = ""
        for u in range(1, 5):
            for z in range(2, int(h * tall) - 1, 2):
                if rng.random() < .5:
                    a, b = s.p(x + w * u / 5, y + d, base + z)
                    lit += f'<rect x="{a - .9:.1f}" y="{b - 2:.1f}" width="1.8" height="2.2" fill="{tone(rng.choice((.5, .7, .9)))}"/>'
        parts.append((y + d, s.box(x, y, base - 2, w, d, h * tall + 2, .27) + lit))
    ground = [at(*p) for p in path]
    road = []
    for i in range(0, len(path), 4):
        a, b = path[i], path[(i + 4) % len(path)]
        road.append(((a[1] + b[1]) / 2 + .9, f'<path d="{line([ground[i], ground[(i + 4) % len(path)]])}"/>'))
    for y, shape in road:
        parts.append((y, f'<g fill="none" stroke="{tone(.36)}" stroke-width="6" stroke-linecap="round">{shape}</g>'))
    s.add(*(shape for _, shape in sorted(parts, key=lambda p: p[0])))

    frames = log[::2]                             # a moment every 0.4 s of driving
    def play(name, rows):
        rows = [(0, rows[0][1])] + thin(rows)
        s.animate(name, rows + [(1, rows[-1][1])], cycle, len(rows) // 3)

    s.css.append("@keyframes q{from{transform:scale(.35);opacity:.9}to{transform:scale(1);opacity:0}}.q{animation:q 1.6s ease-out infinite}"
                 "@keyframes o{50%{transform:translateY(-2.5px)}}.o{animation:o 4s ease-in-out infinite}text{font:600 9.5px 'Segoe UI',system-ui,-apple-system,sans-serif}")

    # raw GPS: a few fixes at a time, each group from the moment it was received
    group = []
    for i, r in enumerate(log[::4]):
        group.append(r)
        if len(group) == 5 or r is log[::4][-1]:
            k, t = i // 5, share(group[0]["t"])
            squares = "".join("<path d=\"M{:.1f} {:.1f}h3.6v3.6h-3.6z\"/>".format(*(v - 1.8 for v in at(*g["fix"], .3))) for g in group)
            s.css.append(f"@keyframes d{k}{{0%,{n(t * 100)}%{{opacity:0}}{n(t * 100 + .8)}%,97%{{opacity:1}}100%{{opacity:0}}}}.d{k}{{animation:d{k} {cycle}s linear infinite}}")
            s.add(f'<g class="d{k}" fill="{YELLOW}">{squares}</g>')
            group = []
    # the trusted estimate
    points = [at(*r["est"], .3) for r in frames]
    total, gone, dash = sum(math.dist(a, b) for a, b in zip(points, points[1:])), 0, [(0, "stroke-dashoffset:1;opacity:1")]
    for i in range(1, len(points)):
        gone += math.dist(points[i - 1], points[i])
        if i % 3 == 0:
            dash.append((share(frames[i]["t"]), f"stroke-dashoffset:{1 - gone / total:.4f};opacity:1"))
    s.css.append(".e{stroke-dasharray:1}")
    s.animate("e", dash + [(.985, "stroke-dashoffset:0;opacity:1"), (1, "stroke-dashoffset:0;opacity:0")], cycle, -2)
    s.add(s.glow_line(line(points), GREEN, 1.9, 'class="e" pathLength="1"'))

    # satellites; a beam goes out while something stands in the way
    spots = [(26 + i * 41, 21 - 9 * math.sin(i / 9 * math.pi)) for i in range(len(SKY))]
    order = sorted(range(len(SKY)), key=lambda i: (SKY[i][0] + 180) % 360)   # west to east as seen from the south
    places = [at(*r["true"], 1.5) for r in frames]
    beams, crafts = "", ""
    for slot, i in enumerate(order):
        a, b = spots[slot]
        rows = [(share(r["t"]), limb((a, b), p, 100) + f";opacity:{.55 if r['seen'][i] else 0}") for r, p in zip(frames, places)]
        play(f"b{i}", rows)
        play(f"c{i}", [(share(r["t"]), f"opacity:{1 if r['seen'][i] else .22}") for r in frames])
        beams += f'<path class="b{i}" d="M0 0H100"/>'
        crafts += (f'<g class="c{i}"><g transform="translate({n(a)} {n(b)}) rotate({-18 + slot * 4})"><g class="o" style="animation-delay:-{slot * .7:.1f}s"><circle r="13" fill="{s.halo(GREEN, .5)}"/>'
                   f'<rect x="-10" y="-2.5" width="20" height="5" fill="{BLUE}" stroke="{GREEN}" stroke-width=".7"/><rect x="-3" y="-3.6" width="6" height="7.2" rx="1.2" fill="{WHITE}"/></g></g></g>')
    s.add(f'<g stroke="{GREEN}" stroke-width="1">{beams}</g>', crafts)

    # the rover, inside a ring that shows the trust
    play("v", [(share(r["t"]), move(p) + f";opacity:{.5 if hidden(*r['true']) else 1}") for r, p in zip(frames, (at(*r["true"]) for r in frames))])
    angle, turns = math.degrees(frames[0]["angle"]), []
    for r in frames:
        angle += (math.degrees(r["angle"]) - angle + 180) % 360 - 180
        turns.append((share(r["t"]), f"transform:rotate({n(angle)}deg)"))
    play("a", turns)
    play("g", [(share(r["t"]), f"opacity:{clamp((r['trust'] - .3) / .4):.2f}") for r in frames])
    play("h", [(share(r["t"]), f"opacity:{1 - clamp((r['trust'] - .3) / .4):.2f}") for r in frames])
    play("m", [(share(r["t"]), f"stroke-dashoffset:{1 - r['trust']:.3f}") for r in frames])
    s.css.append(".m{stroke-dasharray:1}")
    plane = " ".join(s.ground(0, 0).split()[:4]) + " 0 0)"

    def ring(colour):
        return (f'<circle r="11" fill="{s.halo(colour, .55)}"/><circle r="7" fill="none" stroke="{colour}" stroke-opacity=".3" stroke-width="1.1"/>'
                f'<circle class="m" pathLength="1" r="7" fill="none" stroke="{colour}" stroke-width="1.3" transform="rotate(-90)"/><circle class="q" r="13" fill="none" stroke="{colour}" stroke-width=".6"/>')

    wheels = "".join(f'<rect x="{x}" y="{y}" width="1.9" height=".9" rx=".3"/>' for x in (-2.6, .8) for y in (-2.1, 1.2))
    slices = [(z, f'<g fill="{tone(.15 + z * .1)}">{wheels}</g>') for z in (0, .4, .8, 1.2)]
    slices += [(z, f'<rect x="-2.6" y="-1.3" width="5.2" height="2.6" rx=".5" fill="{tone(v)}"/>') for z, v in ((1.3, .4), (1.7, .52), (2.1, .66), (2.5, .95))]
    slices += [(z, f'<rect x="-.6" y="-.8" width="2" height="1.6" rx=".3" fill="{tone(v)}"/>') for z, v in ((2.9, .3), (3.3, .4), (3.7, .6))]
    body = "".join(f'<g transform="translate(0 {n(-z * s.up * s.scale)})"><g transform="{plane}"><g class="a">{shape}</g></g></g>' for z, shape in slices)
    s.add(f'<g class="v"><g transform="{plane}"><g class="g">{ring(GREEN)}</g><g class="h">{ring(RED)}</g></g>{body}</g>')

    # the panel: what the rover is steering by, and its trust in GPS over the lap
    left, right, top, bottom = 136, 404, 179, 200
    s.add(f'<rect x="8" y="172" width="404" height="32" rx="6" fill="{BACK}" fill-opacity=".86" stroke="{tone(.3)}" stroke-width=".8"/>')
    curve = [(left + (right - left) * r["t"] / lap, bottom - (bottom - top) * r["trust"]) for r in frames]
    s.defs["level"] = (f'<linearGradient id="level" gradientUnits="userSpaceOnUse" x1="0" x2="0" y1="{bottom}" y2="{top}"><stop offset=".2" stop-color="{RED}"/><stop offset=".5" stop-color="{YELLOW}"/><stop offset=".75" stop-color="{GREEN}"/></linearGradient>')
    s.animate("w", [(0, f"transform:translateX({left - right}px)"), (1, "transform:none")], cycle, 1)
    s.add(f'<text x="{right}" y="187.5" text-anchor="end" style="font-size:8px" fill="{tone(.5)}">GPS trust</text>')
    s.defs["sweep"] = f'<clipPath id="sweep"><rect class="w" x="{left}" y="170" width="{right - left}" height="34"/></clipPath>'
    s.add(f'<path d="M{left} {top}H{right}M{left} {bottom}H{right}" stroke="{tone(.28)}" stroke-width=".7" stroke-dasharray="2 3"/>',
          f'<g clip-path="url(#sweep)"><path d="{line(curve + [(right, bottom), (left, bottom)], True)}" fill="url(#level)" fill-opacity=".18"/><path d="{line(curve)}" fill="none" stroke="url(#level)" stroke-width="1.7" stroke-linejoin="round"/></g>')
    modes = {"Trusting GPS": GREEN, "Sky partly blocked": YELLOW, "GPS jumped: ignored": RED, "GPS drifting: ignored": RED, "Wheels + IMU only": RED}

    def mode(i):
        r, near = frames[i], frames[max(0, i - 10):i + 11]
        if not r["used"] or r["trust"] < .35:
            return {"jump": "GPS jumped: ignored", "drift": "GPS drifting: ignored"}.get(r["fault"], "Wheels + IMU only")
        return "Trusting GPS" if r["trust"] > .8 else "Sky partly blocked" if sum(sum(f["seen"]) for f in near) < 9.2 * len(near) else "Trusting GPS"

    names = [mode(i) for i in range(len(frames))]
    for i in range(1, len(names) - 1):            # no label for less than a second and a half of driving
        run = next((j for j in range(i, len(names)) if names[j] != names[i]), len(names)) - i
        if names[i] != names[i - 1] and run < 5:
            names[i] = names[i - 1]
    print("labels:", " > ".join(name for i, name in enumerate(names) if not i or name != names[i - 1]))
    for k, (text, colour) in enumerate(modes.items()):
        if text not in names:
            continue
        rows, last = [], None
        for r, name in zip(frames, names):
            on = int(name == text)
            if last is not None and on != last:
                rows.append((share(r["t"]) - .0008, f"opacity:{last}"))
            if on != last:
                rows.append((share(r["t"]), f"opacity:{on}"))
            last = on
        if rows[0][0] > 0:
            rows.insert(0, (0, rows[0][1]))
        s.animate(f"l{k}", rows + [(1, f"opacity:{last}")], cycle, 0)
        s.add(f'<g class="l{k}"><circle cx="20" cy="188" r="3.2" fill="{colour}"/><text x="28" y="191.3" fill="{colour}">{text}</text></g>')
    s.save("gnss", "A rover drives a lap through hills and a town. When satellites are blocked or GPS jumps or drifts, its trust drops and it steers by wheels and IMU instead")


if __name__ == "__main__":
    gnss()

"""One small looping scene per project, drawn from how the project works.

    python scripts/scenes.py

Each scene is a fixed number of frames turned into CSS keyframes, so GitHub can show it
as a plain image. All of them share the banner's colours.
"""

import math

import numpy as np

from common import THEMES, keyframes, n, save

W, H = 420, 210


def frame(theme, body):
    return (f'<defs><clipPath id="k"><rect width="{W}" height="{H}" rx="8"/></clipPath></defs>'
            f'<g clip-path="url(#k)"><rect width="{W}" height="{H}" fill="{theme["free"]}"/>{body}</g>')


def move(x, y, angle=None):
    turn = "" if angle is None else f" rotate({n(angle)}deg)"
    return f"transform:translate({n(x)}px,{n(y)}px){turn}"


def animated(name, frames, seconds, still=0):
    """Keyframes plus the rule that plays them; `still` is the frame shown without motion."""
    return keyframes(name, frames) + f".{name}{{{frames[still][1]};animation:{name} {n(seconds)}s linear infinite}}"


def line(points):
    return "M" + "L".join(f"{n(x)} {n(y)}" for x, y in points)


def limb(a, b):
    """Place a horizontal unit-length part so that it joins a and b."""
    return move(*a, math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])))


# --- rescue swarm: the legs fold so that the body stays level over debris -----------------

def swarm(theme):
    steps = [(60, 130, 12), (190, 235, 24), (235, 300, 13), (372, 396, 18), (470, 560, 26),
             (560, 600, 12)]
    period, ground, wheel = 660, 176, 17

    def height(x):
        """Wheel centre height over the debris, as a circle rolling on it."""
        best = 0
        for offset in (-period, 0, period):
            for x0, x1, top in steps:
                gap = max(x0 + offset - x, x - x1 - offset, 0)
                if gap < wheel:
                    best = max(best, top + math.sqrt(wheel ** 2 - gap ** 2) - wheel)
        return best

    count, body_y, robot_x = 132, 92, 205
    css, hips = [], {"a": -46, "b": 46}
    for name, hip in hips.items():
        wheels, upper, lower, spin = [], [], [], []
        for i in range(count + 1):
            travelled = period * i / count
            at = robot_x + hip + travelled
            wx, wy = robot_x + hip, ground - wheel - height(at)
            # two equal links; the knee bends outwards
            dx, dy = 0, wy - body_y
            link = 38
            half = math.hypot(dx, dy) / 2
            out = math.sqrt(max(link ** 2 - half ** 2, 0)) * (1 if hip > 0 else -1)
            knee = (wx + out, body_y + dy / 2)
            t = i / count
            wheels.append((t, move(wx, wy)))
            upper.append((t, limb((wx, body_y), knee)))
            lower.append((t, limb(knee, (wx, wy))))
        css += [animated(f"w{name}", wheels, 11), animated(f"u{name}", upper, 11), animated(f"l{name}", lower, 11)]
    css.append(f"@keyframes g{{to{{transform:translateX(-{period}px)}}}}.g{{animation:g 11s linear infinite}}")
    css.append("@keyframes o{to{transform:rotate(360deg)}}.o{animation:o 1.83s linear infinite}")

    debris = "".join(f'<rect x="{x0 + k * period}" y="{ground - top}" width="{x1 - x0}" height="{top}"/>'
                     for k in range(2) for x0, x1, top in steps if x0 + k * period < period + W)
    legs = ""
    for name in hips:
        legs += (f'<g class="u{name}"><rect x="-4" y="-4" width="46" height="8" rx="4" fill="{theme["r1"]}"/></g>'
                 f'<g class="l{name}"><rect x="-4" y="-3.5" width="46" height="7" rx="3.5" fill="{theme["wall"]}"/></g>'
                 f'<g class="w{name}"><circle r="{wheel}" fill="{theme["wall"]}"/>'
                 f'<g class="o"><path d="M-11 0H11M0-11V11" stroke="{theme["free"]}" stroke-width="2.5"/></g>'
                 f'<circle r="4.5" fill="{theme["r1"]}"/></g>')
    x, y = robot_x, body_y
    body = (f'<path d="M0 {y}H{W}" stroke="{theme["soft"]}" stroke-width="1.5" stroke-dasharray="2 6"/>'
            f'<g class="g" fill="{theme["line"]}">{debris}</g>'
            f'<rect y="{ground}" width="{W}" height="{H - ground}" fill="{theme["unknown"]}"/>'
            f'<path d="M{x + 64} {y - 24}L{W} {y - 62}V{y + 34}z" fill="{theme["r1"]}" opacity=".16"/>{legs}'
            f'<rect x="{x - 62}" y="{y - 16}" width="124" height="25" rx="7" fill="{theme["r1"]}"/>'
            f'<path d="M{x - 44} {y - 16}V{y - 44}" stroke="{theme["wall"]}" stroke-width="2"/>'
            f'<rect x="{x - 12}" y="{y - 25}" width="24" height="9" rx="2" fill="{theme["wall"]}"/>'
            f'<rect x="{x + 38}" y="{y - 34}" width="28" height="18" rx="4" fill="{theme["wall"]}"/>'
            f'<circle cx="{x + 60}" cy="{y - 25}" r="4" fill="{theme["r2"]}"/>')
    return "Side view: a wheel-leg robot keeps its body level while its legs fold over debris", "".join(css), body


# --- search-and-rescue drone: route around the buildings, then circle the person ----------

def drone(theme):
    blocks = [(38, 18, 50, 44), (112, 18, 50, 44), (190, 18, 64, 36), (38, 92, 50, 44), (116, 92, 62, 44),
              (204, 92, 44, 68), (38, 162, 50, 34), (112, 164, 66, 32), (372, 20, 40, 60), (378, 130, 34, 62),
              (280, 14, 62, 26)]
    home, person, radius = (18, 150), (312, 106), 34
    # the planned route: along the streets, entering the circle on its left side
    route = np.array([home, (19, 146), (22, 78), (30, 73), (96, 73), (180, 72), (262, 68), (281, 78)], float)
    for _ in range(3):  # round the corners
        route = chaikin(route)
    turns = 2
    start = math.atan2(route[-1][1] - person[1], route[-1][0] - person[0])
    reach = math.hypot(route[-1][1] - person[1], route[-1][0] - person[0])
    circle = [(person[0] + (radius if a > .4 else reach + (radius - reach) * a / .4) * math.cos(start + a),
               person[1] + (radius if a > .4 else reach + (radius - reach) * a / .4) * math.sin(start + a))
              for a in np.linspace(0, 2 * math.pi * turns, 90)[1:]]
    path = np.array(list(route) + circle)
    along = np.r_[0, np.cumsum(np.hypot(*np.diff(path, axis=0).T))]
    count, fly = 110, .93
    s = np.linspace(0, along[-1], count)
    x, y = np.interp(s, along, path[:, 0]), np.interp(s, along, path[:, 1])
    arrived = fly * along[len(route) - 1] / along[-1]
    frames = [(i / (count - 1) * fly, move(x[i], y[i]) + ";opacity:1") for i in range(count)]
    frames += [(.96, move(x[-1], y[-1]) + ";opacity:0"), (.97, move(*home) + ";opacity:0"), (1, move(*home) + ";opacity:1")]
    css = [animated("d", frames, 13, still=70),
           f"@keyframes p{{0%{{stroke-dashoffset:1}}{n(arrived * 100)}%,94%{{stroke-dashoffset:0;opacity:1}}97%,100%{{stroke-dashoffset:0;opacity:0}}}}"
           ".p{stroke-dasharray:1;animation:p 13s linear infinite}",
           f"@keyframes b{{0%,{n(arrived * 100)}%{{opacity:0}}{n(arrived * 100 + 2)}%,93%{{opacity:1}}96%,100%{{opacity:0}}}}.b{{animation:b 13s linear infinite}}",
           "@keyframes q{from{transform:scale(.4);opacity:.9}to{transform:scale(2.6);opacity:0}}.q{animation:q 2s ease-out infinite}",
           "@keyframes r{to{transform:rotate(360deg)}}.r{animation:r .5s linear infinite}"]
    city = "".join(f'<rect x="{a}" y="{b}" width="{c}" height="{d}" rx="2"/>' for a, b, c, d in blocks)
    arms = "".join(f'<g transform="translate({a} {b})"><circle r="6.5" fill="{theme["r2"]}" opacity=".3"/>'
                   f'<g class="r"><path d="M-6 0H6" stroke="{theme["wall"]}" stroke-width="1.8"/></g></g>'
                   for a in (-8.5, 8.5) for b in (-8.5, 8.5))
    px, py = person
    body = (f'<g fill="{theme["line"]}" opacity=".55">{city}</g>'
            f'<rect x="{home[0] - 10}" y="{home[1] - 10}" width="20" height="20" rx="3" fill="none" stroke="{theme["wall"]}" stroke-width="2"/>'
            f'<circle cx="{px}" cy="{py}" r="{radius}" fill="{theme["r1"]}" opacity=".1"/>'
            f'<path class="p" pathLength="1" d="{line(route)}" fill="none" stroke="{theme["r2"]}" stroke-width="2.5"/>'
            f'<g transform="translate({px} {py})"><circle class="q" r="9" fill="none" stroke="{theme["r1"]}" stroke-width="1.5"/>'
            f'<circle r="5.5" fill="{theme["r1"]}"/>'
            f'<path class="b" d="M-14-7v-7h7M7-14h7v7M14 7v7h-7M-7 14h-7v-7" fill="none" stroke="{theme["good"]}" stroke-width="2.5"/></g>'
            f'<g class="d"><path d="M-8.5-8.5L8.5 8.5M8.5-8.5L-8.5 8.5" stroke="{theme["wall"]}" stroke-width="2.5"/>{arms}'
            f'<circle r="4.5" fill="{theme["r2"]}"/></g>')
    return "Top view: a drone flies around buildings to a person, locks on and circles them", "".join(css), body


def chaikin(points):
    cut = [points[0]]
    for a, b in zip(points[:-1], points[1:]):
        cut += [a * .75 + b * .25, a * .25 + b * .75]
    return np.array(cut + [points[-1]])


# --- GNSS Sentinel: raw GPS drifts away, the trusted estimate stays on the trail ----------

def gnss(theme):
    rng = np.random.default_rng(11)
    count = 100
    x = np.linspace(18, 268, count)
    y = 118 - 36 * np.sin((x - 18) / 250 * 2 * math.pi * 1.05) * np.linspace(.9, 1.1, count)
    share = np.linspace(0, 1, count)
    # slow drift that starts a third of the way along and ends near the finish
    drift = np.interp(share, [0, .34, .68, .78, .82, 1], [0, 0, 46, 46, 0, 0])
    trust = np.interp(share, [0, .38, .5, .83, .97, 1], [.97, .97, .08, .08, .9, .95])
    noise = rng.normal(0, 2.4, (count, 2))
    seconds, run = 12, .9
    css, dots = [], []
    for i in range(2, count, 2):
        gx, gy = x[i] + noise[i, 0], y[i] + noise[i, 1] + drift[i]
        dots.append(f'<rect x="{n(gx - 2.5)}" y="{n(gy - 2.5)}" width="5" height="5"/>')
    angle = np.degrees(np.arctan2(np.gradient(y), np.gradient(x)))
    frames = [(share[i] * run, move(x[i], y[i], angle[i])) for i in range(count)] + [(1, move(x[-1], y[-1], angle[-1]))]
    css.append(animated("v", frames, seconds, still=70))
    css.append(f"@keyframes c{{0%{{width:0}}{n(run * 100)}%,100%{{width:270px}}}}.c{{animation:c {seconds}s linear infinite}}")
    cx, cy, r = 340, 105, 52
    ring = 2 * math.pi * r
    arcs = [(share[i] * run, f"stroke-dashoffset:{n(ring * (1 - trust[i]))};stroke:{theme['good'] if trust[i] > .7 else theme['r1']}")
            for i in range(0, count, 3)]
    arcs.append((1, arcs[-1][1]))
    css.append(f".a{{stroke-dasharray:{n(ring)}}}" + animated("a", arcs, seconds, still=24))
    sats = "".join(f'<circle cx="{n(34 * k * math.cos(a))}" cy="{n(34 * k * math.sin(a))}" r="3.6"/>'
                   for k, a in ((.95, .3), (.6, 1.5), (.9, 2.3), (.35, 3.4), (.8, 4.1), (.95, 5.2), (.5, 5.9)))
    css.append("@keyframes z{to{transform:rotate(360deg)}}.z{animation:z 60s linear infinite}")
    trail = line(zip(x, y))
    body = (f'<defs><clipPath id="m"><rect class="c" x="0" y="0" width="270" height="{H}"/></clipPath></defs>'
            f'<path d="{trail}" fill="none" stroke="{theme["soft"]}" stroke-width="20" stroke-linecap="round"/>'
            f'<g clip-path="url(#m)"><g fill="{theme["r1"]}">{"".join(dots)}</g>'
            f'<path d="{trail}" fill="none" stroke="{theme["r2"]}" stroke-width="3"/></g>'
            f'<g class="v"><rect x="-11" y="-7.5" width="22" height="15" rx="3.5" fill="{theme["wall"]}"/>'
            f'<rect x="-1" y="-4" width="8" height="8" rx="1.5" fill="{theme["r2"]}"/></g>'
            f'<g transform="translate({cx} {cy})"><circle r="{r}" fill="none" stroke="{theme["soft"]}" stroke-width="9"/>'
            f'<g transform="rotate(-90)"><circle class="a" r="{r}" fill="none" stroke-width="9"/></g>'
            f'<g fill="none" stroke="{theme["line"]}" opacity=".7"><circle r="36"/><circle r="18"/><path d="M-36 0H36M0-36V36"/></g>'
            f'<g class="z" fill="{theme["r2"]}">{sats}</g></g>')
    return "Raw GPS drifts off the trail, the trust ring drops, and the estimate stays with the rover", "".join(css), body


# --- robotic arm: pick the cube, pan round, place it --------------------------------------

def arm(theme):
    base, l1, l2, l3 = (176, 138), 70, 66, 34
    table, cube = 176, 18
    pick, place = (118, 1), (104, -1)  # reach from the base, and which side (cosine of the pan)
    down, up = table - cube / 2 - 2, 112

    def joints(reach, y, side):
        """Solve the arm in its own plane, then view that plane at the current pan angle."""
        dx, dy = reach, y - l3 - base[1]
        d = math.hypot(dx, dy)
        a = math.atan2(dy, dx) - math.acos((l1 ** 2 + d ** 2 - l2 ** 2) / (2 * l1 * d))
        return ((base[0] + side * l1 * math.cos(a), base[1] + l1 * math.sin(a)),
                (base[0] + side * reach, y - l3))

    def stretch(a, b, length):
        return limb(a, b) + f" scaleX({n(math.dist(a, b) / length)})"

    def ease(a, b, count):
        """Move (reach, side, height) smoothly; the pan turns at an even rate."""
        out = []
        for t in (1 - np.cos(np.linspace(0, math.pi, count))) / 2:
            pan = math.acos(a[1]) + (math.acos(b[1]) - math.acos(a[1])) * t
            out.append((a[0] + (b[0] - a[0]) * t, math.cos(pan), a[2] + (b[2] - a[2]) * t))
        return out

    over_pick, at_pick, over_place, at_place = (*pick, up), (*pick, down), (*place, up), (*place, down)
    phases = [  # gripper path, jaw opening (0 shut, 1 open), who holds the cube
        (ease(over_pick, at_pick, 12), 1, "pick"), ([at_pick] * 4, 0, "pick"),
        (ease(at_pick, over_pick, 12), 0, "held"), (ease(over_pick, over_place, 28), 0, "held"),
        (ease(over_place, at_place, 12), 0, "held"), ([at_place] * 4, 1, "place"),
        (ease(at_place, over_place, 12), 1, "place"), (ease(over_place, over_pick, 28)[1:], 1, "place")]
    tips = [(p, jaw, where) for points, jaw, where in phases for p in points]
    count, seconds, rest = len(tips) - 1, 9, table - cube / 2
    cube_at = {"pick": (base[0] + pick[0] * pick[1], rest), "place": (base[0] + place[0] * place[1], rest)}
    parts = {k: [] for k in ("u", "f", "e", "j", "h", "jl", "jr")}
    for i, ((reach, side, y), jaw, where) in enumerate(tips):
        t = i / count
        elbow, wrist = joints(reach, y, side)
        parts["u"].append((t, stretch(base, elbow, l1)))
        parts["f"].append((t, stretch(elbow, wrist, l2)))
        parts["j"].append((t, move(*elbow)))
        parts["h"].append((t, move(*wrist)))
        parts["jl"].append((t, f"transform:translateX({n(-cube / 2 - 5 * jaw)}px)"))
        parts["jr"].append((t, f"transform:translateX({n(cube / 2 + 5 * jaw)}px)"))
        parts["e"].append((t, move(*cube_at.get(where, (wrist[0], min(y + 2, rest))))))
    # the next cube arrives while the arm swings back
    e = parts["e"]
    back = len(e) - 18
    parts["e"] = [(t, c + ";opacity:1") for t, c in e[:back]] + [
        (e[back + 6][0], move(*cube_at["place"]) + ";opacity:0"), (e[back + 7][0], move(*cube_at["pick"]) + ";opacity:0"),
        (1, move(*cube_at["pick"]) + ";opacity:1")]
    css = "".join(animated(name, frames, seconds, still=34) for name, frames in parts.items())
    bx, by = base
    c, cam = cube / 2, 340
    body = (f'<rect y="{table}" width="{W}" height="{H - table}" fill="{theme["unknown"]}"/>'
            f'<rect x="{cube_at["place"][0] - 24}" y="{table}" width="48" height="5" fill="{theme["good"]}"/>'
            f'<path d="M{cam - 5} 40L{cube_at["pick"][0] - 44} {table}H398L{cam + 5} 40z" fill="{theme["r3"]}" opacity=".13"/>'
            f'<path d="M{cam} 0V18" stroke="{theme["wall"]}" stroke-width="3"/>'
            f'<rect x="{cam - 17}" y="16" width="34" height="18" rx="3" fill="{theme["wall"]}"/><rect x="{cam - 7}" y="33" width="14" height="7" rx="1" fill="{theme["line"]}"/>'
            f'<g class="e"><rect x="-{n(c)}" y="-{n(c)}" width="{cube}" height="{cube}" rx="2" fill="{theme["r1"]}"/>'
            f'<path d="M-4-4h3v3h-3zM1-4h3v3h-3zM-4 1h3v3h-3z" fill="{theme["free"]}"/></g>'
            f'<path d="M{bx - 26} {table}l8-30h36l8 30z" fill="{theme["wall"]}"/>'
            f'<g class="u"><rect y="-9" width="{l1}" height="18" fill="{theme["r3"]}"/></g>'
            f'<g class="f"><rect y="-7" width="{l2}" height="14" fill="{theme["r3"]}"/></g>'
            f'<g class="j"><circle r="9" fill="{theme["r3"]}"/><circle r="4.5" fill="{theme["free"]}"/></g>'
            f'<circle cx="{bx}" cy="{by}" r="12" fill="{theme["r3"]}"/><circle cx="{bx}" cy="{by}" r="6" fill="{theme["free"]}"/>'
            f'<g class="h"><circle r="8" fill="{theme["wall"]}"/><rect x="-6" y="0" width="12" height="14" fill="{theme["wall"]}"/>'
            f'<rect x="-17" y="11" width="34" height="6" rx="2" fill="{theme["wall"]}"/>'
            f'<g class="jl"><rect x="-4" y="14" width="4" height="24" rx="1" fill="{theme["wall"]}"/></g>'
            f'<g class="jr"><rect y="14" width="4" height="24" rx="1" fill="{theme["wall"]}"/></g></g>')
    return "Side view: a robotic arm picks up a cube and places it on a green target", css, body


# --- Parali Setu: straw bales go from the field to the plant ------------------------------

def parali(theme):
    ground, seconds = 168, 11
    left, right = 118, 262
    truck = [(0, left, 1), (.1, left, 1), (.44, right, 1), (.54, right, 1), (.55, right, -1), (.93, left, -1), (.94, left, 1), (1, left, 1)]
    css = [keyframes("v", [(t, f"transform:translate({x}px,{ground}px) scaleX({side})"
                               + (";animation-timing-function:ease-in-out" if t in (.1, .55) else "")) for t, x, side in truck])
           + f".v{{transform:translate(200px,{ground}px);animation:v {seconds}s linear infinite}}"]
    # bales hop from the stack in the field to the truck, then into the plant
    for i in range(3):
        on, off = .01 + i * .025, .46 + i * .025
        css.append(keyframes(f"b{i}", [(0, "opacity:0;transform:translateY(-14px)"), (on, "opacity:0;transform:translateY(-14px)"),
                                       (on + .03, "opacity:1;transform:none"), (off, "opacity:1;transform:none"),
                                       (off + .03, "opacity:0;transform:translate(26px,-14px)"), (1, "opacity:0;transform:translate(26px,-14px)")])
                   + f".b{i}{{animation:b{i} {seconds}s linear infinite}}")
    css.append("@keyframes o{to{transform:rotate(360deg)}}.o{animation:o 1.1s linear infinite}")
    css.append("@keyframes l{0%,45%,90%,100%{opacity:.35}52%,82%{opacity:1}}.l{animation:l 11s linear infinite}")

    def bale(x, y, extra=""):
        return (f'<g transform="translate({x} {y})"><g{extra}><rect width="24" height="15" rx="2" fill="{theme["r1"]}"/>'
                f'<path d="M7 0V15M17 0V15" stroke="{theme["free"]}" stroke-width="1.5"/></g></g>')

    stubble = "".join(f'<path d="M{x} {ground}l-2-{9 + x * 7 % 6}M{x} {ground}l3-{8 + x * 5 % 7}"/>' for x in range(8, 78, 9))
    wheel = (f'<circle r="9" fill="{theme["wall"]}"/><g class="o"><path d="M-5 0H5M0-5V5" stroke="{theme["free"]}" stroke-width="2"/></g>')
    load = bale(-39, -36, ' class="b0"') + bale(-13, -36, ' class="b1"') + bale(-26, -52, ' class="b2"')
    body = (f'<circle cx="96" cy="64" r="22" fill="{theme["r1"]}" opacity=".25"/>'
            f'<path d="M0 {ground}V142Q60 118 130 138T420 128V{ground}z" fill="{theme["soft"]}" opacity=".7"/>'
            f'<g stroke="{theme["r1"]}" stroke-width="2" stroke-linecap="round">{stubble}</g>'
            f'{bale(22, ground - 15)}{bale(48, ground - 15)}{bale(35, ground - 31)}'
            f'<g fill="{theme["line"]}"><path d="M322 {ground}V96l28 18V96l28 18V96l28 18V{ground}z"/><rect x="334" y="48" width="14" height="60"/></g>'
            f'<g class="l" fill="{theme["good"]}"><rect x="336" y="130" width="14" height="12"/><rect x="360" y="130" width="14" height="12"/><rect x="384" y="130" width="14" height="12"/></g>'
            f'<rect y="{ground}" width="{W}" height="{H - ground}" fill="{theme["unknown"]}"/>'
            f'<path d="M0 189H{W}" stroke="{theme["free"]}" stroke-width="2" stroke-dasharray="16 14" opacity=".6"/>'
            f'<g class="v">{load}<path d="M-44-21H16v9H-44zM18-12V-42h15l10 14v16z" fill="{theme["r2"]}"/><path d="M23-37h8l7 10H23z" fill="{theme["free"]}"/>'
            f'<g transform="translate(-28 -9)">{wheel}</g><g transform="translate(27 -9)">{wheel}</g></g>')
    return "A truck carries straw bales from a field to a biomass plant", "".join(css), body


# --- movie agent: score every free block of seats and keep the best -----------------------

def seats(theme):
    rows, cols, aisle, want, seconds = 6, 16, 4, 3, 9
    rng = np.random.default_rng(4)
    taken = rng.random((rows, cols)) < np.linspace(.2, .5, rows)[:, None]
    taken[3, 6:9] = False
    taken[3, 5] = taken[3, 9] = True

    def spot(row, col):
        return 46 + col * 19 + (24 if col >= aisle else 0), 54 + row * 23

    options = []
    for row in range(rows):
        for col in range(cols - want + 1):
            crosses = col < aisle < col + want
            if not crosses and not taken[row, col:col + want].any():
                options.append((abs(row - 3) * 2 + abs(col + want / 2 - (aisle + cols) / 2 + 2), row, col))
    order = sorted(options, key=lambda o: (o[1], o[2]))
    best = min(options)
    scan = .62
    stops = [(i / len(order) * scan, *spot(o[1], o[2])) for i, o in enumerate(order)]
    frames = []
    for i, (t, x, y) in enumerate(stops):
        until = stops[i + 1][0] if i + 1 < len(stops) else scan
        frames += [(t, move(x, y)), (until - .004, move(x, y))]
    bx, by = spot(best[1], best[2])
    frames += [(scan + .03, move(bx, by)), (1, move(bx, by))]
    css = [animated("s", frames, seconds, still=-1),
           f"@keyframes w{{0%,{n(scan * 100 + 3)}%{{opacity:0}}{n(scan * 100 + 6)}%,96%{{opacity:1}}100%{{opacity:0}}}}.w{{animation:w {seconds}s linear infinite}}"]
    seat = '<rect x="{}" y="{}" width="15" height="15" rx="4"/>'
    free = "".join(seat.format(*spot(r, c)) for r in range(rows) for c in range(cols) if not taken[r, c])
    gone = "".join(seat.format(*spot(r, c)) for r in range(rows) for c in range(cols) if taken[r, c])
    mine = "".join(seat.format(*spot(best[1], best[2] + k)) for k in range(want))
    body = (f'<path d="M60 22Q210 8 360 22" fill="none" stroke="{theme["wall"]}" stroke-width="5" stroke-linecap="round"/>'
            f'<path d="M60 28Q210 14 360 28L396 {H}H24z" fill="{theme["soft"]}" opacity=".35"/>'
            f'<g fill="{theme["unknown"]}" opacity=".75">{gone}</g><g fill="{theme["line"]}">{free}</g>'
            f'<g class="w" fill="{theme["good"]}">{mine}</g>'
            f'<g class="s"><rect x="-4" y="-4" width="61" height="23" rx="6" fill="none" stroke="{theme["r2"]}" stroke-width="2.5"/></g>')
    return "A cinema seat map: every free block of three is checked and the best one is picked", "".join(css), body


if __name__ == "__main__":
    for scene in (swarm, drone, gnss, arm, parali, seats):
        for mode, colours in THEMES.items():
            title, css, body = scene(colours)
            save(scene.__name__, mode, W, H, title, css, frame(colours, body))

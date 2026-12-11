"""One looping 3D scene per project, drawn from how the project works.

    python scripts/scenes.py
"""

import math
import random

from common import AMBER, BACK, RAMP, Scene, blend, ease, limb, line, mix, move, n, tone

W, H = 420, 210
BLUE, CYAN, WHITE = RAMP[1:]


def smooth(a, b, t):
    return mix(a, b, t * t * (3 - 2 * t))


def track(value, stops):
    """Read a value off a list of (position, value) points."""
    for (x0, y0), (x1, y1) in zip(stops, stops[1:]):
        if value <= x1:
            return mix(y0, y1, max(0, (value - x0) / (x1 - x0)))
    return stops[-1][1]


def flat_plane(s):
    """Like Scene.ground, but centred on the current position."""
    return " ".join(s.ground(0, 0).split()[:4]) + " 0 0)"


# --- rescue swarm: three robots cross the rubble, bodies level, legs folding --------------

def swarm():
    s = Scene(W, H, 194, 142, .57, turn=.36)
    period, seconds, wheel, body, link = 660, 12, 17, 84, 38
    steps = [(60, 130, 12), (190, 235, 24), (235, 300, 13), (372, 396, 18), (470, 560, 26), (560, 600, 12)]
    s.add(s.grid(-520, 520, -300, 300, 40, .15))
    vx, vy = (b - a for a, b in zip(s.p(0, 0), s.p(period, 0)))
    turn_time = seconds / (period / (2 * math.pi * wheel))
    s.css.append(f"@keyframes go{{to{{transform:translate({n(-vx)}px,{n(-vy)}px)}}}}.go{{animation:go {seconds}s linear infinite}}"
                 f"@keyframes o{{to{{transform:rotate(360deg)}}}}.o{{animation:o {n(turn_time)}s linear infinite}}"
                 "@keyframes k{50%{opacity:.35}}.k{animation:k 1.6s ease-in-out infinite}")
    # one unit of depth, measured inside an upright drawing
    sx = -s.sin / s.cos
    sy = (s.cos * s.flat - sx * s.sin * s.flat) / s.up

    for i, (lane, at, shift) in enumerate(((-118, -70, 250), (0, 66, 0), (118, -96, 430))):
        def height(x):
            """Wheel lift over the debris, as a circle rolling on it."""
            best = 0
            for k in range(-1, 3):
                for x0, x1, top in steps:
                    gap = max(x0 + k * period - x, x - x1 - k * period, 0)
                    if gap < wheel:
                        best = max(best, top + math.sqrt(wheel ** 2 - gap ** 2) - wheel)
            return best

        blocks = sorted((x0 - shift + k * period, x1 - x0, top) for k in range(-1, 4) for x0, x1, top in steps)
        s.add('<g class="go">')
        s.add(*(s.box(x, lane - 38, 0, w, 76, top, .2 + top / 260) for x, w, top in blocks if -480 < x < 480 + period))
        s.add("</g>")
        for name, hip in (("a", -46), ("b", 46)):
            wheels, upper, lower = [], [], []
            for j in range(73):
                y = -wheel - height(at + hip + shift + period * j / 72)
                half = (y + body) / 2
                out = math.sqrt(max(link ** 2 - half ** 2, 0))
                knee = (hip + (out if hip > 0 else -out), -body + half)
                wheels.append((j / 72, move((hip, y))))
                upper.append((j / 72, limb((hip, -body), knee, link)))
                lower.append((j / 72, limb(knee, (hip, y), link)))
            for part, frames in (("w", wheels), ("u", upper), ("l", lower)):
                s.animate(f"{part}{name}{i}", frames, seconds)

        def legs(side, near):
            out = f'<g transform="{s.upright(lane + side)} translate({at} 0)">'
            for name in "ab":
                tyre = "".join(f'<circle cx="{n(sx * d)}" cy="{n(sy * d)}" r="{wheel}" fill="{tone(.12 if d < 4 else .3)}"/>' for d in (-6, -3, 0, 3, 5))
                hub = (f'<g transform="translate({n(sx * 5)} {n(sy * 5)})"><circle r="{wheel - 1}" fill="none" stroke="{CYAN}" stroke-width="2"/>'
                       f'<g class="o"><path d="M-12 0H12M0-12V12" stroke="{tone(.75)}" stroke-width="2.4"/></g><circle r="4.5" fill="{WHITE}"/></g>')
                out += (f'<g class="u{name}{i}"><rect y="-5" width="{link}" height="10" fill="{tone(.62 if near else .3)}"/></g>'
                        f'<g class="l{name}{i}"><rect y="-4" width="{link}" height="8" fill="{tone(.5 if near else .25)}"/>'
                        f'<circle r="6" fill="{tone(.85 if near else .4)}"/></g>'
                        f'<g class="w{name}{i}">{tyre}{hub if near else ""}</g>')
            return out + "</g>"

        head, mast, tip = s.p(at + 62, lane, 112), s.p(at - 48, lane, 100), s.p(at - 48, lane, 138)
        beam = [head, s.p(at + 330, lane - 62), s.p(at + 330, lane + 62)]
        s.add(f'<ellipse transform="{s.ground(at, lane)}" rx="92" ry="52" fill="{BACK}" opacity=".5"/>', legs(-27, False),
              f'<path d="{line(beam, True)}" fill="url(#beam)"/>',
              s.box(at - 64, lane - 22, 76, 128, 44, 24, .58), s.box(at - 20, lane - 12, 100, 26, 24, 9, .35),
              s.box(at + 42, lane - 14, 100, 22, 28, 16, .75), s.glow_line(line([mast, tip]), tone(.6), 1.2),
              f'<circle class="k" cx="{n(tip[0])}" cy="{n(tip[1])}" r="7" fill="{s.halo(AMBER, .95)}"/>', legs(27, True),
              f'<circle cx="{n(head[0])}" cy="{n(head[1])}" r="9" fill="{s.halo(WHITE, .9)}"/>')
    s.defs["beam"] = (f'<linearGradient id="beam"><stop stop-color="{CYAN}" stop-opacity=".42"/>'
                      f'<stop offset="1" stop-color="{CYAN}" stop-opacity="0"/></linearGradient>')
    s.save("swarm", "Three wheel-leg robots cross rubble side by side while their bodies stay level")


# --- search-and-rescue drone: over the city to a person, lock on, circle ------------------

def drone():
    s = Scene(W, H, 206, 112, .83, turn=.42)
    height = 58
    city = [(38, 18, 50, 44, 26), (112, 18, 50, 44, 46), (190, 18, 64, 36, 32), (38, 92, 50, 44, 34), (116, 92, 62, 44, 24),
            (204, 92, 44, 68, 42), (38, 162, 50, 34, 18), (112, 164, 66, 32, 34), (372, 20, 40, 60, 40), (378, 130, 34, 62, 26),
            (280, 14, 62, 26, 22), (270, 168, 70, 30, 14)]
    route = [(18, 150), (20, 112), (28, 80), (46, 73), (100, 73), (180, 73), (240, 71), (268, 74), (282, 86)]
    person, seconds, arrive, leave = (312, 108), 14, .4, .95

    def at(x, y, z=0):
        return s.p(x - 210, y - 105, z)

    s.add(f'<path d="{line([at(x, y) for x, y in ((-4, -2), (426, -2), (426, 214), (-4, 214))], True)}" fill="{tone(.1)}" stroke="{tone(.3)}"/>',
          s.grid(-214, 216, -107, 109, 21.5, .17))
    s.css.append("@keyframes q{from{transform:scale(.15);opacity:1}to{transform:scale(1);opacity:0}}.q{animation:q 2.6s ease-out infinite}.q2{animation-delay:-1.3s}"
                 "@keyframes o{to{transform:rotate(360deg)}}.o{animation:o .45s linear infinite}"
                 "@keyframes k{50%{opacity:.15}}.k{animation:k 3s ease-in-out infinite}")
    s.add(f'<g transform="{s.ground(person[0] - 210, person[1] - 105)}" fill="none" stroke="{AMBER}" stroke-width="2"><circle class="q" r="46"/><circle class="q q2" r="46"/></g>')
    rng = random.Random(6)
    for x, y, w, d, h in sorted(city, key=lambda b: s.depth(b[0] + b[2] / 2, b[1] + b[3] / 2)):
        windows = ""
        for front in (False, True):
            for u in range(1, 5):
                for z in range(6, h - 3, 8):
                    if rng.random() < .5:
                        px, py = at(x + w * u / 5, y + d, z) if front else at(x + w, y + d * u / 5, z)
                        blink = f' class="k" style="animation-delay:-{rng.random() * 3:.1f}s"' if rng.random() < .2 else ""
                        windows += f'<rect x="{px - 1:.1f}" y="{py - 3:.1f}" width="2" height="3" fill="{tone(rng.choice((.6, .75, .95)))}"{blink}/>'
        s.add(s.box(x - 210, y - 105, 0, w, d, h, .24), windows)

    lengths = [0]
    for a, b in zip(route, route[1:]):
        lengths.append(lengths[-1] + math.dist(a, b))

    def along(d):
        return tuple(track(d, [(far, p[i]) for far, p in zip(lengths, route)]) for i in (0, 1))

    radius, start = math.dist(route[-1], person), math.atan2(route[-1][1] - person[1], route[-1][0] - person[0])
    spot = at(*person)
    flight, shadow, cone = [], [], []
    for i in range(121):
        t = i / 120
        if t < arrive:
            x, y = along(smooth(0, lengths[-1], t / arrive))
        else:
            a = start + min(1, (t - arrive) / (leave + .03 - arrive)) * 4 * math.pi
            x, y = person[0] + radius * math.cos(a), person[1] + radius * math.sin(a)
        z = height * ease(t / .11) + 2 * math.sin(t * 2 * math.pi * 6)
        shown = f";opacity:{0 if t > leave + .03 else 1}"
        flight.append((t, move(at(x, y, z), shown)))
        shadow.append((t, move(at(x, y), shown)))
        cone.append((t, limb(at(x, y, z), spot, 100) + f";opacity:{1 if arrive + .03 < t < leave else 0}"))
    s.animate("f", flight, seconds, 60)
    s.animate("h", shadow, seconds, 60)
    s.animate("c", cone, seconds, 60)
    trail = [at(*along(lengths[-1] * i / 40), height * ease(lengths[-1] * i / 40 / 60)) for i in range(41)]
    dash = [(i / 40 * arrive, f"stroke-dashoffset:{n(1 - smooth(0, 1, i / 40))};opacity:1") for i in range(0, 41, 2)]
    s.css.append(".t{stroke-dasharray:1}")
    s.animate("t", dash + [(leave, "stroke-dashoffset:0;opacity:1"), (.98, "stroke-dashoffset:0;opacity:0"), (1, "stroke-dashoffset:0;opacity:0")], seconds, -3)
    s.animate("b", [(0, "opacity:0;transform:scale(2)"), (arrive, "opacity:0;transform:scale(2);animation-timing-function:ease-out"),
                    (arrive + .04, "opacity:1;transform:none"), (leave, "opacity:1;transform:none"),
                    (leave + .03, "opacity:0;transform:none"), (1, "opacity:0;transform:scale(2)")], seconds, 2)
    rotors = "".join(f'<g transform="translate({a} {b})"><circle r="8.5" fill="{CYAN}" fill-opacity=".28" stroke="{WHITE}"/>'
                     f'<path class="o" d="M-8 0H8" stroke="{WHITE}" stroke-width="1.8"/></g>' for a in (-11, 11) for b in (-11, 11))
    s.defs["cone"] = (f'<linearGradient id="cone"><stop stop-color="{AMBER}" stop-opacity=".6"/>'
                      f'<stop offset="1" stop-color="{AMBER}" stop-opacity=".1"/></linearGradient>')
    x, y = spot
    s.add(f'<circle cx="{n(x)}" cy="{n(y - 6)}" r="26" fill="{s.halo(AMBER, .6)}"/><path class="c" d="M0 0L100 -15V15z" fill="url(#cone)"/>',
          f'<g transform="translate({n(x)} {n(y)})" fill="{AMBER}"><circle cy="-15.5" r="2.9"/><path d="M-2.8-11.6h5.6v6.6h-.5V0H.3v-5h-.6v5h-2v-5h-.5z"/>'
          f'<g transform="translate(0 -8)"><g class="b">{s.brackets(14, 14)}</g></g></g>',
          f'<g class="h"><ellipse rx="13" ry="8" fill="{s.halo(CYAN, .7)}"/></g>', s.glow_line(line(trail), CYAN, 2, 'class="t" pathLength="1"'),
          f'<g class="f"><circle r="30" fill="{s.halo(CYAN, .55)}"/><g transform="{flat_plane(s)}"><path d="M-11-11L11 11M11-11L-11 11" stroke="{WHITE}" stroke-width="3"/>{rotors}</g>'
          f'<ellipse cy="1" rx="5" ry="3.6" fill="{BLUE}"/><ellipse cy="-1" rx="5" ry="3.6" fill="{WHITE}"/></g>')
    s.save("drone", "A drone crosses a 3D city to a person, locks on and circles them")


# --- robotic arm: reach, grasp, swing round, place ----------------------------------------

def arm():
    s = Scene(W, H, 206, 128, 1.12, turn=.3)
    shoulder, l1, l2, hand = 34, 74, 70, 30
    cube, seconds = 20, 10
    pick, place = (104, math.radians(-8)), (104, math.radians(152))  # reach and pan angle
    low, high = cube / 2 + 1, 54

    def pose(reach, pan, z):
        """Screen positions of elbow, wrist, gripper tip and the table below it."""
        up = z + hand - shoulder
        d = math.hypot(reach, up)
        a = math.atan2(up, reach) + math.acos((l1 ** 2 + d ** 2 - l2 ** 2) / (2 * l1 * d))

        def spot(r, h):
            return s.p(r * math.cos(pan), r * math.sin(pan), h)
        return spot(l1 * math.cos(a), shoulder + l1 * math.sin(a)), spot(reach, z + hand), spot(reach, z), spot(reach, 0)

    legs = [  # from, height, to, height, frames, jaw open, who has the cube
        (pick, high, pick, low, 12, 1, "a"), (pick, low, pick, low, 4, 0, "a"), (pick, low, pick, high, 12, 0, "held"),
        (pick, high, place, high, 30, 0, "held"), (place, high, place, low, 12, 0, "held"), (place, low, place, low, 4, 1, "b"),
        (place, low, place, high, 12, 1, "b"), (place, high, pick, high, 30, 1, "b")]
    poses = []
    for a, z0, b, z1, k, jaw, holder in legs:
        for i in range(k):
            t = ease(i / (k - 1))
            poses.append((mix(a[0], b[0], t), mix(a[1], b[1], t), mix(z0, z1, t), jaw, holder))
    count = len(poses) - 1
    rest = {key: s.p(r * math.cos(p), r * math.sin(p), cube / 2) for key, (r, p) in (("a", pick), ("b", place))}
    root = s.p(0, 0, shoulder)
    frames = {k: [] for k in "ufewhlrc"}
    for i, (reach, pan, z, jaw, holder) in enumerate(poses):
        t = i / count
        elbow, wrist, tip, below = pose(reach, pan, z)
        frames["u"].append((t, limb(root, elbow, 70)))
        frames["f"].append((t, limb(elbow, wrist, 70)))
        frames["e"].append((t, move(elbow)))
        frames["w"].append((t, move(wrist)))
        frames["h"].append((t, move(below)))
        frames["l"].append((t, f"transform:translateX({n(-11.5 - 5 * jaw)}px)"))
        frames["r"].append((t, f"transform:translateX({n(11.5 + 5 * jaw)}px)"))
        # the next cube appears while the arm swings back
        where = tip if holder == "held" else rest["a"] if i > count - 11 else rest[holder]
        frames["c"].append((t, move(where, f";opacity:{0 if count - 16 < i <= count - 6 else 1}")))
    for name, f in frames.items():
        s.animate(name, f, seconds, 36)
    s.css.append("@keyframes q{50%{opacity:.35}}.q{animation:q 2.4s ease-in-out infinite}")
    s.add(s.grid(-260, 260, -150, 150, 20, .14), s.box(-170, -62, -14, 340, 130, 14, .2), s.grid(-170, 170, -62, 68, 20, .27))
    zx, zy = place[0] * math.cos(place[1]), place[0] * math.sin(place[1])
    s.add(f'<g class="q" transform="{s.ground(zx, zy)}"><circle r="46" fill="{s.halo(AMBER, .5)}"/>'
          f'<rect x="-18" y="-18" width="36" height="36" rx="3" fill="{AMBER}" fill-opacity=".18" stroke="{AMBER}" stroke-width="2.2"/></g>')
    # the overhead camera and what it sees
    px, py = pick[0] * math.cos(pick[1]), pick[0] * math.sin(pick[1])
    eye = s.p(px, py - 30, 112)
    s.defs["eye"] = (f'<linearGradient id="eye" x2="0" y2="1"><stop stop-color="{CYAN}" stop-opacity=".4"/>'
                     f'<stop offset="1" stop-color="{CYAN}" stop-opacity=".03"/></linearGradient>')
    view = [s.p(px + dx, py + dy) for dx, dy in ((-40, 26), (40, 26), (40, -34))]
    s.add(f'<path d="{line([eye] + view, True)}" fill="url(#eye)"/><path d="M{n(eye[0])} {n(eye[1])}V-5" stroke="{tone(.45)}" stroke-width="3"/>',
          s.box(px - 13, py - 40, 110, 26, 20, 12, .6), f'<g class="h"><ellipse rx="24" ry="15" fill="{BACK}" opacity=".55"/></g>')
    ox, oy = s.p(0, 0)
    s.add(f'<g class="c"><circle r="27" fill="{s.halo(AMBER, .45)}"/><g transform="translate({n(-ox)} {n(-oy)})">'
          f'{s.box(-cube / 2, -cube / 2, -cube / 2, cube, cube, cube, colour=AMBER)}</g></g>', s.box(-24, -24, 0, 48, 48, 8, .36))
    for z in range(8, shoulder, 2):  # the turntable, as a stack of discs
        s.add(f'<circle transform="{s.ground(0, 0, z)}" r="{17 if z < 28 else 15}" fill="{tone(.2 + z / 90)}"/>')
    s.defs["tube"] = (f'<linearGradient id="tube" x2="0" y2="1"><stop stop-color="{tone(.85)}"/><stop offset=".45" stop-color="{tone(.55)}"/>'
                      f'<stop offset="1" stop-color="{tone(.3)}"/></linearGradient>')

    def joint(r):
        return f'<circle r="{r}" fill="{tone(.42)}" stroke="{tone(.8)}" stroke-width="1.4"/><circle r="{n(r * .42)}" fill="{WHITE}"/>'

    s.add('<g class="u"><rect y="-9" width="70" height="18" fill="url(#tube)"/></g>', f'<g transform="translate({n(root[0])} {n(root[1])})">{joint(13)}</g>',
          '<g class="f"><rect y="-7" width="70" height="14" fill="url(#tube)"/></g>', f'<g class="e">{joint(11)}</g>',
          f'<g class="w"><rect x="-6" width="12" height="11" fill="{tone(.5)}"/><rect x="-19" y="8" width="38" height="6" rx="2" fill="{tone(.8)}"/>'
          f'<g class="l"><rect x="-4.5" y="12" width="4.5" height="19" rx="1" fill="{WHITE}"/></g>'
          f'<g class="r"><rect y="12" width="4.5" height="19" rx="1" fill="{WHITE}"/></g>{joint(8)}</g>')
    s.save("arm", "A 3D robotic arm picks up a glowing cube, swings round and places it on its target")


# --- GNSS Sentinel: raw GPS wanders off, the trusted estimate stays on the trail ----------

def gnss():
    s = Scene(W, H, 208, 126, 1, turn=.22, tilt=.68)
    hills = [(-120, -78, 50, 34), (-30, -104, 62, 40), (70, -80, 70, 36), (165, -96, 48, 38), (-205, -40, 44, 34), (205, -28, 34, 30),
             (-90, 92, 15, 26), (60, 96, 12, 30)]

    def trail_y(x):
        return 20 * math.sin(x / 48)

    def ground(x, y):
        return .7 * sum(h * math.exp(-((x - a) ** 2 + (y - b) ** 2) / (2 * r * r)) for a, b, h, r in hills)

    for y in range(-130, 131, 9):  # ridge lines, far to near, each hiding what is behind it
        top = [(x, ground(x, y)) for x in range(-280, 281, 9)]
        pts = [s.p(x, y, h) for x, h in top]
        peak = min(1, max(h for _, h in top) / 46)
        s.add(f'<path d="{line(pts + [(pts[-1][0], 260), (pts[0][0], 260)], True)}" fill="{blend(BACK, tone(.16), peak)}" stroke="{tone(.2 + .3 * peak)}"/>')
    count, seconds, run = 91, 13, .9
    rng = random.Random(3)
    share = [i / (count - 1) for i in range(count)]
    xs = [mix(-165, 160, t) for t in share]
    spots = [s.p(x, trail_y(x), ground(x, trail_y(x))) for x in xs]
    drift = [track(t, [(0, 0), (.32, 0), (.66, 50), (.77, 50), (.81, 0), (1, 0)]) for t in share]
    trust = [track(t, [(0, 1), (.36, 1), (.46, 0), (.82, 0), (.92, 1), (1, 1)]) for t in share]
    trail = line(spots)
    s.add(s.glow_line(trail, tone(.25), 7))
    s.animate("v", [(t * run, move(p)) for t, p in zip(share, spots)][::2] + [(1, move(spots[-1]))], seconds, 22)
    s.animate("m", [(t * run, f"width:{n(p[0])}px") for t, p in zip(share, spots)][::2] + [(1, f"width:{n(spots[-1][0])}px")], seconds, 22)
    s.defs["seen"] = f'<clipPath id="seen"><rect class="m" height="{H}"/></clipPath>'
    dots = ""
    for i in range(1, count, 2):
        x, y = xs[i] + rng.gauss(0, 2.4), trail_y(xs[i]) + rng.gauss(0, 2.6) + drift[i]
        px, py = s.p(x, y, ground(x, y) + 2)
        dots += f'<rect x="{px - 2.2:.1f}" y="{py - 2.2:.1f}" width="4.4" height="4.4" rx="1"/>'
    s.add(f'<g clip-path="url(#seen)">{s.glow_line(trail, CYAN, 2.6)}<g fill="{AMBER}">{dots}</g></g>')
    s.css.append("@keyframes q{from{transform:scale(.3);opacity:.9}to{transform:scale(1);opacity:0}}.q{animation:q 1.8s ease-out infinite}"
                 "@keyframes o{50%{transform:translateY(-3px)}}.o{animation:o 4s ease-in-out infinite}")
    # satellites and their beams; three of them are cut off while GPS cannot be trusted
    sky = [(52, 26, True), (132, 16, False), (214, 24, True), (298, 14, True), (374, 30, False)]
    moments = list(zip(share, spots, trust))[::3]
    for i, (a, b, blocked) in enumerate(sky):
        beam = []
        for t, p, sure in moments:
            level = sure if blocked else .35 + .65 * sure
            beam.append((t * run, limb((a, b), (p[0], p[1] - 9), 100) + f";opacity:{n(.06 + .62 * level)}"))
        s.animate(f"b{i}", beam + [(1, beam[-1][1])], seconds, 2)
        s.add(f'<path class="b{i}" d="M0 0H100" stroke="{CYAN}" stroke-width="1.3"/>')
    for i, (a, b, _) in enumerate(sky):
        s.add(f'<g transform="translate({a} {b}) rotate({-24 + i * 12})"><g class="o" style="animation-delay:-{i * .8:.1f}s"><circle r="17" fill="{s.halo(CYAN, .5)}"/>'
              f'<rect x="-14" y="-3.5" width="28" height="7" fill="{BLUE}" stroke="{CYAN}" stroke-width=".8"/><rect x="-4" y="-5" width="8" height="10" rx="1.5" fill="{WHITE}"/></g></g>')
    s.animate("y", [(t * run, f"opacity:{n(v)}") for t, _, v in moments] + [(1, "opacity:1")], seconds, 2)
    s.animate("x", [(t * run, f"opacity:{n(1 - v)}") for t, _, v in moments] + [(1, "opacity:0")], seconds, 2)

    def ring(c):
        return (f'<circle r="46" fill="{s.halo(c, .5)}"/><circle r="26" fill="none" stroke="{c}" stroke-width="3"/>'
                f'<circle class="q" r="46" fill="none" stroke="{c}" stroke-width="2"/>')

    ox, oy = s.p(0, 0)
    wheels = "".join('<circle cx="{}" cy="{}" r="4" fill="{}" stroke="{}" stroke-width="1.2"/>'.format(*map(n, s.p(x, 9, 4)), BACK, CYAN) for x in (-8, 8))
    s.add(f'<g class="v"><g transform="{flat_plane(s)}"><g class="y">{ring(CYAN)}</g><g class="x">{ring(AMBER)}</g></g>'
          f'<g transform="translate({n(-ox)} {n(-oy)})">{s.box(-13, -8, 3, 26, 16, 8, .7)}{s.box(-5, -5, 11, 12, 10, 5, .95)}{wheels}</g></g>')
    s.save("gnss", "A rover crosses 3D hills. Satellite beams fade and raw GPS drifts away, but its own estimate stays on the trail")


# --- Parali Setu: straw bales go from the field to the plant ------------------------------

def parali():
    s = Scene(W, H, 206, 116, .9, turn=.3)
    seconds, road = 13, 46
    ox, oy = s.p(0, 0)

    def shape(points):
        return line([s.p(*q) for q in points], True)

    def centred(inner):
        return f'<g transform="translate({n(-ox)} {n(-oy)})">{inner}</g>'

    def bale(x, y, z=0):
        a, b = s.p(x, y, z)
        return f'<use href="#bale" x="{n(a)}" y="{n(b)}"/>'

    twine = "".join(f'<path d="{line([s.p(x, -7, 12), s.p(x, 7, 12), s.p(x, 7, 0)])}" stroke="{BACK}" stroke-opacity=".5" fill="none" stroke-width="1.2"/>' for x in (-4, 4))
    s.defs["bale"] = f'<g id="bale">{centred(s.box(-10, -7, 0, 20, 14, 12, colour=AMBER) + twine)}</g>'
    s.add(s.grid(-300, 300, -160, 160, 20, .14), f'<path d="{shape([(-215, -78), (-70, -78), (-70, 20), (-215, 20)])}" fill="{AMBER}" opacity=".08"/>')
    rng, stubble = random.Random(2), ""
    for y in range(-72, 20, 10):
        for x in range(-208, -72, 8):
            a, b = s.p(x, y)
            stubble += f"M{a:.0f} {b:.0f}l{rng.uniform(-1.6, 1.6):.1f} {-rng.uniform(4, 8):.1f}"
    s.add(f'<path d="{stubble}" stroke="{AMBER}" stroke-width="1.1" opacity=".6"/>')
    far, near = [s.p(x, road - 17) for x in (-330, 330)], [s.p(x, road + 17) for x in (330, -330)]
    s.add(f'<path d="{line(far + near, True)}" fill="{tone(.13)}"/>', s.glow_line(line(far) + line(near), tone(.4), 1.1),
          f'<path d="{line([s.p(-330, road), s.p(330, road)])}" stroke="{tone(.6)}" stroke-width="1.4" stroke-dasharray="12 12"/>',
          bale(-98, -52), bale(-176, -50), bale(-150, -20), bale(-124, -20), bale(-137, -20, 12))
    # the plant: hall, saw-tooth roof, chimneys, and windows that light up after a delivery
    s.add(s.box(70, -76, 0, 130, 70, 42, .3))
    for x in range(70, 190, 33):
        s.add(f'<g stroke="{tone(.6)}" stroke-width=".8" stroke-linejoin="round"><path d="{shape([(x, -76, 60), (x, -6, 60), (x + 31, -6, 42), (x + 31, -76, 42)])}" fill="{tone(.26)}"/>'
              f'<path d="{shape([(x, -6, 42), (x, -6, 60), (x + 31, -6, 42)])}" fill="{tone(.36)}"/></g>')
    s.add(s.box(142, -66, 42, 12, 12, 48, .36), s.box(168, -66, 42, 15, 15, 62, .4))
    s.css.append(f"@keyframes g{{0%,44%{{opacity:.12}}54%,82%{{opacity:1}}96%,100%{{opacity:.12}}}}.g{{animation:g {seconds}s linear infinite}}"
                 "@keyframes s{from{transform:scale(.4);opacity:.55}to{transform:translate(16px,-42px) scale(1.7);opacity:0}}.s{opacity:0;animation:s 4s linear infinite}")
    s.add(f'<g class="g" fill="{AMBER}">' + "".join(f'<path d="{shape([(x, -6, 14), (x + 16, -6, 14), (x + 16, -6, 30), (x, -6, 30)])}"/>' for x in (80, 106, 132, 158)) + "</g>")
    a, b = s.p(175, -58, 106)
    s.add(f'<g transform="translate({n(a)} {n(b)})" fill="{tone(.5)}">' + "".join(f'<circle class="s" style="animation-delay:-{i * 1.33:.2f}s" r="10"/>' for i in range(3)) + "</g>")

    left, right, drive, stop, back, home = -112, 128, .12, .42, .56, .88
    spots = []
    for i in range(61):
        t = i / 60
        if t < drive or t >= home:
            x = left
        elif t < stop:
            x = smooth(left, right, (t - drive) / (stop - drive))
        else:
            x = right if t < back else smooth(right, left, (t - back) / (home - back))
        spots.append((t, move(s.p(x, road))))
    s.animate("v", spots, seconds, 16)
    s.animate("e", [(0, "opacity:1"), (back - .01, "opacity:1"), (back + .01, "opacity:0"), (home + .01, "opacity:0"), (home + .03, "opacity:1"), (1, "opacity:1")], seconds)
    s.animate("i", [(0, "opacity:0"), (back - .01, "opacity:0"), (back + .01, "opacity:1"), (home + .01, "opacity:1"), (home + .03, "opacity:0"), (1, "opacity:0")], seconds)

    def truck(way):
        def wheels(y):
            return "".join('<circle cx="{}" cy="{}" r="6" fill="{}" stroke="{}" stroke-width="1.6"/>'.format(*map(n, s.p(x * way, y, 6)), BACK, CYAN) for x in (-24, 24))
        bed, cab = s.box(min(-38 * way, 12 * way), -13, 8, 50, 26, 5, .5), s.box(min(14 * way, 34 * way), -13, 8, 20, 26, 25, .72)
        glass = [(16 * way, 13, 21), (32 * way, 13, 21), (32 * way, 13, 30), (16 * way, 13, 30)]
        lamp = s.p(35 * way, 6, 13)
        light = (f'<path d="{line([lamp, s.p(120 * way, -16), s.p(120 * way, 26)], True)}" fill="{WHITE}" opacity=".1"/>'
                 f'<circle cx="{n(lamp[0])}" cy="{n(lamp[1])}" r="9" fill="{s.halo(WHITE, .9)}"/>')
        return centred(wheels(-10) + (bed + cab if way > 0 else cab + bed) + f'<path d="{shape(glass)}" fill="{BACK}"/>' + wheels(13) + light)

    load = ""
    for i, (x, z) in enumerate(((-26, 13), (-2, 13), (-14, 25))):
        on, off = .015 + i * .03, .44 + i * .03
        before, after = "opacity:0;transform:translate(-26px,-22px)", "opacity:0;transform:translate(6px,-30px)"
        s.animate(f"b{i}", [(0, before), (on, before + ";animation-timing-function:ease-out"), (on + .035, "opacity:1;transform:none"),
                            (off, "opacity:1;transform:none;animation-timing-function:ease-in"), (off + .035, after), (1, after)], seconds, 2)
        a, b = s.p(x, 0, z)
        load += f'<g class="b{i}"><use href="#bale" x="{n(a - ox)}" y="{n(b - oy)}"/></g>'
    s.add(f'<g class="v"><ellipse rx="52" ry="20" cy="3" fill="{BACK}" opacity=".5"/><g class="e">{truck(1)}</g><g class="i">{truck(-1)}</g>{load}</g>')
    s.save("parali", "A truck carries glowing straw bales from a field to a 3D biomass plant, which lights up")


# --- movie agent: check every free block of three seats and keep the best -----------------

def seats():
    s = Scene(W, H, 207, 122, 1.04, turn=.2, tilt=.74)
    rows, cols, aisle, want, seconds = 6, 16, 4, 3, 10
    rng = random.Random(8)
    taken = {(r, c) for r in range(rows) for c in range(cols) if rng.random() < .24 + r * .03}
    taken = taken - {(3, 8), (3, 9), (3, 10)} | {(3, 7), (3, 11)}

    def spot(r, c):
        return -143 + c * 17 + (16 if c >= aisle else 0), -44 + r * 22, r * 7

    # the screen and the light it throws on the floor
    s.defs["film"] = (f'<linearGradient id="film" x2="1" y2="1"><stop stop-color="{BLUE}"/><stop offset=".5" stop-color="{CYAN}"/>'
                      f'<stop offset="1" stop-color="{WHITE}"/></linearGradient>')
    s.css.append("@keyframes k{0%,100%{opacity:.75}22%{opacity:1}37%{opacity:.6}58%{opacity:.95}80%{opacity:.68}}.k{animation:k 5s ease-in-out infinite}")
    x, y = s.p(0, -92, 45)
    screen = line([s.p(*q) for q in ((-112, -92, 12), (112, -92, 12), (112, -92, 78), (-112, -92, 78))], True)
    spill = line([s.p(*q) for q in ((-112, -92, 12), (112, -92, 12), (165, 10), (-165, 10))], True)
    s.add(s.grid(-300, 300, -160, 160, 22, .12), f'<g class="k"><ellipse cx="{n(x)}" cy="{n(y)}" rx="210" ry="95" fill="{s.halo(CYAN, .5)}"/>'
          f'<path d="{screen}" fill="url(#film)"/><path d="{spill}" fill="{CYAN}" opacity=".13"/></g>')
    ox, oy = s.p(0, 0)

    def seat(key, v, colour=None, occupied=False):
        a, b = s.p(6, 3, 22)
        head = f'<circle cx="{n(a)}" cy="{n(b)}" r="4.6" fill="{tone(.3)}"/>' if occupied else ""
        s.defs[key] = (f'<g id="{key}"><g transform="translate({n(-ox)} {n(-oy)})">{s.box(0, -5, 0, 13, 11, 6, v, colour, False)}'
                       f'{head}{s.box(0, 6, 0, 13, 4, 16, v, colour)}</g></g>')

    seat("free", .55)
    seat("gone", .14, occupied=True)
    seat("mine", 1, AMBER)

    def put(key, r, c):
        a, b = s.p(*spot(r, c))
        return f'<use href="#{key}" x="{n(a)}" y="{n(b)}"/>'

    options = [(abs(r - 3) * 2 + abs(c + want / 2 - (aisle + cols) / 2), r, c) for r in range(rows) for c in range(cols - want + 1)
               if not c < aisle < c + want and not any((r, c + k) in taken for k in range(want))]
    _, best_row, best_col = min(options)
    scan, order = .6, sorted((r, c) for _, r, c in options)
    for r in range(rows):
        x0, y0, z0 = spot(r, 0)
        if z0:
            s.add(s.box(x0 - 8, y0 - 10, 0, 17 * cols + 30, 22, z0, .13, edge=False))
        s.add(*(put("gone" if (r, c) in taken else "free", r, c) for c in range(cols)))
        if r == best_row:
            s.add('<g class="w">', *(put("mine", r, best_col + k) for k in range(want)), "</g>")

    def middle(r, c):
        x0, y0, z0 = spot(r, c)
        return s.p(x0 + 23.5, y0 + 2, z0 + 10)

    frame = line([(a - ox, b - oy) for a, b in (s.p(*q) for q in ((-28, 0, -15), (28, 0, -15), (28, 0, 15), (-28, 0, 15)))], True)
    frames = []
    for i, (r, c) in enumerate(order):
        frames += [((i + late) / len(order) * scan, move(middle(r, c))) for late in (0, .75)]
    x, y = middle(best_row, best_col)
    s.animate("s", frames + [(scan + .04, move((x, y))), (1, move((x, y)))], seconds, -1)
    s.animate("w", [(0, "opacity:0"), (scan + .03, "opacity:0"), (scan + .07, "opacity:1"), (.95, "opacity:1"), (1, "opacity:0")], seconds, 2)
    s.css.append("@keyframes q{50%{opacity:.4}}.q{animation:q 2s ease-in-out infinite}")
    s.add(f'<g class="w"><ellipse class="q" cx="{n(x)}" cy="{n(y)}" rx="58" ry="36" fill="{s.halo(AMBER, .6)}"/></g>',
          f'<g class="s">{s.glow_line(frame, WHITE, 1.8)}</g>')
    s.save("seats", "A 3D cinema: every free block of three seats is checked and the best one lights up")


if __name__ == "__main__":
    for scene in (swarm, drone, arm, gnss, parali, seats):
        scene()

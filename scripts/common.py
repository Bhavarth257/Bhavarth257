"""Colours, 3D projection and animation helpers shared by the banner and the scenes."""

import math
import re
from pathlib import Path

ASSETS = Path(__file__).parent.parent / "assets"

BACK, FLOOR = "#030918", "#0b1a3a"
RAMP = ["#1a2fa8", "#2f6dff", "#2bff77", "#f5ff9e"]  # deep blue, blue, neon green, pale yellow
YELLOW = "#ffd60a"                                    # whatever the robots are looking for


def n(value):
    """Short number: 12.50 -> 12.5, 3.00 -> 3."""
    text = f"{value:.2f}".rstrip("0").rstrip(".")
    return "0" if text in ("", "-0") else text


def mix(a, b, t):
    return a + (b - a) * t


def blend(a, b, t):
    """Mix two #rrggbb colours."""
    pairs = [(int(a[i:i + 2], 16), int(b[i:i + 2], 16)) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(mix(x, y, t)):02x}" for x, y in pairs)


def tone(v):
    """Colour for a brightness: below 0.25 it sinks into the background."""
    v = min(1, max(0, v))
    if v < .25:
        return blend(BACK, RAMP[0], v / .25)
    x = (v - .25) / .75 * 3
    i = min(2, int(x))
    return blend(RAMP[i], RAMP[i + 1], x - i)


def ease(t):
    """Slow start, slow finish."""
    t = min(1, max(0, t))
    return 4 * t ** 3 if t < .5 else 1 - (2 - 2 * t) ** 3 / 2


def keyframes(name, frames):
    """frames: list of (share of the cycle 0..1, css declarations)."""
    return f"@keyframes {name}{{" + "".join(f"{n(t * 100)}%{{{css}}}" for t, css in frames) + "}"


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


def move(p, extra=""):
    return f"transform:translate({n(p[0])}px,{n(p[1])}px){extra}"


def limb(a, b, length):
    """Lay a horizontal part of this length from a to b."""
    return (f"transform:translate({n(a[0])}px,{n(a[1])}px) rotate({n(math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])))}deg)"
            f" scaleX({n(math.dist(a, b) / length)})")


def line(points, close=False):
    return "M" + "L".join(f"{n(x)} {n(y)}" for x, y in points) + ("z" if close else "")


class Scene:
    """Collects the parts of one SVG and projects 3D points: x right, y towards you, z up."""

    def __init__(self, width, height, cx, cy, scale=1, turn=.4, tilt=.72):
        self.width, self.height, self.cx, self.cy, self.scale = width, height, cx, cy, scale
        self.cos, self.sin = math.cos(turn), math.sin(turn)
        self.flat, self.up = math.sin(tilt), math.cos(tilt)
        self.css, self.defs, self.body = [], {}, []

    def p(self, x, y, z=0):
        a, b = x * self.cos - y * self.sin, x * self.sin + y * self.cos
        return self.cx + a * self.scale, self.cy + (b * self.flat - z * self.up) * self.scale

    def ground(self, x, y, z=0):
        """SVG transform that lays a flat drawing on the floor at this point."""
        s = self.scale
        return "matrix({})".format(" ".join(n(v) for v in (
            s * self.cos, s * self.sin * self.flat, -s * self.sin, s * self.cos * self.flat, *self.p(x, y, z))))

    def upright(self, y):
        """SVG transform for a side view (x right, y down) standing at this depth."""
        s = self.scale
        return "matrix({})".format(" ".join(n(v) for v in (
            s * self.cos, s * self.sin * self.flat, 0, s * self.up, *self.p(0, y))))

    def add(self, *parts):
        self.body += parts

    def animate(self, name, frames, seconds, still=0, timing="linear"):
        # turn the short way round: 179 -> -179 degrees must not become a full spin back
        last = None
        for i, (t, css) in enumerate(frames):
            found = re.search(r"rotate\((-?[\d.]+)deg\)", css)
            if found:
                angle = float(found[1])
                last = angle if last is None else last + (angle - last + 180) % 360 - 180
                frames[i] = t, css.replace(found[0], f"rotate({n(last)}deg)")
        self.css.append(keyframes(name, frames)
                        + f".{name}{{{frames[still][1]};animation:{name} {n(seconds)}s {timing} infinite}}")

    def fade(self, top, bottom):
        key = f"f{round(top * 100)}_{round(bottom * 100)}"
        self.defs[key] = (f'<linearGradient id="{key}" x2="0" y2="1"><stop stop-color="{tone(top)}"/>'
                          f'<stop offset="1" stop-color="{tone(bottom)}"/></linearGradient>')
        return f"url(#{key})"

    def halo(self, colour, strength=.6):
        key = f"h{colour[1:]}{round(strength * 100)}"
        self.defs[key] = (f'<radialGradient id="{key}"><stop stop-color="{colour}" stop-opacity="{strength}"/>'
                          f'<stop offset=".35" stop-color="{colour}" stop-opacity="{n(strength * .35)}"/>'
                          f'<stop offset="1" stop-color="{colour}" stop-opacity="0"/></radialGradient>')
        return f"url(#{key})"

    def glow_line(self, d, colour, width=2, extra=""):
        return "".join(f'<path {extra} d="{d}" fill="none" stroke="{colour}" stroke-width="{n(width * w)}" '
                       f'stroke-opacity="{o}" stroke-linecap="round" stroke-linejoin="round"/>' for w, o in ((5, .1), (2.6, .22), (1, 1)))

    def box(self, x, y, z, w, d, h, v=.3, colour=None, edge=True):
        """A lit block: bright top, gradient front, darker side."""
        side = x + w if self.sin > 0 else x  # only one of the two sides faces the viewer
        def face(points, fill, line_colour=None):
            stroke = f' stroke="{line_colour}" stroke-width=".8" stroke-linejoin="round"' if line_colour else ""
            return f'<path d="{line([self.p(*q) for q in points], True)}" fill="{fill}"{stroke}/>'
        if colour:
            fills = colour, blend(colour, BACK, .3), blend(colour, BACK, .55)
        else:
            fills = tone(v), self.fade(v * .85, v * .3), self.fade(v * .5, v * .15)
        rim = (blend(colour, "#ffffff", .4) if colour else tone(v + .25)) if edge else None
        return (face([(side, y, z), (side, y + d, z), (side, y + d, z + h), (side, y, z + h)], fills[2])
                + face([(x, y + d, z), (x + w, y + d, z), (x + w, y + d, z + h), (x, y + d, z + h)], fills[1])
                + face([(x, y, z + h), (x + w, y, z + h), (x + w, y + d, z + h), (x, y + d, z + h)], fills[0], rim))

    def depth(self, x, y):
        return x * self.sin + y * self.cos

    def grid(self, x0, x1, y0, y1, step, v=.2):
        d = ""
        for i in range(int((x1 - x0) / step) + 1):
            d += line([self.p(x0 + i * step, y0), self.p(x0 + i * step, y1)])
        for i in range(int((y1 - y0) / step) + 1):
            d += line([self.p(x0, y0 + i * step), self.p(x1, y0 + i * step)])
        return f'<path d="{d}" stroke="{tone(v)}" stroke-width=".8" fill="none"/>'

    def brackets(self, w, h, width=2.4):
        arm = min(w, h) * .55
        d = "".join(f"M{n(a * w)} {n(b * (h - arm))}V{n(b * h)}H{n(a * (w - arm))}" for a in (-1, 1) for b in (-1, 1))
        return f'<path d="{d}" fill="none" stroke="{YELLOW}" stroke-width="{width}"/>'

    def save(self, name, title):
        ASSETS.mkdir(exist_ok=True)
        # Without animation every scene must still show its finished state.
        still = "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"
        w, h = self.width, self.height
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img">'
               f'<title>{title}</title><style>{"".join(self.css)}{still}</style><defs>{"".join(self.defs.values())}'
               f'<radialGradient id="sky" cy=".6" r=".75"><stop stop-color="{FLOOR}"/><stop offset="1" stop-color="{BACK}"/></radialGradient>'
               f'<clipPath id="frame"><rect width="{w}" height="{h}" rx="10"/></clipPath></defs>'
               f'<g clip-path="url(#frame)"><rect width="{w}" height="{h}" fill="url(#sky)"/>{"".join(self.body)}</g></svg>')
        (ASSETS / f"{name}.svg").write_text(svg, encoding="utf-8")
        print(f"{name}.svg: {len(svg) / 1024:.0f} KB")

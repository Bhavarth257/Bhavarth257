"""One looping 3D scene per project, drawn from how the project works.

    python scripts/scenes.py
"""

import math
import random

from common import AMBER, BACK, RAMP, Scene, line, mix, move, n, tone
from arm import arm
from drone import drone
from gnss import gnss
from seats import seats
from swarm import swarm

W, H = 420, 210
BLUE, GREEN, WHITE = RAMP[1:]


def smooth(a, b, t):
    return mix(a, b, t * t * (3 - 2 * t))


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
            return "".join('<circle cx="{}" cy="{}" r="6" fill="{}" stroke="{}" stroke-width="1.6"/>'.format(*map(n, s.p(x * way, y, 6)), BACK, GREEN) for x in (-24, 24))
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


if __name__ == "__main__":
    for scene in (swarm, drone, arm, gnss, parali, seats):
        scene()

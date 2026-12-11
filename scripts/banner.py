"""The banner: three robots drive through the dark and raise the walls of a 3D map,
which spell BHAVARTH KOKANE.

    python scripts/banner.py

The loop opens with the whole name standing. Later the walls drop and rise again, each one
when a robot comes within lidar range of it. The walls are stacks of flat layers, so turning every layer
by the same small angle turns the whole map in 3D.
"""

import math

from common import YELLOW, BACK, RAMP, Scene, ease, keyframes, mix, n, tone

W, H = 840, 300
MIDDLE = (420, 152)
COLS, ROWS = 116, 41
TILT = .86              # how far we look down on the map
LAYERS, LIFT = 3, 5.7   # wall height in layers, and pixels per layer; few layers keep it fast
RANGE = 14.5            # lidar range in cells
GROUPS = 18             # walls that rise together
EXPLORE, CRUISE, LEAVE, REST = 4, 18, 2.8, .2
OPENING = EXPLORE + 1.2    # the loop starts here, with the whole name standing
SKY = "#7fd4ff"            # light blue, so the first name is as bright as the surname
CYCLE = EXPLORE + CRUISE + LEAVE + REST
LANES = (-4, 20.5, 45)

GLYPHS = {  # 11 x 17 cells as boxes (x0, y0, x1, y1)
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


def at(x, y):
    """Screen position of a floor cell, with a little perspective."""
    px, py = (x - COLS / 2) * 6.25, (y - ROWS / 2) * 6.7
    s = 1000 / (1000 - py * math.cos(TILT))
    return MIDDLE[0] + px * s, MIDDLE[1] + py * math.sin(TILT) * s


def robot(lane, share):
    """Robots cross the map in alternating directions."""
    return (mix(124, -8, share) if lane == 1 else mix(-8, 124, share)), LANES[lane]


def share(t):
    """How far along their lanes the robots are at time t."""
    if t < EXPLORE:
        return ease(t / EXPLORE)
    if t < EXPLORE + CRUISE:  # there and back while the name is up
        return .5 + .5 * math.cos((t - EXPLORE) / CRUISE * 2 * math.pi)
    return 1 - ease((t - EXPLORE - CRUISE) / LEAVE)


def build_cells():
    cells = set()
    for word, left, top in (("BHAVARTH", 0, 0), ("KOKANE", 15, 24)):
        for i, char in enumerate(word):
            for x0, y0, x1, y1 in GLYPHS[char]:
                cells |= {(left + 15 * i + x, top + y) for x in range(x0, x1) for y in range(y0, y1)}
    return cells


def found_at(cell):
    for step in range(101):
        if any(math.hypot(x - cell[0], y - cell[1]) < RANGE for x, y in (robot(i, step / 100) for i in range(3))):
            return step / 100
    raise ValueError(f"no robot ever sees {cell}")


def quads(cells):
    """Cover the cells with as few four-cornered pieces as possible; they overlap a hair to hide the seams."""
    left, d = set(cells), ""
    while left:
        x, y = min(left, key=lambda c: (c[1], c[0]))
        best = None
        wide, tall = 1, 0
        while (x + wide, y) in left:
            wide += 1
        while wide and (x, y + tall) in left:  # grow downwards, narrowing when a row is shorter
            run = 0
            while run < wide and (x + run, y + tall) in left:
                run += 1
            wide, tall = run, tall + 1
            if best is None or wide * tall > best[0] * best[1]:
                best = wide, tall
        wide, tall = best
        left -= {(x + a, y + b) for a in range(wide) for b in range(tall)}
        e = .07
        corners = [at(x - e, y - e), at(x + wide + e, y - e), at(x + wide + e, y + tall + e), at(x - e, y + tall + e)]
        d += "M" + "L".join(f"{a:.1f} {b:.1f}" for a, b in corners) + "z"
    return d


def main():
    scene = Scene(W, H, *MIDDLE)
    cells = build_cells()
    groups = {}
    for cell in cells:
        groups.setdefault(round(found_at(cell) * GROUPS), set()).add(cell)
    times = [i * CYCLE / 1200 for i in range(1201)]
    for g, members in groups.items():
        seen = g / GROUPS
        rise = next(t for t in times if share(t) >= seen)
        fall = next(t for t in times if t >= EXPLORE + CRUISE and share(t) <= seen)
        low = f"transform:translateY(calc(var(--k)*{LIFT}px))"
        f = lambda t: t / CYCLE
        rise, fall = max(rise, .02), min(fall, CYCLE - .6)
        scene.css.append(keyframes(f"w{g}", [
            (0, f"opacity:0;{low}"), (f(rise), f"opacity:0;{low};animation-timing-function:cubic-bezier(.2,.7,.3,1)"),
            (f(rise + .05), f"opacity:1;{low};animation-timing-function:cubic-bezier(.2,.7,.3,1)"),
            (f(rise + .45), f"opacity:1;transform:translateY(calc(var(--k)*-.35px));animation-timing-function:ease-in-out"),
            (f(rise + .8), "opacity:1;transform:none"), (f(fall), "opacity:1;transform:none;animation-timing-function:ease-in"),
            (f(fall + .5), f"opacity:0;{low}"), (1, f"opacity:0;{low}")]) + f".w{g}{{animation:w{g} {CYCLE}s linear infinite}}")
        scene.css.append(keyframes(f"z{g}", [
            (0, "opacity:0"), (f(rise), "opacity:0"), (f(rise + .06), "opacity:1;animation-timing-function:ease-out"),
            (f(rise + 1.5), "opacity:0"), (1, "opacity:0")]) + f".z{g}{{opacity:0;animation:z{g} {CYCLE}s linear infinite}}")
        scene.defs[f"g{g}"] = f'<path id="g{g}" d="{quads(members)}"/>'

    flat = math.sin(TILT)
    sway = []
    for i in range(33):
        a = .085 * math.sin(i / 32 * 2 * math.pi)
        sway.append((i / 32, f"transform:matrix({math.cos(a):.4f},{math.sin(a) * flat:.4f},{-math.sin(a) / flat:.4f},{math.cos(a):.4f},0,0)"))
    scene.animate("y", sway, CYCLE)
    turn = lambda inner: (f'<g transform="translate({MIDDLE[0]} {MIDDLE[1]})"><g class="y"><g transform="translate(-{MIDDLE[0]} -{MIDDLE[1]})">{inner}</g></g></g>')

    top = " ".join(f"{v:.0f}" for v in (at(0, 0)[1], at(0, ROWS)[1])).split()
    scene.defs["face"] = (f'<linearGradient id="face" gradientUnits="userSpaceOnUse" x1="0" x2="0" y1="{top[0]}" y2="{top[1]}">'
                          f'<stop stop-color="{SKY}"/><stop offset=".12" stop-color="{SKY}"/><stop offset=".44" stop-color="{RAMP[2]}"/><stop offset=".66" stop-color="{RAMP[2]}"/><stop offset="1" stop-color="{RAMP[3]}"/></linearGradient>')
    d = "".join(f"M{a[0]:.0f} {a[1]:.0f}L{b[0]:.0f} {b[1]:.0f}" for a, b in
                [(at(x, -14), at(x, 56)) for x in range(-34, 152, 6)] + [(at(-34, y), at(150, y)) for y in range(-14, 57, 7)])
    floor = f'<path d="{d}" stroke="{tone(.17)}" stroke-width=".9"/>'

    # robots: floor light below the walls, bodies on top of everything
    scene.css.append("@keyframes s{to{transform:rotate(360deg)}}.s{animation:s 2.6s linear infinite}")
    pools, bodies = [], []
    for lane in range(3):
        frames = []
        for i in range(81):
            x, y = at(*robot(lane, share(i / 80 * CYCLE)))
            frames.append((i / 80, f"transform:translate({n(x)}px,{n(y)}px)"))
        scene.animate(f"r{lane}", frames, CYCLE, still=40)
        pools.append(f'<g class="r{lane}"><g transform="scale(1 {flat:.2f})"><circle r="112" fill="{scene.halo(RAMP[2], .5)}"/>'
                     f'<g class="s"><path d="M0 0L92 -20A94 94 0 0 1 92 20z" fill="{RAMP[2]}" opacity=".16"/><path d="M0 0H94" stroke="{RAMP[3]}" stroke-width="1.6" opacity=".7"/></g>'
                     f'<circle r="94" fill="none" stroke="{RAMP[2]}" stroke-opacity=".22"/></g></g>')
        hull = "".join(f'<rect x="-11" y="{n(-6 - k * 1.5)}" width="22" height="12" rx="3.5" fill="{colour}"/>'
                       for k, colour in enumerate((BACK, "#6b5600", "#b39300", YELLOW)))
        bodies.append(f'<g class="r{lane}"><circle r="30" fill="{scene.halo(YELLOW, .55)}"/>{hull}'
                      f'<ellipse cy="-6" rx="4.2" ry="3.2" fill="{BACK}"/><ellipse cy="-8" rx="4.2" ry="3.2" fill="{RAMP[3]}"/></g>')
    scene.add(turn(floor + "".join(pools)))
    order = sorted(groups)
    for k in range(LAYERS + 1):
        last = k == LAYERS
        fill = "url(#face)" if last else tone(mix(.15, .31, k / (LAYERS - 1)))
        uses = "".join(f'<use href="#g{g}" class="w{g}"/>' for g in order)
        if last:
            uses += f'<g fill="#fff">{"".join(f"""<g class="w{g}"><use href="#g{g}" class="z{g}"/></g>""" for g in order)}</g>'
        scene.add(f'<g transform="translate(0 {n(-k * LIFT)})" fill="{fill}" style="--k:{k}">{turn(uses)}</g>')
    scene.add(turn("".join(bodies)))
    scene.css.append(f"*{{animation-delay:-{OPENING}s!important}}")
    scene.save("banner", "Three robots map a dark building in 3D. Its walls rise as they pass and spell Bhavarth Kokane")


if __name__ == "__main__":
    main()

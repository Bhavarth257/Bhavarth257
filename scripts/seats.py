"""movie_agent: from a request to the best seats, even when somebody else is faster.

    python scripts/seats.py

Shows are sorted into exact, other theatre and other time, like the repository's matcher.
Then every block of side-by-side free seats is ranked with the repository's seat rules:
inside the wanted row band first, then closest to the centre, then closest to the middle
of the band, and never across an aisle. The columns over the seats show that ranking.
"""

import random

from common import YELLOW, BACK, RAMP, Scene, line, move, n, tone

BLUE, GREEN, WHITE = RAMP[1:]
RED = "#ff4d6a"
W, H = 420, 210
ROWS, COLS, AISLES = "ABCDEFGH", 14, (4, 10)      # an aisle after these seats
WANT, BAND = 3, (.4, .75)                         # three seats in the middle rows
VENUES, WINDOW, SCREEN = ["Aurora", "Galaxy"], (18 * 60, 21 * 60), "Laser"
SHOWS = [("Orbit", 18, 30, "Laser"), ("Aurora", 16, 20, "Laser"), ("Galaxy", 18, 10, "2D"),
         ("Galaxy", 19, 20, "Laser"), ("Aurora", 20, 5, "Laser"), ("Aurora", 22, 30, "Laser")]
CYCLE, TALLEST = 21, 30
CHECK, HALL, SCAN, LOCK, STOLEN, AGAIN, HELD, END = 1.6, 5.2, 6.4, 9.6, 11.5, 12.1, 13.6, 20.3


def match(show):
    """Which of the matcher's three groups a show belongs to."""
    venue, hour, minute, screen = show
    slot = WINDOW[0] <= hour * 60 + minute <= WINDOW[1] and screen == SCREEN
    if venue in VENUES and slot:
        return "exact"
    return "other theatre" if slot else "other time"


def column(seat):
    """Physical column; every aisle leaves a gap in the numbers."""
    return seat + sum(seat > a for a in AISLES)


def ranking(taken):
    """All blocks of free neighbouring seats, best first."""
    last, centre, ideal = len(ROWS) - 1, (column(1) + column(COLS)) / 2, sum(BAND) / 2
    blocks = []
    for r in range(len(ROWS)):
        part = r / last
        miss = max(BAND[0] - part, 0, part - BAND[1])
        for first in range(1, COLS - WANT + 2):
            block = [(r, c) for c in range(first, first + WANT)]
            if any(s in taken for s in block) or column(first + WANT - 1) - column(first) != WANT - 1:
                continue
            middle = (column(first) + column(first + WANT - 1)) / 2
            blocks.append(((miss, abs(middle - centre), abs(part - ideal)), block))
    return [block for _, block in sorted(blocks)]


def heights(blocks):
    """Column height of every seat: how high its best block ranks."""
    result = {}
    for i, block in enumerate(blocks):
        for seat in block:
            result.setdefault(seat, TALLEST * (1 - i / len(blocks)) ** 1.6 + 1.5)
    return result


def seats():
    rng = random.Random(369)
    taken = {(r, c) for r in range(len(ROWS)) for c in range(1, COLS + 1) if rng.random() < .3 + .02 * r}
    first = ranking(taken)
    stolen = first[0][1]                          # somebody else takes the middle seat of the best block
    second = ranking(taken | {stolen})
    best, final = first[0], second[0]
    label = lambda block: ", ".join(f"{ROWS[r]}{c}" for r, c in block)
    groups = [match(s) for s in SHOWS]
    exact = [s for s, g in zip(SHOWS, groups) if g == "exact"]
    show = min(exact, key=lambda s: (VENUES.index(s[0]), abs(s[1] * 60 + s[2] - sum(WINDOW) / 2)))
    print(f"{len(exact)} exact shows, chose {show[0]} {show[1]}:{show[2]:02d}; {len(first)} blocks, best {label(best)}; "
          f"{ROWS[stolen[0]]}{stolen[1]} taken, then {len(second)} blocks, best {label(final)}")

    s = Scene(W, H, 283, 124, .8, turn=.2, tilt=.8)
    at = lambda t: min(1, t / CYCLE)
    s.css.append("text{font:600 9px 'Segoe UI',system-ui,-apple-system,sans-serif}.big{font-size:9.5px}"
                 "@keyframes k{0%,100%{opacity:.75}22%{opacity:1}37%{opacity:.6}58%{opacity:.95}80%{opacity:.68}}.k{animation:k 4s ease-in-out infinite}"
                 "@keyframes q{50%{opacity:.4}}.q{animation:q 1.6s ease-in-out infinite}")

    def window(name, start, stop, soft=.25, low=0, high=1, extra=("", "")):
        """Visible between two moments; `extra` holds css for the hidden and the shown state."""
        off, on = f"opacity:{low}{extra[0]}", f"opacity:{high}{extra[1]}"
        frames = [(0, off), (at(start), off + ";animation-timing-function:ease-out"), (at(start + soft), on), (at(stop), on), (min(at(stop + soft), .9995), off), (1, off)]
        s.animate(name, frames, CYCLE, 2)

    # --- the hall ---------------------------------------------------------------------
    def place(r, c):
        return -126 + (column(c) - 1) * 16.5, -46 + r * 20, r * 5

    s.add(s.grid(-420, 260, -190, 190, 22, .12))
    s.defs["film"] = (f'<linearGradient id="film" x2="1" y2="1"><stop stop-color="{BLUE}"/><stop offset=".6" stop-color="{GREEN}"/><stop offset="1" stop-color="{WHITE}"/></linearGradient>')
    screen = [s.p(*q) for q in ((-112, -84, 14), (112, -84, 14), (112, -84, 84), (-112, -84, 84))]
    spill = [s.p(*q) for q in ((-112, -84, 14), (112, -84, 14), (160, 0, 0), (-160, 0, 0))]
    x, y = s.p(0, -84, 48)
    window("on", HALL, END, .8, low=.12)
    window("film", HELD + .6, END, 1.2)
    s.add(f'<g class="on"><path d="{line(screen, True)}" fill="{tone(.42)}" stroke="{tone(.7)}"/></g>'
          f'<g class="film"><g class="k"><ellipse cx="{n(x)}" cy="{n(y)}" rx="190" ry="90" fill="{s.halo(GREEN, .5)}"/><path d="{line(screen, True)}" fill="url(#film)"/><path d="{line(spill, True)}" fill="{GREEN}" opacity=".14"/></g></g>')
    ox, oy = s.p(0, 0)

    def seat(key, v, colour=None, person=False):
        a, b = s.p(6, 3, 21)
        head = f'<circle cx="{n(a)}" cy="{n(b)}" r="3.7" fill="{tone(.42)}"/>' if person else ""
        s.defs[key] = f'<g id="{key}"><g transform="translate({n(-ox)} {n(-oy)})">{s.box(0, -5, 0, 13, 10, 5, v, colour, False)}{head}{s.box(0, 5, 0, 13, 3.5, 14, v, colour)}</g></g>'

    seat("free", .66)
    seat("gone", .17, person=True)
    seat("thief", .5, RED, person=True)
    seat("mine", 1, YELLOW)

    def put(key, r, c):
        a, b = s.p(*place(r, c))
        return f'<use href="#{key}" x="{n(a)}" y="{n(b)}"/>'

    s.defs["bar"] = f'<linearGradient id="bar" x2="0" y2="1"><stop stop-color="{WHITE}"/><stop offset=".2" stop-color="{GREEN}"/><stop offset="1" stop-color="{GREEN}" stop-opacity=".12"/></linearGradient>'
    before, after = heights(first), heights(second)
    window("w1", LOCK, STOLEN + .1, .2)
    window("w2", AGAIN + .7, END, .2)
    window("th", STOLEN, END, .15)
    s.add('<g class="on">')
    for r in range(len(ROWS)):
        x0, y0, z0 = place(r, 1)
        s.add(s.box(x0 - 7, y0 - 8, -4, 16.5 * (COLS + 2) + 8, 20, z0 + 4, .14, edge=False))
        s.add(*(put("gone" if (r, c) in taken else "free", r, c) for c in range(1, COLS + 1)))
        for name, block in (("w1", best), ("w2", final)):
            if block[0][0] == r:
                s.add(f'<g class="{name}">{"".join(put("mine", *q) for q in block)}</g>')
        if stolen[0] == r:
            s.add(f'<g class="th">{put("thief", *stolen)}</g>')
        # score columns rise when the scan passes the row, and change when a seat is lost
        seen = SCAN + (LOCK - SCAN - .9) * r / (len(ROWS) - 1)
        for c in range(1, COLS + 1):
            one, two = before.get((r, c), 0), after.get((r, c), 0)
            if not one and not two:
                continue
            size = lambda h: f"transform:scaleY({h / TALLEST:.3f})"
            s.animate(f"b{r}_{c}", [(0, size(0)), (at(seen), size(0) + ";animation-timing-function:cubic-bezier(.2,.8,.3,1.2)"), (at(seen + .5), size(one)), (at(AGAIN), size(one) + ";animation-timing-function:ease-in-out"),
                                    (at(AGAIN + .6), size(two)), (at(HELD), size(two) + ";animation-timing-function:ease-in"), (at(HELD + .6), size(0)), (1, size(0))], CYCLE, 0)
            px, py, pz = place(r, c)
            a, b = s.p(px + 6.5, py, pz + 7)
            s.add(f'<g transform="translate({n(a)} {n(b)})"><rect class="b{r}_{c}" x="-2.6" y="-{TALLEST}" width="5.2" height="{TALLEST}" rx="1" fill="url(#bar)"/></g>')
    s.add("</g>")
    # the scanning line
    def edge(r):
        x0, y0, z0 = place(r, 1)
        return s.p(x0 - 8, y0, z0 + 8), s.p(x0 + 16.5 * (COLS + 2), y0, z0 + 8)
    (ax, ay), (bx, by) = edge(0)
    end = edge(len(ROWS) - 1)[0]
    s.animate("sc", [(0, "opacity:0;" + move((0, 0))), (at(SCAN - .1), "opacity:0;" + move((0, 0))), (at(SCAN), "opacity:1;" + move((0, 0))), (at(LOCK - .9), "opacity:1;" + move((end[0] - ax, end[1] - ay))),
                     (at(LOCK - .7), "opacity:0;" + move((end[0] - ax, end[1] - ay))), (1, "opacity:0;" + move((0, 0)))], CYCLE, 0)
    s.add(f'<g class="sc">{s.glow_line(line([(ax, ay), (bx, by)]), GREEN, 1.8)}</g>')
    for name, block, start, stop in (("l1", best, LOCK, STOLEN + .1), ("l2", final, AGAIN + .7, END)):
        px, py, pz = place(*block[0])
        a, b = s.p(px + 23, py + 1, pz + 9)
        window(name, start, stop, .3, extra=(";transform:scale(1.7)", ";transform:none"))
        s.add(f'<g transform="translate({n(a)} {n(b)})"><g class="{name}"><ellipse class="q" rx="42" ry="26" fill="{s.halo(YELLOW, .6)}"/>{s.brackets(25, 15, 2)}</g></g>')

    # --- the request, the shows and the status ----------------------------------------
    s.add(f'<rect x="8" y="8" width="132" height="194" rx="8" fill="{BACK}" fill-opacity=".9" stroke="{tone(.34)}" stroke-width=".8"/>')
    window("ask", .2, END)
    s.add(f'<g class="ask"><path d="M22 16H126a6 6 0 0 1 6 6V40a6 6 0 0 1-6 6H30l-8 6v-6a6 6 0 0 1-6-6V22a6 6 0 0 1 6-6z" fill="{tone(.4)}"/>'
          f'<text x="23" y="28.5" fill="{WHITE}">3 seats, middle rows</text><text x="23" y="40" fill="{WHITE}">6 to 9 pm, laser</text></g>')
    s.animate("ck", [(0, "opacity:0;transform:none"), (at(CHECK - .2), "opacity:0;transform:none")] +
              [(at(CHECK + i * .5 + d), f"opacity:1;transform:translateY({i * 17}px)") for i in range(len(SHOWS)) for d in (0, .34)] +
              [(at(CHECK + len(SHOWS) * .5), f"opacity:0;transform:translateY({(len(SHOWS) - 1) * 17}px)"), (1, "opacity:0;transform:none")], CYCLE, 0)
    s.add(f'<rect class="ck" x="13" y="59" width="122" height="15" rx="4" fill="{GREEN}" fill-opacity=".16" stroke="{GREEN}" stroke-width=".8"/>')
    colours = {"exact": GREEN, "other theatre": BLUE, "other time": tone(.3)}
    for i, ((venue, hour, minute, kind), group) in enumerate(zip(SHOWS, groups)):
        y, t = 70 + i * 17, CHECK + i * .5 + .3
        text = f'<text x="27" y="{y}">{venue}</text><text x="65" y="{y}">{hour - 12}:{minute:02d} pm</text><text x="130" y="{y}" text-anchor="end">{kind}</text>'
        window(f"u{i}", .9 + i * .08, END)
        # every show starts neutral; once checked it lights up or fades
        s.animate(f"n{i}", [(0, "opacity:.75"), (at(t), "opacity:.75"), (at(t + .15), f"opacity:{0 if group == 'exact' else .5}"), (at(END), f"opacity:{0 if group == 'exact' else .5}"), (1, "opacity:.75")], CYCLE, 2)
        window(f"g{i}", t, END, .15)
        s.add(f'<g class="u{i}"><g class="n{i}" fill="{tone(.62)}">{text}</g><g class="g{i}"><circle cx="20" cy="{y - 3}" r="2.6" fill="{colours[group]}"/>{f"""<g fill="{GREEN}">{text}</g>""" if group == "exact" else ""}</g></g>')
    y = 59 + SHOWS.index(show) * 17
    window("pk", CHECK + len(SHOWS) * .5 + .2, END, .25)
    s.add(f'<rect class="pk" x="13" y="{y}" width="122" height="15" rx="4" fill="none" stroke="{YELLOW}" stroke-width="1.5"/>')
    status = [(.2, CHECK, "Reading the request", BLUE), (CHECK, CHECK + 3.1, f"Checking {len(SHOWS)} shows", GREEN), (CHECK + 3.1, SCAN, f"{len(exact)} fit, picked {show[0]}", GREEN),
              (SCAN, LOCK, f"Ranking {len(first)} seat blocks", GREEN), (LOCK, STOLEN, f"Best: {label(best)}", YELLOW), (STOLEN, AGAIN + .7, f"{ROWS[stolen[0]]}{stolen[1]} was just taken", RED),
              (AGAIN + .7, END, f"New best: {label(final)}", YELLOW)]
    s.add(f'<path d="M16 168H132" stroke="{tone(.3)}" stroke-width=".8"/>')
    for i, (start, stop, text, colour) in enumerate(status):
        a, b = at(start), min(at(stop), .998)
        s.animate(f"s{i}", [(0, "opacity:0"), (a, "opacity:0"), (a + .004, "opacity:1"), (b - .001, "opacity:1"), (b, "opacity:0"), (1, "opacity:0")], CYCLE, 3 if i == len(status) - 1 else 0)
        s.add(f'<g class="s{i}"><circle cx="20" cy="184" r="3" fill="{colour}"/><text class="big" x="28" y="187.4" fill="{colour}">{text}</text></g>')
    s.save("seats", "A request is matched to the right show, every free block of three seats is ranked in 3D, and when a seat is taken the next best block is picked")


if __name__ == "__main__":
    seats()

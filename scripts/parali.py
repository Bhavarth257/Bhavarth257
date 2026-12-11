"""Parali Setu: a district after the harvest, with the marketplace running.

    python scripts/parali.py

Every field has to be cleared before its sowing date. Farmers list their straw, buyers
make offers with the repository's price band and haulage rules (one counter round), the
nearest free truck takes the job and drives the shortest way. One farmer is not on the
app, and that field burns.
"""

import heapq
import math
import random

from common import YELLOW, BACK, RAMP, Scene, line, move, n, thin, tone

BLUE, GREEN, WHITE = RAMP[1:]
RED = "#ff4d6a"
W, H = 420, 210
KM = .5                                         # kilometres per map unit
SPEED, LOADING, STEP = 38, .6, .05             # units per second, seconds
ROADS_X, ROADS_Y, EDGE = (-95, -30, 35, 100), (-22, 30), 152
BAND = 1500, 2300                               # rupees a tonne for baled paddy straw in Punjab
CO2 = 1.42                                      # tonnes of CO2 per tonne burnt
FIELDS = {  # x, y, width, depth, tonnes, listed at, sowing date (seconds), where the gate is
    "A": (-88, -14, 51, 36, 45, 1.0, 11, (-62, -22)), "B": (42, -14, 51, 36, 60, 1.9, 12, (67, 30)), "C": (-148, -14, 46, 36, 40, 3.1, 16, (-125, -22)),
    "D": (-23, -60, 51, 31, 35, 4.6, 18, (3, -22)), "E": (42, 38, 51, 26, 50, 7.0, 22, (67, 30)), "F": (107, -60, 41, 31, 40, 8.6, 24, (127, -22)),
    "G": (-23, -14, 51, 36, 55, 10.4, 25, (3, 30))}
BURNING = (-88, 38, 51, 26, 5.9)                # the field without a listing: position, size and when it is lit
BUYERS = {"Paper mill": ((67, -22), 2750), "Biogas plant": ((-62, -22), 2600)}  # gate, highest delivered price per tonne
TRUCKS = [(-10, 30), (12, 30), (-128, 30)]


# --- the marketplace ----------------------------------------------------------------------

def roads(points):
    """Road graph: crossings plus every gate, joined along the roads."""
    nodes = {(x, y) for x in ROADS_X for y in ROADS_Y} | {(s * EDGE, y) for s in (-1, 1) for y in ROADS_Y} | set(points)
    graph = {p: [] for p in nodes}
    for lines, axis in ((ROADS_Y, 0), (ROADS_X, 1)):
        for value in lines:
            along = sorted(p for p in nodes if p[1 - axis] == value)
            for a, b in zip(along, along[1:]):
                graph[a].append(b)
                graph[b].append(a)
    return graph


def shortest(graph, start, goal):
    queue, came, cost = [(0, start)], {start: None}, {start: 0}
    while queue:
        d, here = heapq.heappop(queue)
        if here == goal:
            break
        for there in graph[here]:
            total = d + math.dist(here, there)
            if total < cost.get(there, 1e9):
                cost[there], came[there] = total, here
                heapq.heappush(queue, (total, there))
    path, here = [], goal
    while here:
        path.append(here)
        here = came[here]
    return path[::-1], cost[goal]


def haulage(km):
    return round(150 + 6 * km)


def negotiate(distances):
    """Offers from the cheapest haulage upwards; returns buyer, price and how it went."""
    near = min(distances.values())
    adjust = -min(500, max(0, near - 30) * 4)
    ask = round((BAND[0] + BAND[1] + 2 * adjust) / 2 / 50) * 50
    for buyer, km in sorted(distances.items(), key=lambda d: d[1]):
        limit = BUYERS[buyer][1] - haulage(km)
        offer = round(min(limit, ask * .9) / 10) * 10
        if offer >= ask * .97:
            return buyer, offer, (offer,)
        counter = round((offer + ask) / 20) * 10
        if counter <= limit:
            return buyer, counter, (offer, counter)
    raise ValueError("nobody can afford this straw")


def simulate():
    gates = [f[7] for f in FIELDS.values()] + [b[0] for b in BUYERS.values()] + TRUCKS
    graph = roads(gates)
    trucks = [dict(at=p, stop=p, path=[], job=None, wait=0, load=False, log=[]) for p in TRUCKS]
    deals, waiting, t = {}, [], 0
    while True:
        for name, (_, _, _, _, tonnes, listed, sowing, gate) in FIELDS.items():
            if name not in deals and t >= listed + .7:
                buyer, price, steps = negotiate({b: shortest(graph, gate, spot)[1] * KM for b, (spot, _) in BUYERS.items()})
                deals[name] = dict(field=name, time=t, buyer=buyer, price=price, steps=steps, tonnes=tonnes, gate=gate, sowing=sowing)
                waiting.append(deals[name])
        for job in list(waiting):
            free = [k for k in trucks if k["job"] is None]
            if free:
                truck = min(free, key=lambda k: shortest(graph, k["stop"], job["gate"])[1])
                truck["job"], truck["path"] = job, shortest(graph, truck["stop"], job["gate"])[0][1:]
                job["truck"] = trucks.index(truck)
                waiting.remove(job)
        for truck in trucks:
            job = truck["job"]
            if truck["wait"] > 0:
                truck["wait"] -= STEP
            elif truck["path"]:
                left = SPEED * STEP
                while truck["path"] and left > 0:
                    gap = math.dist(truck["at"], truck["path"][0])
                    if gap <= left:
                        truck["at"] = truck["stop"] = truck["path"].pop(0)
                        left -= gap
                    else:
                        truck["at"] = tuple(a + (b - a) * left / gap for a, b in zip(truck["at"], truck["path"][0]))
                        left = 0
                if not truck["path"]:
                    truck["wait"] = LOADING
            elif job and not truck["load"]:
                truck["load"], job["picked"] = True, t
                truck["path"] = shortest(graph, truck["stop"], BUYERS[job["buyer"]][0])[0][1:]
            elif job:
                truck["load"], truck["job"], job["paid"] = False, None, t
            truck["log"].append((truck["at"], truck["load"]))
        t += STEP
        if len(deals) == len(FIELDS) and all("paid" in d for d in deals.values()):
            return deals, [k["log"] for k in trucks], t
        assert t < 60, "some straw was never delivered"


# --- drawing ------------------------------------------------------------------------------

def parali():
    deals, logs, end = simulate()
    late = [d["field"] for d in deals.values() if d["picked"] > d["sowing"]]
    total = sum(d["tonnes"] for d in deals.values())
    print(f"{len(deals)} deals in {end:.1f} s, {total} t kept out of the fire, farmers paid Rs {sum(d['tonnes'] * d['price'] for d in deals.values()):,}; late: {late or 'none'}")
    assert not late, "a field was cleared after its sowing date"
    cycle = end + 4.6
    at = lambda t: min(.9995, t / cycle)
    fade = cycle - .7

    s = Scene(W, H, 208, 88, 1.2, turn=.13, tilt=.7)
    s.css.append("text{font:600 9px 'Segoe UI',system-ui,-apple-system,sans-serif}.tag{font-size:8.5px}"
                 "@keyframes f{0%,100%{transform:scale(1,1)}30%{transform:scale(.8,1.25)}60%{transform:scale(1.12,.8)}}.f{animation:f .7s ease-in-out infinite}"
                 "@keyframes m{from{transform:scale(.4);opacity:.6}to{transform:translate(34px,-44px) scale(2.4);opacity:0}}.m{opacity:0;animation:m 4.5s linear infinite}"
                 "@keyframes q{50%{opacity:.35}}.q{animation:q 1.8s ease-in-out infinite}")

    def window(name, start, stop, soft=.3, hidden="", shown=""):
        off, on = "opacity:0" + hidden, "opacity:1" + shown
        s.animate(name, [(0, off), (at(start), off + ";animation-timing-function:ease-out"), (at(start + soft), on), (at(stop), on), (at(stop + soft), off), (1, off)], cycle, 2)

    def patch(x, y, w, d):
        return line([s.p(*q) for q in ((x, y), (x + w, y), (x + w, y + d), (x, y + d))], True)

    ox, oy = s.p(0, 0)
    s.add(s.grid(-260, 260, -130, 130, 13, .1))
    # roads
    tar = "".join(patch(-EDGE - 60, y - 5, 2 * EDGE + 120, 10) for y in ROADS_Y) + "".join(patch(x - 5, -160, 10, 330) for x in ROADS_X)
    middle = "".join(line([s.p(-EDGE - 60, y), s.p(EDGE + 60, y)]) for y in ROADS_Y) + "".join(line([s.p(x, -160), s.p(x, 170)]) for x in ROADS_X)
    s.add(f'<path d="{tar}" fill="{tone(.17)}"/><path d="{middle}" stroke="{tone(.42)}" stroke-width=".9" stroke-dasharray="5 5"/>')

    # fields: straw first, then the next crop
    bale = s.box(-4, -3, 0, 8, 6, 5, colour=YELLOW)
    s.defs["bale"] = f'<g id="bale"><g transform="translate({n(-ox)} {n(-oy)})">{bale}</g></g>'
    rng = random.Random(3)

    def straw(x, y, w, d):
        d_, bales = "", ""
        for i in range(int(d / 4.5)):
            for j in range(int(w / 4)):
                a, b = s.p(x + 2.5 + j * 4, y + 3 + i * 4.5)
                d_ += f"M{a:.0f} {b:.0f}l{rng.uniform(-1, 1):.1f} {-rng.uniform(2.2, 4.2):.1f}"
        for fx, fy in ((.2, .3), (.5, .25), (.8, .35), (.32, .72), (.66, .74)):
            a, b = s.p(x + w * fx, y + d * fy)
            bales += f'<use href="#bale" x="{n(a)}" y="{n(b)}"/>'
        return f'<path d="{d_}" stroke="{YELLOW}" stroke-width=".9" opacity=".55"/>', bales

    def crop(x, y, w, d):
        rows = "".join(line([s.p(x + 2, y + 3 + i * 4), s.p(x + w - 2, y + 3 + i * 4)]) for i in range(int((d - 2) / 4)))
        tips = ""
        for i in range(int((d - 2) / 4)):
            for j in range(int(w / 5)):
                a, b = s.p(x + 4 + j * 5, y + 3 + i * 4)
                tips += f"M{a:.0f} {b:.0f}v-3.4"
        return f'<path d="{patch(x, y, w, d)}" fill="{GREEN}" fill-opacity=".13"/><path d="{rows}" stroke="{GREEN}" stroke-opacity=".45" stroke-width=".8"/><path d="{tips}" stroke="{GREEN}" stroke-width="1.2"/>'

    tags, arcs = "", ""
    for name, (x, y, w, d, tonnes, listed, sowing, _) in FIELDS.items():
        deal, k = deals[name], name.lower()
        stubble, bales = straw(x, y, w, d)
        window("w" + k, 0, deal["picked"], .25)
        window("c" + k, deal["picked"] + .9, fade, 1)
        s.animate("o" + k, [(0, "opacity:1"), (at(deal["picked"]), "opacity:1"), (at(deal["picked"] + 1.2), "opacity:0"), (at(fade), "opacity:0"), (1, "opacity:1")], cycle, 0)
        s.add(f'<path d="{patch(x, y, w, d)}" fill="{tone(.12)}" stroke="{tone(.36)}" stroke-width=".9"/><g class="o{k}"><path d="{patch(x, y, w, d)}" fill="{YELLOW}" opacity=".09"/>{stubble}</g><g class="w{k}">{bales}</g><g class="c{k}">{crop(x, y, w, d)}</g>')
        # the days left until sowing, as a closing ring
        middle_x, middle_y = x + w / 2, y + d / 2
        left = 1 - (deal["picked"] - listed) / (sowing - listed)
        s.animate("r" + k, [(0, "stroke-dashoffset:0;opacity:0"), (at(listed), "stroke-dashoffset:0;opacity:0"), (at(listed + .2), "stroke-dashoffset:0;opacity:1"),
                            (at(deal["picked"]), f"stroke-dashoffset:{1 - left:.3f};opacity:1"), (at(deal["picked"] + .3), f"stroke-dashoffset:{1 - left:.3f};opacity:0"), (1, "stroke-dashoffset:0;opacity:0")], cycle, 0)
        s.add(f'<g transform="{s.ground(middle_x, middle_y)} rotate(-90)"><circle class="r{k}" r="13.5" pathLength="1" stroke-dasharray="1" fill="none" stroke="{WHITE}" stroke-width="2.2"/></g>')
        # the deal: an arc to the buyer and the agreed price
        a, b = s.p(middle_x, middle_y), s.p(BUYERS[deal["buyer"]][0][0], BUYERS[deal["buyer"]][0][1] - 14, 14)
        top = (a[0] + b[0]) / 2, min(a[1], b[1]) - 30
        s.animate("a" + k, [(0, "stroke-dashoffset:1;opacity:1"), (at(deal["time"]), "stroke-dashoffset:1;opacity:1;animation-timing-function:ease-in-out"), (at(deal["time"] + .7), "stroke-dashoffset:0;opacity:1"),
                            (at(deal["time"] + 1.5), "stroke-dashoffset:0;opacity:1"), (at(deal["time"] + 2), "stroke-dashoffset:0;opacity:0"), (1, "stroke-dashoffset:1;opacity:0")], cycle, 0)
        arcs += s.glow_line(f"M{n(a[0])} {n(a[1])}Q{n(top[0])} {n(top[1])} {n(b[0])} {n(b[1])}", GREEN, 1.5, f'class="a{k}" pathLength="1" stroke-dasharray="1"')
        window("t" + k, deal["time"] + .1, deal["time"] + 2.2, .25, ";transform:translateY(5px)", ";transform:none")
        tags += (f'<g transform="translate({n(a[0])} {n(a[1] - 17)})"><g class="t{k}"><rect x="-22" y="-8.5" width="44" height="13" rx="4" fill="{BACK}" stroke="{GREEN}" stroke-width=".9"/>'
                 f'<text class="tag" y="1.2" text-anchor="middle" fill="{GREEN}">₹{deal["price"]:,}/t</text></g></g>')

    # the field nobody listed
    x, y, w, d, lit = BURNING
    stubble, bales = straw(x, y, w, d)
    window("bs", 0, lit + 2.2, .9)
    window("bf", lit, lit + 6.5, .6)
    window("bm", lit + .3, lit + 8, 1.2)
    window("ba", lit + 1.6, fade, 1.5)
    flames = ""
    for fx, fy, size in ((.14, .5, 1), (.3, .3, .8), (.34, .75, 1.2), (.5, .5, 1.1), (.66, .28, .8), (.7, .72, 1.25), (.86, .5, 1)):
        a, b = s.p(x + w * fx, y + d * fy)
        flames += (f'<g transform="translate({n(a)} {n(b)}) scale({size})"><g class="f" style="animation-delay:-{rng.random():.2f}s"><path d="M0 0C-6-2-5-8-1.5-11C-1.5-7 2-8 1-14C5-10 7-3 0 0z" fill="{RED}"/>'
                   f'<path d="M0 0C-3-1-3-4-.5-6.5C0-4 2-4 1.5-8C3.5-5 3.5-1 0 0z" fill="{YELLOW}"/></g></g>')
    middle_x, middle_y = s.p(x + w / 2, y + d / 2)
    s.add(f'<path d="{patch(x, y, w, d)}" fill="{tone(.12)}" stroke="{tone(.36)}" stroke-width=".9"/><g class="bs">{stubble}{bales}</g><path class="ba" d="{patch(x, y, w, d)}" fill="#02040a" fill-opacity=".85" stroke="{RED}" stroke-opacity=".5"/>'
          f'<g class="bf"><ellipse class="q" cx="{n(middle_x)}" cy="{n(middle_y)}" rx="56" ry="30" fill="{s.halo(RED, .7)}"/>{flames}</g>')

    # houses, then the two buyers
    for hx, hy in ((-20, 42), (-8, 46), (5, 41), (17, 47), (-14, 56), (8, 57), (-118, 42), (-106, 48), (110, 42), (122, 48), (-118, -50), (-128, -42)):
        s.add(s.box(hx, hy, 0, 7, 6, 5, .3), f'<path d="{line([s.p(hx + 2, hy + 6, 1.5), s.p(hx + 4, hy + 6, 1.5), s.p(hx + 4, hy + 6, 3.5), s.p(hx + 2, hy + 6, 3.5)], True)}" fill="{YELLOW}" opacity=".8"/>')

    def glow(name, buyer):
        """Windows that light up after every delivery."""
        times = sorted(d["paid"] for d in deals.values() if d["buyer"] == buyer)
        frames = [(0, "opacity:.15")]
        for i, t in enumerate(times):
            frames += [(at(t), f"opacity:{.15 if not i else .6}"), (at(t + .25), "opacity:1"), (at(t + 1.2), "opacity:.6")]
        s.animate(name, frames + [(at(fade), "opacity:.6"), (1, "opacity:.15")], cycle, -2)

    def panes(x, y, count, step, z0, z1, width):
        return "".join(f'<path d="{line([s.p(x + i * step, y, z0), s.p(x + i * step + width, y, z0), s.p(x + i * step + width, y, z1), s.p(x + i * step, y, z1)], True)}"/>' for i in range(count))

    glow("gp", "Paper mill")
    glow("gb", "Biogas plant")
    s.add(s.box(46, -62, 0, 42, 30, 17, .3), s.box(50, -58, 17, 18, 22, 8, .34), s.box(76, -56, 17, 6, 6, 24, .4), s.box(66, -56, 17, 5, 5, 17, .36),
          f'<g class="gp" fill="{GREEN}">{panes(50, -32, 5, 7.5, 5, 12, 4.5)}</g>')
    for cx, cy, r, h in ((-76, -50, 11, 13), (-52, -50, 11, 13)):     # round digesters, as stacks of discs
        for z in range(0, h + 1):
            s.add(f'<circle transform="{s.ground(cx, cy, z)}" r="{r}" fill="{tone(.12 + .2 * z / h)}"/>')
        for i in range(1, 8):
            s.add(f'<circle transform="{s.ground(cx, cy, h + i * .9)}" r="{n(r * math.cos(i / 8 * math.pi / 2))}" fill="{tone(.3 + i * .035)}"/>')
    s.add(s.box(-71, -40, 0, 18, 8, 8, .34), f'<g class="gb" fill="{GREEN}">{panes(-69, -32, 3, 5.5, 2.5, 6, 3.5)}</g>')

    # trucks: flat slices that turn with the road
    plane = " ".join(s.ground(0, 0).split()[:4]) + " 0 0)"
    moments = [i * STEP * 2 for i in range(int(end / STEP / 2) + 1)]
    wheels = "".join(f'<rect x="{a}" y="{b}" width="3.4" height="1.6" rx=".6"/>' for a in (-7, 3.6) for b in (-4.4, 2.8))
    for i, log in enumerate(logs):
        spots, turns, loads, angle = [], [], [], 0
        for t in moments:
            k = min(len(log) - 1, round(t / STEP))
            here, loaded = log[k]
            ahead = log[min(len(log) - 1, k + 3)][0]
            if math.dist(here, ahead) > .5:
                want = math.degrees(math.atan2(ahead[1] - here[1], ahead[0] - here[0]))
                angle += ((want - angle + 180) % 360 - 180) * .7
            spots.append((at(t), move(s.p(*here))))
            turns.append((at(t), f"transform:rotate({n(angle)}deg)"))
            loads.append((at(t), f"opacity:{int(loaded)}"))
        for name, frames in (("v", spots), ("h", turns), ("l", loads)):
            frames = thin(frames)
            s.animate(f"{name}{i}", frames + ([(1, frames[-1][1])] if frames[-1][0] < 1 else []), cycle, len(frames) // 2)
        slices = [(z, f'<g fill="{tone(.1 + z * .08)}">{wheels}</g>') for z in (0, .8, 1.6)]
        slices += [(z, f'<rect x="-8.5" y="-3.8" width="17" height="7.6" rx="1" fill="{tone(v)}"/>') for z, v in ((2.4, .34), (3.1, .48))]
        slices += [(3.8 + j * .75, f'<rect x="3.2" y="-3.6" width="5.2" height="7.2" rx=".9" fill="{GREEN if j == 5 else tone(.45 + j * .05)}"/><g class="l{i}"><rect x="-8" y="-3.4" width="10.4" height="6.8" rx=".6" fill="{YELLOW if j == 5 else "#b39300"}"/>'
                    + (f'<path d="M-4.6-3.4V3.4M-1.1-3.4V3.4" stroke="{BACK}" stroke-opacity=".6" stroke-width=".7"/>' if j == 5 else "") + "</g>") for j in range(6)]
        body = "".join(f'<g transform="translate(0 {n(-z * s.up * s.scale)})"><g transform="{plane}"><g class="h{i}">{shape}</g></g></g>' for z, shape in slices)
        light = f'<g transform="{plane}"><g class="h{i}"><path d="M8-2L34-9V9L8 2z" fill="{GREEN}" opacity=".2"/></g></g>'
        s.add(f'<g class="v{i}"><circle r="17" fill="{s.halo(GREEN, .45)}"/>{light}{body}</g>')
    # smoke drifts over everything
    s.add(f'<g class="bm" transform="translate({n(middle_x)} {n(middle_y - 6)})" fill="{tone(.46)}">' + "".join(f'<circle class="m" cx="{n(rng.uniform(-24, 24))}" r="{n(rng.uniform(7, 11))}" style="animation-delay:-{i * .56:.2f}s"/>' for i in range(8)) + "</g>")
    s.add(arcs, tags)

    # the panel: what just happened, and the running total
    s.add(f'<rect x="8" y="176" width="404" height="27" rx="6" fill="{BACK}" fill-opacity=".9" stroke="{tone(.34)}" stroke-width=".8"/>')
    news = [(.1, "Harvest is over, fields must be cleared", BLUE), (lit, "Not listed in time: this field burns", RED)]
    for deal in deals.values():
        offer, *counter = deal["steps"]
        news.append((deal["time"], f"Offer ₹{offer:,}, counter ₹{counter[0]:,}: deal" if counter else f"Offer ₹{offer:,}: deal", GREEN))
    for deal in sorted(deals.values(), key=lambda d: d["paid"])[-3:]:
        news.append((deal["paid"], f"{deal['tonnes']} t delivered, farmer paid ₹{deal['tonnes'] * deal['price']:,}", YELLOW))
    news.sort()
    news.append((end + .7, f"{total} t sold, {total * CO2:.0f} t of CO₂ avoided", GREEN))
    spaced = []
    for item in news:                              # every line stays readable for a moment
        if not spaced or item[0] - spaced[-1][0] >= 1.1 or item[2] == RED:
            if item[2] == RED and spaced and item[0] - spaced[-1][0] < .9:
                spaced.pop()
            if spaced and spaced[-1][2] == RED and item[0] - spaced[-1][0] < 1.7:
                continue
            spaced.append(item)
    for i, (t, text, colour) in enumerate(spaced):
        stop = spaced[i + 1][0] if i + 1 < len(spaced) else fade
        a, b = at(t), at(stop)
        s.animate(f"n{i}", [(0, "opacity:0"), (a, "opacity:0"), (a + .004, "opacity:1"), (b - .001, "opacity:1"), (b, "opacity:0"), (1, "opacity:0")], cycle, 3 if i == len(spaced) - 1 else 0)
        s.add(f'<g class="n{i}"><circle cx="20" cy="189.5" r="3" fill="{colour}"/><text x="28" y="192.7" fill="{colour}">{text}</text></g>')
    s.add(f'<path d="M232 181V198" stroke="{tone(.34)}" stroke-width=".8"/><text x="242" y="192.7" fill="{tone(.55)}">Kept out of the fire</text>')
    steps, saved = [(0, 0)], 0
    for deal in sorted(deals.values(), key=lambda d: d["paid"]):
        saved += deal["tonnes"]
        steps.append((deal["paid"], saved))
    for i, (t, value) in enumerate(steps):
        a, b = at(t), at(steps[i + 1][0]) if i + 1 < len(steps) else .9995
        start = [(0, "opacity:1")] if i == 0 else [(0, "opacity:0"), (a, "opacity:0"), (a + .003, "opacity:1")]
        s.animate(f"k{i}", start + [(b - .001, "opacity:1"), (b, "opacity:0"), (1, "opacity:0")], cycle, 2 if i == len(steps) - 1 else -1)
        s.add(f'<text class="k{i}" x="402" y="192.7" text-anchor="end" fill="{GREEN}">{value} t straw</text>')
    s.save("parali", "Farmers sell their straw through offers and counter-offers, trucks collect it before sowing and green crops follow, while one unlisted field burns")


if __name__ == "__main__":
    parali()

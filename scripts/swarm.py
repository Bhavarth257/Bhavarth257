"""Rescue swarm: a small simulation of three robots searching a collapsed building.

    python scripts/swarm.py

The robots share one map. Whenever one is free it claims the nearest room nobody has
taken, plans a path there with A* and drives it. Lidar rays decide when each piece of
floor and wall appears, and a victim is found when a robot has a clear view of them.
When every room is done the robots drive back out.
"""

import heapq
import math
import random

from common import AMBER, BACK, RAMP, Scene, limb, line, move, n, tone

BLUE, CYAN, WHITE = RAMP[1:]
W, H = 420, 210
CELL = 5                                  # size of a map cell in drawing units
COLS, ROWS, YARD = 66, 34, 9              # building size in cells, and the yard in front of it
WALL_X, WALL_Y = (0, 16, 33, 49, 65), (0, 11, 22, 33)
ENTRANCE = 8                              # where the way in starts on the front wall
DOOR = 5
CLOSED = {("x", 2, 0), ("x", 3, 2), ("y", 1, 2), ("y", 2, 0)}  # walls without a door
CLEARANCE = 1.75                          # cells kept free around a robot's centre
LIDAR, SIGHT = 13, 8.5                    # range of the lidar and of the victim detector
SPEED, STEP = 9.6, .05                    # cells per second, seconds
FOUND_PAUSE = .45                         # a robot stops for a moment at a new victim
HOLD, GROUPS = 2.2, 44
WAITS, SPREAD = (.17, 2.04, 3.7), 18       # start delays and room spacing; tuned so robots never meet head-on
VICTIMS = [(4, 4, False), (29, 5, True), (42, 8, False), (60, 4, False), (20, 18, False), (57, 17, True), (38, 29, False), (61, 29, False)]
PILES = [(11, 7), (29, 5), (37, 4), (54, 8), (9, 17), (27, 15), (43, 18), (57, 17), (21, 27), (54, 26), (44, 25)]
SLABS = [(21, 6, 5, 3), (38, 14, 4, 4), (6, 26, 5, 2), (28, 29, 3, 3), (50, 14, 4, 3), (22, 20, 4, 1)]


def build():
    """Walls (cell -> True), tall rubble and low slabs."""
    rng = random.Random(4)
    walls = {(x, y) for x in WALL_X for y in range(ROWS)} | {(x, y) for y in WALL_Y for x in range(COLS)}
    for i, x in enumerate(WALL_X[1:-1], 1):
        for r in range(3):
            if ("x", i, r) not in CLOSED:
                start = rng.randint(WALL_Y[r] + 3, WALL_Y[r + 1] - DOOR - 2)
                walls -= {(x, y) for y in range(start, start + DOOR)}
    for i, y in enumerate(WALL_Y[1:-1], 1):
        for c in range(4):
            if ("y", i, c) not in CLOSED:
                start = rng.randint(WALL_X[c] + 3, WALL_X[c + 1] - DOOR - 2)
                walls -= {(x, y) for x in range(start, start + DOOR)}
    walls -= {(x, ROWS - 1) for x in range(ENTRANCE, ENTRANCE + DOOR)}
    piles = {}
    for x, y in PILES:
        blocks = [(x + dx + rng.uniform(-.2, .2), y + dy + rng.uniform(-.2, .2), rng.uniform(.9, 1.5), rng.uniform(5, 11))
                  for dx, dy in ((0, 0), (1, .2), (.3, 1.1), (1.2, 1.2))]
        piles[x, y] = blocks
    return walls, piles


def plan(start, goal, blocked):
    """A* over the cells, eight directions."""
    queue, came, cost = [(0, start)], {start: None}, {start: 0}
    while queue:
        _, here = heapq.heappop(queue)
        if here == goal:
            path = []
            while here:
                path.append(here)
                here = came[here]
            return path[::-1]
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                there = here[0] + dx, here[1] + dy
                if there in blocked or not (0 <= there[0] < COLS and 0 <= there[1] < ROWS + YARD):
                    continue
                total = cost[here] + math.hypot(dx, dy)
                if total < cost.get(there, 1e9):
                    cost[there], came[there] = total, here
                    heapq.heappush(queue, (total + math.dist(there, goal), there))
    raise ValueError(f"no way from {start} to {goal}")


def soften(path, rounds=6):
    """Round off the zigzags of a grid path."""
    for _ in range(rounds):
        path = [path[0]] + [tuple((a[i] + 2 * b[i] + c[i]) / 4 for i in (0, 1)) for a, b, c in zip(path, path[1:], path[2:])] + [path[-1]]
    return path


def simulate(walls, piles, scan=True):
    solid = set(walls)
    for x, y in piles:
        solid |= {(x, y), (x + 1, y), (x, y + 1), (x + 1, y + 1)}
    blocked = {(x, y) for x in range(COLS) for y in range(ROWS + YARD)
               if any((x + dx, y + dy) in solid and math.hypot(dx, dy) < CLEARANCE for dx in range(-2, 3) for dy in range(-2, 3))}
    rooms = {}
    for c in range(4):
        for r in range(3):
            middle = (WALL_X[c] + WALL_X[c + 1]) / 2, (WALL_Y[r] + WALL_Y[r + 1]) / 2
            rooms[c, r] = min(((x, y) for x in range(WALL_X[c] + 1, WALL_X[c + 1]) for y in range(WALL_Y[r] + 1, WALL_Y[r + 1]) if (x, y) not in blocked),
                              key=lambda p: math.dist(p, middle))

    def length(path):
        return sum(math.dist(a, b) for a, b in zip(path, path[1:]))

    homes = [(ENTRANCE + 2 + k * 5, ROWS + 4) for k in (-1, 0, 1)]
    bots = [dict(at=h, home=h, path=[], wait=w, log=[], going=None) for w, h in zip(WAITS, homes)]
    todo, seen, found, t = set(rooms), {}, {}, 0
    rays = [(math.cos(a), math.sin(a)) for a in (i * math.tau / 220 for i in range(220))]
    while True:
        busy = False
        for bot in bots:
            if bot["wait"] > 0:
                bot["wait"] -= STEP
                busy = True
            elif not bot["path"] and bot["going"] != "home":
                here = tuple(round(v) for v in bot["at"])
                options = {room: plan(here, rooms[room], blocked) for room in todo}
                if options:
                    # a little dislike for rooms close to where a teammate is heading keeps them spread out
                    others = [rooms[b["going"]] for b in bots if b is not bot and b["going"] in rooms]
                    room = min(options, key=lambda k: length(options[k]) + sum(max(0, SPREAD - math.dist(rooms[k], o)) for o in others))
                    todo.remove(room)
                    bot["going"], bot["path"] = room, soften(options[room])[1:]
                else:
                    bot["going"], bot["path"] = "home", soften(plan(here, bot["home"], blocked))[1:]
                busy = True
            else:
                left = SPEED * STEP
                while bot["path"] and left > 0:
                    gap = math.dist(bot["at"], bot["path"][0])
                    if gap <= left:
                        bot["at"], left = bot["path"].pop(0), left - gap
                    else:
                        bot["at"], left = tuple(a + (b - a) * left / gap for a, b in zip(bot["at"], bot["path"][0])), 0
                busy = busy or bool(bot["path"]) or bot["going"] != "home"
            bot["log"].append(bot["at"])
            x, y = bot["at"][0] + .5, bot["at"][1] + .5
            for dx, dy in rays if scan else ():
                r = 0
                while r < LIDAR:
                    cell = int(x + dx * r), int(y + dy * r)
                    if not (0 <= cell[0] < COLS and 0 <= cell[1] < ROWS):
                        if r > 3 and cell[1] < ROWS:
                            break
                    else:
                        seen.setdefault(cell, t + r * .02)
                        if cell in solid:
                            break
                    r += .5
            for i, (vx, vy, buried) in enumerate(VICTIMS):
                if i not in found and math.dist((x, y), (vx + .5, vy + .5)) < SIGHT:
                    clear = all((int(x + (vx + .5 - x) * k / 20), int(y + (vy + .5 - y) * k / 20)) not in solid for k in range(20 if not buried else 15))
                    if clear:
                        found[i], bot["wait"] = t, FOUND_PAUSE
        t += STEP
        if not busy:
            return [b["log"] for b in bots], seen, found, t
        assert t < 60, "the search never ends"


def swarm():
    walls, piles = build()
    logs, seen, found, end = simulate(walls, piles)
    cycle = end + HOLD
    nearest = min(math.dist(a[i], b[i]) for i in range(len(logs[0])) for a, b in ((logs[0], logs[1]), (logs[1], logs[2]), (logs[0], logs[2])))
    floor_cells = [(x, y) for x in range(1, COLS - 1) for y in range(1, ROWS - 1)]
    print(f"search takes {end:.1f} s, {len(found)}/{len(VICTIMS)} victims found, "
          f"{100 * sum(c in seen for c in floor_cells) / len(floor_cells):.0f} % of the floor mapped, robots stay {nearest:.1f} cells apart")

    s = Scene(W, H, 214, 106, .98, turn=.36, tilt=.68)

    def at(x, y, z=0):
        return s.p((x - COLS / 2) * CELL, (y - ROWS / 2) * CELL, z)

    def box(x, y, w, d, h, v, z=0):
        return s.box((x - COLS / 2) * CELL, (y - ROWS / 2) * CELL, z, w * CELL, d * CELL, h, v)

    def share(t):
        return min(t / cycle, .999)

    # everything the lidar uncovers belongs to the group of its moment
    fade = 1 - .7 / cycle
    used = set()

    def group(cells):
        times = [seen[c] for c in cells if c in seen]
        k = round(min(times) / end * GROUPS) if times else GROUPS
        used.add(k)
        return k

    s.add(s.grid(-320, 320, -190, 190, 20, .12))
    s.add(box(-1, -1, COLS + 2, ROWS + 2, 7, .07, z=-7))
    dots = {}
    for y in range(ROWS):
        for x in range(COLS):
            if (x, y) in seen and (x, y) not in walls:
                dots.setdefault(group([(x, y)]), set()).add((x, y))
    plane = s.ground(-COLS / 2 * CELL, -ROWS / 2 * CELL)
    s.add(f'<g transform="{plane}">')
    for k, cells in sorted(dots.items()):
        d = ""
        for x, y in sorted(cells, key=lambda c: (c[1], c[0])):
            if (x - 1, y) in cells:
                continue
            stop = x
            while (stop, y) in cells:
                stop += 1
            d += f"M{x * CELL} {y * CELL}h{(stop - x) * CELL}v{CELL}H{x * CELL}z"
        s.add(f'<path class="g{k}" d="{d}"/>')
    mesh = "".join(f"M{x * CELL} 0V{ROWS * CELL}" for x in range(2, COLS, 2)) + "".join(f"M0 {y * CELL}H{COLS * CELL}" for y in range(2, ROWS, 2))
    s.add(f'<path d="{mesh}" stroke="{BACK}" stroke-opacity=".55" stroke-width=".8"/></g>')

    # solid things from far to near, each with its group
    items = []
    for x, y, w, d in SLABS:
        items.append((x + w / 2, y + d / 2, group([(x, y), (x + w - 1, y + d - 1)]), box(x, y, w, d, 2.5, .36)))
    for (x, y), blocks in piles.items():
        shapes = "".join(box(bx, by, size, size, h, .4) for bx, by, size, h in sorted(blocks, key=lambda b: s.depth(b[0], b[1])))
        items.append((x + 1, y + 1, group([(x, y), (x + 1, y), (x, y + 1), (x + 1, y + 1)]), shapes))
    runs = []
    for y in WALL_Y:
        runs += split([(x, y) for x in range(COLS) if (x, y) in walls], 0)
    for x in WALL_X:
        runs += split([(x, y) for y in range(ROWS) if (x, y) in walls and y not in WALL_Y], 1)
    for cells in runs:
        (x0, y0), (x1, y1) = cells[0], cells[-1]
        items.append(((x0 + x1) / 2, (y0 + y1) / 2, group(cells), f'<g fill-opacity=".55">{box(x0 + .25, y0 + .25, x1 - x0 + (1 if x1 > x0 else .5), y1 - y0 + (1 if y1 > y0 else .5), 12, .42)}</g>'))
    solids = "".join(f'<g class="r{k}">{shape}</g>' for x, y, k, shape in sorted(items, key=lambda i: s.depth(i[0], i[1])))

    # where each robot is, which way it faces and how far it has come
    samples = 170
    moments = [i / samples * end for i in range(samples + 1)]
    places, trails, bodies, pools = [], "", "", ""
    for b, log in enumerate(logs):
        spots = [log[min(len(log) - 1, round(t / STEP))] for t in moments]
        places.append(spots)
        heading, turns = -90.0, []
        for i in range(samples + 1):
            ahead, behind = spots[min(samples, i + 2)], spots[max(0, i - 1)]
            if math.dist(ahead, behind) > .25:
                want = math.degrees(math.atan2(ahead[1] - behind[1], ahead[0] - behind[0]))
                heading += ((want - heading + 180) % 360 - 180) * .6
            turns.append(heading)
        lift = [2.5 if any(x - .6 < p[0] + .5 < x + w + .6 and y - .6 < p[1] + .5 < y + d + .6 for x, y, w, d in SLABS) else 0 for p in spots]
        s.animate(f"p{b}", [(share(t), move(at(p[0] + .5, p[1] + .5, h))) for t, p, h in zip(moments, spots, lift)] + [(1, move(at(spots[-1][0] + .5, spots[-1][1] + .5)))], cycle, samples // 3)
        s.animate(f"a{b}", [(share(t), f"transform:rotate({n(a)}deg)") for t, a in zip(moments, turns)] + [(1, f"transform:rotate({n(turns[-1])}deg)")], cycle, samples // 3)
        route = [spots[0]]
        for p in spots[1:]:
            if math.dist(p, route[-1]) > .9:
                route.append(p)
        total = sum(math.dist(p, q) for p, q in zip(spots, spots[1:]))
        gone, dash = 0, [(0, "stroke-dashoffset:1;opacity:1")]
        for i in range(1, samples + 1):
            gone += math.dist(spots[i - 1], spots[i])
            if i % 4 == 0 or i == samples:
                dash.append((share(moments[i]), f"stroke-dashoffset:{1 - gone / total:.3f};opacity:1"))
        s.animate(f"t{b}", dash + [(fade, "stroke-dashoffset:0;opacity:1"), (1, "stroke-dashoffset:0;opacity:0")], cycle, -2)
        colour = (CYAN, "#8f7bff", WHITE)[b]
        trails += f'<path class="t{b}" pathLength="1" d="{line([at(x + .5, y + .5) for x, y in route])}" stroke="{colour}"/>'
        pools += (f'<g class="p{b}"><g transform="{" ".join(plane.split()[:4])} 0 0)"><circle r="{LIDAR * CELL * .8:.0f}" fill="{s.halo(CYAN, .6)}"/>'
                  f'<g class="s" style="animation-delay:-{b * .5}s"><path d="M0 0L50-11A51 51 0 0 1 50 11z" fill="{CYAN}" opacity=".3"/><path d="M0 0H51" stroke="{WHITE}" stroke-width="1.2" opacity=".75"/></g></g></g>')
        bodies += f'<g class="p{b}"><circle cy="-8" r="25" fill="{s.halo(colour, .6)}"/><g transform="scale(1.3)">{robot(s, b, colour, plane)}</g></g>'
    s.css.append("@keyframes s{to{transform:rotate(360deg)}}.s{animation:s 1.5s linear infinite}.t0,.t1,.t2{stroke-dasharray:1}")

    # radio links: bright when two robots are close enough to talk
    links = ""
    for i, (a, b) in enumerate(((0, 1), (1, 2), (0, 2))):
        frames = []
        for j in range(0, samples + 1, 2):
            p, q = places[a][j], places[b][j]
            strength = max(0, min(1, (34 - math.dist(p, q)) / 14))
            frames.append((share(moments[j]), limb(at(p[0] + .5, p[1] + .5, 20), at(q[0] + .5, q[1] + .5, 20), 100) + f";opacity:{n(strength * .8)}"))
        s.animate(f"l{i}", frames + [(1, frames[-1][1])], cycle, 20)
        links += f'<path class="l{i}" d="M0 0H100"/>'

    # victims: a person, or a warm glow from under the rubble
    people, pips = "", ""
    for order, i in enumerate(sorted(found, key=found.get)):
        x, y, buried = VICTIMS[i]
        px, py = at(x + (1 if buried else .5), y + (1 if buried else .5), 4 if buried else 0)
        t = share(found[i])
        s.animate(f"v{i}", [(0, "opacity:0;transform:scale(2.2)"), (t, "opacity:0;transform:scale(2.2);animation-timing-function:ease-out"), (t + .02, "opacity:1;transform:none"),
                            (fade, "opacity:1;transform:none"), (1, "opacity:0;transform:none")], cycle, 2)
        s.animate(f"n{i}", [(0, "opacity:.16"), (t, "opacity:.16"), (t + .01, "opacity:1"), (fade, "opacity:1"), (1, "opacity:.16")], cycle, 2)
        figure = "" if buried else '<circle cy="-11.6" r="2.3"/><path d="M-2.2-8.6h4.4v5h-.4V0H.2v-3.8h-.4V0h-1.6v-3.6h-.4z"/>'
        people += (f'<g transform="translate({n(px)} {n(py)})" fill="{AMBER}"><g class="v{i}"><circle cy="-4" r="{26 if buried else 18}" fill="{s.halo(AMBER, .85 if buried else .6)}"/>{figure}'
                   f'<g transform="translate(0 -6)">{s.brackets(9, 9.5, 1.7)}</g></g></g>')
        pips += f'<g class="n{i}" transform="translate({W - 18 - (len(found) - 1 - order) * 11} 20)"><circle cy="-6" r="2"/><path d="M-2-3.3h4V5h-4z"/></g>'

    for k in sorted(used):
        t = share(k / GROUPS * end)
        if t <= 0:
            t = .0005
        s.css.append(f"@keyframes g{k}{{0%,{n(t * 100)}%{{opacity:0;fill:{CYAN}}}{n(t * 100 + .7)}%{{opacity:1;fill:{CYAN}}}{n(t * 100 + 6)}%,{n(fade * 100)}%{{opacity:1;fill:{tone(.17)}}}100%{{opacity:0;fill:{tone(.17)}}}}}"
                     f".g{k}{{fill:{tone(.17)};animation:g{k} {n(cycle)}s linear infinite}}"
                     f"@keyframes r{k}{{0%,{n(t * 100)}%{{opacity:0;transform:translateY(7px)}}{n(t * 100 + 2.2)}%,{n(fade * 100)}%{{opacity:1;transform:none}}100%{{opacity:0}}}}.r{k}{{animation:r{k} {n(cycle)}s ease-out infinite}}")
    s.add(pools, f'<g fill="none" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" opacity=".6">{trails}</g>', solids,
          f'<g stroke="{WHITE}" stroke-width="1" stroke-dasharray="3 5">{links}</g>', people, bodies, f'<g fill="{AMBER}">{pips}</g>')
    s.save("swarm", "Three robots search a collapsed building together, map it room by room, find the victims and drive back out")


def split(cells, axis):
    """Cut a wall into straight pieces of at most six cells."""
    pieces = []
    for cell in cells:
        if pieces and cell[axis] == pieces[-1][-1][axis] + 1 and len(pieces[-1]) < 6:
            pieces[-1].append(cell)
        else:
            pieces.append([cell])
    return pieces


def robot(s, b, colour, plane):
    """A wheel-leg robot as a stack of flat slices, so turning each slice turns it in 3D."""
    flat = " ".join(plane.split()[:4]) + " 0 0)"
    wheels = "".join(f'<rect x="{x}" y="{y}" width="8" height="3.4" rx="1.4"/>' for x in (-12, 4) for y in (-9, 5.6))
    legs = '<path d="M-8-7.3L-3-3M8-7.3L3-3M-8 7.3L-3 3M8 7.3L3 3" stroke-width="2.4"/>'
    slices = [(z, f'<g fill="{tone(.12 + z * .03)}"{f""" stroke="{CYAN}" stroke-width=".8" """ if z == 6 else ""}>{wheels}</g>') for z in (0, 1.5, 3, 4.5, 6)]
    slices += [(z, f'<g stroke="{tone(.7)}">{legs}</g>') for z in (7, 8.5)]
    slices += [(z, f'<rect x="-11" y="-5.5" width="22" height="11" rx="2.5" fill="{tone(v)}"/>') for z, v in ((9.5, .34), (10.7, .42), (11.9, .5), (13.1, .58))]
    slices.append((14.3, f'<rect x="-11" y="-5.5" width="22" height="11" rx="2.5" fill="{colour}"/><rect x="-8" y="-3" width="8" height="6" rx="1" fill="{tone(.3)}"/>'))
    slices += [(z, f'<rect x="4" y="-3.5" width="6" height="7" rx="1.5" fill="{tone(v)}"/>') for z, v in ((15.5, .3), (16.7, .4), (17.9, .95))]
    return "".join(f'<g transform="translate(0 {n(-z * s.up * s.scale)})"><g transform="{flat}"><g class="a{b}">{shape}</g></g></g>' for z, shape in slices)


if __name__ == "__main__":
    swarm()

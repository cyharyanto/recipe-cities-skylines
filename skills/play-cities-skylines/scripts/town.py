"""Whole jobs, each with the order and the checks that live play taught us, so that nobody has to remember them.

The parts that decide something are plain functions without a game, and are tested that way.
"""
import math
import re

import city

ZONE_REACH = 44       # metres from the middle of a road to the far edge of its four zoning cells
SAMPLE = 24           # metres between the squares that are zoned along a lane


class Stopped(Exception):
    """A job ended early. The message says what stands and what does not."""


def pieces(points):
    """A smooth lane as (start, bend or None, end) curves that join halfway between two bends, without a kink."""
    start, *bends, end = points
    if not bends:
        return [(start, None, end)]
    out = []
    for i, bend in enumerate(bends):
        to = end if i == len(bends) - 1 else tuple((p + q) / 2 for p, q in zip(bend, bends[i + 1]))
        out.append((start, bend, to))
        start = to
    return out


def lane(net, points):
    return ['road "{}" {:g} {:g} {:g} {:g}'.format(net, *a, *b) + (" bend={:g},{:g}".format(*c) if c else "") for a, c, b in pieces(points)]


def along(points, step=SAMPLE):
    """Points on the lane, close enough together to zone beside all of it."""
    out = []
    for a, c, b in pieces(points):
        c = c or ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        n = max(1, math.ceil((math.dist(a, c) + math.dist(c, b)) / step))
        for i in range(n + 1):
            t = i / n
            out.append(tuple((1 - t) ** 2 * p + 2 * t * (1 - t) * q + t * t * r for p, q, r in zip(a, c, b)))
    return out


def grid_values(text):
    """The numbers of a 'resources' or 'survey' reply as {(x, z): value}."""
    lines = text.splitlines()
    x0, step = map(float, re.match(r"columns x from (\S+) every (\S+)", lines[0]).groups())
    out = {}
    for line in lines[1:]:
        z, row = line.split(":", 1)
        for i, value in enumerate(row.split()):
            out[x0 + i * step, float(z[2:])] = float(value.rstrip("~x"))
    return out


def spread_best(values, count, apart):
    """The highest spots first, none closer together than 'apart'. A tie goes to the lowest coordinates."""
    chosen = []
    for spot in sorted(values, key=lambda s: (-values[s], s)):
        if values[spot] > 0 and all(math.dist(spot, other) >= apart for other in chosen):
            chosen.append(spot)
            if len(chosen) == count:
                break
    return chosen


def run(lines):
    """Runs a batch that has to succeed as a whole."""
    for line, (outcome, text) in zip(lines, city.send(lines)):
        if outcome != "ok":
            raise Stopped(f"stopped at: {line}\n{text}")


def street(road, points, zone=None):
    """Road, then a pipe under all of it, then zoning. Nothing is built unless the game accepts every part of the road."""
    roads = lane(road, points)
    run(["test-" + line for line in roads])
    run(roads)
    run(lane("Water Pipe", points))
    if not zone:
        return "road and pipe built"
    cells = 0
    for x, z in along(points):   # a later batch than the road, because the game makes the cells only after it
        r = ZONE_REACH
        (outcome, text), = city.send([f"zone {zone} {x - r:g} {z - r:g} {x + r:g} {z + r:g}"])
        if outcome == "ok":
            cells += int(re.search(r"changed=(\d+)", text).group(1))
        elif not text.startswith("no zonable cells"):
            raise Stopped(f"road and pipe stand, {cells} cells zoned, then: {text}")
    return f"road and pipe built, {cells} cells zoned {zone}"


def first(command, spots, build=True):
    """Builds at the first spot that the game accepts, and says why it passed over the others."""
    said = []
    for x, z in spots:
        (outcome, text), = city.send([f"test-{command} {x:g} {z:g}"])
        said.append(f"{x:g},{z:g}: {text}")
        if outcome == "ok":
            if build:
                run([f"{command} {x:g} {z:g}"])
            return "\n".join(said)
    raise Stopped("no spot was accepted\n" + "\n".join(said))


def best_sites(building, kind, area, count=3, apart=70):
    """The strongest spots of a resource where the building really fits. It only looks; building stays a decision."""
    x1, z1, x2, z2 = area
    step = max(40, math.ceil(max(abs(x2 - x1), abs(z2 - z1)) / 45))
    (outcome, text), = city.send([f"resources {kind} {x1:g} {z1:g} {x2:g} {z2:g} step={step}"])
    if outcome != "ok":
        raise Stopped(text)
    values, found = grid_values(text), []
    for spot in spread_best(values, count * 8, apart):
        (outcome, text), = city.send([f'test-place "{building}" {spot[0]:g} {spot[1]:g}'])
        if outcome == "ok":
            found.append(f"{spot[0]:g},{spot[1]:g} {kind}={values[spot]:g} {text}")
            if len(found) == count:
                break
    return "\n".join(found) or f"no spot with {kind} was accepted there"


def price(lines):
    """What a plan costs, asked from the game piece by piece. It lists every refusal instead of stopping at the first."""
    total, refused, tested = 0, [], 0
    for line in lines:
        if line.split()[0] not in ("road", "place"):
            continue   # zoning is free, and the rest has no test
        tested += 1
        (outcome, text), = city.send(["test-" + line])
        cost = re.search(r"cost=(\d+)", text)
        if outcome == "ok" and cost:
            total += int(cost.group(1))
        else:
            refused.append(f"{line}\n  {text}")
    if refused:
        raise Stopped(f"{len(refused)} of {tested} pieces are refused as things stand now; the others cost {total}\n" + "\n".join(refused))
    return f"{tested} pieces, cost {total}"


def around(point, reach=32, step=8):
    """The point itself, then its surroundings, nearest first."""
    n = reach // step
    near = [(point[0] + i * step, point[1] + j * step) for i in range(-n, n + 1) for j in range(-n, n + 1)]
    return sorted((p for p in near if math.dist(p, point) <= reach), key=lambda p: math.dist(p, point))


def poles_at(point, net, reach=16):
    """The nearest existing pole of this net, as a list of one, or an empty list."""
    x, z = point
    rows = city.listing("map-roads", (x - reach, z - reach, x + reach, z + reach))
    ends = [tuple(map(float, end.split(","))) for _, name, a, b in rows if name == net for end in (a, b)]
    near = [p for p in ends if math.dist(p, point) <= reach]
    return [min(near, key=lambda p: math.dist(p, point))] if near else []


def wire(points, net="Power Line"):
    """A power line through the points. Poles may not stand on roads, so each point may move a little until its leg is accepted.

    Every leg starts where the last one ended, so the line is never split. A pole of the same net that stands at the first
    point is used as it is: a new one beside it would look joined and carry nothing. Both ends have to stand beside something that
    has, or needs, power; the result says where they came to stand.
    """
    starts, stood, cost = poles_at(points[0], net) or around(points[0], 16), [], 0
    for goal in points[1:]:
        for start, to in ((s, t) for t in around(goal) for s in starts):
            if math.dist(start, to) < 24:
                continue
            leg = '"{}" {:g} {:g} {:g} {:g}'.format(net, *start, *to)
            (outcome, text), = city.send(["test-road " + leg])
            if outcome == "ok":
                break
        else:
            raise Stopped(f"no way found to {goal[0]:g},{goal[1]:g}; the line stands up to {stood[-1] if stood else 'nowhere'}")
        run(["road " + leg])
        cost += int(re.search(r"cost=(\d+)", text).group(1))
        stood, starts = (stood or [start]) + [to], [to]
    return "poles at " + " ".join("{:g},{:g}".format(*p) for p in stood) + f", cost {cost}"

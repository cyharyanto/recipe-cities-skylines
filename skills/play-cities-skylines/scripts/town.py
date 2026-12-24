"""Whole jobs, each with the order and the checks that live play taught us, so that nobody has to remember them.

The parts that decide something are plain functions without a game, and are tested that way.
"""
import datetime
import math
import re
import time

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


def lie_of_the_land(heights, x, z, reach=50):
    """Height at a spot and how fast it rises to the east and north, from the plane that fits its surroundings best. The survey rounds to
    whole metres, so two neighbours alone would show steps and not a slope."""
    near = [(a - x, b - z, h) for (a, b), h in heights.items() if math.dist((a, b), (x, z)) <= reach]
    if len(near) < 6:
        return None
    n = len(near)
    mx, mz, mh = (sum(p[i] for p in near) / n for i in range(3))
    xx, zz, xz = (sum((p[i] - m) * (p[j] - k) for p in near) for i, m, j, k in ((0, mx, 0, mx), (1, mz, 1, mz), (0, mx, 1, mz)))
    xh, zh = (sum((p[i] - m) * (p[2] - mh) for p in near) for i, m in ((0, mx), (1, mz)))
    det = xx * zz - xz * xz
    if det < 1e-6 * xx * zz or not xx * zz:
        return None
    east, north = (xh * zz - zh * xz) / det, (zh * xx - xh * xz) / det
    return mh - east * mx - north * mz, east, north


def level_lane(heights, start, length, step=40, flat=0.015):
    """Points of a lane through 'start' that stays at its height, half of the length to each side. On flat land it goes straight on, and
    it ends early at the edge of the survey."""
    first = lie_of_the_land(heights, *start)
    if not first or math.hypot(*first[1:]) < flat:
        raise Stopped("the land there is flat, so it gives a lane no direction; a straight street fits")
    sides = []
    for side in (1, -1):
        at, points, heading = start, [], None
        for _ in range(round(length / 2 / step)):
            here = lie_of_the_land(heights, *at)
            if not here:
                break
            height, east, north = here
            steep = math.hypot(east, north)
            if steep >= flat:
                back = (first[0] - height) / steep ** 2   # metres to go up the slope to be at the first height again
                back = max(-step / 2 / steep, min(step / 2 / steep, back * steep)) / steep if steep else 0
                way = (-north / steep * step * side + east * back, east / steep * step * side + north * back)
                size = math.hypot(*way)
                heading = (way[0] / size, way[1] / size)
            at = (at[0] + heading[0] * step, at[1] + heading[1] * step)
            if not lie_of_the_land(heights, *at):
                break
            points.append(at)
        sides.append(points)
    lane = sides[1][::-1] + [start] + sides[0]
    return [(round(x), round(z)) for x, z in lane]


def level(x, z, length=400):
    """A lane that follows the land, as points for 'street'. It builds nothing."""
    r = length / 2 + 80
    (outcome, text), = city.send([f"survey {x - r:g} {z - r:g} {x + r:g} {z + r:g} step={max(16, math.ceil(2 * r / 60))}"])
    if outcome != "ok":
        raise Stopped(text)
    heights = grid_values(text)
    points = level_lane(heights, (x, z), length)
    stands = [lie_of_the_land(heights, *p)[0] for p in points]
    return " ".join("{:g},{:g}".format(*p) for p in points) + f"\nheight {min(stands):.0f} to {max(stands):.0f} m"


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


def way_on(points, width=12):
    """Beyond each end of a lane, the squares that a longer street would need, as (end, [(x1, z1, x2, z2)])."""
    out = []
    for end, inner in ((points[0], points[1]), (points[-1], points[-2])):
        dx, dz = ((e - i) / math.dist(end, inner) for e, i in zip(end, inner))
        centres = [(end[0] + dx * far, end[1] + dz * far) for far in range(width, ZONE_REACH + 1, 16)]
        out.append((end, [(x - width, z - width, x + width, z + width) for x, z in centres]))
    return out


def street(road, points, zone=None, goes_on=None, pipe="Water Pipe"):
    """Road, then a pipe under all of it, then zoning. Nothing is built unless the game accepts every part of the road.

    'goes_on' says which ends the street will be continued from one day: start, end, both or none. Only whoever plans the city knows that, so with
    zoning it has to be said. The ground beyond those ends stays without zoning."""
    if zone and goes_on not in ("start", "end", "both", "none"):
        raise Stopped("nothing was built. Say which ends this street goes on from later, because homes would close them: goes-on=start, end, both or none")
    roads = lane(road, points)
    ahead = [squares for (_, squares), which in zip(way_on(points), ("start", "end")) if goes_on in (which, "both")]
    there = [standing(squares) for squares in ahead]
    dry = "" if any(comes_to(p, pipe) for piece in pieces(points) for p in (piece[0], piece[2])) else f"; its pipe touches no other {pipe} yet, so join it before anyone moves in"
    run(["test-" + line for line in roads])
    run(roads)
    run(lane(pipe, points))
    if not zone:
        return "road and pipe built" + dry
    cells = 0
    for x, z in along(points):   # a later batch than the road, because the game makes the cells only after it
        r = ZONE_REACH
        (outcome, text), = city.send([f"zone {zone} {x - r:g} {z - r:g} {x + r:g} {z + r:g}"])
        if outcome == "ok":
            cells += int(re.search(r"changed=(\d+)", text).group(1))
        elif not text.startswith("no zonable cells"):
            raise Stopped(f"road and pipe stand, {cells} cells zoned, then: {text}")
    said = ""
    for squares, names in zip(ahead, there):
        if names:   # what stands on ground that loses its zoning is torn down by the game
            said += f"; an end was NOT kept free, because this stands there: {', '.join(names)}"
            continue
        free(squares)
        said += "; an end is kept free"
    return f"road and pipe built, {cells} cells zoned {zone}" + said + dry


def standing(squares):
    return sorted({name for square in squares for _, name, *_ in city.listing("map-buildings", square)})


def free(squares):
    for square in squares:
        city.send(["zone Unzoned {:g} {:g} {:g} {:g}".format(*square)])   # refused where there are no cells, which is as good


def keep(inner, end):
    """Frees the ground ahead of a street that will go on one day: the street that comes from 'inner' and ends, or meets another, at 'end'."""
    if inner == end:
        raise Stopped("two different points are needed: one on the street, and its end")
    if not stands_at(end):
        raise Stopped(f"nothing was changed: no street reaches {end[0]:g},{end[1]:g} today. Name the point where the street ends now, not where it is to go")
    ahead = way_on([inner, end])[-1][1]
    names = standing(ahead)
    if names:   # what stands on ground that loses its zoning is torn down by the game
        raise Stopped(f"nothing was changed, because this stands ahead: {', '.join(names)}")
    free(ahead)
    return f"{ZONE_REACH} m ahead of {end[0]:g},{end[1]:g} are free of zoning"


def stands_at(point, reach=6):
    """Whether any street or path ends or meets another at a spot."""
    x, z = point
    rows = city.listing("map-roads", (x - 60, z - 60, x + 60, z + 60))
    return any(math.dist(point, tuple(map(float, end.split(",")))) <= reach for row in rows for end in row[2:4])


def comes_to(point, net, reach=4):
    """Whether a network of this very name comes to a spot."""
    x, z = point
    return any(name == net for _, name, *_ in city.listing("map-roads", (x - reach, z - reach, x + reach, z + reach)))


AT_ONCE = 16   # tests in one message: quick for the game, and few are wasted when an early one fits


def tried(lines):
    """Tests one line after the other and gives (number, outcome, text) for each. An older mod skips what follows a refusal; that is asked again."""
    start = 0
    while start < len(lines):
        for outcome, text in city.send(lines[start:start + AT_ONCE]):
            if outcome == "skipped":
                break
            yield start, outcome, text
            start += 1


def first(command, spots, build=True):
    """Builds at the first spot that the game accepts, and says why it passed over the others."""
    said = []
    for n, outcome, text in tried([f"test-{command} {x:g} {z:g}" for x, z in spots]):
        x, z = spots[n]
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
    spots = spread_best(values, count * 8, apart)
    for n, outcome, text in tried([f'test-place "{building}" {x:g} {z:g}' for x, z in spots]):
        spot = spots[n]
        if outcome == "ok":
            found.append(f"{spot[0]:g},{spot[1]:g} {kind}={values[spot]:g} {text}")
            if len(found) == count:
                break
    return "\n".join(found) or f"no spot with {kind} was accepted there"


def easy(heights, reach=240, gentle=0.04):
    """The share of the surveyed land that slopes less than 'gentle'."""
    lies = [lie for lie in (lie_of_the_land(heights, x, z, reach) for x, z in heights) if lie]   # a corner has too few neighbours to tell
    return sum(math.hypot(*lie[1:]) < gentle for lie in lies) / max(1, len(lies))


def land(step=160):
    """The tiles that can be bought now, the flattest first. Which one the city needs is a decision."""
    (outcome, text), = city.send(["tiles"])
    if outcome != "ok":
        raise Stopped(text)
    rows = []
    for x, z, state, x1, z1, x2, z2, cost in (line.split() for line in text.splitlines()[1:]):
        if state != "buyable":
            continue
        (outcome, survey), = city.send([f"survey {x1} {z1} {x2} {z2} step={step}"])
        if outcome != "ok":
            raise Stopped(survey)
        water = survey.count("~")
        heights = grid_values(survey)
        rows.append((easy(heights), f"tile {x} {z}, x {x1} to {x2}, z {z1} to {z2}: {cost}, {easy(heights):.0%} slopes less than 4%, {water / len(heights):.0%} water"))
    return "\n".join(text for _, text in sorted(rows, reverse=True)) or "no tile can be bought now; milestones open more"


def price(lines):
    """What a plan costs, once and every week, asked from the game piece by piece. It lists every refusal instead of stopping at the first."""
    total, weekly, refused, tested = 0, 0.0, [], 0
    pieces = [line for line in lines if line.split()[0] in ("road", "place")]   # zoning is free, and the rest has no test
    for n, outcome, text in tried(["test-" + line for line in pieces]):
        line, tested = pieces[n], tested + 1
        cost = re.search(r"cost=(\d+)", text)
        if outcome == "ok" and cost:
            total += int(cost.group(1))
            upkeep = re.search(r"upkeep=([\d.]+)", text)
            weekly = None if weekly is None or not upkeep else weekly + float(upkeep.group(1))
        else:
            refused.append(f"{line}\n  {text}")
    if refused:
        raise Stopped(f"{len(refused)} of {tested} pieces are refused as things stand now; the others cost {total}\n" + "\n".join(refused))
    if not tested:
        return "there is nothing in it that has a price"
    (known, status), = city.send(["status"])
    return f"{tested} pieces, cost {total}" + (afterwards(reading(status), total, weekly) if known == "ok" else "")


def afterwards(now, cost, weekly):
    """What a purchase does to the bank and to every week after it. 'weekly' is None when an older mod does not tell the upkeep."""
    left, income = now["money"] - cost, now["weekly-balance"] - round(weekly or 0)
    if left < 0:
        later = f"{-left} is missing" + (f"; saved in about {math.ceil(-left / now['weekly-balance'])} weeks" if now["weekly-balance"] > 0 else "")
    elif income > 0:
        later = f"the bank is back at {now['money']} in about {math.ceil(cost / income)} weeks"
    elif income < 0:
        later = f"the bank would be empty in about {left // -income} weeks"
    else:
        later = "the bank would not recover"
    upkeep = "its upkeep is not known: the mod in the game is older than this tool" if weekly is None else f"upkeep {weekly:g} a week at a budget of 100%"
    return (f", {upkeep}\nbank: {now['money']} -> {left}\na week: {now['weekly-balance']} -> {income}{' before upkeep' if weekly is None else ''}\n"
            f"{later}, if nothing else changes")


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
        ways = [(s, t) for t in around(goal) for s in starts if math.dist(s, t) >= 24]
        legs = ['"{}" {:g} {:g} {:g} {:g}'.format(net, *s, *t) for s, t in ways]
        for n, outcome, text in tried(["test-road " + leg for leg in legs]):
            if outcome == "ok":
                (start, to), leg = ways[n], legs[n]
                break
        else:
            raise Stopped(f"no way found to {goal[0]:g},{goal[1]:g}; the line stands up to {stood[-1] if stood else 'nowhere'}. "
                          "If a pole stands close to a building there, begin on another side of that building")
        run(["road " + leg])
        cost += int(re.search(r"cost=(\d+)", text).group(1))
        stood, starts = (stood or [start]) + [to], [to]
    return "poles at " + " ".join("{:g},{:g}".format(*p) for p in stood) + f", cost {cost}"


SHOWN = (("people", "population"), ("happiness", "happiness"), ("unemployment", "unemployment%"), ("a week", "weekly-balance"), ("bank", "money"),
         ("homes wanted", "residential"), ("shops wanted", "commercial"), ("work wanted", "workplace"))


def reading(status):
    """The 'status' reply as {name: number}, with its date, and why time stands still, if it does."""
    out = {name: int(value) for name, value in re.findall(r"([\w%-]+)=(-?\d+)(?=[\s/]|$)", status)}
    out["date"] = datetime.date.fromisoformat(re.search(r"date=(\S+)", status).group(1))
    out["paused"] = re.search(r"paused=(\S+)", status).group(1)
    building = re.search(r"building=(\S+)", status)
    if building:
        out["building"] = building.group(1)
    return out


def little_moves(seen, weeks=3):
    """Over the last weeks the number of people changed by no more than 3% and they are no less happy. Whether the city has absorbed the last step is for whoever looks at it to say."""
    now = seen[-1]
    then = [r for r in seen if (now["date"] - r["date"]).days >= 7 * weeks]
    if not then:
        return False
    before = then[-1]
    return abs(now["population"] - before["population"]) <= before["population"] * 0.03 and now["happiness"] >= before["happiness"] - 1


QUIET = "little moved in the last three weeks: people within 3%, happiness not lower. Look whether the last step is really absorbed"


def why_stop(seen, new_troubles, weeks, people, bank=0):
    """The reason to stop the clock now, or None. The player's stop comes first, then trouble, because it is what the others would hide."""
    now, start = seen[-1], seen[0]
    if now.get("building") == "Locked":
        return "the player pressed the button to stop you. Build nothing and do not start the clock again until they allow it"
    if new_troubles:
        return "trouble: " + "; ".join(new_troubles)
    if now["paused"] == "True" and len(seen) > 1:
        return "someone paused the game. Ask before you let time run again, if it was not you"
    if now["paused"].startswith("by"):
        return "a window of the game holds the time, perhaps a milestone"
    if people and now["population"] >= people:
        return f"{now['population']} people reached"
    if bank and now["money"] >= bank:
        return f"{now['money']} in the bank"
    if (now["date"] - start["date"]).days >= 7 * weeks:
        return f"{weeks} weeks are over, and {QUIET if little_moves(seen) else 'the city is still changing'}"
    if not people and not bank and little_moves(seen):
        return QUIET
    return None


def compared(first, last):
    """Before and after, one figure a line."""
    return "\n".join(f"{label}: {first[key]} -> {last[key]}" for label, key in SHOWN if key in first and key in last)


def wishes(words):
    """What 'settle' was asked, as its arguments. A word it does not know is refused, because time that has passed cannot be taken back."""
    out = {}
    for word in words:
        name, _, value = word.partition("=")
        if word.isdecimal() and "weeks" not in out:
            out["weeks"] = int(word)
        elif name in ("people", "bank") and value.isdecimal():
            out[name] = int(value)
        elif name == "knowing" and value:
            out["knowing"] = [k for k in value.split(",") if k]
        else:
            raise Stopped(f"settle does not know '{word}', so no time has passed. It takes [WEEKS] [people=N] [bank=N] [knowing=WARNING,...]")
    return out


def remember(text, weeks=0):
    """The city's own notebook keeps what came of each run, so that it does not depend on anyone writing it down."""
    import notes
    try:
        (outcome, status), = city.send(["status"])
        if outcome == "ok" and notes.city_name(status):
            notes.went(text, status, city.bridge_root())
            return notes.overdue(status, city.bridge_root(), weeks)
    except (city.Unreachable, city.OutcomeUnknown, OSError):
        pass   # a lost note is no reason to lose the result
    return ""


def settle(weeks=8, people=0, speed=3, patience=100, knowing=(), bank=0):
    """Lets time run until little moves any more, and pauses it at the first trouble that was not there before.

    'knowing' names warnings whose cause is understood and treated; they do not stop the clock again. 'patience' is in real seconds. The clock is always stopped at the end, also after an error, so that a city never runs on unwatched.
    """
    import ear
    import health
    wake, kinds, before = health.chosen(ear.nest()), {}, None

    def look():
        nonlocal before
        (outcome, status), (known, stats) = city.send(["status", "stats"])
        if outcome != "ok":
            raise Stopped(status)
        rows = city.warnings()
        marks = [row.rsplit(" | ", 1)[1] for row in rows if " | " in row]
        here = city.facilities(rows, kinds)
        lasting, before = {k: v for k, v in here.items() if before is None or k in before}, here   # what stood there at the start is known; later it has to last for two looks
        troubles = health.troubles(status, marks, {}, stats if known == "ok" else "", wake, lasting)
        if marks.count("Fire") < wake["many"]:
            troubles.pop("warning Fire", None)   # one burning house is work for the fire house, not a reason to stop the city
        return reading(status), troubles
    now, old = look()
    seen, deadline, reason = [now], time.time() + patience, None
    run([f"time {speed}"])
    try:
        while not reason:
            time.sleep(2)
            now, troubles = look()
            seen.append(now)
            reason = why_stop(seen, [text for kind, text in troubles.items() if kind not in old and not any(word in kind for word in knowing)], weeks, people, bank)
            if not reason and time.time() > deadline:
                reason = "still changing; run it again to go on"
    finally:
        (paused, _), = city.send(["time 0"])
    if paused != "ok" and now["paused"] == "False":
        reason += ". The clock could not be paused and may still run: ask the player to pause the game"
    known = "\nknown before: " + "; ".join(old.values()) if old else ""
    due = remember(f"Time ran for {(now['date'] - seen[0]['date']).days} days, then: {reason}\n" + "; ".join(compared(seen[0], now).splitlines()), wake["inspect"])
    return f"stopped after {(now['date'] - seen[0]['date']).days} days: {reason}\n{compared(seen[0], now)}{known}" + (f"\n{due}" if due else "")

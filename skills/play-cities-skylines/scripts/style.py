"""The character of a quarter, read from what stands there, so that a new one can continue it."""
import math
import re
from collections import Counter

GREEN = ("Park", "Plaza", "Playground", "Garden", "Gazebo", "Basketball", "Tennis")
NOT_GREEN = ("College Park", "Parking", "SubBuilding", "Service Point", "Side Gate")
PARTS = re.compile(r"sub\d*$|sub1 |SubBuilding|Pillar|Pole|Junction", re.I)


def homes(name):
    """'house', 'apartments' or None. The game names its homes by style; shops share some of those names."""
    n = name.lower()
    if "commercial" in n:
        return None
    if re.match(r"l\d.*(detached|villa)|art deco house|college park", n):   # the last two come with content packs
        return "house"
    return "apartments" if re.match(r"h\d.*(blockhouse|tenement)", n) or "eco_residential_high" in n else None


def is_green(name):
    return any(k in name for k in GREEN) and not any(k in name for k in NOT_GREEN) and not PARTS.search(name)


def is_station(name):
    return "Station" in name and any(k in name for k in ("Metro", "Train", "Monorail", "Bus")) and not PARTS.search(name)


def is_street(name):
    return any(k in name for k in ("Road", "Street", "Avenue")) and not any(k in name for k in ("Line", "Bus", "Depot", "Industry"))


def middle(values):
    s = sorted(values)
    return s[len(s) // 2] if s else None


def grid(streets):
    """(share of the street length that follows one straight grid, how far that grid is turned in degrees)."""
    turns = [(math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])) % 90, math.dist(a, b)) for _, a, b in streets]
    off = lambda turn, k: min(abs(turn - k), 90 - abs(turn - k))
    along = {k: sum(l for t, l in turns if off(t, k) <= 4) for k in range(90)}
    most = max(along.values())
    best = middle([k for k, l in along.items() if l > most * 0.999])
    return most / (sum(l for _, l in turns) or 1), best


def describe(buildings, roads, centre, reach):
    """buildings: [(name, (x, z))], roads: [(name, start, end)]. Parks and stations outside the quarter count too, if they are near."""
    inside = lambda p: math.dist(p, centre) <= reach
    here = [(n, p) for n, p in buildings if inside(p)]
    lived = [(homes(n), p) for n, p in here if homes(n)]
    streets = [(n, a, b) for n, a, b in roads if is_street(n) and (inside(a) or inside(b))]
    if not lived or not streets:
        return "too little stands here to speak of a style; choose a spot inside a quarter, or a wider reach"
    kinds, length = Counter(k for k, _ in lived), Counter()
    for n, a, b in streets:
        length[n] += math.dist(a, b)
    total = sum(length.values())
    share = lambda word: round(100 * sum(l for n, l in length.items() if word in n) / total)
    ends = Counter(p for _, a, b in streets for p in (a, b))
    crossings = [p for p, n in ends.items() if n >= 3]
    gap = middle([min(math.dist(p, q) for q in crossings if q != p) for p in crossings]) if len(crossings) > 1 else None
    out = [f"{len(here)} buildings within {reach:g} m",
           "homes: " + ", ".join(f"{100 * n // len(lived)}% {k}" for k, n in kinds.most_common()),
           "streets: " + ", ".join(f"{n} {100 * l / total:.0f}%" for n, l in length.most_common(4)),
           f"{share('Tree')}% of street length has trees, {share('Pedestrian')}% is for pedestrians"]
    straight, turn = grid(streets)
    out.append(f"{100 * straight:.0f}% of street length follows one straight grid, turned {turn} degrees; the rest curves or runs its own way")
    if gap:
        out.append(f"junctions typically {gap:.0f} m apart")
    for label, test in (("park or plaza", is_green), ("station", is_station)):
        places = [p for n, p in buildings if test(n)]
        if places:
            out.append(f"typical home to the nearest {label}: {middle([min(math.dist(h, p) for p in places) for _, h in lived]):.0f} m in a straight line")
    common = Counter(n for n, _ in here if is_green(n)).most_common(4)
    if common:
        out.append("green: " + ", ".join(f"{n} x{c}" for n, c in common))
    return "\n".join(out)

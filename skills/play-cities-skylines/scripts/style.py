"""What stands in a quarter, and the measurements of it. Which of it is a home, a street or a park is said by whoever asks, after looking:
content packs and Workshop items carry any name, so no list of names here could know."""
import math
from collections import Counter
from fnmatch import fnmatchcase

LISTED = 40


def named(name, patterns):
    return any(fnmatchcase(name, p) for p in patterns)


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


def lengths(nets):
    out = Counter()
    for n, a, b in nets:
        out[n] += math.dist(a, b)
    return out


def near(nets, centre, reach):
    return [(n, a, b) for n, a, b in nets if min(math.dist(a, centre), math.dist(b, centre)) <= reach]


def stands(buildings, nets, centre, reach):
    """Everything there by name, the most common first. It sorts nothing into kinds."""
    here = Counter(n for n, p in buildings if math.dist(p, centre) <= reach)
    out = [f"{sum(here.values())} buildings within {reach:g} m:"] + [f"  {c} x {n}" for n, c in here.most_common(LISTED)]
    if len(here) > LISTED:
        out.append(f"  and {len(here) - LISTED} more names; choose a shorter reach to see them")
    out += ["roads, pipes, lines and paths, by length:"] + [f"  {l:.0f} m {n}" for n, l in lengths(near(nets, centre, reach)).most_common(LISTED)]
    return "\n".join(out + ["Look at a picture, decide what is what, and ask again with homes=NAME streets=NAME near=NAME (each as often as needed, * stands for anything)."])


def measure(buildings, nets, centre, reach, homes=(), streets=(), near_to=()):
    """Figures of what was named. What is near is searched for outside the quarter too."""
    out, lived = [], [(n, p) for n, p in buildings if math.dist(p, centre) <= reach and named(n, homes)]
    if homes:
        out.append(f"{len(lived)} homes: " + ", ".join(f"{c} x {n}" for n, c in Counter(n for n, _ in lived).most_common(8)))
    ways = [w for w in near(nets, centre, reach) if named(w[0], streets)]
    if streets and not ways:
        out.append("no such street within reach")
    if ways:
        length = lengths(ways)
        total = sum(length.values()) or 1
        out.append("streets: " + ", ".join(f"{n} {100 * l / total:.0f}%" for n, l in length.most_common(8)))
        straight, turn = grid(ways)
        out.append(f"{100 * straight:.0f}% of their length follows one straight grid, turned {turn} degrees")
        ends = Counter(p for _, a, b in ways for p in (a, b))
        crossings = [p for p, n in ends.items() if n >= 3]
        if len(crossings) > 1:
            out.append(f"junctions typically {middle([min(math.dist(p, q) for q in crossings if q != p) for p in crossings]):.0f} m apart")
    for pattern in near_to:
        places = [p for n, p in buildings if named(n, [pattern])]
        if not places or not lived:
            out.append(f"{pattern}: " + ("nothing has that name" if not places else "name the homes too"))
        else:
            ways_there = [min(math.dist(h, p) for p in places) for _, h in lived]
            out.append(f"from a home to the nearest {pattern}: typically {middle(ways_there):.0f} m, at most {max(ways_there):.0f} m, in a straight line")
    return "\n".join(out)

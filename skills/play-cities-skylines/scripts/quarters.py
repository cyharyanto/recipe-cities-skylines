"""The city piece by piece: who lives and works where, how full each street is, and what reaches each spot. As a table, or as one picture for one figure.

It only counts and draws what the game counts. Which quarter needs a wider street, denser homes, another school or a different budget is for the agent to
judge, with the brief and the pictures beside it.
"""
import html
import math
import re
from collections import defaultdict

import city
import town

AGES = ("children", "teens", "young-adults", "adults", "seniors")
COUNTS = ("people", *AGES, "homes", "empty-homes", "jobs", "open-jobs", "without-work")   # what can be drawn as dots; 'traffic' as streets, anything else as what the game spreads over the land
INK, MUTED, GROUND, STREET, BLUE = "#191919", "#666666", "#ffffff", "#c9c9c9", "#257de0"
STEPS = ("#cce3fd", "#84b9f3", "#519ced", "#257de0", "#1757ac", "#0e3d7e")   # one hue, light to dark
WIDTH, SIDE = 1500, 380


MOST = 1500   # buildings that are asked one by one; in a larger city evenly spread ones stand for the rest


def levels(rows, told):
    """How far what grew on zones has come, by the game's own classes, and what the game says is missing. 'rows' from 'map-people', 'told' {id: its 'inspect' text}."""
    kinds = defaultdict(list)
    for row in rows:
        if row[0] in told:
            kinds[row[1].split("/")[0]].append((int(row[2]), told[row[0]]))
    out = []
    for kind, some in sorted(kinds.items()):
        count, missing, moods = defaultdict(int), defaultdict(int), []
        for level, text in some:
            count[level] += 1
            mood = re.search(r"happiness=(\d+)", text)
            if mood:
                moods.append(int(mood.group(1)))
            need = text.partition("to improve: ")[2].strip().split("\n")[0].split(". ")[0].rstrip(".")
            if need:
                missing[level, need] += 1
        out.append(f"{kind}: {len(some)} buildings, " + ", ".join(f"level {n}: {count[n]}" for n in sorted(count)) + (f"; happiness {sum(moods) / len(moods):.0f}" if moods else ""))
        out += [f"  {n} at level {level}: {need}" for (level, need), n in sorted(missing.items(), key=lambda item: -item[1])[:5]]
    return "\n".join(out) or "nothing has grown on zones there yet"


def look_at_levels(area=None):
    rows = [row for row in city.listing("map-people", area or (-9000, -9000, 9000, 9000)) if row[1].split("/")[0] in city.ZONED]
    step = -(-len(rows) // MOST) or 1
    asked, told = rows[::step], {}
    for i in range(0, len(asked), 80):
        part = asked[i:i + 80]
        told.update({row[0]: text for row, (outcome, text) in zip(part, city.send(["inspect " + row[0] for row in part])) if outcome == "ok"})
    return (f"asked {len(asked)} of {len(rows)} buildings\n" if step > 1 else "") + levels(asked, told)


def read_people(rows):
    """[(id, kind, (x, z), {figure: number})] from 'map-people'."""
    out = []
    for i, kind, _, at, homes, ages, idle, jobs in rows:
        (lived, all_homes), (filled, places) = (map(int, pair.split("/")) for pair in (homes, jobs))
        old = dict(zip(AGES, map(int, ages.split())))
        out.append((i, kind, tuple(map(float, at.split(","))), {"people": sum(old.values()), **old, "homes": all_homes, "empty-homes": all_homes - lived,
                                                               "jobs": places, "open-jobs": max(0, places - filled), "without-work": int(idle)}))
    return out


def read_traffic(rows):
    point = lambda text: tuple(map(float, text.split(",")))
    return [(i, name, point(a), point(b), int(full)) for i, name, a, b, full, _ in rows]


def table(people, streets, size=400):
    """One row for each square of the land that holds something, the most people first, then the fullest streets."""
    square = lambda p: (math.floor(p[0] / size) * size, math.floor(p[1] / size) * size)
    sums, worst = defaultdict(lambda: defaultdict(int)), defaultdict(int)
    for _, _, at, figures in people:
        for name, n in figures.items():
            sums[square(at)][name] += n
    for _, _, a, b, full in streets:
        here = square(((a[0] + b[0]) / 2, (a[1] + b[1]) / 2))
        worst[here] = max(worst[here], full)
    out = [f"squares of {size:g} m, named by their south-west corner", "x,z | people | children+teens seniors % | homes empty | jobs open | without work | fullest street %"]
    for at in sorted(set(sums) | set(worst), key=lambda s: (-sums[s]["people"], s)):
        s = sums[at]
        part = lambda n: round(100 * n / s["people"]) if s["people"] else 0
        out.append(f"{at[0]:g},{at[1]:g} | {s['people']} | {part(s['children'] + s['teens'])} {part(s['seniors'])} | {s['homes']} {s['empty-homes']} | {s['jobs']} {s['open-jobs']} | {s['without-work']} | {worst[at]}")
    out.append("fullest streets:")
    out += [f"  {full}% {name} {a[0]:g},{a[1]:g} to {b[0]:g},{b[1]:g} (id {i})" for i, name, a, b, full in sorted(streets, key=lambda s: -s[4])[:12]]
    return "\n".join(out)


def step_of(value, top):
    return STEPS[min(len(STEPS) - 1, int(len(STEPS) * value / top))] if top else STEPS[0]


def round_up(n):
    """The next number that is easy to read in a legend."""
    if n <= 5:
        return max(1, math.ceil(n))
    tens = 10 ** math.floor(math.log10(n))
    return next(int(k * tens) for k in (1, 2, 5, 10) if k * tens >= n)


def draw(figure, view, streets, people=(), spread=None, note=""):
    """One figure on the map, north up: dots on buildings, colour on streets, or colour on the land."""
    x1, z1, x2, z2 = view
    k = WIDTH / (x2 - x1)
    tall = max(520, (z2 - z1) * k)
    xy = lambda p: ((p[0] - x1) * k, (z2 - p[1]) * k)
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH + SIDE} {tall:.0f}" font-family="Segoe UI, Arial, sans-serif">',
           f'<rect width="{WIDTH + SIDE}" height="{tall:.0f}" fill="{GROUND}"/><clipPath id="m"><rect width="{WIDTH}" height="{tall:.0f}"/></clipPath><g clip-path="url(#m)">']
    key = []
    if spread:
        top = round_up(max(spread.values()) or 1)
        xs = sorted({p[0] for p in spread})
        side = (xs[1] - xs[0]) * k + 0.6 if len(xs) > 1 else 20
        for p, v in spread.items():
            if v > 0:
                x, y = xy(p)
                out.append(f'<rect x="{x - side / 2:.1f}" y="{y - side / 2:.1f}" width="{side:.1f}" height="{side:.1f}" fill="{step_of(v, top)}"/>')
        key = [(c, f"{top * i / len(STEPS):.0f} to {top * (i + 1) / len(STEPS):.0f}") for i, c in enumerate(STEPS)]
    for _, _, a, b, full in sorted(streets, key=lambda s: s[4]):
        (ax, ay), (bx, by) = xy(a), xy(b)
        traffic = figure == "traffic"
        out.append(f'<line x1="{ax:.1f}" y1="{ay:.1f}" x2="{bx:.1f}" y2="{by:.1f}" stroke="{step_of(full, 100) if traffic else MUTED if spread else STREET}" stroke-width="{4 + full / 14 if traffic else 2.5:.1f}" stroke-linecap="round"/>')
    if figure == "traffic":
        key = [(c, f"{100 * i / len(STEPS):.0f} to {100 * (i + 1) / len(STEPS):.0f}% full") for i, c in enumerate(STEPS)]
    dots = [(at, figures[figure]) for _, _, at, figures in people if figures.get(figure)] if not spread and figure != "traffic" else []
    top = round_up(max((n for _, n in dots), default=1))
    radius = lambda n: 4 + 20 * math.sqrt(n / top)
    for at, n in sorted(dots, key=lambda d: -d[1]):
        x, y = xy(at)
        out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{radius(n):.1f}" fill="{BLUE}" fill-opacity="0.8" stroke="{GROUND}" stroke-width="2"/>')
    metres = 500
    out.append(f'</g><rect x="24" y="{tall - 24:.0f}" width="{metres * k:.0f}" height="4" fill="{INK}"/><text x="24" y="{tall - 32:.0f}" font-size="18" fill="{MUTED}">{metres} m, north is up</text>')
    x, y = WIDTH + 28, 50
    out.append(f'<text x="{x}" y="{y}" font-size="28" font-weight="700" fill="{INK}">{html.escape(re.sub(r"(?<=[a-z])(?=[A-Z])|-", " ", figure).capitalize())}</text>')
    if figure in COUNTS:
        y += 36
        out.append(f'<text x="{x}" y="{y}" font-size="19" fill="{MUTED}">{sum(n for _, n in dots):,} in {len(dots):,} buildings</text>')
        for n in sorted({top, max(1, round_up(top / 4)), 1}, reverse=True):
            y += 54
            out.append(f'<circle cx="{x + 24}" cy="{y - 6}" r="{radius(n):.1f}" fill="{BLUE}" fill-opacity="0.8"/><text x="{x + 62}" y="{y}" font-size="19" fill="{INK}">{n:,} in one building</text>')
    for colour, words in key:
        y += 34
        out.append(f'<rect x="{x}" y="{y - 16}" width="26" height="20" fill="{colour}"/><text x="{x + 40}" y="{y}" font-size="19" fill="{INK}">{words}</text>')
    for line in filter(None, note.split("\n")):
        y += 34
        out.append(f'<text x="{x}" y="{y}" font-size="17" fill="{MUTED}">{html.escape(line)}</text>')
    return "\n".join(out + ["</svg>"])


def around(people, streets, room=120):
    """A view that holds everything that was built, with a little room."""
    points = [at for _, _, at, _ in people] or [p for _, _, a, b, _ in streets for p in (a, b)]
    if not points:
        raise town.Stopped("nothing stands there yet")
    return [min(p[0] for p in points) - room, min(p[1] for p in points) - room, max(p[0] for p in points) + room, max(p[1] for p in points) + room]


def look(area=None):
    where = (area,) if area else ()
    return read_people(city.listing("map-people", *where)), read_traffic(city.listing("map-traffic", *where))


def picture(figure, path, area=None):
    import atlas
    people, streets = look(area)
    view = list(area) if area else around(people, streets)
    spread = None
    if figure not in COUNTS and figure != "traffic":
        spread, _ = atlas.read("reach " + figure, view, max(40, round(max(view[2] - view[0], view[3] - view[1]) / 80)))
    note = "What the game spreads over the land.\nMore is more; each kind has its own scale." if spread else ""
    path.write_text(draw(figure, view, streets, people, spread, note), encoding="utf-8")

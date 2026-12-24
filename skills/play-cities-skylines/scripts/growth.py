#!/usr/bin/env python3
"""growth.py                       lists the cities among the player's saves
growth.py NAME [PICTURE.svg]    how the player grew the city whose saves begin with NAME; the picture shows what was added when

Saves are only read, and what is read from them stays in cities/saves/. The game need not run."""
import json
import math
import re
import subprocess
import sys
from collections import Counter, OrderedDict, defaultdict
from pathlib import Path
from statistics import median

from style import homes

HERE = Path(__file__).parent
FOLDERS = ("/mnt/?/Users/*/AppData/Local/Colossal Order/Cities_Skylines/Saves", "/mnt/?/Program Files*/Steam/userdata/*/255710/remote",
           "/mnt/?/Steam*/userdata/*/255710/remote")
OURS = re.compile(r"^(Claude|Before Claude|AutoSave|QuickSave)")   # copies made by the mod or the game, not steps of the player
YEAR = 585.14 * 365.25   # frames in a year of the game

GROWN = re.compile(r"^[LH]\d.*\dx\d|^\dx\d[_ ]|^eco[_ ]|^(hightech )?office |^(residential|commercial) |^rci|^college |^art deco|officebuilding"
                   r"|^game store|^future store|^newks|^brick commercial|^(forestry|farming) ?\dx", re.I)
SERVICES = OrderedDict((k, re.compile(p, re.I)) for k, p in (
    ("water", r"water (tower|intake|outlet|treatment)"), ("power", r"power plant|wind turbine|solar|power house"),
    ("rubbish", r"landfill|combustion plant|recycling|waste "), ("clinic", r"medical|hospital|child health|eldercare"),
    ("cemetery", r"cemetery|crematory"), ("fire house", r"^fire"), ("police", r"police|prison"),
    ("school", r"elementary|high.?school|community school|^university( of|_eu|$)|library"),
    ("station", r"(metro|train|monorail|bus|tram).*(station|hub)|(station|hub).*(metro|train|monorail|bus|tram)"),
    ("park", r"park(?!ing)|plaza|playground|garden")))
FACTORY = re.compile(r"factory|sweatshop|(?<!transfer )facility", re.I)   # a waste transfer facility is a service
CAPACITY = {"electricity": "ElectricityCapacity", "water": "WaterCapacity", "sewage": "SewageCapacity"}


def kind(name):
    """'grown' for what people build by themselves on zoned land, a service, or None."""
    if GROWN.search(name):
        return "grown"
    return next((k for k, p in SERVICES.items() if p.search(name)), None)


def is_street(name):
    return bool(re.search(r"road|street|avenue", name, re.I)) and not re.search(r"line$|connection", name, re.I)


def is_rail(name):
    return bool(re.search(r"train track|metro track|monorail track", name, re.I)) and not re.search(r"connection|station", name, re.I)


class Near:
    """Finds things near a spot without looking at all of them."""

    def __init__(self, things, cell=100):
        self.cell, self.at = cell, defaultdict(list)
        for x, z, *rest in things:
            self.at[int(x // cell), int(z // cell)].append((x, z, *rest))

    def __call__(self, x, z, reach):
        i, j, n = int(x // self.cell), int(z // self.cell), int(reach // self.cell) + 1
        return [t for a in range(i - n, i + n + 1) for b in range(j - n, j + n + 1) for t in self.at.get((a, b), ())
                if math.dist(t[:2], (x, z)) <= reach]


def grown(save):
    return [(x, z, number) for name, number, x, z, given in save["buildings"] if not given and kind(name) == "grown"]


def along(save, wanted):
    """Points every 30 m or so on the wanted lines: (x, z, build number)."""
    points = []
    for name, number, x1, z1, x2, z2, given in save["segments"]:
        if wanted(name) and not given:
            n = max(1, int(math.dist((x1, z1), (x2, z2)) // 30))
            points += [(x1 + (x2 - x1) * i / n, z1 + (z2 - z1) * i / n, number) for i in range(n + 1)]
    return points


def in_order(saves):
    """One city from its first save to its last. The same name on another map is another city; the largest group is meant."""
    maps = defaultdict(dict)
    for s in saves:
        if s["people"]:
            maps[s["map"]][s["frame"]] = s   # saved twice at the same moment counts once
    group = max(maps.values(), key=len, default={})
    return [group[f] for f in sorted(group)]


def pipes_first(saves):
    """(buildings that came up on fresh land, how many of them had a water pipe within 100 m before they came)."""
    fresh = served = 0
    for a, b in zip(saves, saves[1:]):
        old, pipes = Near(grown(a)), Near(along(b, lambda n: n in ("Water Pipe", "Heating Pipe")))   # a heating pipe carries water too
        for x, z, number in grown(b):
            if number > a["buildIndex"] and not old(x, z, 150):
                fresh += 1
                served += any(p[2] < number for p in pipes(x, z, 100))
    return fresh, served


def taken_down(a, b):
    """How many grown buildings of the first save are gone from their spot in the second. Moved or replaced ones count."""
    spots = {(round(x), round(z)) for _, _, x, z, _ in b["buildings"]}
    return sum((round(x), round(z)) not in spots for x, z, _ in grown(a))


def first_services(save):
    """[(service, how many buildings had grown when the first one came)], in that order. Build numbers only ever rise."""
    homes, first = [n for *_, n in grown(save)], {}
    for name, number, _, _, given in save["buildings"]:
        k = kind(name)
        if not given and k and k != "grown":
            first[k] = min(number, first.get(k, number))
    return [(k, sum(h < n for h in homes)) for k, n in sorted(first.items(), key=lambda t: t[1])]


def capacity_steps(saves):
    """{service: [(share in use just before capacity was added, share after)]}. Use between two saves is estimated from the people."""
    steps = defaultdict(list)
    for a, b in zip(saves, saves[1:]):
        people = b["history"].get("EducatedCount")
        for name, statistic in CAPACITY.items():
            history, (use_b, cap_b), (use_a, _) = b["history"].get(statistic), b["limits"][name], a["limits"][name]
            if not people or not people[2] or not history or len(history[2]) < 5 or not history[2][-1] or not cap_b:
                continue
            start, end, values = history
            scale, each, last = cap_b / history[2][-1], (end - start) / len(values), 0
            for i in range(2, len(values) - 2):
                frame = start + (i + 0.5) * each
                before, after = max(values[i - 2:i]), min(values[i + 1:i + 3])   # weather makes power wobble; a real step stays
                if frame < a["frame"] or i - last < 4 or not before or after < before * 1.12 or values[i] < before * 1.02:
                    continue
                last = i
                w = min(1, (frame - a["frame"]) / (b["frame"] - a["frame"]))
                per_head = use_a / a["people"] * (1 - w) + use_b / b["people"] * w
                j = min(len(people[2]) - 1, int((frame - people[0]) / (people[1] - people[0]) * len(people[2])))
                used = per_head * people[2][max(0, j)]
                steps[name].append((used / before / scale, used / after / scale))
    return steps


def siting(save):
    """Where homes stand in relation to what nobody wants, or everybody wants, beside them: [(what, typical distance in m)] and
    the share of homes within 150 m of a factory (None without factories)."""
    placed = [(name, x, z) for name, _, x, z, given in save["buildings"] if not given]
    lived = [(x, z) for name, x, z in placed if homes(name)]
    if not lived:
        return [], None
    sample = lived[::len(lived) // 500 + 1]

    def nearest(spots, others):
        index = Near(others)
        for p in spots:
            for reach in (150, 500, 1500, 5000, 20000):
                found = index(*p, reach)
                if found:
                    yield min(math.dist(q, p) for q in found)
                    break

    factories = [(x, z) for name, x, z in placed if FACTORY.search(name)]
    far = [("home to park", list(nearest(sample, [(x, z) for name, x, z in placed if kind(name) == "park"])))]
    for what in ("rubbish", "power"):   # from the plant's side: one plant near homes matters, however far the other homes are
        far.append((f"{what} plant to home", list(nearest([(x, z) for name, x, z in placed if kind(name) == what], lived))))
    beside = None
    if factories:
        index = Near(factories)
        beside = sum(bool(index(*p, 150)) for p in sample) / len(sample)
    return [(what, median(d)) for what, d in far if d], beside


def with_the_land(save, steep=40):
    """How streets lie on sloping land: (km of street there, share of it within 30 degrees of level). Streets laid without a look at the
    land would come to a third. 'steep' is in metres per km; flatter land gives a street no direction to follow."""
    level = total = 0
    for (name, _, x1, z1, x2, z2, given), (east, north) in zip(save["segments"], save.get("slopes", ())):
        long, slope = math.dist((x1, z1), (x2, z2)), math.hypot(east, north)
        if given or not long or slope < steep or not is_street(name) or re.search(r"bridge|elevated|tunnel|slope", name, re.I):
            continue
        climb = abs(east * (x2 - x1) + north * (z2 - z1)) / long
        total += long
        level += long * (climb <= slope / 2)   # half of the slope is what a street at 30 degrees climbs
    return total / 1000, level / total if total else None


def shares(save):
    total = sum(cells for _, cells in save["zones"].values()) or 1
    of = lambda *names: round(100 * sum(save["zones"].get(n, (0, 0))[1] for n in names) / total)
    return {"houses": of("ResidentialLow"), "flats": of("ResidentialHigh"), "shops": of("CommercialLow", "CommercialHigh"),
            "factories": of("Industrial"), "offices": of("Office")}


def report(saves):
    if len(saves) < 2:
        return "one save shows a city, not how it grew; at least two of the same city are needed"
    out = ["people  date     tiles  tightest service       houses/flats/shops/factories/offices  loans  lines  jobless  traffic  happy"]
    for s in saves:
        full = [(used / cap, n) for n, (used, cap) in s["limits"].items() if cap and n != "garbage-processing"]
        tight, name = max(full, default=(0, "none"))
        out.append(f"{s['people']:>6}  {s['date'][:7]}  {s['tiles']:>5}  {name + ' ' + format(tight, '.0%'):<21}  "
                   f"{'/'.join(str(v) for v in shares(s).values()):<36}  {s['loans']:>5}  {sum(s['lines'].values()):>5}  {s['unemployment']:>6}%  {s['traffic']:>6}%  {s['happiness']:>5}")
    out += ["", "Habits:"]
    out.append("  first services, with the buildings that stood when each came: " + ", ".join(f"{k} {n}" for k, n in first_services(saves[0])))
    fresh, served = pipes_first(saves)
    if fresh:
        out.append(f"  water before homes: {served / fresh:.0%} of {fresh} buildings on fresh land had a pipe within 100 m before they came")
    used = [sum(u for u, _ in s["zones"].values()) / (sum(c for _, c in s["zones"].values()) or 1) for s in saves]
    out.append(f"  zoned land in use: {median(used):.0%} in the typical save")
    down = [taken_down(a, b) for a, b in zip(saves, saves[1:])]
    out.append(f"  taken down or replaced between saves: {sum(down)} buildings in all, {median(down):g} in the typical step; the last save has {len(grown(saves[-1]))}")
    for name, steps in capacity_steps(saves).items():
        out.append(f"  {name}: added at about {median(b for b, _ in steps):.0%} in use, down to about {median(a for _, a in steps):.0%} after ({len(steps)} times)")
    typical, beside = siting(saves[-1])
    if typical:
        out.append("  siting in the last save: " + ", ".join(f"{what} {d:.0f} m" for what, d in typical)
                   + ("" if beside is None else f"; {beside:.0%} of homes stand within 150 m of a factory"))
    km, level = with_the_land(saves[-1])
    if km > 1:
        out.append(f"  on sloping land: {level:.0%} of {km:.0f} km of streets run along the slope; without a look at the land it would be 33%")
    for label, there in (("first flats", lambda s: shares(s)["flats"] >= 3), ("first offices", lambda s: shares(s)["offices"] >= 2),
                         ("first line", lambda s: s["lines"]), ("no loans left", lambda s: not s["loans"])):
        at = next((i for i, s in enumerate(saves) if there(s)), None)
        if at:
            out.append(f"  {label}: between {saves[at - 1]['people']:,} and {saves[at]['people']:,} people")
    return "\n".join(out)


def picture(saves):
    """The last save from above, every building in the colour of the save in which it first stood."""
    last, ends = saves[-1], [s["buildIndex"] for s in saves]
    homes = grown(last)
    xs, zs = sorted(x for x, _, _ in homes), sorted(z for _, z, _ in homes)
    cut = len(homes) // 200   # a lone building far away must not shrink the rest
    x0, x1, z0, z1 = xs[cut] - 250, xs[-1 - cut] + 250, zs[cut] - 250, zs[-1 - cut] + 250
    wide = 1500
    scale = wide / (x1 - x0)
    high = int((z1 - z0) * scale)
    at = lambda x, z: (round((x - x0) * scale, 1), round((z1 - z) * scale, 1))
    colour = lambda i: f"hsl({260 - 215 * i / max(1, len(saves) - 1):.0f},75%,{38 + 18 * i / max(1, len(saves) - 1):.0f}%)"
    dot = max(2, 9 * scale)
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {wide} {high + 90}" font-family="Segoe UI,Arial">',
           f'<rect width="{wide}" height="{high + 90}" fill="#f7f5ef"/><svg width="{wide}" height="{high}">']
    for name, _, *ends_, given in last["segments"]:
        look = ("#9a9a9a", 4) if "Highway" in name else ("#c0392b", 2.4) if is_rail(name) else ("#cfcabd", 2.2) if is_street(name) else None
        if look:
            (a, b), (c, d) = at(*ends_[:2]), at(*ends_[2:])
            out.append(f'<line x1="{a}" y1="{b}" x2="{c}" y2="{d}" stroke="{look[0]}" stroke-width="{look[1]}"/>')
    for x, z, number in homes:
        a, b = at(x, z)
        i = next((i for i, e in enumerate(ends) if number <= e), len(ends) - 1)
        out.append(f'<rect x="{a - dot:.1f}" y="{b - dot:.1f}" width="{2 * dot:.1f}" height="{2 * dot:.1f}" fill="{colour(i)}"/>')
    for name, _, x, z, given in last["buildings"]:
        if not given and kind(name) in ("park", "station"):
            a, b = at(x, z)
            out.append(f'<circle cx="{a}" cy="{b}" ' + (f'r="{dot * .9:.1f}" fill="#2e9e4f"/>' if kind(name) == "park"
                       else f'r="{dot * 2.3:.1f}" fill="#fff" stroke="#c0392b" stroke-width="3"/>'))
    out.append("</svg>")
    each = (wide - 40) / len(saves)
    for i, s in enumerate(saves):
        out.append(f'<rect x="{20 + i * each:.0f}" y="{high + 14}" width="{each - 3:.0f}" height="20" fill="{colour(i)}"/>'
                   f'<text x="{20 + i * each:.0f}" y="{high + 54}" font-size="15" fill="#333">{s["people"] / 1000:.3g}k</text>')
    out.append(f'<text x="20" y="{high + 80}" font-size="17" fill="#333">People when each building first stood. Red: rails and stations. Green: parks.</text></svg>')
    return "\n".join(out)


def find():
    """{name: path of the newest save with that name}, oldest first."""
    found = [f for pattern in FOLDERS for f in Path("/").glob(pattern[1:] + "/*.crp")]
    return OrderedDict((f.stem, f) for f in sorted(found, key=lambda f: f.stat().st_mtime) if not OURS.match(f.stem))


def cities(names):
    return Counter(re.sub(r"\s+(\d+[A-Za-z]?|[IVX]+)$", "", n) for n in names)


def main(args):
    saves = find()
    if not args or args[0].startswith("-"):
        print(__doc__ + "\n\nCities with more than one save:")
        for name, n in cities(saves).most_common():
            if n > 1:
                print(f"  {name}: {n}")
        return 0
    chosen = [n for n in saves if cities([n]).keys() & {args[0]}] or [n for n in saves if n.startswith(args[0])]
    if not chosen:
        print(f"no save begins with '{args[0]}'", file=sys.stderr)
        return 1
    store = Path("cities/saves")
    newest = lambda n: max(saves[n].stat().st_mtime, (HERE / "saves/SaveReader.cs").stat().st_mtime)   # a changed reader may tell more
    old = [n for n in chosen if not (store / f"{n}.json").exists() or (store / f"{n}.json").stat().st_mtime < newest(n)]
    if old:
        done = subprocess.run([HERE / "saves/read.sh", store, *(saves[n] for n in old)], stdout=subprocess.PIPE, text=True)
        for line in done.stdout.splitlines():
            if line.startswith("failed"):
                print(line, file=sys.stderr)
    read = [json.loads((store / f"{n}.json").read_text()) for n in chosen if (store / f"{n}.json").exists()]
    if not read:
        print("none of these saves could be read", file=sys.stderr)
        return 1
    city = in_order(read)
    print(report(city))
    if len(args) > 1 and len(city) > 1:
        Path(args[1]).write_text(picture(city), encoding="utf-8")
        print(f"\npicture: {args[1]} (svg_to_png.sh makes it a PNG)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

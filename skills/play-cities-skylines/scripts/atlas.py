"""Draws the city from above as one SVG file: land, water, soil, forest, wind and roads, with a proposal on top.

A proposal is a JSON file, so that a plan can be drawn, talked about, changed and drawn again:
  {"title": "...", "view": [x1, z1, x2, z2],
   "areas": [{"name": "Farms", "phase": 2, "kind": "farm", "points": [[x, z], ...]}],
   "lanes": [{"name": "Farm Road", "phase": 2, "points": [[x, z], ...]}],
   "spots": [{"name": "Plaza", "phase": 1, "at": [x, z]}]}
"""
import html
import json
import shutil
import subprocess
import tempfile
from pathlib import Path

import city
import style
import town

KINDS = {"home": "#4caf50", "shop": "#2f80ed", "farm": "#d9a400", "forest": "#1b6e3c", "industry": "#b8651b", "park": "#00a99d", "keep": "#ffffff"}
PAINT = {"home": "green", "shop": "blue", "farm": "yellow", "forest": "pine", "industry": "brown", "park": "teal", "keep": "white"}   # the mod's names
WIDTH = 1500          # pixels of the map itself
SIDE = 430            # pixels for the legend
CHUNK = 45            # samples along one side of one request, well under the mod's limits


def read(command, view, step):
    """A whole grid, however large, as {(x, z): value}. For a survey also the points that are water."""
    x1, z1, x2, z2 = view
    values, water, reach = {}, set(), step * (CHUNK - 1)
    x = x1
    while x <= x2:
        z = z1
        while z <= z2:
            (outcome, text), = city.send([f"{command} {x:g} {z:g} {min(x + reach, x2):g} {min(z + reach, z2):g} step={step}"])
            if outcome != "ok":
                raise town.Stopped(text)
            values.update(town.grid_values(text))
            for line in text.splitlines()[1:]:
                at, row = line.split(":", 1)
                water.update((x + i * step, float(at[2:])) for i, v in enumerate(row.split()) if v.endswith("~"))
            z += reach + step
        x += reach + step
    return values, water


def mix(a, b, t):
    pair = [(int(c[i:i + 2], 16) for i in (1, 3, 5)) for c in (a, b)]
    return "#" + "".join(f"{round(p + (q - p) * min(1, max(0, t))):02x}" for p, q in zip(*pair))


def curve(points, xy):
    d = "M{:.1f},{:.1f}".format(*xy(points[0]))
    for _, bend, to in town.pieces([tuple(p) for p in points]):
        d += (" Q{:.1f},{:.1f} {:.1f},{:.1f}".format(*xy(bend), *xy(to)) if bend else " L{:.1f},{:.1f}".format(*xy(to)))
    return d


def draw(view, land, water, soil, forest, wind, roads, tiles, plan):
    """The SVG text. Everything it needs is passed in, so it can be tested without a game."""
    x1, z1, x2, z2 = view
    k = WIDTH / (x2 - x1)
    tall = (z2 - z1) * k
    xy = lambda p: ((p[0] - x1) * k, (z2 - p[1]) * k)   # north is up
    heights = [v for p, v in land.items() if p not in water]   # the sea bed would flatten the shading of the hills
    low, high = min(heights), max(heights)
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH + SIDE} {tall:.0f}" font-family="Segoe UI, Arial, sans-serif">',
           f'<rect width="{WIDTH + SIDE}" height="{tall:.0f}" fill="#f7f5ef"/><clipPath id="m"><rect width="{WIDTH}" height="{tall:.0f}"/></clipPath><g clip-path="url(#m)">']

    def cells(values, colour, opacity=1.0):
        xs = sorted({p[0] for p in values})
        side = (xs[1] - xs[0]) * k + 0.6
        for p, v in values.items():
            c = colour(p, v)
            if c:
                x, y = xy(p)
                out.append(f'<rect x="{x - side / 2:.1f}" y="{y - side / 2:.1f}" width="{side:.1f}" height="{side:.1f}" fill="{c}" fill-opacity="{opacity}"/>')

    cells(land, lambda p, v: "#8fc1e3" if p in water else mix("#e6efd3", "#b9a987", (v - low) / max(1, high - low)))
    dry = lambda p: min(land, key=lambda q: abs(q[0] - p[0]) + abs(q[1] - p[1])) not in water
    cells(forest, lambda p, v: "#3f8f4f" if v > 60 and dry(p) else None, 0.35)
    cells(soil, lambda p, v: "#f2b705" if v > 60 and dry(p) else None, 0.5)
    for p in town.spread_best({p: v for p, v in wind.items() if v >= 95 and dry(p)}, 40, 220):
        x, y = xy(p)
        out.append(f'<text x="{x:.0f}" y="{y:.0f}" font-size="20" fill="#35607f" text-anchor="middle">≋</text>')
    for a, b, big in roads:
        (ax, ay), (bx, by) = xy(a), xy(b)
        out.append(f'<line x1="{ax:.1f}" y1="{ay:.1f}" x2="{bx:.1f}" y2="{by:.1f}" stroke="#4a4a4a" stroke-width="{6 if big else 3.5}" stroke-linecap="round"/>')
    for (tx1, tz1, tx2, tz2), owned in tiles:
        x, y = xy((tx1, tz2))
        out.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{(tx2 - tx1) * k:.1f}" height="{(tz2 - tz1) * k:.1f}" fill="none" '
                   f'stroke="{"#222" if owned else "#888"}" stroke-width="{4 if owned else 1.5}" stroke-dasharray="{"none" if owned else "10 8"}"/>')
    numbered = []
    for area in plan.get("areas", []):
        colour = KINDS[area["kind"]]
        pts = " ".join("{:.1f},{:.1f}".format(*xy(p)) for p in area["points"])
        dash = ' stroke-dasharray="14 8"' if area["kind"] == "keep" else ""
        out.append(f'<polygon points="{pts}" fill="{colour}" fill-opacity="0.38" stroke="{colour}" stroke-width="4" stroke-linejoin="round"{dash}/>')
        numbered.append((area, colour, [sum(p[i] for p in area["points"]) / len(area["points"]) for i in (0, 1)]))
    for lane in plan.get("lanes", []):
        d = curve(lane["points"], xy)
        out.append(f'<path d="{d}" fill="none" stroke="#fff" stroke-width="10"/><path d="{d}" fill="none" stroke="#d6336c" stroke-width="5" stroke-dasharray="14 7"/>')
        middle = town.along([tuple(p) for p in lane["points"]])
        if all(item is not lane and item["name"] != lane["name"] for item, _, _ in numbered):   # streets of one name share a number
            numbered.append((lane, "#d6336c", middle[len(middle) // 2]))
    for spot in plan.get("spots", []):
        numbered.append((spot, "#6f42c1", spot["at"]))
    for n, (item, colour, at) in enumerate(numbered, 1):
        x, y = xy(at)
        out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="19" fill="#fff" stroke="{"#555" if colour == "#ffffff" else colour}" stroke-width="5"/>'
                   f'<text x="{x:.1f}" y="{y + 7:.1f}" font-size="20" font-weight="700" text-anchor="middle">{n}</text>')
    metres = 500
    out.append(f'<rect x="24" y="{tall - 46:.0f}" width="{metres * k + 24:.0f}" height="34" fill="#fff" fill-opacity="0.85"/><rect x="36" y="{tall - 22:.0f}" width="{metres * k:.0f}" height="5" fill="#222"/>'
               f'<text x="36" y="{tall - 27:.0f}" font-size="17">{metres} m, north is up</text></g>')
    y = 48

    def words(text, size=19, bold=False, x=WIDTH + 28, gap=1.45, colour="#222"):
        nonlocal y
        room, line = int((SIDE - (x - WIDTH) - 18) / (size * 0.52)), ""
        for word in text.split() + [None]:
            if word is None or len(line) + len(word) + 1 > room:
                out.append(f'<text x="{x}" y="{y:.0f}" font-size="{size}" fill="{colour}"{" font-weight=\"700\"" if bold else ""}>{html.escape(line)}</text>')
                y, line = y + size * gap, word or ""
            else:
                line = (line + " " + word).strip()

    words(plan.get("title", "The land"), 27, True)
    y += 8
    for phase in sorted({item.get("phase", 0) for item, _, _ in numbered}):
        words({0: "Kept free"}.get(phase, f"Phase {phase}"), 21, True, colour="#7a1f3d")
        for n, (item, _, _) in enumerate(numbered, 1):
            if item.get("phase", 0) == phase:
                out.append(f'<text x="{WIDTH + 28}" y="{y:.0f}" font-size="19" font-weight="700">{n}</text>')
                words(item["name"], x=WIDTH + 62)
        y += 10
    words("Map colours", 21, True, colour="#7a1f3d")
    for colour, name in (("#f2b705", "Fertile soil (farms)"), ("#3f8f4f", "Forest"), ("#8fc1e3", "Water"), ("#4a4a4a", "Roads today"), ("#d6336c", "Proposed roads")):
        out.append(f'<rect x="{WIDTH + 28}" y="{y - 15:.0f}" width="22" height="17" fill="{colour}"/>')
        words(name, x=WIDTH + 62)
    words("≋ strongest wind. Thick border: our land. Dashed: land we could buy.", 17)
    return "\n".join(out + ["</svg>"])


def declared_roads(names):
    """Those that the game itself files under roads. Its own class holds for roads from any content pack or the Workshop; a name would not."""
    names = sorted(names)
    out = set()
    for name, (outcome, text) in zip(names, city.send([f'networks "{name}"' for name in names]) if names else []):
        for row in text.splitlines()[1:] if outcome == "ok" else []:
            cells = row.split(" | ")
            if cells[0] == name and cells[1].startswith("Road/"):
                out.add(name)
    return out


def make(path, plan):
    view = plan.get("view", [-4800, -4800, 4800, 4800])
    span = max(view[2] - view[0], view[3] - view[1])
    fine, coarse = max(20, round(span / 110)), max(40, round(span / 60))
    land, water = read("survey", view, fine)
    soil, forest, wind = (read("resources " + kind, view, coarse)[0] for kind in ("Fertility", "Forest", "Wind"))
    point = lambda text: tuple(map(float, text.split(",")))
    rows = city.listing("map-roads", view)
    drawn = declared_roads({r[1] for r in rows})
    roads = [(point(r[2]), point(r[3]), style.named(r[1], plan.get("main-roads", []))) for r in rows if r[1] in drawn]
    (_, text), = city.send(["tiles"])
    tiles = [(tuple(map(float, row.split()[3:7])), row.split()[2] == "owned") for row in text.splitlines()[1:]]
    tiles.sort(key=lambda t: t[1])
    with open(path, "w", encoding="utf-8") as f:
        f.write(draw(view, land, water, soil, forest, wind, roads, tiles, plan))
    return path


def load(path):
    with open(path, encoding="utf-8") as f:
        plan = json.load(f)
    strange = sorted({str(area.get("kind")) for area in plan.get("areas", [])} - KINDS.keys())
    if strange:
        raise town.Stopped(f"the drawing has areas of a kind that is not known: {', '.join(strange)}. It can be {', '.join(KINDS)}")
    return plan


def sketch_lines(plan):
    """The commands that paint a proposal on the ground in the game, numbered in the same order as on the map."""
    out, n = ["sketch-clear"], 0
    flat = lambda points: " ".join(f"{x:.0f} {z:.0f}" for x, z in points)

    def note(at, item):
        nonlocal n
        n += 1
        out.append('sketch-note {:.0f} {:.0f} "{}  {}"'.format(*at, n, item["name"].split(":")[0].split(",")[0].replace('"', "'")))

    for area in plan.get("areas", []):
        out.append(f"sketch-area {PAINT[area['kind']]} 8 {flat(area['points'])}")
        note([sum(p[i] for p in area["points"]) / len(area["points"]) for i in (0, 1)], area)
    named = {area["name"] for area in plan.get("areas", [])}
    for lane in plan.get("lanes", []):
        way = town.along([tuple(p) for p in lane["points"]], 90)
        out.append(f"sketch-line pink 12 {flat(way)}")
        if lane["name"] not in named:
            named.add(lane["name"])
            note(way[len(way) // 2], lane)
    for spot in plan.get("spots", []):
        note(spot["at"], spot)
    return out


def picture_of(draw, name, shown=False):
    """Draws into a file that stays, as a picture to look at, and opens it over the game if asked."""
    folder = Path(tempfile.gettempdir()) / "claudebridge-charts"
    folder.mkdir(mode=0o700, exist_ok=True)
    drawing = folder / f"{Path(name).name}.svg"
    draw(drawing)
    picture = drawing.with_suffix(".png")
    done = subprocess.run([Path(__file__).with_name("svg_to_png.sh"), drawing, picture], capture_output=True, text=True)
    if done.returncode:
        raise town.Stopped(done.stderr.strip())
    if shown:
        there = city.bridge_root() / "pictures"
        there.mkdir(exist_ok=True)
        shutil.copyfile(picture, there / "chart.png")
        town.run(["picture chart.png"])
    return picture


def show(plan):
    """Paints the proposal on the ground and opens its map over the game, so the player sees both without leaving."""
    with tempfile.TemporaryDirectory() as work:
        drawing, picture = Path(work) / "map.svg", Path(work) / "map.png"
        make(drawing, plan)
        done = subprocess.run([Path(__file__).with_name("svg_to_png.sh"), drawing, picture], capture_output=True, text=True)
        if done.returncode:
            raise town.Stopped(done.stderr.strip())
        folder = city.bridge_root() / "pictures"
        folder.mkdir(exist_ok=True)
        shutil.copyfile(picture, folder / "proposal.png")
    town.run(sketch_lines(plan))
    town.run(["picture proposal.png"])

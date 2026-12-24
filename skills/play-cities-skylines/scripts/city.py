#!/usr/bin/env python3
"""Talk to a running Cities: Skylines city through the ClaudeBridge mod.

  city.py do 'status' 'tiles'          run commands given as arguments
  city.py run plan.txt                 run a plan (one command per line, # comments); - reads stdin
  city.py shot X Z [size] [tilt]       aim the camera, take a screenshot, print its path
  city.py overlay VIEW X Z [size] [tilt]  the same with an info view open, e.g. Electricity; closes it after
  city.py problems                     every building with a warning, however large the city
  city.py listen                       print what the player types in the game, one line each, forever
  city.py doing ["text"]               the status line in the game: what you are doing now; without text, that you wait for the player
  city.py say "text"                   answer in the game's chat box
  city.py ask "question" "answer" "answer" ... [many=yes]    ask with answers to click; many=yes lets the player tick several
  city.py street ROAD X,Z X,Z ... [zone=ResidentialLow goes-on=start|end|both|none] [pipe=NAME]     a smooth lane with its pipe, then zoned on both sides; the ends it goes on from stay free
  city.py keep X,Z X,Z                 frees the ground ahead of a street that will go on: a point on it, then its end
  city.py map OUT.svg [proposal.json]  draw land, water, soil, forest, wind and roads, with a proposal on top
  city.py show proposal.json           both in the game: the map as a picture, and the plan painted on the ground
  city.py sketch proposal.json|clear   paint the same proposal on the ground in the game; it is not built
  city.py quarters [size=400] [X1 Z1 X2 Z2]    who lives and works in each part of the city, and how full its streets are
  city.py levels [X1 Z1 X2 Z2]         homes, shops, works and offices by level, how happy they are, and what the game says each needs to improve
  city.py chart FIGURE [X1 Z1 X2 Z2] [show=yes]    one figure as a map: traffic, people, seniors, open-jobs, without-work ... or what the game
                                       spreads over the land, such as LandValue or FireDepartment; show=yes opens it in the game
  city.py notes                        the notebook of the open city: what the player wants, what was decided, what happened last; read it first
  city.py note ["text" | intent "the player's words" | inspection "what became of it"]    writes into it: a step and why, or a wish that lasts. It stays with the city, for every later session
  city.py checkup [MORE_PEOPLE]        the figures side by side, and what more people would use; the verdict is yours
  city.py land                         tiles for sale, with their price, how much slopes less than 4%, and how much is water
  city.py level X Z [length]           points of a lane that stays at the same height, for 'street'; builds nothing
  city.py settle [WEEKS] [people=N] [bank=N] [knowing=WARNING,...]    let time run until little moves, stop at the first new trouble, compare, pause
  city.py wake [full=PERCENT] [demand=BAR] [street=PERCENT] [many=BUILDINGS] [fires=BUILDINGS] [cash=MONEY] [without=CAPACITY,...] [ignore=WARNING,...]    what should wake you in this city, and stop 'settle'; without words, what holds now
  city.py style X Z [reach] [homes=NAME] [streets=NAME] [near=NAME]    what stands in a quarter; then the measurements of what you named
  city.py price plan.txt               test a plan's roads and buildings, and add up their cost; builds nothing
  city.py wire X,Z X,Z ...             a power line through these points, moving poles a little where they do not fit
  city.py first 'place "Regular Park"' X,Z X,Z ...          build at the first spot the game accepts
  city.py sites "Wind Turbine" Wind X1 Z1 X2 Z2 [count]     the best spots for it; builds nothing
  city.py grid ROAD X Z COLS ROWS W H  print a street grid as plan lines (no game needed)

A plan stops at its first refusal; only a refused test- lets the rest go on, because it changes nothing. Exit codes: 0 all done, 1 something refused,
2 the game cannot be reached, 3 the outcome is unknown.
"""
import glob
import os
import sys
import time
import uuid
from pathlib import Path

STATE_STALE_AFTER = 30   # the mod writes every second; a save can freeze the game for a while
REPLY_TIMEOUT = 300


class Unreachable(Exception):
    """Nothing was run."""


class OutcomeUnknown(Exception):
    """The game accepted the plan but never reported back."""


def bridge_root():
    if "CITY_BRIDGE" in os.environ:
        return Path(os.environ["CITY_BRIDGE"])
    found = glob.glob("/mnt/c/Users/*/AppData/Local/Colossal Order/Cities_Skylines")
    if len(found) != 1:
        raise Unreachable(f"found {len(found)} game data folders; set CITY_BRIDGE to the right ClaudeBridge folder")
    return Path(found[0]) / "ClaudeBridge"


def require_city(root):
    state = root / "state"
    for attempt in range(10):
        try:
            text, age = state.read_text(), time.time() - state.stat().st_mtime
            break
        except FileNotFoundError:
            time.sleep(0.1)   # the mod replaces this file every second, and for a moment it is not there
    else:
        raise Unreachable("the mod has never run; install it, enable it in Content Manager and load a city")
    if "state=ready" not in text:
        raise Unreachable("the mod says: " + text.strip().replace("\n", ", "))
    if age > STATE_STALE_AFTER:
        raise Unreachable("no sign of life from the game; load a city first")


# All that a helper may send which is only there to look (CITY_LOOK_ONLY=1). It also keeps still: one voice speaks to the player, and the view is theirs.
LOOKS = {"status", "tiles", "survey", "current", "networks", "buildings", "map-roads", "map-buildings", "problems", "loans", "stats", "history", "trees",
         "resources", "map-people", "map-traffic", "reach", "districts", "test-road", "test-place", "lines", "test-line", "inspect", "milestone",
         "levers", "view", "map-zones"}
# While the player is followed (record.py), they play. The assistant may talk, take a picture of what they see and draw a suggestion on the ground, once they gave it the screen.
BESIDE = LOOKS | {"say", "ask", "ask-screen", "doing", "shot", "sketch-line", "sketch-area", "sketch-note", "sketch-clear"}
RECORDING_LIVES = 60   # seconds; the recorder renews its sign every second


def recording(root):
    """Whether someone is being followed now."""
    try:
        return time.time() - (root / "recording").stat().st_mtime < RECORDING_LIVES
    except FileNotFoundError:
        return False


def send(lines, root=None, timeout=REPLY_TIMEOUT):
    """Runs commands in order. Returns [(outcome, text)], outcome being ok, refused or skipped."""
    if os.environ.get("CITY_LOOK_ONLY"):
        barred = [line for line in lines if line.split()[0] not in LOOKS]
        if barred:
            raise Unreachable(f"you may only look, so nothing was sent: {barred[0]}")
    root = root or bridge_root()
    barred = [line for line in lines if line.split()[0] not in BESIDE]
    if barred and recording(root):
        raise Unreachable(f"the player is playing and you follow along, so nothing was sent: {barred[0]}. If they want you to act, stop first: record.py stop")
    require_city(root)
    name = f"{time.time_ns():020d}-{uuid.uuid4().hex[:8]}"
    request, reply = root / "in" / f"{name}.req", root / "out" / f"{name}.res"
    draft = request.with_suffix(".tmp")
    draft.write_text("\n".join(lines) + "\n")
    draft.rename(request)
    deadline = time.time() + timeout
    while not reply.exists():
        if time.time() > deadline:
            try:
                request.unlink()   # still queued, so withdrawing it guarantees that it never runs later
            except FileNotFoundError:
                raise OutcomeUnknown("the game took the plan but did not answer; inspect the city before retrying")
            raise Unreachable("the game did not pick the plan up; it was withdrawn and nothing ran")
        time.sleep(0.05)
    results = [tuple(row.split("\t", 1)) for row in reply.read_text().splitlines()]
    reply.unlink()
    if len(results) != len(lines):
        raise OutcomeUnknown(f"{len(lines)} commands sent but {len(results)} results came back")
    return [(outcome, text.replace("\\n", "\n")) for outcome, text in results]


def listen(root, out=print, rounds=None, attended=lambda: True):
    """Hands on the player's messages in order. A message is deleted only after it was printed."""
    inbox = root / "messages"
    beat = 0
    while rounds is None or rounds > 0:
        if root.exists() and time.time() - beat > 5:
            if attended():
                (root / "listening").touch()   # shown to the player as "Claude" rather than "Claude (away)"
            beat = time.time()
        for message in sorted(inbox.glob("*.msg")):
            try:
                text = message.read_text(encoding="utf-8").strip()
                out(text, flush=True)
                message.unlink()
            except FileNotFoundError:
                pass   # the game discards old messages when a city is loaded
        if rounds is not None:
            rounds -= 1
        time.sleep(0.25)


def unheard(root):
    """What the player wrote and nobody has read: still with the game, or already with the listener."""
    import ear
    folder = ear.nest()
    (folder / "attended").touch()   # someone is working on the city, so the chat box need not say "away"
    return len(list((root / "messages").glob("*.msg"))) + sum(line.startswith("[player") for line in ear.unread(folder)[0])


def buildings(root=None):
    """Every building as (id, name, "x,z", problems)."""
    return listing("map-buildings", root=root)


def listing(command, area=(-4800, -4800, 4800, 4800), root=None, least=None):
    """All rows of map-buildings, map-roads and the like in an area. The mod caps one listing, so a full area is split until all of it fits, and all parts of one size are asked for together."""
    rows, areas = set(), [tuple(area)]
    while areas:
        smaller = []
        for (x1, z1, x2, z2), (outcome, text) in zip(areas, send([command + " {:g} {:g} {:g} {:g}".format(*a) + (f" least={least}" if least is not None else "") for a in areas], root)):
            if outcome != "ok":
                raise Unreachable(text)
            lines = text.splitlines()[1:]
            if lines and lines[-1].startswith("("):   # "(N more not shown; ...)"
                x, z = (x1 + x2) / 2, (z1 + z2) / 2
                smaller += [(x1, z1, x, z), (x, z1, x2, z), (x1, z, x, z2), (x, z, x2, z2)]
            else:
                rows.update(tuple(line.split(" | ")) for line in lines)
        areas = smaller
    return sorted(rows, key=lambda row: int(row[0]))


def warnings(root=None):
    """Everything that carries a warning, as rows that end in the problems. Poles, pipes and roads need a mod that lists them."""
    (outcome, text), = send(["problems"], root)
    if outcome == "ok":
        return text.splitlines()[1:]
    return [" | ".join(row) for row in buildings(root) if row[3] != "None"]


ZONED = ("Residential", "Commercial", "Industrial", "Office")   # the game's own classes for what grows on zones; everything else is placed, and run by the city


def facilities(rows, kinds, root=None):
    """The city's own buildings among some warnings, as {(id, warning): sentence}. A fire has its own alarm. 'kinds' remembers the class of each building between two calls."""
    found = {}
    marked = [row.split(" | ") for row in rows if row.startswith("building ")]
    new = [(row[0].split()[1], *map(float, row[2].split(","))) for row in marked if len(row) == 4 and row[0].split()[1] not in kinds]
    if new:
        for (number, _, _), (outcome, text) in zip(new, send(["map-people {:g} {:g} {:g} {:g}".format(x - 1, z - 1, x + 1, z + 1) for _, x, z in new], root)):
            if outcome == "ok":   # an older mod does not know it
                kinds[number] = next((r.split(" | ")[1] for r in text.splitlines()[1:] if r.split(" | ")[0] == number), "")
    for row in marked:
        number = row[0].split()[1]
        if len(row) == 4 and kinds.get(number) and kinds[number].split("/")[0] not in ZONED:
            found.update({(number, p): f"{row[1]} at {row[2]} reports {p}" for p in row[3].split(", ") if p not in ("None", "Fire")})
    return found


def job(verb, rest):
    import town
    point = lambda text: tuple(map(float, text.split(",")))
    try:
        if verb == "street":
            said = {k.replace("-", "_"): v for k, _, v in (w.partition("=") for w in rest[1:] if "=" in w)}
            strange = said.keys() - {"zone", "goes_on", "pipe"}
            if strange:
                raise town.Stopped(f"nothing was built; not known: {', '.join(sorted(strange))}")
            print(town.street(rest[0], [point(w) for w in rest[1:] if "=" not in w], **said))
        elif verb == "keep":
            print(town.keep(point(rest[0]), point(rest[1])))
        elif verb == "map":
            import atlas
            print(atlas.make(rest[0], atlas.load(rest[1]) if len(rest) > 1 else {}))
        elif verb == "show":
            import atlas
            atlas.show(atlas.load(rest[0]))
            print("shown in the game")
        elif verb == "sketch":
            import atlas
            town.run(["sketch-clear"] if rest[0] == "clear" else atlas.sketch_lines(atlas.load(rest[0])))
            print("cleared" if rest[0] == "clear" else "drawn on the ground")
        elif verb == "wire":
            print(town.wire([point(w) for w in rest]))
        elif verb == "style":
            import style
            plain, said = [w for w in rest if "=" not in w], {"homes": [], "streets": [], "near": []}
            for name, _, pattern in (w.partition("=") for w in rest if "=" in w):
                if name not in said:
                    raise town.Stopped(f"style does not know '{name}='; it takes homes=, streets= and near=")
                said[name].append(pattern)
            where = ([(n, point(p)) for _, n, p, _ in listing("map-buildings")], [(n, point(a), point(b)) for _, n, a, b in listing("map-roads")],
                     (float(plain[0]), float(plain[1])), float(plain[2]) if len(plain) > 2 else 400)
            print(style.measure(*where, said["homes"], said["streets"], said["near"]) if any(said.values()) else style.stands(*where))
        elif verb == "wake":
            import ear
            import health
            try:
                print(health.choose(ear.nest(), rest))
            except ValueError as e:
                raise town.Stopped(str(e))
        elif verb == "levels":
            import quarters
            print(quarters.look_at_levels(tuple(map(float, rest)) or None))
        elif verb in ("quarters", "chart"):
            import quarters
            said = dict(w.split("=", 1) for w in rest if "=" in w)
            plain = [w for w in rest if "=" not in w]
            figure = plain.pop(0) if verb == "chart" else None
            area = tuple(map(float, plain)) or None
            if verb == "quarters":
                print(quarters.table(*quarters.look(area), float(said.get("size", 400))))
            else:
                import atlas
                print(atlas.picture_of(lambda path: quarters.picture(figure, path, area), figure, said.get("show") == "yes"))
        elif verb == "checkup":
            import checkup
            (_, status), (known, stats) = send(["status", "stats"])
            if known != "ok":
                raise town.Stopped(stats)
            (known, history), = send(["history"])
            try:
                streets = listing("map-traffic", (-9000, -9000, 9000, 9000))
            except Unreachable:   # an older mod
                streets = ()
            print(checkup.report(stats, history if known == "ok" else "", int(rest[0]) if rest else 0, status, streets))
        elif verb == "land":
            print(town.land())
        elif verb == "level":
            print(town.level(*map(float, rest)))
        elif verb == "settle":
            print(town.settle(**town.wishes(rest)))
        elif verb == "price":
            print(town.price(plan_lines(Path(rest[0]).read_text())))
        elif verb == "first":
            print(town.first(rest[0], [point(w) for w in rest[1:]]))
        else:
            print(town.best_sites(rest[0], rest[1], tuple(map(float, rest[2:6])), *map(int, rest[6:7])))
        return 0
    except town.Stopped as e:
        print(e, file=sys.stderr)
        return 1


def say(text, root=None):
    done = send(["say " + text.strip().replace("\r", "").replace("\n", "\\n")], root)
    if text.rstrip().endswith("?"):
        doing("Waiting for your answer", root)
    return done


def ask(question, answers, many=False, root=None):
    """A question with answers to click. The player may write something else instead, so it never narrows what they can say."""
    def one_field(text):
        return text.strip().replace("\r", "").replace("\t", " ").replace("\n", "\\n")
    done = send(["ask " + "\t".join(["many" if many else "one", *map(one_field, [question, *answers])])], root)
    if done[0][0] == "ok":
        doing("Waiting for your answer", root)
    return done


# What the status line in the game says while a job runs. The steps below that line come from the mod itself.
JOBS = {"settle": "Letting time run", "keep": "Keeping a street open", "street": "Building a street", "wire": "Laying a power line", "price": "Working out a price",
        "checkup": "Checking the city", "quarters": "Looking at each quarter", "levels": "Seeing how the buildings improve", "chart": "Drawing a map of the city", "style": "Studying a quarter", "map": "Reading the land", "show": "Drawing a plan", "sites": "Looking for the best spot",
        "land": "Comparing land for sale", "level": "Following the slope", "shot": "Taking a look", "overlay": "Taking a look", "run": "Building", "first": "Looking for a spot"}


def doing(text, root=None):
    """Tells a player who sees only the game what goes on. It never stands in the way of the work: an older mod does not know it."""
    try:
        send([("doing " + " ".join(text.split())).strip()], root, timeout=20)
    except (Unreachable, OutcomeUnknown):
        pass


def plan_lines(text):
    lines = (line.strip() for line in text.splitlines())
    return [line for line in lines if line and not line.startswith("#")]


def grid(road, x, z, cols, rows, w, h):
    """Streets of a cols x rows grid of blocks from the corner (x, z), one road per block side.

    Each side ends on a crossing, so the next one snaps to that junction rather than running over it.
    """
    out = []
    for j in range(rows + 1):
        for i in range(cols + 1):
            here = (x + i * w, z + j * h)
            if i < cols:
                out.append(f'road "{road}" {here[0]:g} {here[1]:g} {here[0] + w:g} {here[1]:g}')
            if j < rows:
                out.append(f'road "{road}" {here[0]:g} {here[1]:g} {here[0]:g} {here[1] + h:g}')
    return out


def overlay(view, x, z, size=800, tilt=60, root=None):
    """A shot with an info view open. The view is closed again whatever happens to the shot."""
    root = root or bridge_root()
    (outcome, text), = send([f"overlay {view}"], root)
    if outcome != "ok":
        raise Unreachable(text)
    try:
        return shot(x, z, size, tilt, root)
    finally:
        send(["overlay None"], root)


def shot(x, z, size=800, tilt=60, root=None):
    root = root or bridge_root()
    aim = f"look {x} {z} size={size} tilt={tilt}"
    for outcome, text in send([aim], root):
        if outcome != "ok":
            raise Unreachable(text)
    time.sleep(2)   # lets the game stream in detail at the new position
    for outcome, text in send([aim, "shot"], root):   # aimed again: a mouse resting at the screen edge scrolls the view away meanwhile
        if outcome != "ok":
            raise Unreachable(text)
    path = root / "shots" / text.split("=", 1)[1]
    size_seen, deadline = -1, time.time() + 20
    while time.time() < deadline:
        now = path.stat().st_size if path.exists() else -1
        if now > 0 and now == size_seen:
            return path
        size_seen = now
        time.sleep(0.3)
    raise OutcomeUnknown("the screenshot never appeared")


VERBS = {"do": 1, "run": 1, "shot": 2, "overlay": 3, "problems": 0, "grid": 7, "street": 3, "wire": 2, "price": 1, "checkup": 0, "quarters": 0, "levels": 0, "chart": 1, "notes": 0, "note": 1, "settle": 0, "wake": 0, "keep": 2, "level": 2, "land": 0, "style": 2, "map": 1, "sketch": 1, "show": 1, "first": 2, "sites": 6, "listen": 0, "say": 1, "ask": 3, "doing": 0}   # least number of arguments


def main(argv):
    if not argv or argv[0] not in VERBS or len(argv) - 1 < VERBS[argv[0]] or argv[1:2] in (["--help"], ["-h"]):
        print(__doc__)
        return 1
    verb, rest = argv[0], argv[1:]
    if verb == "doing":
        doing(" ".join(rest))
        return 0
    if verb in ("notes", "note"):
        import notes
        try:
            (_, status), = send(["status"])
            if verb == "notes":
                import ear, health
                print(notes.show(status, bridge_root(), health.chosen(ear.nest())["inspect"]))
            elif os.environ.get("CITY_LOOK_ONLY"):
                raise Unreachable("you may only look, so nothing was written")
            else:
                wants = rest[0] == "intent" and len(rest) > 1
                seen = rest[0] == "inspection" and len(rest) > 1
                print(notes.note((notes.INSPECTION if seen else "") + " ".join(rest[1:] if wants or seen else rest), status, bridge_root(), wants))
            return 0
        except (Unreachable, OutcomeUnknown) as e:
            print(f"unreachable: {e}", file=sys.stderr)
            return 2
    if verb in JOBS:
        doing(JOBS[verb])
    try:
        if verb == "grid":
            print("\n".join(grid(rest[0], *map(float, rest[1:3]), int(rest[3]), int(rest[4]), *map(float, rest[5:7]))))
            return 0
        if verb == "shot":
            print(shot(*map(float, rest)))
            return 0
        if verb == "overlay":
            print(overlay(rest[0], *map(float, rest[1:])))
            return 0
        if verb == "problems":
            print("\n".join(warnings()) or "no warnings anywhere in the city")
            return 0
        if verb in ("street", "wire", "first", "sites", "price", "checkup", "quarters", "levels", "chart", "settle", "wake", "keep", "level", "land", "style", "map", "sketch", "show"):
            return job(verb, rest)
        if verb == "listen":
            import ear
            behind_ear = "CITY_EAR" in os.environ   # it collects for others, so only they can say whether anyone reads
            listen(bridge_root(), attended=(lambda: ear.attended(ear.nest())) if behind_ear else (lambda: True))
        if verb == "say":
            (outcome, reply), = say(" ".join(rest))
            print(reply)
            return 0 if outcome == "ok" else 1
        if verb == "ask":
            (outcome, reply), = ask(rest[0], [w for w in rest[1:] if w != "many=yes"], "many=yes" in rest[1:])
            print(reply)
            return 0 if outcome == "ok" else 1
        text = "\n".join(rest) if verb == "do" else sys.stdin.read() if rest[0] == "-" else Path(rest[0]).read_text()
        lines = plan_lines(text)
        if not lines:
            print("nothing to run")
            return 1
        results = send(lines)
    except Unreachable as e:
        print(f"unreachable: {e}", file=sys.stderr)
        return 2
    except OutcomeUnknown as e:
        print(f"outcome unknown: {e}", file=sys.stderr)
        return 3
    for line, (outcome, reply) in zip(lines, results):
        if outcome != "skipped":
            print(f"[{outcome}] {line}\n{reply}")
    done = sum(outcome == "ok" for outcome, _ in results)
    print(f"{done} of {len(lines)} done")
    return 0 if done == len(lines) else 1


if __name__ == "__main__":
    try:
        code = main(sys.argv[1:])
        try:
            waiting = unheard(bridge_root())
        except Unreachable:
            waiting = 0
        if waiting:
            print(f"{waiting} unread message(s) from the player: run scripts/ear.py", file=sys.stderr)
        sys.exit(code)
    except KeyboardInterrupt:
        sys.exit(130)

#!/usr/bin/env python3
"""record.py start [FOLDER]    follows the player from now on: tells them so in the game, then writes down what changes in the city (cities/recordings)
record.py wait [SECONDS]     ends when the player did something and then let go for SECONDS (45), and prints what it was. Run it in the background, again after each time.
record.py note "TEXT"        adds your own remark to the recording: what the player said, or what you think they are after
record.py read FILE [MINUTES]    the whole recording, in portions of MINUTES (10)
record.py stop

It only reads. While it runs, city.py sends nothing that changes the city or moves the player's view: the player plays, the assistant watches.
It finds out by comparing the city with a moment ago, so it tells what changed and where. Why, and what it says about the player, is for the agent to judge.
"""
import datetime
import json
import math
import subprocess
import sys
import time
from collections import defaultdict
from pathlib import Path

import checkup
import city
import ear

EVERY = 5              # seconds between two looks, or more in a city that takes long to read
SHARE = 4              # so many times as long as a look took is left to the game before the next one
VITALS_EVERY = 60      # seconds between two readings of the vital signs
GONE_AFTER = 90        # seconds without a city before the recording ends by itself; a long save takes less
LONGEST = 600          # seconds after which 'wait' tells what happened although the player is still busy
ZONED = ("Residential", "Commercial", "Industrial", "Office")   # the game's own classes for what grows on zones; everything else is placed
TABLES = ("tiles", "districts", "lines", "loans")
LATER = ("levers", "view")   # what an older mod does not know


def rows(text):
    return [tuple(line.split(" | ")) for line in text.splitlines()[1:]]


def look(kinds_known=True, root=None):
    """The city at this moment, as {table: {key: what stands there}}."""
    replies = city.send(["status", "stats", *TABLES], root)
    if any(outcome != "ok" for outcome, _ in replies):
        raise city.Unreachable("; ".join(text for outcome, text in replies if outcome == "refused"))
    status, stats, tiles, districts, lines, loans = (text for _, text in replies)
    said = dict(word.split("=", 1) for word in status.replace("\n", " ").split() if "=" in word)
    now = {
        "date": said.get("date"), "city": city_name(status), "money": said.get("money"), "stats": dict(line.rsplit(" ", 1) for line in stats.splitlines() if line.count(" ") == 1 and line != "name value"),
        "capacities": {k: list(v) for k, v in checkup.read_stats(stats)[0].items()},
        "clock": {"time": "paused" if said.get("paused") != "False" else "speed " + said.get("speed", "?")},
        "road": {row[0]: row[1:4] for row in city.listing("map-roads", root=root)},
        "building": {row[0]: row[1:3] for row in city.listing("map-buildings", root=root)},
        "tile": {tuple(line.split()[:2]): (line.split()[2],) for line in tiles.splitlines()[1:]},
        "district": {row[0]: (row[1], *row[3:]) for row in rows(districts)},      # without the people, who change all the time
        "line": {row[0]: row[1:4] for row in rows(lines)},
        "loan": {row[0]: (row[1].split(",")[0],) for row in rows(loans)},         # without what is still owed
        "lever": {}, "view": {}, "zone": {},
    }
    if kinds_known:
        (_, levers), (_, view) = city.send(list(LATER), root)
        now["lever"] = {row[0]: row[1:] for row in rows(levers)}
        now["view"] = {"view": (view,)}
        now["zone"] = {(row[1], row[2]): (row[3],) for row in city.listing("map-zones", root=root)}
    return now


def city_name(status):
    return status.split("city=", 1)[-1].split(" date=", 1)[0]


def compare(was, now):
    """What is different, as [{what, did, id, ...}]. The game gives a number again after something was removed, so a number alone proves nothing."""
    out = []
    for what in ("road", "building"):
        for key in sorted(was[what].keys() | now[what].keys(), key=int):
            a, b = was[what].get(key), now[what].get(key)
            if a == b:
                continue
            if a and b and a[1:] == b[1:]:
                out.append({"what": what, "did": "changed", "id": key, "name": b[0], "was": a[0], "at": list(b[1:])})
                continue
            if a:
                out.append({"what": what, "did": "removed", "id": key, "name": a[0], "at": list(a[1:])})
            if b:
                out.append({"what": what, "did": "added", "id": key, "name": b[0], "at": list(b[1:])})
    for what in ("tile", "district", "line", "loan", "lever", "zone", "clock", "view"):
        for key in sorted(was[what].keys() | now[what].keys(), key=str):
            a, b = was[what].get(key), now[what].get(key)
            if a != b:
                out.append({"what": what, "did": "changed", "id": " ".join(key) if isinstance(key, tuple) else key, "was": a, "is": b})
    return out


def grown(event):
    """Whether the game's own class says that a building of this kind comes by itself on a zone. With a mod, a player may place such a building by hand."""
    return event["what"] == "building" and event.get("kind", "").split("/")[0] in ZONED


def players(event):
    """What only a person does: everything but what grows on zones, the vital signs, and where they look."""
    return event["what"] not in ("vitals", "view", "begin", "stands", "end", "note") and not grown(event)


def spot(at):
    points = [tuple(map(float, p.split(","))) for p in at]
    return tuple(sum(c) / len(points) for c in zip(*points)), math.dist(*points) if len(points) == 2 else 0


def digest(events):
    """The same, short enough to think about. Splitting a street at a new crossing shows as one removed and two added, so read the metres."""
    out, groups = [], defaultdict(list)
    for e in events:
        if e["what"] in ("road", "building"):
            groups[e["what"], e["did"], e.get("was", ""), e["name"], e.get("kind", "")].append(e)
    for (what, did, was, name, kind), some in groups.items():
        where = [spot(e["at"]) for e in some]
        xs, zs = [p[0] for p, _ in where], [p[1] for p, _ in where]
        metres = f", {sum(length for _, length in where):.0f} m" if what == "road" else ""
        place = f"at {xs[0]:.0f},{zs[0]:.0f}" if len(some) == 1 else f"between {min(xs):.0f},{min(zs):.0f} and {max(xs):.0f},{max(zs):.0f}"
        out.append(f"{what} {did}: {len(some)} {name}{f' (was {was})' if was else ''}{f' [{kind}]' if kind else ''}{metres}, {place}")
    zones = defaultdict(lambda: [0, []])
    last = {}
    for e in events:
        if e["what"] == "zone":
            at, kind = e["id"].split(" ", 1)
            zones[kind][0] += int((e["is"] or ["0"])[0]) - int((e["was"] or ["0"])[0])
            zones[kind][1].append(at)
        elif e["what"] in ("tile", "district", "line", "loan", "lever", "clock"):
            last.setdefault((e["what"], e["id"]), [e["was"], None])[1] = e["is"]
        elif e["what"] == "note":
            out.append("note: " + e["text"])
    out += [f"zone {kind}: {cells:+d} cells around {', '.join(sorted(set(at))[:4])}{' ...' if len(set(at)) > 4 else ''}" for kind, (cells, at) in zones.items()]
    say = lambda v: "none" if v is None else v if isinstance(v, str) else " ".join(v)
    out += [f"{what} {key}: {say(a)} -> {say(b)}" for (what, key), (a, b) in last.items() if a != b]
    views = [e["is"][0] for e in events if e["what"] == "view" and e["is"]]
    if views:
        out.append("last looked at " + views[-1])
    vitals = [e for e in events if e["what"] in ("vitals", "begin", "end") and e.get("stats")]
    if len(vitals) > 1:
        a, b = vitals[0], vitals[-1]
        out.append(f"vital signs {a['game']} -> {b['game']}: money {a['money']} -> {b['money']}" + "".join(f", {k} {a['stats'][k]} -> {v}" for k, v in b["stats"].items() if a["stats"].get(k, v) != v))
    if not events:
        return "nothing happened"
    return f"{events[0]['time'][11:]} to {events[-1]['time'][11:]}, in the game {events[0]['game']} to {events[-1]['game']}\n" + "\n".join("  " + line for line in out)


def marker(root):
    """While this file is fresh, someone is being followed. Taking it away ends the recording."""
    return root / "recording"


def kinds_of(root):
    """{building: the game's class for it}, or nothing when the mod or the moment does not allow it."""
    try:
        return {row[0]: row[1] for row in city.listing("map-people", root=root)}
    except (city.Unreachable, city.OutcomeUnknown):
        return {}


def keep(path, root, every=EVERY):
    """Writes the recording until it is stopped, or the city is closed or replaced."""
    sign, was, kinds = marker(root), None, {}
    told = seen = time.time()
    with path.open("a", encoding="utf-8") as f:
        def write(now, event):
            f.write(json.dumps({"time": datetime.datetime.now().isoformat(timespec="seconds"), "game": now["date"], **event}) + "\n")
            f.flush()

        def vitals(now, what):
            write(now, {"what": what, "city": now["city"], **{k: now[k] for k in ("money", "stats", "capacities")}})

        known = None
        while True:
            begun, now = time.time(), None
            try:
                if known is None:
                    known = city.send(["levers"], root)[0][0] == "ok"
                now = look(known, root)
                seen = time.time()
            except (city.Unreachable, city.OutcomeUnknown):
                pass   # a long save, or no city any more
            if now and was and now["city"] != was["city"] or not now and time.time() - seen > GONE_AFTER:
                break
            if now and not was:
                kinds = kinds_of(root)
                vitals(now, "begin")
                write(now, {"what": "stands", **{k: now[k] for k in ("road", "building", "line", "district", "lever")}, "kinds": kinds})
            elif now:
                changes = compare(was, now)
                if any(e["what"] == "building" and e["did"] != "removed" for e in changes):
                    kinds = {**kinds, **kinds_of(root)}
                for e in changes:
                    write(now, {**e, "kind": kinds.get(e["id"], "")} if e["what"] == "building" else e)
                if time.time() - told > VITALS_EVERY and now["date"] != was["date"]:
                    vitals(now, "vitals")
                    told = time.time()
            was = now or was
            pause = max(every, SHARE * (time.time() - begun))
            if not beat(sign, pause):
                break
        if was:
            vitals(was, "end")
    sign.unlink(missing_ok=True)


def beat(sign, pause):
    """Waits, and shows meanwhile that the recording lives. False once someone has taken the sign away."""
    end = time.time() + pause
    while True:
        try:
            sign.write_text(sign.read_text())   # not touch(), which would put a sign back that was taken away
        except FileNotFoundError:
            return False
        left = end - time.time()
        if left <= 0:
            return True
        time.sleep(min(left, 1))


def start(folder, root):
    if city.recording(root):
        return "already recording: " + marker(root).read_text()
    (_, status), = city.send(["status"], root)
    name = "".join(c if c.isalnum() else "-" for c in city_name(status))
    folder.mkdir(parents=True, exist_ok=True)
    path = folder.resolve() / f"{name}-{datetime.datetime.now():%Y%m%d-%H%M%S}.jsonl"
    (outcome, text), = city.say("I'm following along now and keep a record: what you build and change, where you look, and how the city takes it. I touch nothing. "
                                "Write \"stop recording\" when you have had enough.", root)
    if outcome != "ok":
        raise city.Unreachable("the player could not be told, so nothing is recorded: " + text)   # nobody is recorded without knowing
    city.doing("Watching while you play, and recording", root)
    path.touch()
    marker(root).write_text(str(path))
    (ear.nest() / "record-read").write_text(f"0 {path}")
    subprocess.Popen([sys.executable, __file__, "--keep", str(path)], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    return f"recording to {path}"


def unread(folder):
    """The events that nobody has read yet, the recording, and the position after them."""
    start, path = (folder / "record-read").read_text().split(" ", 1)
    with open(path, "rb") as f:
        f.seek(int(start))
        data = f.read()
    whole = data[:data.rfind(b"\n") + 1]
    return [json.loads(line) for line in whole.splitlines()], path, int(start) + len(whole)


def wait(root, quiet=45):
    """Ends once the player has done something and then let go, so that a remark does not fall into the middle of their work."""
    folder, begun = ear.nest(), time.time()
    if not (folder / "record-read").exists():
        return "nothing is being recorded; begin with: record.py start"
    while True:
        (folder / "attended").touch()
        events, path, position = unread(folder)
        stamps = [datetime.datetime.fromisoformat(e["time"]).timestamp() for e in events if players(e)]
        over = not city.recording(root)
        if over or stamps and (time.time() - stamps[-1] > quiet or time.time() - max(stamps[0], begun) > LONGEST):
            (folder / "record-read").write_text(f"{position} {path}")
            return digest([e for e in events if e["what"] != "stands"]) + (f"\nthe recording is over: {path}" if over else "")
        time.sleep(2)


def note(root, text):
    with open(marker(root).read_text(), "a", encoding="utf-8") as f:
        f.write(json.dumps({"time": datetime.datetime.now().isoformat(timespec="seconds"), "game": "", "what": "note", "text": text}) + "\n")
    return "noted"


def read(path, minutes=10):
    """A whole recording, portion by portion, each beginning when something happened after the last one."""
    out, portion = [], []
    at = lambda e: datetime.datetime.fromisoformat(e["time"])
    for e in (json.loads(line) for line in Path(path).read_text(encoding="utf-8").splitlines()):
        if e["what"] == "stands":
            continue
        if portion and at(e) - at(portion[0]) > datetime.timedelta(minutes=minutes):
            out.append(digest(portion))
            portion = [v for v in portion if v.get("stats")][-1:]   # so that the vital signs join up
        portion.append(e)
    return "\n".join(out + [digest(portion)])


def main(argv):
    verb, rest = (argv or ["--help"])[0], argv[1:]
    root = None if verb == "read" else city.bridge_root()
    if verb == "--keep" and len(rest) == 1:
        keep(Path(rest[0]), root)
    elif verb == "start" and len(rest) < 2:
        print(start(Path(*rest) if rest else Path("cities/recordings"), root))
    elif verb == "wait" and (not rest or rest[0].isdigit()):
        print(wait(root, *map(int, rest[:1])))
    elif verb == "note" and rest:
        print(note(root, " ".join(rest)))
    elif verb == "read" and rest and (len(rest) == 1 or rest[1].isdigit()):
        print(read(rest[0], *map(int, rest[1:2])))
    elif verb == "stop" and not rest:
        running = city.recording(root)
        marker(root).unlink(missing_ok=True)
        city.doing("", root)
        print("stopped; the last events are written within a few seconds" if running else "nothing was being recorded")
    else:
        print(__doc__)
        return 1
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except (city.Unreachable, city.OutcomeUnknown) as e:
        sys.exit(f"unreachable: {e}")
    except FileNotFoundError as e:
        sys.exit(f"nothing is being recorded, or no such recording: {e.filename}")
    except KeyboardInterrupt:
        sys.exit(130)

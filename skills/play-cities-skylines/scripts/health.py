#!/usr/bin/env python3
"""Prints one line when a figure of the city reaches what the assistant asked to be woken for, and one when it is over. Used by watch.sh.

It exists because a town left running while Claude is busy elsewhere grows past its power supply within minutes.
"""
import json
import re
import sys
import time
from collections import Counter
from pathlib import Path

import checkup
import city
import ear

EVERY = 20              # seconds
# When to wake the assistant. It chooses this for the city it plays ('city.py wake'); these hold until it has.
WAKE = {"full": 85, "demand": 70, "street": 90, "many": 3, "fires": 1, "cash": 3000, "inspect": 13, "without": [], "ignore": []}
WANTED = {"residential": "homes", "commercial": "shops", "workplace": "workplaces"}   # the game's three demand bars, 0 to 100
GAP = 7                 # percent below 'full' before an alarm is over, so that it does not flap


def chosen(folder):
    """What the assistant chose, or the start values."""
    try:
        return {**WAKE, **json.loads((folder / "wake").read_text())}
    except (FileNotFoundError, ValueError):
        return dict(WAKE)


def choose(folder, words):
    """Keeps new values, as in 'full=90 cash=20000', and says what holds now."""
    new = {}
    for word in words:
        name, _, value = word.partition("=")
        if name == "without":   # capacities that may be full in this city, because something else takes the rest
            new[name] = [k for k in value.split(",") if k]
            strange = [k for k in new[name] if k not in checkup.PER_HEAD]
            if strange:
                raise ValueError(f"not known: {', '.join(strange)}. It can leave out {', '.join(checkup.PER_HEAD)}")
        elif name == "ignore":   # warnings that belong to this city, as the game calls them
            new[name] = [k for k in value.split(",") if k]
        elif name in WAKE and value.isdecimal():
            new[name] = int(value)
        else:
            raise ValueError(f"not known: {word}. It takes full=PERCENT demand=BAR street=PERCENT many=BUILDINGS fires=BUILDINGS cash=MONEY inspect=WEEKS without=CAPACITY,... ignore=WARNING,...")
    now = {**chosen(folder), **new}
    (folder / "wake").write_text(json.dumps(now))
    return "wakes you when a capacity is {full}% used, a demand bar reaches {demand}, a street is {street}% full, {many} buildings carry the same warning, {fires} burn, or less than {cash} is in the bank".format(**now) + (f"; an inspection is due every {now['inspect']} weeks of the game" if now["inspect"] else "; no inspections") + (f"; not for {', '.join(now['without'])}" if now["without"] else "") + (f"; never for the warnings {', '.join(now['ignore'])}" if now["ignore"] else "")


def troubles(status, warnings, active, stats="", wake=WAKE, facilities=(), streets=()):
    """What reached the values in 'wake', as {kind: sentence}. 'warnings' is one problems text per building, 'active' holds the kinds that were already reported."""
    found = {f"facility {number} {problem}": text for (number, problem), text in dict(facilities).items() if problem not in wake["ignore"]}   # one is enough: a full landfill or a dry school serves a whole quarter
    limit = lambda kind: (wake["full"] - (GAP if kind in active else 0)) / 100
    limits = {kind: (int(used), int(capacity)) for kind, used, capacity in re.findall(r"(electricity|water|sewage)(?: used/capacity)?=(\d+)/(\d+)", status)}
    for name, pair in checkup.read_stats(stats)[0].items():
        if name in checkup.PER_HEAD:
            limits.setdefault(name, pair)
    for name, (used, capacity) in limits.items():
        if name not in wake["without"] and used and capacity and used / capacity > limit(name):
            found[name] = f"{checkup.PER_HEAD[name]} at {100 * used // capacity}% of capacity ({used} of {capacity})"
    for bar, name in WANTED.items():
        height = re.search(rf"\b{bar}=(-?\d+)", status)
        if height and int(height.group(1)) >= wake["demand"] - (GAP if "demand " + bar in active else 0):
            found["demand " + bar] = f"{name} are wanted: the demand bar stands at {height.group(1)} of 100"
    for number, name, a, b, full, _ in streets:
        if int(full) >= wake["street"] - (GAP if f"street {number}" in active else 0):
            found[f"street {number}"] = f"{name} from {a} to {b} is {full}% full: look at the queue there"
    money = re.search(r"money=(-?\d+)", status)
    if money and int(money.group(1)) < wake["cash"]:
        found["money"] = f"only {money.group(1)} in the bank"
    marks = Counter(p for text in warnings for p in text.split(", ") if p != "None")
    for problem, n in marks.items():
        if problem in wake["ignore"]:
            continue
        if n >= wake["fires" if problem == "Fire" else "many"] or problem in ("MajorProblem", "FatalProblem"):   # the game's own marks for what cannot wait
            found["warning " + problem] = f"{n} building(s) report {problem}"
    return found


def jammed(least):
    try:
        return city.listing("map-traffic", (-9000, -9000, 9000, 9000), least=least)
    except city.Unreachable:
        return []   # an older mod does not count streets


def main():
    active, kinds, before, queues = {}, {}, {}, {}
    while True:
        try:
            (outcome, status), = city.send(["status"], timeout=30)
            (known, stats), = city.send(["stats"], timeout=30)   # an older mod does not know it
            wake, rows = chosen(ear.nest()), city.warnings()
            jams = {row[0]: row for row in jammed(wake["street"] - GAP)}
            crowded, queues = [row for number, row in jams.items() if number in queues], jams   # one full moment is no jam: it has to last for two looks
            marks = [row.rsplit(" | ", 1)[1] for row in rows if " | " in row]
            here = city.facilities(rows, kinds)
            lasting, before = {k: v for k, v in here.items() if k in before}, here   # a building that was placed a moment ago is not connected yet
            now = troubles(status, marks, active, stats if known == "ok" else "", wake, lasting, crowded) if outcome == "ok" else active
        except (city.Unreachable, city.OutcomeUnknown):
            now = active   # no city, or a long save: watch.sh reports the bridge's own state
        for kind in now.keys() - active.keys():
            print("[health] " + now[kind], flush=True)
        for kind in active.keys() - now.keys():
            print("[health] over: " + active[kind], flush=True)
        active = now
        time.sleep(EVERY)


if __name__ == "__main__":
    main()

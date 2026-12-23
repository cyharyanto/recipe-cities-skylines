#!/usr/bin/env python3
"""Prints one line when the city starts to need attention, and one when it is over. Used by watch.sh.

It exists because a town left running while Claude is busy elsewhere grows past its power supply within minutes.
"""
import re
import sys
import time
from collections import Counter
from pathlib import Path

import checkup
import city

EVERY = 20              # seconds
HIGH, CALM = 0.85, 0.78  # share of capacity in use; the gap stops an alarm from flapping
MANY = 3                # buildings with the same warning; fewer come and go by themselves
LOW_CASH = 3000


def troubles(status, warnings, active, stats=""):
    """What is wrong now, as {kind: sentence}. 'warnings' is one problems text per building, 'active' holds the kinds that were already reported."""
    found = {}
    for kind, used, capacity in re.findall(r"(electricity|water|sewage)(?: used/capacity)?=(\d+)/(\d+)", status):
        used, capacity = int(used), int(capacity)
        if used and capacity and used / capacity > (CALM if kind in active else HIGH):
            found[kind] = f"{kind} at {100 * used // capacity}% of capacity ({used} of {capacity})"
    for name, (used, capacity) in checkup.read_stats(stats)[0].items():
        known = name in checkup.GROWS and name not in found and name not in ("electricity", "water", "sewage")
        if known and used and capacity and used / capacity > (CALM if name in active else HIGH):
            found[name] = f"{checkup.GROWS[name]} at {100 * used // capacity}% of capacity ({used} of {capacity})"
    money = re.search(r"money=(-?\d+)", status)
    if money and int(money.group(1)) < LOW_CASH:
        found["money"] = f"only {money.group(1)} in the bank"
    marks = Counter(p for text in warnings for p in text.split(", ") if p != "None")
    for problem, n in marks.items():
        if n >= MANY or problem in ("Fire", "MajorProblem", "FatalProblem"):
            found["warning " + problem] = f"{n} building(s) report {problem}"
    return found


def main():
    active = {}
    while True:
        try:
            (outcome, status), = city.send(["status"], timeout=30)
            (known, stats), = city.send(["stats"], timeout=30)   # an older mod does not know it
            marks = [row.rsplit(" | ", 1)[1] for row in city.warnings() if " | " in row]
            now = troubles(status, marks, active, stats if known == "ok" else "") if outcome == "ok" else active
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

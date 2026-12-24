"""The city's figures side by side, with the sums that hold in any game: shares, what is left, and what more people would use.

It gives no verdict. Mods and maps change what is normal, so whether a figure is good here, and what to do about it, is for the agent to judge.
"""
import datetime
import re

PER_HEAD = {  # what the mod's figures are called for a reader; people use these every day
    "electricity": "electricity", "water": "water", "sewage": "sewage", "heating": "heating", "garbage-processing": "rubbish processing",
    "jails": "jail places", "hospital-beds": "hospital beds", "elementary": "primary school places", "high-school": "high school places",
    "university": "university places"}
FILLS = {"landfill": "landfill space", "cemeteries": "cemetery space"}   # these fill up with time
AGES = ("children", "teens", "young-adults", "adults", "seniors")
SCHOOLED = ("uneducated", "educated", "well-educated", "highly-educated")
PLACES = ("shops", "industry", "offices", "services")


def read_stats(text):
    """(limits, values): {name: (used, capacity)} and {name: number}."""
    limits, values = {}, {}
    for line in text.splitlines():
        words = line.split()
        if words and words[0] == "name":
            continue
        if len(words) == 3:
            limits[words[0]] = (int(words[1]), int(words[2]))
        elif len(words) == 2:
            values[words[0]] = int(words[1])
    return limits, values


def read_history(text):
    """{name: [(date, value)]}, the dates spread evenly between the first and the last one."""
    told = {}
    for line in text.splitlines()[1:]:
        name, first, last, numbers = line.split(" |")
        a, b = (datetime.date.fromisoformat(d.strip()) for d in (first, last))
        v = [float(n) for n in numbers.split()]
        told[name.strip()] = [(a + (b - a) * ((i + 1) / len(v)), n) for i, n in enumerate(v)]
    return told


def room(limits, people):
    """Every capacity that people use up: (share in use, people it is enough for at today's use per head, name), the fullest first."""
    rows = [(used / capacity, int(people * capacity / used), name)
            for name, (used, capacity) in limits.items() if name in PER_HEAD and used > 0 and capacity > 0]
    return sorted(rows, reverse=True)


def missing(limits, people, target):
    """What would be short at 'target' people if each uses as much as today: [(name, amount)]. What the city does not have at all is not in it."""
    short = [(name, round(used * target / people - capacity)) for name, (used, capacity) in limits.items() if name in PER_HEAD and used > 0 and capacity > 0]
    return [(name, n) for name, n in short if n > 0]


def then_and_now(history):
    """(name, highest, its date, lowest, its date, now) over the city's life. Counts are given per 1,000 people."""
    people = history.get("EducatedCount", [])
    whole = {"CityHappiness": "happiness", "TrafficFlow": "traffic flow"}
    per_head = {"BirthRate": "births", "DeathRate": "deaths", "AbandonedBuildings": "abandoned buildings", "GarbagePiles": "rubbish piles", "PrisonerAmount": "prisoners"}
    out = []
    for name, label in {**whole, **per_head}.items():
        rows = [(d, v if name in whole else 1000 * v / people_at(people, d)) for d, v in history.get(name, []) if people and people_at(people, d)]
        if rows:
            (high_day, high), (low_day, low) = max(rows, key=lambda p: p[1]), min(rows, key=lambda p: p[1])
            out.append((label + ("" if name in whole else " per 1,000 people"), high, high_day, low, low_day, rows[-1][1]))
    return out


def people_at(people, day):
    """The population nearest to a day. The game ends its histories up to a few weeks apart, so the dates rarely match."""
    return min(people, key=lambda p: abs((p[0] - day).days))[1]


def shares(v, names, prefix=""):
    """'12% this, 88% that', or None where an older mod does not tell."""
    counts = {n: v.get(prefix + n, 0) for n in names}
    total = sum(counts.values())
    return ", ".join(f"{100 * n / total:.0f}% {name.replace('-', ' ')}" for name, n in counts.items()) if total else None


def wanted(status):
    """The demand bars, before everything else, because they say what the people of the city ask for next."""
    bars = re.search(r"demand residential=(-?\d+) commercial=(-?\d+) workplace=(-?\d+)", status)
    return ["", "Wanted, on the demand bars from 0 to 100: homes {}, shops {}, workplaces {}".format(*bars.groups())] if bars else []


def full_streets(rows, most=5):
    """The fullest streets by themselves. An average over the whole city stays good while one street that everybody needs is blocked."""
    worst = sorted(rows, key=lambda row: -int(row[4]))[:most]
    return ["", "The fullest streets, which the average hides:"] + [f"  {row[4]}% {row[1]} {row[2]} to {row[3]}" for row in worst] if worst else []


def report(stats, history="", extra=0, status="", streets=()):
    limits, v = read_stats(stats)
    people = v["population"]
    out = [f"{people:,} people, happiness {v['happiness']}, health {v['health']}, crime {v['crime']}, traffic flow {v['traffic-flow']}% on average",
           *wanted(status), *full_streets(streets), "", "In use, and for how many people it is enough if each uses as much as today:"]
    out += [f"  {PER_HEAD[name]}: {100 * share:.0f}% of {limits[name][1]:,}, enough for {lasts:,}" for share, lasts, name in room(limits, people)]
    out += [f"  {label}: {100 * used / capacity:.0f}% full" for name, label in FILLS.items() for used, capacity in [limits.get(name, (0, 0))] if capacity]
    out += [f"  {PER_HEAD.get(name, name)}: {used:,} wanted, and the city has none" for name, (used, capacity) in limits.items() if used and not capacity]
    if "temperature" in v:
        out.append(f"  it is {v['temperature']} degrees now" + (f"; the coldest of this climate is {v['coldest']}" if "coldest" in v else ""))
    out += ["", "People:", f"  {shares(v, AGES)}" if shares(v, AGES) else "", f"  a week: {v['births']} born, {v['deaths']} died; {v['waiting-for-hearse']} wait for a hearse"]
    schooling = shares(v, SCHOOLED, "workers-")
    if schooling:
        out.append(f"  schooling of those who can work: {schooling}")
    idle = {k: v["unemployed-" + k] for k in SCHOOLED}
    unfilled = v["jobs"] - v["employed"] - sum(idle.values())
    out += ["", "Work:", f"  {v['jobs']:,} jobs, {v['employed']:,} filled, {v['unemployment']}% of the people who can work have none",
            "  without work: " + ", ".join(f"{n} {k.replace('-', ' ')}" for k, n in idle.items()),
            "  open jobs: " + ", ".join(f"{v['open-jobs-' + k]} {k}" for k in PLACES),
            f"  if everyone took a job, {unfilled:,} would stay open" if unfilled >= 0 else f"  if every job was taken, {-unfilled:,} people would still have none"]
    told = then_and_now(read_history(history)) if history else []
    if told:
        out += ["", "Over the city's life (a tiny young city gives extremes):"]
        out += [f"  {name}: {now:.3g} now; highest {high:.3g} around {a:%B %Y}, lowest {low:.3g} around {b:%B %Y}" for name, high, a, low, b, now in told]
    if extra:
        short = missing(limits, people, people + extra)
        out += ["", f"With {extra:,} more people who use as much as today's:"]
        out += [f"  {n:,} {PER_HEAD[name]} short" for name, n in short] or ["  nothing that the city has would be short"]
    out += ["", "These are measurements and sums. What they mean for this city, its mods and its weather is yours to judge."]
    return "\n".join(line for i, line in enumerate(out) if line or (i and out[i - 1]))

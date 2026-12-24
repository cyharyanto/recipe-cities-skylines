"""What to look after in a city, and what gives way first when it grows. Pure reasoning over the mod's `stats` and `history`."""
import datetime

GROWS = {  # what each limit is called for the player; all of these rise with the number of people
    "electricity": "electricity", "water": "water", "sewage": "sewage", "heating": "heating", "garbage-processing": "rubbish processing",
    "jails": "jail places", "hospital-beds": "hospital beds", "elementary": "primary school places", "high-school": "high school places",
    "university": "university places"}
VITAL = ("electricity", "water", "sewage", "heating", "garbage-processing")   # homes fail without these; the rest can follow the people
FILLS = {"landfill": "landfill space", "cemeteries": "cemetery space"}   # these fill up with time, whatever the city does
ABSENT = {"elementary": "primary school", "high-school": "high school", "university": "university", "hospital-beds": "clinic"}   # people ask for these before the city has one
HIGH_CRIME = 15       # percent; a well-run city of 47,000 had 5
UNSCHOOLED = 0.6      # at 80% the first level 2 shops failed; they want about half a school level per worker
TIGHT = 0.8
MILD = 20             # degrees; colder than this, homes without a heating network heat with electricity
WINTER = 0.3          # how much more electricity a small city used in the cold; 19% and 29% were seen, and it was not the coldest yet
COMFORT = 0.9         # a service may be this full after a step; wind, seasons and growth need the rest
SMALLEST_STEP = 0.02  # a step smaller than this share of the population is not worth the disruption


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


def in_the_cold(limits, v):
    """The limits as the coldest weather of this climate will strain them. Unchanged where the climate is not known or heating is provided."""
    now, coldest = v.get("temperature"), v.get("coldest")
    if now is None or coldest is None or now <= coldest or coldest >= MILD or limits.get("heating", (0, 0))[1] or "electricity" not in limits:
        return limits
    used, capacity = limits["electricity"]
    part = lambda degrees: 1 + WINTER * min(1, max(0, (MILD - degrees) / (MILD - coldest)))
    return {**limits, "electricity": (round(used * part(coldest) / part(now)), capacity)}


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
    """Every limit that grows with the city: (share in use, people it lasts for, name), the tightest first."""
    rows = [(used / capacity, int(people * capacity / used), name)
            for name, (used, capacity) in limits.items() if name in GROWS and used > 0 and capacity > 0]
    return sorted(rows, reverse=True)


def missing(limits, people, target):
    """What the city lacks at 'target' people if newcomers use as much as today's people do: [(name, amount)].

    A service that the city does not have yet, such as heating in a warm place, is a choice and not a shortage.
    """
    short = [(name, round(used * target / people - capacity)) for name, (used, capacity) in limits.items() if name in GROWS and used > 0 and capacity > 0]
    return [(name, n) for name, n in short if n > 0]


def some(n):
    """A round number that is never more than n."""
    step = 100 if n >= 1000 else 10
    return f"{int(n) // step * step:,}"


def next_step(limits, v):
    """One balanced step of growth: what to add now, and how much, so that homes, jobs and services stay together.

    Vital services come first, because homes fail without them; schools or jails that are full are named beside the step.
    Then whichever side is short: homes if jobs are waiting, workplaces if people are. The step is small enough that the
    tightest vital service stays below COMFORT after it.
    """
    people = v["population"]
    rows = [r for r in room(limits, people) if r[2] in VITAL]
    beside = [GROWS[name] for share, _, name in room(limits, people) if name not in VITAL and share > COMFORT]
    along = f". Add {' and '.join(beside)} along with it" if beside else ""
    safe = min((int(lasts * COMFORT) for _, lasts, _ in rows), default=people) - people
    if safe < people * SMALLEST_STEP:
        tight = [GROWS[name] for share, _, name in rows if share > COMFORT - SMALLEST_STEP]
        return "services first: " + ", ".join(tight) + ". Add no homes until they have room"
    idle = sum(v["unemployed-" + k] for k in ("uneducated", "educated", "well-educated", "highly-educated"))
    waiting = v["jobs"] - v["employed"] - idle   # jobs that nobody in the city is left to take
    workers = max(0.1, (v["employed"] + idle) / people)
    if waiting > v["jobs"] * 0.03:
        want = int(waiting / workers)
        size = min(want, safe)
        return f"homes for about {some(size)} people. {waiting:,} jobs would stay open even if everyone worked" + (
            "" if want <= safe else "; services allow no more than that for now") + along
    if -waiting > v["jobs"] * 0.03:
        return f"workplaces for about {some(-waiting)} people, before more homes. More people look for work than there are jobs" + along
    size = min(safe, people // 20)
    return f"both together: homes for about {some(size)} people and about {some(size * workers)} jobs. The city is in balance" + along


def people_notes(v):
    """What the make-up of the population and its jobs says."""
    notes, n = [], max(1, v["population"])
    if v["deaths"] > v["births"] * 1.2:
        notes.append(f"{v['deaths']} die a week and {v['births']} are born. {100 * v['seniors'] // n}% are seniors, "
                     f"{100 * v['children'] // n}% children: without newcomers the city shrinks")
    out_of_work = {k: v["unemployed-" + k] for k in ("uneducated", "educated", "well-educated", "highly-educated")}
    open_jobs = {k: v["open-jobs-" + k] for k in ("shops", "industry", "offices", "services")}
    total, free = sum(out_of_work.values()), sum(open_jobs.values())
    if v["unemployment"] >= 8 and total:
        most, where = max(out_of_work, key=out_of_work.get), max(open_jobs, key=open_jobs.get)
        text = f"{v['unemployment']}% are out of work: {total} people, {100 * out_of_work[most] // total}% of them {most.replace('-', ' ')}"
        notes.append(text + (f". {free} jobs are open, most of them in {where}" if free else ", and no job is open"))
    able = {k: v.get("workers-" + k, 0) for k in out_of_work}
    unschooled = able["uneducated"] / (sum(able.values()) or 1)
    if n >= 1000 and unschooled > UNSCHOOLED:
        notes.append(f"{100 * unschooled:.0f}% of those who can work never went to school, and shops and offices that improve will find no staff. A library teaches adults; "
                     "better homes bring educated newcomers; add no more shops for now")
    if v["waiting-for-hearse"] > n / 2000:
        nowhere = v["cremation-capacity"] == 0 and v["cemetery-places"] == 0
        notes.append(f"{v['waiting-for-hearse']} dead are waiting for a hearse" + (", and the city has no cemetery or crematorium" if nowhere else ""))
    return notes


def slipped(history, by=0.1):
    """What was clearly better once: (name, best value, its date, value now). Counts are compared per 1,000 people."""
    people = history.get("EducatedCount", [])
    better_high = {"CityHappiness": "happiness", "TrafficFlow": "traffic flow"}
    per_head = {"DeathRate": "deaths", "AbandonedBuildings": "abandoned buildings", "GarbagePiles": "rubbish piles", "PrisonerAmount": "prisoners"}
    found = []
    for name, label in better_high.items():
        grown = settled(history.get(name, []), people)
        if len(grown) >= 4:
            day, best = max(grown, key=lambda p: p[1])
            now = grown[-1][1]
            if best > 0 and (best - now) / best > by:
                found.append((label, best, day, now))
    for name, label in per_head.items():
        rows = [(d, 1000 * v / people_at(people, d)) for d, v in settled(history.get(name, []), people)]
        if len(rows) >= 4:
            day, best = min(rows, key=lambda p: p[1])
            now = rows[-1][1]
            if now - best > max(0.2, by * best):
                found.append((label + " per 1,000 people", best, day, now))
    return found


def settled(rows, people):
    """Leaves out the years in which the city was still tiny; everything looks extreme then."""
    most = max((n for _, n in people), default=0)
    return [(d, v) for d, v in rows if most and people_at(people, d) >= most / 4]


def people_at(people, day):
    """The population nearest to a day. The game ends its histories up to a few weeks apart, so the dates rarely match."""
    return min(people, key=lambda p: abs((p[0] - day).days))[1]


def report(stats, history="", extra=0):
    limits, v = read_stats(stats)
    today, limits = limits, in_the_cold(limits, v)
    v["cemetery-places"] = limits.get("cemeteries", (0, 0))[1]
    people = v["population"]
    out = [f"{people:,} people, happiness {v['happiness']}, health {v['health']}, crime {v['crime']}, traffic flow {v['traffic-flow']}%", "", "Runs out first if the city grows:"]
    for share, lasts, name in room(limits, people)[:6]:
        out.append(f"  {'!' if share >= TIGHT else ' '} {GROWS[name]}: {100 * share:.0f}% used, " +
                   (f"already short for {people:,}" if lasts < people else f"lasts to about {lasts:,} people"))
    if limits != today:
        out.append(f"    (electricity counts the coldest weather here, {v['coldest']} degrees; today it is {v['temperature']} and {100 * today['electricity'][0] // max(1, today['electricity'][1])}% is used)")
    for name, label in FILLS.items():
        used, capacity = limits.get(name, (0, 0))
        if capacity and used / capacity >= TIGHT:
            out.append(f"  ! {label}: {100 * used // capacity}% full")
    for name, label in ABSENT.items():
        used, capacity = limits.get(name, (0, 0))
        if used and not capacity:
            out.append(f"  ! no {label} yet, and {used:,} people would use one: build it once it is unlocked")
    if v["crime"] >= HIGH_CRIME:
        out.append(f"  ! crime is {v['crime']}%: police do not reach enough homes, or too many are out of work")
    notes = people_notes(v)
    if notes:
        out += ["", "People and jobs:"] + ["  ! " + n for n in notes]
    if history:
        lost = slipped(read_history(history))
        out += ["", "Was better before:" if lost else "Nothing has clearly slipped since the city grew up."]
        out += [f"  ! {name}: {now:.3g} now, {best:.3g} around {day:%B %Y}" for name, best, day, now in lost]
    out += ["", "A balanced next step: " + next_step(limits, v) + "."]
    if extra:
        short = missing(limits, people, people + extra)
        out += ["", f"Before {extra:,} more people move in" + (", add:" if short else ": nothing is missing.")]
        out += [f"  + {n:,} {GROWS[name]}" for name, n in short]
        out.append("  (if they use as much as people do today; offices and factories differ)")
    return "\n".join(out)

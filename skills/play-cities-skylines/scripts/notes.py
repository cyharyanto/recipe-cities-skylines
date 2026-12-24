"""The notebook of a city: what the player wants, what was decided and why, and what happened. It lies beside the game's own files, so that whoever opens the city next
finds it, in any session, any folder and any assistant.

It holds two pages that people can read and change: brief.md, what the city is to be, and log.md, what was done. This only finds the right notebook, stamps what is
written, and tells what does not fit the save that is open. What the notes mean is for the agent.
"""
import datetime
import re
from pathlib import Path

import city

TEMPLATE = Path(__file__).parent.parent / "assets/city-brief.md"
WANTS = "## What the player wants, in their words"
ENTRY = re.compile(r"^## (\d{4}-\d\d-\d\d)", re.M)
INSPECTION = "Inspection: "   # how the log marks one; the time to the next is counted from it
SHOWN = 6   # the last entries of the log that are shown


def field(status, name):
    found = re.search(rf"\b{name}=(\S+)", status)
    return found.group(1) if found else ""


def city_name(status):
    return status.split("city=", 1)[-1].split(" date=", 1)[0].strip()


def shelf(root):
    return root / "notebooks"


def identity(folder):
    """The game's own number for the city this notebook belongs to, or nothing when an older mod did not tell it."""
    try:
        return (folder / "game").read_text().strip()
    except FileNotFoundError:
        return ""


def folder_of(status, root):
    """The notebook of the open city. The game's number decides, because a city can be renamed and two can share a name."""
    number, name = field(status, "game"), "".join(c if c.isalnum() else "-" for c in city_name(status)) or "city"
    books = [f for f in shelf(root).glob("*") if f.is_dir()] if shelf(root).exists() else []
    if number:
        for book in books:
            if identity(book) == number:
                return book
    same = shelf(root) / name
    if number and identity(same):   # another city of that name
        return shelf(root) / f"{name}-{number[:8]}"
    return same


def open_book(status, root):
    folder = folder_of(status, root)
    folder.mkdir(parents=True, exist_ok=True)
    if field(status, "game") and not identity(folder):
        (folder / "game").write_text(field(status, "game"))
    return folder


def now(status):
    return f"{field(status, 'date')}, {field(status, 'population') or '?'} people"


def note(text, status, root, wants=False):
    """Adds to the log, or to what the player wants. Nothing that stands there is changed."""
    folder = open_book(status, root)
    if wants:
        page = folder / "brief.md"
        old = page.read_text(encoding="utf-8") if page.exists() else TEMPLATE.read_text(encoding="utf-8").replace("NAME", city_name(status), 1)
        if WANTS not in old:
            head, _, rest = old.partition("\n")
            old = f"{head}\n\n{WANTS}\n\nNewest last; a newer wish counts more than an older one.\n\n{rest.lstrip()}"
        before, _, after = old.partition(WANTS)
        section, mark, others = after.partition("\n## ")
        said = section.rstrip() + ("\n" if "\n- " in section else "\n\n") + f'- {field(status, "date")} (played {datetime.date.today()}): "{" ".join(text.split())}"\n'
        page.write_text(before + WANTS + said + mark + others, encoding="utf-8")
    else:
        page = folder / "log.md"
        with page.open("a", encoding="utf-8") as f:
            f.write(f"\n## {now(status)} (played {datetime.datetime.now():%Y-%m-%d %H:%M})\n{text.strip()}\n")
    return f"written to {page}"


def went(text, status, root):
    """A line that a tool writes by itself, in a notebook that somebody has begun."""
    if (folder_of(status, root) / "log.md").exists() or (folder_of(status, root) / "brief.md").exists():
        note(text, status, root)


def entries(folder):
    try:
        text = (folder / "log.md").read_text(encoding="utf-8")
    except FileNotFoundError:
        return []
    starts = [m.start() for m in re.finditer(r"^## ", text, re.M)] + [len(text)]
    return [text[a:b].strip() for a, b in zip(starts, starts[1:])]


def overdue(status, root, weeks):
    """Says that somebody should walk through the city again, or nothing. Counted in the game's own days, from the last inspection or, before the first, from the first entry."""
    today = field(status, "date")
    past = [(ENTRY.match(e).group(1), e) for e in entries(folder_of(status, root)) if ENTRY.match(e)]
    past = [(day, e) for day, e in past if day <= today]   # an older save has not seen the later ones
    if not weeks or not past:
        return ""
    last = [day for day, e in past if e.partition("\n")[2].startswith(INSPECTION)]
    since = (datetime.date.fromisoformat(today) - datetime.date.fromisoformat(max(last) if last else past[0][0])).days // 7
    if since < weeks:
        return ""
    return (f"INSPECTION DUE: {'the last was' if last else 'none yet, and the notebook began'} {since} weeks ago. Send the city inspector (references/city-inspector.md) in the background, "
            "then write what became of it: city.py note inspection \"...\"")


def show(status, root, weeks=0):
    folder = folder_of(status, root)
    if not folder.exists():
        others = sorted(f.name for f in shelf(root).glob("*") if f.is_dir()) if shelf(root).exists() else []
        return (f"{city_name(status)} has no notebook yet. Ask the player what the city is to be, and begin it with their words: city.py note intent \"...\""
                + (f"\nThere are notebooks for: {', '.join(others)}. Ask whether one of them belongs to this city." if others else ""))
    out, log = [f"Notebook: {folder}"], entries(folder)
    late = [e for e in log if (m := ENTRY.match(e)) and m.group(1) > field(status, "date")]
    if late:
        out.append(f"CAREFUL: this save is from {field(status, 'date')}, and {len(late)} entries are from later, the last from {ENTRY.match(late[-1]).group(1)}. An older save was opened: what they tell has not happened in this city. "
                   "Look at the city itself, and ask the player whether to go another way this time.")
    if field(status, "game") and identity(folder) and identity(folder) != field(status, "game"):
        out.append("CAREFUL: this notebook was begun for another city of the same name.")
    if overdue(status, root, weeks):
        out.append(overdue(status, root, weeks))
    brief = folder / "brief.md"
    out.append(brief.read_text(encoding="utf-8").strip() if brief.exists() else "There is no brief yet: what the player wants is not written down.")
    past = [e for e in log if e not in late]
    out.append(f"---\nThe log, last {min(SHOWN, len(past))} of {len(past)} entries:\n\n" + "\n\n".join(past[-SHOWN:]) if past else "---\nThe log is empty.")
    common = [str(shelf(root) / name) for name in ("player.md", "lessons.md") if (shelf(root) / name).exists()]
    if common:
        out.append("---\nFor all cities of this player, read too: " + ", ".join(common))
    more = sorted(f.name for f in folder.iterdir() if f.name not in ("brief.md", "log.md", "game"))
    if more:
        out.append("---\nAlso there: " + ", ".join(more))
    return "\n\n".join(out)


def pointer(status, root):
    """One line for whoever has just met the city."""
    if folder_of(status, root).exists():
        return f"[notes] {city_name(status)} has a notebook with what the player wants. Read it before you do anything: city.py notes"
    return f"[notes] {city_name(status)} has no notebook yet. Ask the player what the city is to be, and begin one: city.py note intent \"their words\""

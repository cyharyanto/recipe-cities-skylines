#!/usr/bin/env python3
"""ear.py          waits until the player writes or the city needs attention, prints it, and ends. Run it in the background, again after each time.
ear.py --keep   the listener behind it, which stays alive until the game is shut down. ear.py starts it when needed.

Two parts, because a tool that wakes an assistant may stop after a while, and a player should not have to notice. The listener
collects everything in a file; whoever waits reads on from where the last one stopped, so nothing is lost or told twice.
"""
import fcntl
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import city

HERE = Path(__file__).parent
CLOSED_AFTER = 60      # seconds without a sign of life before asking Windows whether the game still runs
STATE = "[bridge] state="   # the watcher says this each time it starts, also when nothing has changed


def nest():
    """Where the listener keeps its files: only for this user, and gone after a restart of the computer."""
    folder = Path(os.environ.get("CITY_EAR", Path(tempfile.gettempdir()) / f"claudebridge-{os.getuid()}"))
    folder.mkdir(mode=0o700, exist_ok=True)
    return folder


def unread(folder):
    """The complete lines that nobody has read yet, and the position after them."""
    log, mark = folder / "events", folder / "read"
    if not log.exists():
        return [], 0
    start = int(mark.read_text()) if mark.exists() else 0
    with log.open("rb") as f:
        size = f.seek(0, os.SEEK_END)
        f.seek(start if start <= size else 0)   # a shorter file is a new one
        start, data = f.tell(), f.read()
    whole = data[:data.rfind(b"\n") + 1]
    return whole.decode("utf-8", "replace").splitlines(), start + len(whole)


def news(lines, known=""):
    """What is worth waking for. The state of the bridge is, once it differs from the one that was told last."""
    out = []
    for line in filter(str.strip, lines):
        if line.startswith(STATE):
            if line.split()[1] == known:
                continue
            known = line.split()[1]
        out.append(line)
    return out, known


def attended(folder, within=300):
    """Whether an assistant waited or worked here lately. If not, the chat box should say that it is away."""
    sign = folder / "attended"
    return sign.exists() and time.time() - sign.stat().st_mtime < within


def alive(folder):
    """Whether a listener runs: it holds a lock for as long as it lives, so a crash cannot leave a false sign behind."""
    with (folder / "lock").open("a") as f:
        try:
            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return True
    return False


def game_runs():
    try:
        said = subprocess.run(["/mnt/c/Windows/System32/tasklist.exe", "/FO", "CSV", "/NH"], capture_output=True, text=True, errors="replace", timeout=30)
    except (OSError, subprocess.TimeoutExpired):
        return True   # not knowing is no reason to stop listening
    return said.returncode != 0 or '"cities.exe"' in said.stdout.lower()


def processes(proc=Path("/proc")):
    """{pid: (parent, name)} of everything that runs here."""
    out = {}
    for stat in proc.glob("[0-9]*/stat"):
        try:
            head, tail = stat.read_text().rsplit(")", 1)   # a name may hold spaces and brackets
        except (OSError, ValueError):
            continue   # it ended meanwhile
        pid, name = head.split(" (", 1)
        out[int(pid)] = (int(tail.split()[1]), name)
    return out


SHELLS = ("bash", "sh", "zsh", "dash", "fish")


def others_at_work(running, me):
    """Whether whoever started this process runs other commands too. An assistant starts each command in a shell of its own, so
    they are the other shells below the program that stands above ours. Only that they run is told, never what they are."""
    mine, pid = {me}, me
    while pid in running and (pid == me or running[pid][1] in SHELLS):
        mine.add(pid)
        pid = running[pid][0]
    return any(parent == pid and name in SHELLS and other not in mine for other, (parent, name) in running.items())


def silent_for(root):
    try:
        return time.time() - (root / "state").stat().st_mtime
    except FileNotFoundError:
        return CLOSED_AFTER + 1


def keep(folder, root):
    """Listens until the game is shut down."""
    with (folder / "lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return   # one listener is enough, and two would take each other's messages
        with (folder / "events").open("ab") as log:
            watcher = subprocess.Popen([HERE / "watch.sh"], stdout=log, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, start_new_session=True,
                                       env={**os.environ, "CITY_EAR": str(folder)}, close_fds=True)
            try:
                seen = False   # started before the game, it waits for the game, for as long as someone waits with it
                while watcher.poll() is None:
                    here = silent_for(root) < CLOSED_AFTER or game_runs()
                    if not here and (seen or not attended(folder)):
                        break
                    seen = seen or here
                    time.sleep(5)
                    if silent_for(root) >= CLOSED_AFTER:
                        time.sleep(15)   # asking Windows is slow, so not at every step
            finally:
                if watcher.poll() is None:
                    os.killpg(watcher.pid, 15)   # its own group: the watcher and what it started, nothing else
                    watcher.wait()
                    log.write(b"[game] it was shut down, so the listener has stopped\n" if seen else b"[listener stopped] the game was not started\n")
                else:
                    log.write(b"[listener stopped] start ear.py again\n")


def show_work(root):
    """Lets the panel in the game show that a command runs which the player cannot see."""
    if root and root.exists() and others_at_work(processes(), os.getpid()):
        (root / "working").touch()


def first_words(root):
    """Who meets a city, perhaps in a session that knows nothing of it, hears first where its notebook is."""
    import notes
    try:
        (_, status), = city.send(["status"], root, timeout=20)
        return notes.pointer(status, root)
    except (city.Unreachable, city.OutcomeUnknown):
        return "[notes] look for the notebook of this city as soon as it answers: city.py notes"


def wait(folder, patience=None, root=None):
    """Prints what is new and ends. It starts the listener if none runs."""
    if not alive(folder):
        subprocess.Popen([sys.executable, __file__, "--keep"], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    end = time.time() + patience if patience else None
    told = folder / "state"
    known = told.read_text() if told.exists() else ""
    while True:
        (folder / "attended").touch()
        show_work(root)
        lines, position = unread(folder)
        if news(lines, known)[0]:
            time.sleep(0.5)   # what belongs together arrives together
            lines, position = unread(folder)
            fresh, known = news(lines, known)
            print("\n".join(fresh), flush=True)
            told.write_text(known)
            if root and any(line.startswith(STATE + "ready") for line in fresh):
                print(first_words(root), flush=True)
            if any(line.startswith("[player") for line in fresh):
                city.doing("Reading your message")
            (folder / "read").write_text(str(position))   # after printing: rather told twice than never
            return 0
        if end and time.time() > end:
            return 0
        time.sleep(1)


if __name__ == "__main__":
    try:
        if sys.argv[1:] == ["--keep"]:
            keep(nest(), city.bridge_root())
        elif len(sys.argv) > 2 or (sys.argv[1:] and not sys.argv[1].isdigit()):
            print(__doc__)
        else:
            sys.exit(wait(nest(), *(map(int, sys.argv[1:]) if sys.argv[1:] else [None]), root=city.bridge_root()))
    except city.Unreachable as e:
        sys.exit(f"unreachable: {e}")
    except KeyboardInterrupt:
        sys.exit(130)

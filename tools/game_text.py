#!/usr/bin/env python3
"""Search the game's own help: game_text.py WORDS...   e.g. game_text.py wind turbine

Reads every English text of the installed game, so the answer fits the installed version. All words have to occur.
"""
import struct
import subprocess
import sys
from pathlib import Path


def game():
    return Path(subprocess.run([Path(__file__).with_name("game_dir.sh")], check=True, capture_output=True, text=True).stdout.strip())


class Reader:
    """The game's DataSerializer format: big-endian numbers, delta-coded text, and repeated strings by index."""

    def __init__(self, data):
        self.data, self.at, self.shared = data, 0, []

    def byte(self):
        self.at += 1
        return self.data[self.at - 1]

    def number(self):
        self.at += 4
        return struct.unpack(">i", self.data[self.at - 4:self.at])[0]

    def text(self):
        size = self.byte()
        if size == 255:
            return None
        size, code, out = size << 16 | self.byte() << 8 | self.byte(), 0x80, []
        narrow, size = size & 0x800000, size & 0x7FFFFF
        for _ in range(size):
            code = (code + self.byte()) & 0xFF if narrow else (code + (self.byte() << 8 | self.byte())) & 0xFFFF
            out.append(chr(code))
        return "".join(out)

    def shared_text(self):
        first = self.byte()
        if first == 255:
            return None
        if first == 254:
            self.shared.append(self.text())
            return self.shared[-1]
        return self.shared[first << 8 | self.byte()]


def texts(data):
    r = Reader(data)
    r.number()                                   # format version
    if (r.byte(), r.byte()) != (254, 254):
        raise ValueError("the game's text format has changed")
    r.text(), r.text(), r.text(), r.number()     # type, two names, app id
    for _ in range(r.number()):                  # how often each key occurs
        r.shared_text(), r.number(), r.shared_text(), r.number()
    for _ in range(r.number()):
        kind, _, key = r.shared_text(), r.number(), r.shared_text()
        yield kind, key, r.text()


if __name__ == "__main__":
    words = [w.lower() for w in sys.argv[1:]]
    if not words:
        sys.exit(__doc__)
    for kind, key, text in texts((game() / "Files/Locale/en.locale").read_bytes()):
        if text and not kind.startswith(("CHIRP", "GAME_CREDITS")) and all(w in f"{key} {text}".lower() for w in words):
            print(f"[{kind} {key or ''}] " + " ".join(text.split()))

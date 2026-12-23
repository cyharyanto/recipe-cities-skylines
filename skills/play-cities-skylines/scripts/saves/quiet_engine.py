"""quiet_engine.py IN.dll OUT.dll   Copies UnityEngine.dll with every call into the engine made silent.

Outside the game there is no engine, and .NET refuses even to prepare code that mentions one. In the copy such a call does
nothing, or throws where a value is due. The game's own file is only read; the copy stays in the temporary folder."""
import struct
import sys

INTERNAL_CALL, NOTHING, THROW, VOID = 0x1000, b"\x06\x2a", b"\x0a\x14\x7a", 1   # tiny method bodies: return; throw null


def quiet(dll):
    """(the copy, how many calls were silenced). Follows the layout in ECMA-335, partition II."""
    b = bytearray(dll)
    u16, u32 = lambda o: struct.unpack_from("<H", b, o)[0], lambda o: struct.unpack_from("<I", b, o)[0]
    pe = u32(0x3C)
    optional = pe + 24
    directories = optional + (112 if u16(optional) == 0x20B else 96)
    sections = [optional + u16(pe + 20) + 40 * i for i in range(u16(pe + 6))]   # +8 size, +12 address, +16 size in file, +20 place in file

    def place(address):
        s = next(s for s in sections if u32(s + 12) <= address < u32(s + 12) + max(u32(s + 8), u32(s + 16)))
        return address - u32(s + 12) + u32(s + 20)

    metadata = place(u32(place(u32(directories + 14 * 8)) + 8))
    o = metadata + 16 + u32(metadata + 12)
    streams, count = {}, u16(o + 2)
    o += 4
    for _ in range(count):
        end = b.index(0, o + 8)
        streams[b[o + 8:end].decode()] = metadata + u32(o)
        o += 8 + ((end - o - 8) // 4 + 1) * 4

    tables = streams["#~"]
    heaps, present = b[tables + 6], struct.unpack_from("<Q", b, tables + 8)[0]
    rows, o = {}, tables + 24
    for t in range(64):
        if present >> t & 1:
            rows[t] = u32(o)
            o += 4
    string, guid, blob = (4 if heaps & bit else 2 for bit in (1, 2, 4))
    index = lambda *to, tag=0: 4 if max(rows.get(t, 0) for t in to) >= 1 << (16 - tag) else 2
    before_methods = {0: 2 + string + 3 * guid, 1: index(0, 1, 26, 35, tag=2) + 2 * string,
                      2: 4 + 2 * string + index(1, 2, 27, tag=2) + index(4) + index(6), 3: index(4), 4: 2 + string + blob, 5: index(6)}
    o += sum(rows.get(t, 0) * size for t, size in before_methods.items())

    # The two bodies that all silenced calls share go into the unused end of the code section.
    code = sections[0]
    end = u32(code + 8) + 3 & ~3
    if u32(code + 16) < end + 8:
        raise ValueError("no room for the silent bodies in this version of UnityEngine.dll")
    at = u32(code + 20) + end
    b[at:at + 8] = NOTHING + b"\0\0" + THROW + b"\0"
    struct.pack_into("<I", b, code + 8, end + 8)
    silenced, size = 0, 8 + string + blob + index(8)
    for m in range(o, o + rows[6] * size, size):
        if u16(m + 4) & INTERNAL_CALL:
            signature = streams["#Blob"] + (u32 if blob == 4 else u16)(m + 8 + string)
            returns = b[signature + (1 if b[signature] < 128 else 2) + 2]   # after its length: convention, count, returned type
            struct.pack_into("<IH", b, m, u32(code + 12) + end + (0 if returns == VOID else 4), 0)
            silenced += 1
    return bytes(b), silenced


if __name__ == "__main__":
    with open(sys.argv[1], "rb") as f:
        copy, n = quiet(f.read())
    with open(sys.argv[2], "wb") as f:
        f.write(copy)
    print(f"{n} engine calls silenced", file=sys.stderr)

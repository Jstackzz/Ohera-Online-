"""mapfile.bin: where each character of the message font sits in FontTex_00.hip (romfs/font/).

Checked by decoding: 12-byte records, u16 character code (UTF-16), u16 x0, u16 y0, u16 x1, u16 y1, u16 0, the
character's cell in the 1024x1024 atlas, rows 24 px apart. The game advances by the cell width (checked in
the game: the cell of ’ is 19 px, like “ ”, with the mark in its first 6 px, and English text showed
"demo’ s"; with the cell of , it reads "demo’s"). `font.bcfna` next to it has its own widths (’ 3 px), which
the message text does not use (inferred from the gap).
"""
import struct


def read(data):
    """Return [(code, x0, y0, x1, y1, pad)]."""
    return [struct.unpack_from('<6H', data, i) for i in range(0, len(data) - 11, 12)]


def narrow(data, ch, like):
    """Give character `ch` a cell as wide as `like`'s, keeping its left edge; None when either is missing."""
    recs = read(data)
    want = next((r for r in recs if r[0] == ord(like)), None)
    for n, r in enumerate(recs):
        if r[0] == ord(ch) and want:
            out = bytearray(data)
            struct.pack_into('<H', out, n * 12 + 6, r[1] + want[3] - want[1])
            return bytes(out)
    return None

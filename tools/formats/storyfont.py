r"""Reader for the glyph table each Dragon Ball story pack carries (`Story/Text/<lang>/storytext_*.pac` ->
`font.abc`, magic ' WSA'). A cousin of the message table's 'ASW2' (glyphs.py) with a direct code table.

Layout (checked 2026-12-04 on JP and USA English story packs; little-endian):
    0x00  ' WSA'
    0x04  f32 size (JP 31.0, USA English 24.0), u32 0, u32 0, f32 size again
    0x14  u32 n: entries in the code table (the highest code + 1, roughly)
    0x18  u16 glyph index per UTF-16 code 0..n-1 (0 = the first glyph, used for codes the font lacks)
          then, with no alignment:
          u32 m: glyphs
          m x 24 bytes: f32 u0, v0, u1, v1 (sheet coordinates), s16 left, width, advance, pad
          m x 32 bytes: s32 x0, x1, y0, y1 (the glyph's box in sheet pixels), 16 zero bytes
The sheet itself is not in the pack (inferred: drawn at run time, as for the message text).

    python -I tools\formats\storyfont.py <story pack or font.abc> ["text to check"]
prints the header and, for a text, the characters the table lacks.
"""
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

MAGIC = b' WSA'


class StoryFont:
    def __init__(self, data):
        if data[:4] != MAGIC:
            raise ValueError('not a story glyph table')
        self.size, _, _, self.size2, n = struct.unpack_from('<fIIfI', data, 4)
        self.table = struct.unpack_from('<%dH' % n, data, 0x18)
        o = 0x18 + 2 * n
        m = struct.unpack_from('<I', data, o)[0]
        a, b = o + 4, o + 4 + 24 * m
        if b + 32 * m != len(data):
            raise ValueError('unexpected size: %d glyphs, %d bytes' % (m, len(data)))
        self.glyphs = []
        for i in range(m):
            u0, v0, u1, v1, left, width, adv, _ = struct.unpack_from('<4f4h', data, a + 24 * i)
            box = struct.unpack_from('<4i', data, b + 32 * i)
            self.glyphs.append({'uv': (u0, v0, u1, v1), 'left': left, 'width': width, 'advance': adv, 'box': box})

    def codes(self):
        """The characters the font draws: codes whose index is not 0, plus the one code glyph 0 belongs to
        (not known which; the space in the English packs, inferred)."""
        return {c for c, g in enumerate(self.table) if g}

    def missing(self, text):
        have = self.codes()
        return sorted({ch for ch in text if ord(ch) not in have and ch not in ' \n'})


def from_pack_or_file(data):
    if data[:4] == MAGIC:
        return StoryFont(data)
    import fpac
    return StoryFont(fpac.get_file(data, 'font.abc'))


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    f = from_pack_or_file(open(argv[0], 'rb').read())
    print('size %.1f, code table %d, glyphs %d, characters drawn %d' % (f.size, len(f.table), len(f.glyphs),
                                                                       len(f.codes())))
    if len(argv) > 1:
        print('missing:', ''.join(f.missing(argv[1])) or 'none')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

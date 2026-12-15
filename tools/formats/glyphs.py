"""ASW2 glyph table (`.abc`) of a GRTX message pack (`font.pac/text.fontpac/text.abc`).

Layout (checked on One Piece 1.1.0 jpn, the leftover BlazBlue eng and DBZ USA eng tables: parse and build
give the same bytes):

    char[4] 'ASW2'; f32 size (28.0 jpn, 32.0 eng); u32 0; u32 0; f32 size
    u32 n; n x (u16 glyph index, u16 character code)        sorted by code, index == position; the last
                                                              entry has code 0 (fallback glyph, inferred)
    u32 n; n x (f32 u0, v0, u1, v1; i16 left, width, advance, 0)   UVs in a 1024 x 1024 atlas
    n x (i16 x0, x1, y0, y1)                                  the same cell in pixels

The pack holds no picture for the atlas (its img.pac/dds.pac are empty), so the game draws the glyphs into the
atlas from a font at run time (inferred, to be confirmed on screen). That is why `add_glyphs` can give the table
characters it lacks: it puts each new cell after the last one in the atlas and takes the metrics from another
table that has the character (scaled to this table's size).
"""
import struct

ATLAS = 1024.0


class Glyph:
    def __init__(self, code, uv, left, width, advance, rect, pad=0):
        self.code = code
        self.uv = uv
        self.left = left
        self.width = width
        self.advance = advance
        self.rect = rect
        self.pad = pad


class Abc:
    def __init__(self, size, size2, glyphs, zeros=(0, 0)):
        self.size = size
        self.size2 = size2
        self.glyphs = glyphs
        self.zeros = zeros

    def codes(self):
        return {g.code for g in self.glyphs}

    def get(self, ch):
        for g in self.glyphs:
            if g.code == ord(ch):
                return g
        return None

    def build(self):
        # sorted by code; the code-0 entry (the fallback glyph) stays last
        gl = sorted((g for g in self.glyphs if g.code), key=lambda g: g.code) + [g for g in self.glyphs if not g.code]
        out = bytearray(b'ASW2')
        out += struct.pack('<f2If', self.size, self.zeros[0], self.zeros[1], self.size2)
        out += struct.pack('<I', len(gl))
        for i, g in enumerate(gl):
            out += struct.pack('<HH', i, g.code)
        out += struct.pack('<I', len(gl))
        for g in gl:
            out += struct.pack('<4f4h', *g.uv, g.left, g.width, g.advance, g.pad)
        for g in gl:
            out += struct.pack('<4h', *g.rect)
        return bytes(out)


def is_abc(data):
    return data[:4] == b'ASW2'


def parse(data):
    if not is_abc(data):
        raise ValueError('not an ASW2 glyph table')
    size, z0, z1, size2 = struct.unpack_from('<f2If', data, 4)
    n = struct.unpack_from('<I', data, 0x14)[0]
    table = [struct.unpack_from('<HH', data, 0x18 + 4 * i) for i in range(n)]
    o = 0x18 + 4 * n
    m = struct.unpack_from('<I', data, o)[0]
    o += 4
    if m != n or any(idx != i for i, (idx, _) in enumerate(table)):
        raise ValueError('unexpected glyph table layout')
    glyphs = []
    for i, (_, code) in enumerate(table):
        u0, v0, u1, v1, left, width, adv, pad = struct.unpack_from('<4f4h', data, o + 24 * i)
        rect = struct.unpack_from('<4h', data, o + 24 * n + 8 * i)
        glyphs.append(Glyph(code, (u0, v0, u1, v1), left, width, adv, rect, pad))
    return Abc(size, size2, glyphs, (z0, z1))


def add_glyphs(abc, donor, chars):
    """Add the characters `chars` (missing in `abc`) using `donor`'s metrics. Returns the characters that the
    donor lacks too (not added)."""
    have = abc.codes()
    scale = abc.size / donor.size
    # the cell height is the row height of this table; new cells go to the right of the last cell, or on a new row
    last = max(abc.glyphs, key=lambda g: (g.rect[2], g.rect[1]))
    row_h = last.rect[3] - last.rect[2]
    x, y = last.rect[1] + 2, last.rect[2]
    missing = []
    for ch in chars:
        if ord(ch) in have:
            continue
        d = donor.get(ch)
        if d is None:
            missing.append(ch)
            continue
        w = max(1, int(round(d.width * scale)))
        if x + w + 1 > ATLAS:
            x, y = 1, y + row_h + 1
        rect = (x, x + w, y, y + row_h)
        uv = (rect[0] / ATLAS, rect[2] / ATLAS, rect[1] / ATLAS, rect[3] / ATLAS)
        abc.glyphs.append(Glyph(ord(ch), uv, int(round(d.left * scale)), w, max(1, int(round(d.advance * scale))),
                                rect))
        have.add(ord(ch))
        x += w + 2
    return missing


def add_like(abc, ch, like):
    """Add character `ch` with the metrics of `like` (a character of the same shape and width already in the
    table). Used where the game draws the glyph from its own font and the table only spaces it. Returns False
    when the table has no `like`; the character is then drawn into the table like any other missing one."""
    g = abc.get(like)
    if g is None:
        return False
    abc.glyphs.append(Glyph(ord(ch), g.uv, g.left, g.width, g.advance, g.rect))
    return True

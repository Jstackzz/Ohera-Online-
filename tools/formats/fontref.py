r"""Reference reader for the game's menu font, LayoutFont.bffnt (One Piece JP, romfs/data_n3ds/layout/).

Self-contained (standard library only), so another implementation (the runtime's Rust) can be checked against
it line by line. Read docs/formats/FONT.md first. Written from the public BFFNT description (3dbrew) and
checked on the file; no code copied. Nothing of the game is stored here: the font is read from the player's
own dump.

    python -I tools\formats\fontref.py FONT "Text"                      glyph table for a string
    python -I tools\formats\fontref.py FONT "Text" --size 12.8x15.2 --cs -1 --png out.png --colour ffffff
    python -I tools\formats\fontref.py FONT --info                      header facts

The glyph table has, per character: code point, glyph index, cell (column, row) and its pixel origin in the
sheet, left / glyph width / advance from CWDH, kerning against the next character, the pen x where it is drawn
(after scaling), and `sum`: the sum of the cell's 0..255 coverage values over glyph width x cell height, a
cheap checksum of the decoded pixels. `--png` writes the string drawn in one colour on a clear ground (for
looking at; keep such pictures out of git).
"""
import argparse
import struct
import zlib


class Font:
    def __init__(self, data):
        if data[:4] != b'FFNT' or data[4:6] != b'\xff\xfe':
            raise ValueError('not a little-endian FFNT file')
        self.data = data
        self.version = struct.unpack_from('<I', data, 8)[0]
        pos = struct.unpack_from('<H', data, 6)[0]      # header size, 0x14: the first section follows
        count = struct.unpack_from('<H', data, 0x10)[0]
        self.cmap, self.cwdh, self.kern = {}, {}, {}
        for _ in range(count):
            magic = data[pos:pos + 4]
            size = struct.unpack_from('<I', data, pos + 4)[0]
            if magic == b'FINF':
                (self.font_type, self.height, self.width, self.ascent, self.line_feed, self.alt_index,
                 dl, dg, dc, self.encoding) = struct.unpack_from('<BBBBHHbBbB', data, pos + 8)
                self.default_width = (dl, dg, dc)
            elif magic == b'TGLP':
                (self.cell_w, self.cell_h, self.sheet_count, self.max_w, self.sheet_bytes, self.baseline,
                 self.sheet_format, self.cols, self.rows, self.sheet_w, self.sheet_h,
                 self.sheet_offset) = struct.unpack_from('<BBBBIHHHHHHI', data, pos + 8)
            elif magic == b'CWDH':
                first, last = struct.unpack_from('<HH', data, pos + 8)
                for g in range(first, last + 1):
                    self.cwdh[g] = struct.unpack_from('<bBb', data, pos + 0x10 + 3 * (g - first))
            elif magic == b'CMAP':
                begin, end, method = struct.unpack_from('<HHH', data, pos + 8)
                p = pos + 0x14
                if method == 0:                          # direct: one range, glyph = first + (code - begin)
                    first = struct.unpack_from('<H', data, p)[0]
                    for c in range(begin, end + 1):
                        self.cmap[c] = first + c - begin
                elif method == 1:                        # table: one u16 glyph per code, 0xFFFF = none
                    for i, c in enumerate(range(begin, end + 1)):
                        g = struct.unpack_from('<H', data, p + 2 * i)[0]
                        if g != 0xFFFF:
                            self.cmap[c] = g
                elif method == 2:                        # scan: u16 count, then (u16 code, u16 glyph) pairs
                    n = struct.unpack_from('<H', data, p)[0]
                    for i in range(n):
                        c, g = struct.unpack_from('<HH', data, p + 2 + 4 * i)
                        self.cmap[c] = g
            elif magic == b'KRNG':
                b = pos + 8
                n = struct.unpack_from('<H', data, b)[0]
                for i in range(n):
                    first, off = struct.unpack_from('<HH', data, b + 2 + 4 * i)
                    o = b + off * 2                      # offset in 16-bit units from the section's data
                    k = struct.unpack_from('<H', data, o)[0]
                    for j in range(k):
                        second, value = struct.unpack_from('<Hh', data, o + 2 + 4 * j)
                        self.kern[(first, second)] = value
            pos += size
        if self.sheet_format != 11:
            raise ValueError('sheet format %d: only A4 (11) is handled' % self.sheet_format)
        self._sheets = {}

    # --- glyph pixels -------------------------------------------------------------------------------------
    def sheet(self, n):
        """Sheet n as rows of 0..255 coverage, top row first. Storage: 8x8 tiles left to right, top to bottom;
        inside a tile the 64 pixels in Morton (Z) order; A4 = two pixels per byte, the low nibble first;
        a nibble v is coverage v * 17."""
        if n not in self._sheets:
            w, h = self.sheet_w, self.sheet_h
            base = self.sheet_offset + n * self.sheet_bytes
            px = bytearray(w * h)
            k = 0
            for ty in range(0, h, 8):
                for tx in range(0, w, 8):
                    for i in range(64):
                        x = (i & 1) | (i >> 1 & 2) | (i >> 2 & 4)
                        y = (i >> 1 & 1) | (i >> 2 & 2) | (i >> 3 & 4)
                        b = self.data[base + k // 2]
                        px[(ty + y) * w + tx + x] = ((b >> 4) if k & 1 else (b & 15)) * 17
                        k += 1
            self._sheets[n] = px
        return self._sheets[n]

    def glyph_index(self, ch):
        return self.cmap.get(ord(ch), self.alt_index)

    def cell(self, g):
        """(sheet, column, row, x, y): cells are (cell_w + 1) x (cell_h + 1) apart from the sheet's corner."""
        per = self.cols * self.rows
        s, r = divmod(g, per)
        row, col = divmod(r, self.cols)
        return s, col, row, col * (self.cell_w + 1), row * (self.cell_h + 1)

    def widths(self, g):
        """(left, glyph width, advance) in font pixels."""
        return self.cwdh.get(g, self.default_width)

    def coverage(self, g):
        """The glyph's pixels: glyph-width columns x cell-height rows of 0..255, starting at the cell's left."""
        s, _, _, x0, y0 = self.cell(g)
        sh = self.sheet(s)
        _, gw, _ = self.widths(g)
        return [sh[(y0 + y) * self.sheet_w + x0:(y0 + y) * self.sheet_w + x0 + gw] for y in range(self.cell_h)]

    # --- a line of text ------------------------------------------------------------------------------------
    def layout(self, text, size_x=None, size_y=None, char_space=0.0, kerning=True):
        """Pen positions as a text pane of the game's layouts places them: scale x = size_x / FINF width,
        scale y = size_y / FINF height (a pane's 16 x 19 is 1.0, 12.8 x 15.2 is 0.8); each character is drawn
        at pen + left * sx and moves the pen by advance * sx + char_space (+ kerning * sx when the pair is in
        KRNG; whether the game applies KRNG was not checked). Returns [(char, glyph, pen, draw x, kern)] and
        the line's width."""
        sx = (size_x or self.width) / float(self.width)
        out, pen = [], 0.0
        for i, ch in enumerate(text):
            g = self.glyph_index(ch)
            left, gw, adv = self.widths(g)
            k = self.kern.get((ord(ch), ord(text[i + 1])), 0) if kerning and i + 1 < len(text) else 0
            out.append((ch, g, pen, pen + left * sx, k))
            pen += adv * sx + char_space + k * sx
        return out, pen - (char_space if text else 0.0)

    def draw(self, text, size_x=None, size_y=None, char_space=0.0, colour=(255, 255, 255)):
        """RGBA of one line, nearest-pixel scaling, letters in one colour, alpha = coverage. Height = line feed
        scaled; the baseline is TGLP baseline (= FINF ascent) pixels below the cell's top."""
        sx = (size_x or self.width) / float(self.width)
        sy = (size_y or self.height) / float(self.height)
        places, width = self.layout(text, size_x, size_y, char_space)
        W, H = max(1, int(round(width)) + 2), max(1, int(round(self.line_feed * sy)))
        a = bytearray(W * H)
        for ch, g, pen, x, _ in places:
            cov = self.coverage(g)
            gw = len(cov[0]) if cov else 0
            for Y in range(H):
                yy = int(Y / sy)
                if yy >= self.cell_h:
                    continue
                for X in range(int(x), min(W, int(x + gw * sx) + 1)):
                    xx = int((X - x) / sx)
                    if 0 <= xx < gw:
                        a[Y * W + X] = max(a[Y * W + X], cov[yy][xx])
        rgba = bytearray()
        for v in a:
            rgba += bytes(colour) + bytes((v,))
        return W, H, bytes(rgba)


def write_png(path, w, h, rgba):
    raw = b''.join(b'\0' + rgba[y * w * 4:(y + 1) * w * 4] for y in range(h))

    def chunk(t, d):
        return struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xFFFFFFFF)
    with open(path, 'wb') as f:
        f.write(b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 6, 0, 0, 0))
                + chunk(b'IDAT', zlib.compress(raw, 9)) + chunk(b'IEND', b''))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('font')
    ap.add_argument('text', nargs='?', default='')
    ap.add_argument('--info', action='store_true')
    ap.add_argument('--size', help='pane font size WxH, e.g. 12.8x15.2 (default: the font\'s own 16x19)')
    ap.add_argument('--cs', type=float, default=0.0, help='character space, pixels')
    ap.add_argument('--png')
    ap.add_argument('--colour', default='ffffff')
    a = ap.parse_args(argv)
    f = Font(open(a.font, 'rb').read())
    if a.info or not a.text:
        print('version 0x%08x  FINF type %d height %d width %d ascent %d line feed %d alt glyph %d default '
              'widths %s encoding %d' % (f.version, f.font_type, f.height, f.width, f.ascent, f.line_feed,
                                         f.alt_index, f.default_width, f.encoding))
        print('TGLP cell %dx%d baseline %d max width %d format %d sheets %d of %dx%d (%d bytes at 0x%x), '
              '%d cols x %d rows' % (f.cell_w, f.cell_h, f.baseline, f.max_w, f.sheet_format, f.sheet_count,
                                     f.sheet_w, f.sheet_h, f.sheet_bytes, f.sheet_offset, f.cols, f.rows))
        print('CWDH %d glyphs, CMAP %d characters, KRNG %d pairs' % (len(f.cwdh), len(f.cmap), len(f.kern)))
        if not a.text:
            return 0
    sx_, sy_ = (float(v) for v in a.size.split('x')) if a.size else (None, None)
    places, width = f.layout(a.text, sx_, sy_, a.cs)
    print('char  code   glyph  cell(c,r)  at(x,y)     left  width  adv  kern  pen     drawn   sum')
    for ch, g, pen, x, k in places:
        s, c, r, X, Y = f.cell(g)
        left, gw, adv = f.widths(g)
        total = sum(sum(row) for row in f.coverage(g))
        print('%-4s  %04x  %5d  %3d,%-3d   %4d,%-4d  %4d  %5d  %3d  %4d  %6.2f  %6.2f  %d'
              % (repr(ch), ord(ch), g, c, r, X, Y, left, gw, adv, k, pen, x, total))
    print('line width %.2f' % width)
    if a.png:
        col = tuple(int(a.colour[i:i + 2], 16) for i in (0, 2, 4))
        write_png(a.png, *f.draw(a.text, sx_, sy_, a.cs, col))
        print('wrote', a.png)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

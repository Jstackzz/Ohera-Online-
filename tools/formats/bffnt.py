"""BFFNT / BCFNT (Nintendo bitmap fonts): which characters a font has, and their widths.

Read-only. Written from the public description (3dbrew "BCFNT"); no code copied.
Sections: FINF (line feed, default widths), TGLP (glyph sheets), CWDH (left, glyph width, advance per glyph
index), CMAP (character code -> glyph index; method 0 direct range, 1 table, 2 scan pairs).
"""
import struct


def _sections(data):
    pos = struct.unpack_from('<H', data, 6)[0]
    while pos + 8 <= len(data):
        magic = data[pos:pos + 4]
        size = struct.unpack_from('<I', data, pos + 4)[0]
        if magic not in (b'FINF', b'TGLP', b'CWDH', b'CMAP', b'KRNG') or size < 8:
            break
        yield pos, magic, size
        pos += size


def char_map(data):
    """Return {codepoint: glyph index}."""
    out = {}
    for pos, magic, size in _sections(data):
        if magic != b'CMAP':
            continue
        begin, end, method = struct.unpack_from('<HHH', data, pos + 8)
        p = pos + 0x14
        if method == 0:
            first = struct.unpack_from('<H', data, p)[0]
            for c in range(begin, end + 1):
                out[c] = first + c - begin
        elif method == 1:
            for i, c in enumerate(range(begin, end + 1)):
                g = struct.unpack_from('<H', data, p + 2 * i)[0]
                if g != 0xFFFF:
                    out[c] = g
        elif method == 2:
            n = struct.unpack_from('<H', data, p)[0]
            for i in range(n):
                c, g = struct.unpack_from('<HH', data, p + 2 + 4 * i)
                out[c] = g
    return out


def widths(data):
    """Return {glyph index: (left, glyph width, advance)}."""
    out = {}
    for pos, magic, size in _sections(data):
        if magic != b'CWDH':
            continue
        first, last = struct.unpack_from('<HH', data, pos + 8)
        p = pos + 0x10
        for g in range(first, last + 1):
            out[g] = struct.unpack_from('<bBb', data, p + 3 * (g - first))
    return out


def info(data):
    for pos, magic, size in _sections(data):
        if magic == b'FINF':
            font_type, height, width, ascent, line_feed, alt = struct.unpack_from('<BBBBHH', data, pos + 8)
            return {'height': height, 'width': width, 'ascent': ascent, 'line_feed': line_feed}
        if magic == b'TGLP':
            pass
    return {}


def tglp(data):
    for pos, magic, size in _sections(data):
        if magic == b'TGLP':
            cw, ch, n, maxw = struct.unpack_from('<BBBB', data, pos + 8)
            return {'cell_width': cw, 'cell_height': ch, 'max_width': maxw}
    return {}


def _sheet_info(data):
    """TGLP fields (BFFNT version 4 order, checked on One Piece's LayoutFont: the glyphs come out where the
    cell grid puts them)."""
    for pos, magic, size in _sections(data):
        if magic == b'TGLP':
            (cw, ch, n, maxw, sheet_size, base, fmt, cols, rows, sw, sh,
             off) = struct.unpack_from('<BBBBIHHHHHHI', data, pos + 8)
            return {'cell_width': cw, 'cell_height': ch, 'sheets': n, 'baseline': base, 'format': fmt,
                    'cols': cols, 'rows': rows, 'sheet_width': sw, 'sheet_height': sh, 'sheet_size': sheet_size,
                    'offset': off}
    raise ValueError('no TGLP')


def _morton(i):
    return (i & 1) | (i >> 1 & 2) | (i >> 2 & 4), (i >> 1 & 1) | (i >> 2 & 2) | (i >> 3 & 4)


class Glyphs:
    """Glyph pictures as 0-255 coverage. Sheets are 3DS textures (8x8 tiles, Morton order inside), format A4
    (11: two pixels per byte, low nibble first) or A8 (8); cells are (cell width + 1) x (cell height + 1)
    apart from the sheet's top-left corner."""

    def __init__(self, data):
        self.data = data
        self.t = _sheet_info(data)
        if self.t['format'] not in (8, 11):
            raise ValueError('glyph sheet format %d not supported' % self.t['format'])
        self.cmap = char_map(data)
        self.w = widths(data)
        self.info = info(data)
        self._sheets = {}

    def _sheet(self, n):
        if n not in self._sheets:
            t = self.t
            sw, sh, a4 = t['sheet_width'], t['sheet_height'], t['format'] == 11
            base = t['offset'] + n * t['sheet_size']
            px = bytearray(sw * sh)
            k = 0
            for ty in range(0, sh, 8):
                for tx in range(0, sw, 8):
                    for i in range(64):
                        x, y = _morton(i)
                        if a4:
                            b = self.data[base + k // 2]
                            v = ((b >> 4) if k & 1 else (b & 15)) * 17
                        else:
                            v = self.data[base + k]
                        px[(ty + y) * sw + tx + x] = v
                        k += 1
            self._sheets[n] = px
        return self._sheets[n]

    def glyph(self, ch):
        """(left, advance, width, height, coverage rows) for a character, or None."""
        g = self.cmap.get(ord(ch))
        if g is None:
            return None
        t = self.t
        per = t['cols'] * t['rows']
        sheet = self._sheet(g // per)
        r, c = divmod(g % per, t['cols'])
        x0, y0 = c * (t['cell_width'] + 1), r * (t['cell_height'] + 1)
        left, gw, adv = self.w.get(g, (0, t['cell_width'], t['cell_width']))
        sw = t['sheet_width']
        cells = [sheet[(y0 + y) * sw + x0:(y0 + y) * sw + x0 + gw] for y in range(t['cell_height'])]
        return left, adv, gw, t['cell_height'], cells

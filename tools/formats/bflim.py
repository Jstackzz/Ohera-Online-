"""BFLIM: Nintendo layout picture (3DS, 'FLIM' footer) to RGBA and back.

Layout (checked on One Piece's layout pictures: every one decodes to a sensible picture): the pixel data comes
first; the last 0x28 bytes are the 'FLIM' header (0x14 bytes, byte order mark, header size, version, file size,
section count) and the 'imag' section (u32 size 0x10, u16 width, u16 height, u16 alignment, u8 format, u8
swizzle, u32 data size). Pixels are stored like other 3DS textures: 8x8 tiles row by row, each tile in Morton
(Z) order (ETC1/ETC1A4: 4x4 blocks, see etc1.py), width and height padded to a power of two (at least 8).
Swizzle byte (checked by decoding and looking): the stored picture is always height x width (padded);
8 = transposed (pixel (x, y) of the picture is stored at (y, x)); 4 = turned a quarter (pixel (x, y) is stored at
(stored width - 1 - y, x)). One Piece uses 8 for all ETC1/ETC1A4 pictures and 4 for the rest.
Written from the 3dbrew texture description and the files; no code copied.
"""
import struct

import etc1

FORMATS = {0: 'L8', 1: 'A8', 2: 'LA4', 3: 'LA8', 4: 'HILO8', 5: 'RGB565', 6: 'RGB8', 7: 'RGBA5551', 8: 'RGBA4',
           9: 'RGBA8', 10: 'ETC1', 11: 'ETC1A4', 12: 'L4', 13: 'A4'}
BPP = {0: 8, 1: 8, 2: 8, 3: 16, 4: 16, 5: 16, 6: 24, 7: 16, 8: 16, 9: 32, 12: 4, 13: 4}


def info(data):
    if data[-0x28:-0x24] != b'FLIM':
        raise ValueError('not a BFLIM')
    imag = len(data) - 0x14
    if data[imag:imag + 4] != b'imag':
        raise ValueError('no imag section')
    w, h, align, fmt, swz = struct.unpack_from('<3HBB', data, imag + 8)
    return {'width': w, 'height': h, 'format': fmt, 'format_name': FORMATS.get(fmt, '?'), 'swizzle': swz,
            'data_size': struct.unpack_from('<I', data, imag + 16)[0]}


def _p2(v):
    n = 8
    while n < v:
        n *= 2
    return n


def _morton(i):
    x = (i & 1) | (i >> 1 & 2) | (i >> 2 & 4)
    y = (i >> 1 & 1) | (i >> 2 & 2) | (i >> 3 & 4)
    return x, y


def _pixel(fmt, d, o, nib):
    if fmt == 9:
        a, b, g, r = d[o:o + 4]
        return r, g, b, a
    if fmt == 6:
        b, g, r = d[o:o + 3]
        return r, g, b, 255
    if fmt in (5, 7, 8):
        v = d[o] | d[o + 1] << 8
        if fmt == 5:
            return (v >> 11 & 31) * 255 // 31, (v >> 5 & 63) * 255 // 63, (v & 31) * 255 // 31, 255
        if fmt == 7:
            return (v >> 11 & 31) * 255 // 31, (v >> 6 & 31) * 255 // 31, (v >> 1 & 31) * 255 // 31, (v & 1) * 255
        return (v >> 12 & 15) * 17, (v >> 8 & 15) * 17, (v >> 4 & 15) * 17, (v & 15) * 17
    if fmt == 3:
        a, l = d[o], d[o + 1]
        return l, l, l, a
    if fmt == 4:
        return d[o + 1], d[o], 0, 255
    if fmt == 0:
        return d[o], d[o], d[o], 255
    if fmt == 1:
        return 255, 255, 255, d[o]
    if fmt == 2:
        v = d[o]
        return (v >> 4) * 17, (v >> 4) * 17, (v >> 4) * 17, (v & 15) * 17
    if fmt in (12, 13):
        v = (d[o] >> 4 if nib else d[o] & 15) * 17
        return (v, v, v, 255) if fmt == 12 else (255, 255, 255, v)
    raise ValueError('format %d' % fmt)


def decode(data):
    """Return (width, height, rgba bytes), top row first."""
    inf = info(data)
    w, h, fmt = inf['width'], inf['height'], inf['format']
    swz = inf['swizzle']
    if swz not in (4, 8):
        raise ValueError('swizzle %d not known' % swz)
    pw, ph = _p2(h), _p2(w)
    if fmt in (10, 11):
        full = etc1.decode(data, pw, ph, fmt == 11)
    else:
        bpp = BPP[fmt]
        full = bytearray(pw * ph * 4)
        n = 0
        for ty in range(0, ph, 8):
            for tx in range(0, pw, 8):
                for i in range(64):
                    x, y = _morton(i)
                    bit = n * bpp
                    px = _pixel(fmt, data, bit // 8, bit % 8 != 0)
                    o = ((ty + y) * pw + tx + x) * 4
                    full[o:o + 4] = bytes(px)
                    n += 1
    out = bytearray(w * h * 4)
    for y in range(h):
        sx = y if swz == 8 else pw - 1 - y
        out[y * w * 4:(y + 1) * w * 4] = b''.join(full[(x * pw + sx) * 4:(x * pw + sx) * 4 + 4] for x in range(w))
    return w, h, bytes(out)


def encode(template, rgba):
    """Make a BFLIM like `template` (same size, format and header) holding RGBA pixels (top row first)."""
    inf = info(template)
    w, h, fmt, swz = inf['width'], inf['height'], inf['format'], inf['swizzle']
    if fmt not in (0, 1, 3, 5, 7, 10, 11):
        raise ValueError('encoding %s not supported' % inf['format_name'])
    if len(rgba) != w * h * 4:
        raise ValueError('expected %dx%d pixels' % (w, h))
    pw, ph = _p2(h), _p2(w)
    full = bytearray(pw * ph * 4)
    for y in range(h):
        sx = y if swz == 8 else pw - 1 - y
        for x in range(w):
            o = (x * pw + sx) * 4
            full[o:o + 4] = rgba[(y * w + x) * 4:(y * w + x) * 4 + 4]
    if fmt in (0, 1, 3, 5, 7):  # L8 / A8 (one byte a pixel), LA8 / RGB565 / RGBA5551 (two): 8x8 Morton tiles, as decode reads them
        pix = bytearray()
        for ty in range(0, ph, 8):
            for tx in range(0, pw, 8):
                for i in range(64):
                    x, y = _morton(i)
                    o = ((ty + y) * pw + tx + x) * 4
                    r, g, b, a = full[o:o + 4]
                    if fmt == 0:
                        pix.append((r * 77 + g * 150 + b * 29) >> 8)
                    elif fmt == 1:
                        pix.append(a)
                    elif fmt == 3:
                        pix += bytes((a, (r * 77 + g * 150 + b * 29) >> 8))
                    elif fmt == 5:
                        v = (r * 31 + 127) // 255 << 11 | (g * 63 + 127) // 255 << 5 | (b * 31 + 127) // 255
                        pix += bytes((v & 255, v >> 8))
                    else:
                        v = ((r * 31 + 127) // 255 << 11 | (g * 31 + 127) // 255 << 6 | (b * 31 + 127) // 255 << 1
                             | (1 if a >= 128 else 0))
                        pix += bytes((v & 255, v >> 8))
        pix = bytes(pix)
    else:
        pix = etc1.encode(bytes(full), pw, ph, fmt == 11)
    if len(pix) != inf['data_size']:
        raise ValueError('pixel data %d bytes, the original has %d' % (len(pix), inf['data_size']))
    return pix + bytes(template[-0x28:])

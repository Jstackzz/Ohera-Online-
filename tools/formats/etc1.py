"""ETC1 / ETC1A4 as stored by the 3DS GPU: decode to RGBA and encode from RGBA.

Written from the Khronos ETC1 specification and the 3DS texture layout on 3dbrew; no code copied.
3DS layout: 8x8 tiles row by row; each tile holds four 4x4 blocks in the order top-left, top-right,
bottom-left, bottom-right; each block is (ETC1A4 only) a little-endian u64 of 4-bit alphas, then a
little-endian u64 ETC1 block. Pixels inside a block are numbered by column (index = x * 4 + y).
The encoder is simple (tries both modes, flips and all tables per half, exhaustive per pixel): fine for
menu pictures.
"""
import functools

TABLES = [(2, 8), (5, 17), (9, 29), (13, 42), (18, 60), (24, 80), (33, 106), (47, 183)]


def _clamp(v):
    return 0 if v < 0 else 255 if v > 255 else v


def _ext4(v):
    return v << 4 | v


def _ext5(v):
    return v << 3 | v >> 2


def _signed3(v):
    return v - 8 if v & 4 else v


@functools.lru_cache(maxsize=1 << 16)
def decode_block(word):
    """Return 16 (r, g, b) tuples indexed by x * 4 + y."""
    diff = word >> 33 & 1
    flip = word >> 32 & 1
    cw = (word >> 37 & 7, word >> 34 & 7)
    if diff:
        r1, g1, b1 = word >> 59 & 31, word >> 51 & 31, word >> 43 & 31
        r2 = (r1 + _signed3(word >> 56 & 7)) & 31
        g2 = (g1 + _signed3(word >> 48 & 7)) & 31
        b2 = (b1 + _signed3(word >> 40 & 7)) & 31
        base = ((_ext5(r1), _ext5(g1), _ext5(b1)), (_ext5(r2), _ext5(g2), _ext5(b2)))
    else:
        base = ((_ext4(word >> 60 & 15), _ext4(word >> 52 & 15), _ext4(word >> 44 & 15)),
                (_ext4(word >> 56 & 15), _ext4(word >> 48 & 15), _ext4(word >> 40 & 15)))
    out = []
    for x in range(4):
        for y in range(4):
            i = x * 4 + y
            half = (y >= 2) if flip else (x >= 2)
            msb = word >> (16 + i) & 1
            lsb = word >> i & 1
            small, big = TABLES[cw[half]]
            mod = (small, big, -small, -big)[msb << 1 | lsb]
            r, g, b = base[half]
            out.append((_clamp(r + mod), _clamp(g + mod), _clamp(b + mod)))
    return out


def _block_positions(w, h):
    for ty in range(0, h, 8):
        for tx in range(0, w, 8):
            for by, bx in ((0, 0), (0, 4), (4, 0), (4, 4)):
                yield tx + bx, ty + by


def decode(data, w, h, alpha):
    rgba = bytearray(w * h * 4)
    pos = 0
    for bx, by in _block_positions(w, h):
        a = None
        if alpha:
            a = int.from_bytes(data[pos:pos + 8], 'little')
            pos += 8
        word = int.from_bytes(data[pos:pos + 8], 'little')
        pos += 8
        px = decode_block(word)
        for x in range(4):
            for y in range(4):
                i = x * 4 + y
                X, Y = bx + x, by + y
                if X >= w or Y >= h:
                    continue
                o = (Y * w + X) * 4
                r, g, b = px[i]
                rgba[o:o + 4] = bytes((r, g, b, _ext4(a >> (4 * i) & 15) if alpha else 255))
    return bytes(rgba)


@functools.lru_cache(maxsize=1 << 16)
def _colours(base, table):
    """the four colours a half block of this base and table can have"""
    small, big = TABLES[table]
    return tuple(tuple(_clamp(v + m) for v in base) for m in (small, big, -small, -big))


def _encode_half(pixels, base, table, most):
    """(the error, the choice for each pixel), or None once the error is `most` or more"""
    (r0, g0, b0), (r1, g1, b1), (r2, g2, b2), (r3, g3, b3) = _colours(base, table)
    err = 0
    idx = []
    for r, g, b in pixels:
        e, k = (r0 - r) * (r0 - r) + (g0 - g) * (g0 - g) + (b0 - b) * (b0 - b), 0
        f = (r1 - r) * (r1 - r) + (g1 - g) * (g1 - g) + (b1 - b) * (b1 - b)
        if f < e:
            e, k = f, 1
        f = (r2 - r) * (r2 - r) + (g2 - g) * (g2 - g) + (b2 - b) * (b2 - b)
        if f < e:
            e, k = f, 2
        f = (r3 - r) * (r3 - r) + (g3 - g) * (g3 - g) + (b3 - b) * (b3 - b)
        if f < e:
            e, k = f, 3
        err += e
        if err >= most:
            return None
        idx.append(k)
    return err, idx


@functools.lru_cache(maxsize=1 << 16)
def encode_block(px):
    """px: 16 (r, g, b) indexed by x * 4 + y, a tuple. Returns the u64 block. The same blocks come again and again (one
    colour, an edge of a letter), so the last ones are kept."""
    best = None
    for flip in (0, 1):
        halves = ([], [])
        pos = ([], [])
        for x in range(4):
            for y in range(4):
                i = x * 4 + y
                h = (y >= 2) if flip else (x >= 2)
                halves[h].append(px[i])
                pos[h].append(i)
        avgs = [tuple(sum(c[k] for c in hv) / 8.0 for k in range(3)) for hv in halves]
        for diff in (1, 0):
            if diff:
                q = [tuple(int(round(v * 31 / 255.0)) for v in a) for a in avgs]
                d = [q[1][k] - q[0][k] for k in range(3)]
                if any(v < -4 or v > 3 for v in d):
                    continue
                bases = [tuple(_ext5(v) for v in qq) for qq in q]
            else:
                q = [tuple(int(round(v * 15 / 255.0)) for v in a) for a in avgs]
                bases = [tuple(_ext4(v) for v in qq) for qq in q]
            total = 0
            choice = []
            for h in (0, 1):
                hb = None
                for t in range(8):
                    found = _encode_half(halves[h], bases[h], t, hb[0] if hb else 1 << 30)
                    if found:
                        hb = (found[0], t, found[1])
                total += hb[0]
                choice.append(hb)
            if best is None or total < best[0]:
                best = (total, flip, diff, q, choice, pos)
    _, flip, diff, q, choice, pos = best
    word = 0
    if diff:
        word |= q[0][0] << 59 | q[0][1] << 51 | q[0][2] << 43
        word |= ((q[1][0] - q[0][0]) & 7) << 56 | ((q[1][1] - q[0][1]) & 7) << 48 | ((q[1][2] - q[0][2]) & 7) << 40
    else:
        word |= q[0][0] << 60 | q[1][0] << 56 | q[0][1] << 52 | q[1][1] << 48 | q[0][2] << 44 | q[1][2] << 40
    word |= choice[0][1] << 37 | choice[1][1] << 34 | diff << 33 | flip << 32
    for h in (0, 1):
        for i, k in zip(pos[h], choice[h][2]):
            # mods order (small, big, -small, -big) -> (msb, lsb) = (0,0), (0,1), (1,0), (1,1)
            word |= (k >> 1) << (16 + i) | (k & 1) << i
    return word


def encode(rgba, w, h, alpha):
    out = bytearray()
    for bx, by in _block_positions(w, h):
        px = []
        a = 0
        for x in range(4):
            for y in range(4):
                X, Y = min(bx + x, w - 1), min(by + y, h - 1)
                o = (Y * w + X) * 4
                px.append((rgba[o], rgba[o + 1], rgba[o + 2]))
                a |= (rgba[o + 3] * 15 + 127) // 255 << (4 * (x * 4 + y))
        if alpha:
            out += a.to_bytes(8, 'little')
        out += encode_block(tuple(px)).to_bytes(8, 'little')
    return bytes(out)

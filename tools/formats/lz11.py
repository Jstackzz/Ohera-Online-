"""Nintendo LZ11 (the `*_LZ.bin` files: LZ11 around a SARC).

Header: byte 0x11, 24-bit little-endian size (if 0, a 32-bit size follows). Then groups of one flag byte (MSB
first) and eight blocks: a literal byte, or a back reference of 2, 3 or 4 bytes. Standard format, written here
from the public description (GBATEK); no code copied.
The compressor is a greedy one: the game takes any valid stream, so it does not try to match Nintendo's bytes.
"""
import struct


def decompress(data):
    if data[0] != 0x11:
        raise ValueError('not LZ11')
    size = data[1] | data[2] << 8 | data[3] << 16
    pos = 4
    if size == 0:
        size = struct.unpack_from('<I', data, 4)[0]
        pos = 8
    out = bytearray()
    while len(out) < size:
        flags = data[pos]
        pos += 1
        for bit in range(7, -1, -1):
            if len(out) >= size:
                break
            if not flags >> bit & 1:
                out.append(data[pos])
                pos += 1
                continue
            b0 = data[pos]
            ind = b0 >> 4
            if ind == 0:
                b1, b2 = data[pos + 1], data[pos + 2]
                length = ((b0 & 0xF) << 4 | b1 >> 4) + 0x11
                disp = ((b1 & 0xF) << 8 | b2) + 1
                pos += 3
            elif ind == 1:
                b1, b2, b3 = data[pos + 1], data[pos + 2], data[pos + 3]
                length = ((b0 & 0xF) << 12 | b1 << 4 | b2 >> 4) + 0x111
                disp = ((b2 & 0xF) << 8 | b3) + 1
                pos += 4
            else:
                b1 = data[pos + 1]
                length = ind + 1
                disp = ((b0 & 0xF) << 8 | b1) + 1
                pos += 2
            start = len(out) - disp
            if start < 0:
                raise ValueError('LZ11 reference before start')
            for i in range(length):
                out.append(out[start + i])
    return bytes(out[:size])


def compress(data):
    n = len(data)
    out = bytearray()
    if n < 0x1000000:
        out += bytes([0x11, n & 0xFF, n >> 8 & 0xFF, n >> 16 & 0xFF])
    else:
        out += b'\x11\0\0\0' + struct.pack('<I', n)
    table = {}
    pos = 0
    maxlen = 0x10110
    while pos < n:
        flag_pos = len(out)
        out.append(0)
        flags = 0
        for bit in range(7, -1, -1):
            if pos >= n:
                break
            best_len, best_disp = 0, 0
            if pos + 3 <= n:
                key = data[pos:pos + 3]
                cands = table.get(key)
                if cands:
                    limit = min(maxlen, n - pos)
                    for cand in reversed(cands[-24:]):
                        disp = pos - cand
                        if disp > 0x1000:
                            continue
                        l = 3
                        while l < limit and data[cand + l] == data[pos + l]:
                            l += 1
                        if l > best_len:
                            best_len, best_disp = l, disp
                            if l == limit:
                                break
            if best_len >= 3:
                flags |= 1 << bit
                d = best_disp - 1
                if best_len <= 0x10:
                    out += bytes([(best_len - 1) << 4 | d >> 8, d & 0xFF])
                elif best_len <= 0x110:
                    l = best_len - 0x11
                    out += bytes([l >> 4, (l & 0xF) << 4 | d >> 8, d & 0xFF])
                else:
                    l = best_len - 0x111
                    out += bytes([0x10 | l >> 12, l >> 4 & 0xFF, (l & 0xF) << 4 | d >> 8, d & 0xFF])
                step = best_len
            else:
                out.append(data[pos])
                step = 1
            for p in range(pos, min(pos + step, n - 2)):
                table.setdefault(data[p:p + 3], []).append(p)
            pos += step
        out[flag_pos] = flags
    while len(out) % 4:
        out.append(0)
    return bytes(out)


if __name__ == '__main__':
    import sys
    if len(sys.argv) != 4 or sys.argv[1] not in ('d', 'c'):
        sys.exit('usage: lz11.py d|c <in> <out>')
    src = open(sys.argv[2], 'rb').read()
    open(sys.argv[3], 'wb').write(decompress(src) if sys.argv[1] == 'd' else compress(src))

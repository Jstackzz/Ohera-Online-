"""ZCMP: Arc System Works' compressed wrapper (fighter scripts `char_*_scr.pac`).

Layout (checked on all 935 ZCMP files of op-jp, dbz-jp, dbz-usa):
    0x00  'ZCMP'
    0x04  u32 decompressed size
    0x08  u32 compressed size (bytes after the 16-byte header)
    0x0C  u32 0
    0x10  zlib stream (zlib.compress level 9 reproduces every file byte for byte)
The payload is always an FPAC.
"""
import struct
import zlib

MAGIC = b'ZCMP'


def is_zcmp(data):
    return data[:4] == MAGIC


def decompress(data):
    if data[:4] != MAGIC:
        raise ValueError('not ZCMP')
    usize, csize, zero = struct.unpack_from('<3I', data, 4)
    out = zlib.decompress(data[16:16 + csize])
    if len(out) != usize:
        raise ValueError('ZCMP size mismatch: %d != %d' % (len(out), usize))
    return out


def compress(data, level=9):
    c = zlib.compress(data, level)
    return MAGIC + struct.pack('<3I', len(data), len(c), 0) + c


if __name__ == '__main__':
    import sys
    if len(sys.argv) != 4 or sys.argv[1] not in ('d', 'c'):
        sys.exit('usage: zcmp.py d|c <in> <out>')
    src = open(sys.argv[2], 'rb').read()
    open(sys.argv[3], 'wb').write(decompress(src) if sys.argv[1] == 'd' else compress(src))

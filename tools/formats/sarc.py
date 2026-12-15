"""SARC: Nintendo's archive (`layout/*.arc`, and inside every `*_LZ.bin` after LZ11).

Standard little-endian SARC, written from the public description (3dbrew); no code copied.
    'SARC' u16 header length 0x14, u16 BOM 0xFEFF, u32 file length, u32 data offset, u16 version 0x0100, u16 0
    'SFAT' u16 0x0C, u16 node count, u32 hash key (0x65)
           nodes: u32 name hash, u32 attributes (0x01000000 | name offset / 4, or 0 for no name),
                  u32 data start, u32 data end (both from the data offset)
    'SFNT' u16 8, u16 0, names NUL-terminated, each padded to 4
    data   files; nodes are sorted by name hash.
`build` gives the parsed bytes back when no file changed size; after a change, a file is placed with the
alignment its old position had (4 to 0x80), which keeps pictures (BCLIM) on the alignment the GPU needs.
"""
import struct

MAGIC = b'SARC'


def name_hash(name, key=0x65):
    h = 0
    for c in name.encode('ascii') if isinstance(name, str) else name:
        if c >= 0x80:
            c -= 0x100
        h = (h * key + c) & 0xFFFFFFFF
    return h


def _align(x, a):
    return (x + a - 1) // a * a


class SarcFile:
    __slots__ = ('name', 'hash', 'attr', 'data', 'orig_start', 'orig_size')

    def __init__(self, name, data, hash=None, attr=None, orig_start=None, orig_size=None):
        self.name = name
        self.data = data
        self.hash = hash
        self.attr = attr
        self.orig_start = orig_start
        self.orig_size = orig_size


class Sarc:
    def __init__(self):
        self.files = []
        self.key = 0x65
        self.version = 0x0100
        self.names_blob = None  # the original SFNT block, reused when names did not change
        self.orig_data_offset = None
        self.orig_length = None

    def find(self, name):
        for f in self.files:
            if f.name == name:
                return f
        raise KeyError(name)

    def build(self):
        names = bytearray()
        name_off = {}
        for f in self.files:
            name_off[f.name] = len(names)
            names += f.name.encode('ascii') + b'\0'
            while len(names) % 4:
                names += b'\0'
        if self.names_blob is not None and self._names_match():
            names = bytearray(self.names_blob)
        sfat = bytearray(b'SFAT' + struct.pack('<HHI', 0x0C, len(self.files), self.key))
        hdr_len = 0x14 + len(sfat) + 16 * len(self.files) + 8 + len(names)
        data_off = self.orig_data_offset if self.orig_data_offset is not None else _align(hdr_len, 0x80)
        same = self.orig_data_offset is not None and data_off >= hdr_len
        if not same:
            data_off = _align(hdr_len, 0x80)
        body = bytearray()
        nodes = bytearray()
        for f in self.files:
            if same and f.orig_start is not None and f.orig_start >= len(body):
                start = f.orig_start
            else:
                same = False
                a = 0x80 if f.name.endswith('.bflim') else 4   # a file added to the archive
                if f.orig_start is not None:
                    o = data_off + f.orig_start
                    a = max(4, min(0x80, o & -o if o else 0x80))
                start = _align(data_off + len(body), a) - data_off
            body += b'\0' * (start - len(body))
            body += f.data
            if f.orig_size != len(f.data):
                same = False
            h = f.hash if f.hash is not None else name_hash(f.name, self.key)
            attr = f.attr if f.attr is not None else 0x01000000 | name_off[f.name] // 4
            nodes += struct.pack('<4I', h, attr, start, start + len(f.data))
        length = data_off + len(body)
        if same and self.orig_length is not None and self.orig_length >= length:
            length = self.orig_length
        out = bytearray(MAGIC + struct.pack('<HHIIHH', 0x14, 0xFEFF, length, data_off, self.version, 0))
        out += sfat + nodes + b'SFNT' + struct.pack('<HH', 8, 0) + names
        out += b'\0' * (data_off - len(out))
        out += body
        out += b'\0' * (length - len(out))
        return bytes(out)

    def _names_match(self):
        blob = self.names_blob
        for f in self.files:
            if f.attr is None:
                return False
            off = (f.attr & 0xFFFFFF) * 4
            end = blob.find(b'\0', off)
            if blob[off:end].decode('ascii') != f.name:
                return False
        return True


def is_sarc(data):
    return data[:4] == MAGIC


def parse(data):
    if data[:4] != MAGIC:
        raise ValueError('not SARC')
    hl, bom, length, data_off, version, _ = struct.unpack_from('<HHIIHH', data, 4)
    if bom != 0xFEFF:
        raise ValueError('big-endian SARC not supported')
    assert data[0x14:0x18] == b'SFAT'
    _, count, key = struct.unpack_from('<HHI', data, 0x18)
    nodes_at = 0x20
    sfnt = nodes_at + 16 * count
    assert data[sfnt:sfnt + 4] == b'SFNT'
    names_at = sfnt + 8
    s = Sarc()
    s.key = key
    s.version = version
    s.names_blob = bytes(data[names_at:data_off])
    s.orig_data_offset = data_off
    s.orig_length = len(data)
    for i in range(count):
        h, attr, start, end = struct.unpack_from('<4I', data, nodes_at + 16 * i)
        if attr >> 24:
            no = names_at + (attr & 0xFFFFFF) * 4
            name = data[no:data.index(b'\0', no)].decode('ascii')
        else:
            name = '0x%08x' % h
        s.files.append(SarcFile(name, bytes(data[data_off + start:data_off + end]), h, attr, start, end - start))
    return s


def main(argv):
    import os
    import sys
    import lz11
    if len(argv) < 2 or argv[0] not in ('list', 'unpack'):
        sys.exit('usage: sarc.py list <arc|_LZ.bin> | unpack <arc|_LZ.bin> <dir>')
    data = open(argv[1], 'rb').read()
    if data[0] == 0x11:
        data = lz11.decompress(data)
    s = parse(data)
    for f in s.files:
        if argv[0] == 'list':
            print('%8d %s' % (len(f.data), f.name))
        else:
            p = os.path.join(argv[2], f.name)
            os.makedirs(os.path.dirname(p) or '.', exist_ok=True)
            open(p, 'wb').write(f.data)


if __name__ == '__main__':
    import sys
    main(sys.argv[1:])

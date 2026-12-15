"""FPAC: Arc System Works' archive (`.pac`), as used by the 3DS BlazBlue-engine games.

Layout (checked on every .pac of op-jp, dbz-jp and dbz-usa, nested ones included):
    0x00  'FPAC'
    0x04  u32 data start (= 0x20 + count * entry size)
    0x08  u32 total size (normally the archive length; see "data" below)
    0x0C  u32 file count
    0x10  u32 flags: bit 1 = no names (name length 0) and files packed without padding, bit 4 = data aligned to 64 bytes instead of 16,
          bit 0 and bit 31 usually set. Values seen: 0x80000001, 0x80000011, 0x80000003, 0x80000000,
          0x00000001, 0x00000011.
    0x14  u32 name length (0, 12, 16, 20 or 32)
    0x18  u32 0, u32 0
    0x20  entries, each `name length + 16` bytes rounded up to 16:
          name (NUL padded), u32 index, u32 offset (from data start), u32 size, u32 name hash
          name hash: h = 0; for each byte c of the name: h = h * 0x89 + c (mod 2^32), case kept.
    data  zero padding between files. Files sit at absolute offsets aligned to 16, or with flag bit 4 to
          16, 32 or 64 depending on the file (pictures 64, sounds 16, the rule is the packer's and not fully
          known). The total size field can be larger than the bytes the parent archive keeps (empty nested
          archives say 0x40 but are stored as 0x20 bytes).
The BlazBlue PC tools describe the same archive; this code was written from the files, not copied.
"""
import struct

MAGIC = b'FPAC'


def name_hash(name):
    if isinstance(name, str):
        name = name.encode('ascii')
    h = 0
    for c in name:
        h = (h * 0x89 + c) & 0xFFFFFFFF
    return h


def _align(x, a):
    return (x + a - 1) // a * a


class Entry:
    __slots__ = ('name', 'index', 'hash', 'data', 'orig_offset', 'orig_size')

    def __init__(self, name, data, index=None, hash=None, orig_offset=None, orig_size=None):
        self.name = name
        self.data = data
        self.index = index
        self.hash = name_hash(name) if hash is None else hash
        self.orig_offset = orig_offset  # where the file sat in the parsed archive (from data start)
        self.orig_size = orig_size


class Fpac:
    """An FPAC in memory. Built from `parse`, `build` gives the same bytes back as long as no file changed
    size; after the first file that changed size, files are placed with the alignment their old position had
    (at most 64, at least the archive's default), because the original packer's rule differs per file."""

    def __init__(self, entries=None, flags=0x80000001, name_len=32):
        self.entries = entries or []
        self.flags = flags
        self.name_len = name_len
        self.orig_count = None
        self.orig_total = None   # the header's total size field as read
        self.orig_length = None  # the real length of the parsed bytes (can be shorter than the field)

    @property
    def alignment(self):
        if self.flags & 0x2:
            return 1
        return 64 if self.flags & 0x10 else 16

    def entry_size(self):
        return _align(self.name_len + 16, 16)

    def find(self, name):
        for e in self.entries:
            if e.name == name:
                return e
        raise KeyError(name)

    def names(self):
        return [e.name for e in self.entries]

    def build(self):
        es = self.entry_size()
        ds = 0x20 + len(self.entries) * es
        default = self.alignment
        same = self.orig_count == len(self.entries)
        table = bytearray()
        body = bytearray()
        for i, e in enumerate(self.entries):
            if same and e.orig_offset is not None and e.orig_offset >= len(body):
                pos = e.orig_offset
            else:
                same = False
                align = default
                if e.orig_offset is not None and default > 1:
                    a = ds + e.orig_offset
                    align = max(default, min(64, a & -a if a else 64))
                pos = _align(ds + len(body), align) - ds
            body += b'\0' * (pos - len(body))
            nm = e.name.encode('ascii') if self.name_len else b''
            if self.name_len and len(nm) >= self.name_len:
                raise ValueError('name too long for this FPAC: %s' % e.name)
            idx = i if e.index is None else e.index
            table += nm.ljust(self.name_len, b'\0')
            table += struct.pack('<4I', idx, pos, len(e.data), e.hash)
            table += b'\0' * (es - self.name_len - 16)
            body += e.data
            if e.orig_size != len(e.data):
                same = False
        if same and self.orig_length is not None and self.orig_length >= ds + len(body):
            body += b'\0' * (self.orig_length - ds - len(body))
            total = self.orig_total
        else:
            end = _align(ds + len(body), default)
            body += b'\0' * (end - ds - len(body))
            total = ds + len(body)
        header = MAGIC + struct.pack('<7I', ds, total, len(self.entries), self.flags, self.name_len, 0, 0)
        return bytes(header + table + body)


def is_fpac(data):
    return data[:4] == MAGIC


def parse(data):
    if data[:4] != MAGIC:
        raise ValueError('not FPAC')
    ds, total, count, flags, name_len, r1, r2 = struct.unpack_from('<7I', data, 4)
    es = _align(name_len + 16, 16)
    if ds != 0x20 + count * es:
        raise ValueError('FPAC: unexpected data start')
    entries = []
    for i in range(count):
        o = 0x20 + i * es
        name = data[o:o + name_len].split(b'\0')[0].decode('ascii') if name_len else '%04d' % i
        idx, off, size, h = struct.unpack_from('<4I', data, o + name_len)
        entries.append(Entry(name, bytes(data[ds + off:ds + off + size]), idx, h, off, size))
    f = Fpac(entries, flags, name_len)
    f.orig_count = count
    f.orig_total = total
    f.orig_length = len(data)
    return f


def get_file(container, path):
    """Read a file inside nested FPACs ('outer.pac/inner.bin'); ZCMP layers are opened on the way."""
    from zcmp import is_zcmp, decompress
    if is_zcmp(container):
        container = decompress(container)
    head, _, rest = path.partition('/')
    data = parse(container).find(head).data
    return get_file(data, rest) if rest else data


def replace_file(container, path, data):
    """Return `container` with the file at `path` replaced; ZCMP layers are re-made on the way."""
    from zcmp import is_zcmp, decompress, compress
    if is_zcmp(container):
        return compress(replace_file(decompress(container), path, data))
    f = parse(container)
    head, _, rest = path.partition('/')
    e = f.find(head)
    e.data = replace_file(e.data, rest, data) if rest else data
    return f.build()


def main(argv):
    import os
    import sys
    if len(argv) < 2 or argv[0] not in ('list', 'unpack', 'repack'):
        sys.exit('usage: fpac.py list <pac> | unpack <pac> <dir> | repack <dir> <pac>\n'
                 '  unpack writes the files plus _fpac.txt (flags, order, hashes) that repack reads')
    if argv[0] == 'list':
        f = parse(open(argv[1], 'rb').read())
        print('flags 0x%08x  name length %d  %d files' % (f.flags, f.name_len, len(f.entries)))
        for e in f.entries:
            print('%5d %10d %08x %s' % (e.index, len(e.data), e.hash, e.name))
    elif argv[0] == 'unpack':
        f = parse(open(argv[1], 'rb').read())
        os.makedirs(argv[2], exist_ok=True)
        with open(os.path.join(argv[2], '_fpac.txt'), 'w') as meta:
            meta.write('flags 0x%08x\nname_len %d\ncount %d\ntotal %d\nlength %d\n'
                       % (f.flags, f.name_len, f.orig_count, f.orig_total, f.orig_length))
            for e in f.entries:
                meta.write('file %d %08x %d %d %s\n' % (e.index, e.hash, e.orig_offset, e.orig_size, e.name))
                open(os.path.join(argv[2], e.name), 'wb').write(e.data)
    else:
        f = Fpac()
        for line in open(os.path.join(argv[1], '_fpac.txt')):
            k, _, v = line.rstrip('\n').partition(' ')
            if k == 'flags':
                f.flags = int(v, 16)
            elif k == 'name_len':
                f.name_len = int(v)
            elif k == 'count':
                f.orig_count = int(v)
            elif k == 'total':
                f.orig_total = int(v)
            elif k == 'length':
                f.orig_length = int(v)
            elif k == 'file':
                idx, h, off, size, name = v.split(' ', 4)
                data = open(os.path.join(argv[1], name), 'rb').read()
                f.entries.append(Entry(name, data, int(idx), int(h, 16), int(off), int(size)))
        open(argv[2], 'wb').write(f.build())


if __name__ == '__main__':
    import sys
    main(sys.argv[1:])

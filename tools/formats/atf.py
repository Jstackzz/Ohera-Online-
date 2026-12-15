"""ATF: the story text table (`Story/Text/jpn/storytext_*.pac` -> `string.atf`, next to `font.abc`).

Layout (checked on all 197 story text packs of op-jp, dbz-jp and dbz-usa):
    0x00  'ATF\\0', u32 row count, u32 0, u32 0
    0x10  four sections, each (u32 offset, u32 count, u32 byte size, u32 0):
          0 rows:    count x 12 u32 = (label ref, text ref, 10 zero words)
          1 refs:    (u32 offset, u32 length, 0, 0); count padded to a multiple of 8 with zero refs
          2 labels:  ASCII or Shift-JIS, offset/length in bytes, length counts one NUL, a second NUL after each
          3 text:    UTF-16LE, offset/length in characters, length without the NUL, NUL after each
    Sections follow each other; the label and text sections start on 16 bytes.
Row 0 usually has its own label as text. Labels look like `FSG_LUFY_01_00_001` (event, fighter, scene, line).
"""
import struct

MAGIC = b'ATF\0'


def _align(x, a):
    return (x + a - 1) // a * a


class Atf:
    def __init__(self):
        self.rows = []   # [label, text]

    def build(self):
        labels = bytearray()
        text = []
        refs = []
        nchars = 0
        for label, t in self.rows:
            lb = label.encode('cp932') + b'\0'
            refs.append((len(labels), len(lb)))
            labels += lb + b'\0'
            refs.append((nchars, len(t)))
            text.append(t + '\0')
            nchars += len(t) + 1
        nrefs = _align(len(refs), 8)
        refs += [(0, 0)] * (nrefs - len(refs))
        textb = ''.join(text).encode('utf-16le')
        o0 = 0x50
        o1 = o0 + 48 * len(self.rows)
        o2 = _align(o1 + 16 * nrefs, 16)
        o3 = _align(o2 + len(labels), 16)
        out = bytearray(MAGIC + struct.pack('<III', len(self.rows), 0, 0))
        out += struct.pack('<4I', o0, len(self.rows), 48 * len(self.rows), 0)
        out += struct.pack('<4I', o1, nrefs, 16 * nrefs, 0)
        out += struct.pack('<4I', o2, len(labels), len(labels), 0)
        out += struct.pack('<4I', o3, len(textb) // 2, len(textb), 0)
        for i in range(len(self.rows)):
            out += struct.pack('<12I', 2 * i, 2 * i + 1, *([0] * 10))
        for o, n in refs:
            out += struct.pack('<4I', o, n, 0, 0)
        out += b'\0' * (o2 - len(out)) + labels
        out += b'\0' * (o3 - len(out)) + textb
        return bytes(out)


def is_atf(data):
    return data[:4] == MAGIC


def parse(data):
    if data[:4] != MAGIC:
        raise ValueError('not ATF')
    nrows = struct.unpack_from('<I', data, 4)[0]
    (o0, c0, _, _), (o1, c1, _, _), (o2, c2, _, _), (o3, c3, _, _) = \
        [struct.unpack_from('<4I', data, 0x10 + 16 * i) for i in range(4)]
    refs = [struct.unpack_from('<2I', data, o1 + 16 * i) for i in range(c1)]
    a = Atf()
    for r in range(c0):
        lr, tr = struct.unpack_from('<2I', data, o0 + 48 * r)
        lo, ln = refs[lr]
        to, tn = refs[tr]
        label = data[o2 + lo:o2 + lo + ln].rstrip(b'\0').decode('cp932')
        text = data[o3 + 2 * to:o3 + 2 * (to + tn)].decode('utf-16le')
        a.rows.append([label, text])
    return a

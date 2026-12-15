"""GRTX: the resident message table (`gr/gr_johchu_<lang>.pac` -> `font.pac/text.fontpac/text.txt`).

Layout (checked on the One Piece, Dragon Ball JP and Dragon Ball USA tables):
    0x00  'GRTX'
    0x04  u32 string count
    0x08  u32 end of the strings (= file length when there is no extra table), padded to 4
    0x0C  u32 extra record count (0 in One Piece and Dragon Ball; the BlazBlue leftover table in One Piece's
          `_eng` pack has 844 move-list records of two u32 after the strings)
    0x10  count x (u32 id, u32 byte offset of the string), sorted by id
    then  the strings: UTF-16LE, NUL-terminated, in id order, end padded with zeros to 4
    then  the extra records, if any
The id is the 32-bit hash of the message label (h = h * 0x89 + byte, the same hash as FPAC names), e.g.
`SVSQ_ReplayAskFinish` -> 0x05559641. The Dragon Ball USA table shows some labels where text is missing.

Markup inside strings (seen): `^n;` and `\n` new line, `^m<name>;` an icon or button (`^mOK;`, `^mCMD214;`),
`^c<...>;` colour (inferred from the shape). Keep them unchanged in translations.
"""
import struct

MAGIC = b'GRTX'


def label_hash(label):
    h = 0
    for c in label.encode('ascii'):
        h = (h * 0x89 + c) & 0xFFFFFFFF
    return h


class Grtx:
    def __init__(self):
        self.strings = {}   # id -> str, insertion order irrelevant (sorted on build)
        self.extra = b''    # raw extra records, kept as they are

    def build(self):
        ids = sorted(self.strings)
        head = 16 + 8 * len(ids)
        table = bytearray()
        body = bytearray()
        for i in ids:
            table += struct.pack('<II', i, head + len(body))
            body += self.strings[i].encode('utf-16le') + b'\0\0'
        while (head + len(body)) % 4:
            body += b'\0'
        end = head + len(body)
        out = MAGIC + struct.pack('<III', len(ids), end, len(self.extra) // 8) + table + body + self.extra
        return bytes(out)


def is_grtx(data):
    return data[:4] == MAGIC


def parse(data):
    if data[:4] != MAGIC:
        raise ValueError('not GRTX')
    count, end, extra = struct.unpack_from('<III', data, 4)
    g = Grtx()
    for k in range(count):
        i, off = struct.unpack_from('<II', data, 16 + 8 * k)
        e = off
        while data[e:e + 2] != b'\0\0':
            e += 2
        g.strings[i] = data[off:e].decode('utf-16le')
    g.extra = bytes(data[end:end + 8 * extra])
    return g


TEXT_PATH = 'font.pac/text.fontpac/text.txt'
GLYPH_PATH = 'font.pac/text.fontpac/text.abc'

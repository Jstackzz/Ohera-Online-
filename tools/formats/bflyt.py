"""BFLYT (Nintendo layout, 3DS 'FLYT' little-endian): read and replace the text of text boxes (txt1 panes).

Written from the public format description (3dbrew / the Switch-Toolbox and "Layout Editor" documentation);
no code copied. Only what text needs is handled:
    header  'FLYT', u16 BOM 0xFEFF, u16 header size, u32 version, u32 file size, u16 section count, u16 pad
    fnl1    font list: u16 count, u16 pad, u32 offsets (from the list start), NUL-terminated names
    txt1    pane (0x4C bytes after the 8-byte section header: flags, origin, alpha, scale, name[24],
            user data[8], translate xyz, rotate xyz, scale xy, width, height), then
            u16 text buffer bytes, u16 text bytes, u16 material, u16 font, u8 position, u8 alignment,
            u8 flags, u8 pad, f32 italic, u32 text offset (from section start), 2 colours,
            f32 size x, size y, char space, line space, u32 text-id offset, ...
            text: UTF-16LE, NUL-terminated, in a buffer of `text buffer bytes`.
The game sets most texts at run time (the buffer is then empty or holds a placeholder). Replacing the text
of a box rewrites its section with a larger buffer when needed and fixes the section and file sizes.
"""
import struct


def _sections(data):
    assert data[:4] == b'FLYT'
    hsize = struct.unpack_from('<H', data, 6)[0]
    count = struct.unpack_from('<H', data, 0x10)[0]
    pos = hsize
    for _ in range(count):
        magic = data[pos:pos + 4]
        size = struct.unpack_from('<I', data, pos + 4)[0]
        yield pos, magic, size
        pos += size


def fonts(data):
    for pos, magic, size in _sections(data):
        if magic == b'fnl1':
            n = struct.unpack_from('<H', data, pos + 8)[0]
            base = pos + 12
            out = []
            for i in range(n):
                o = base + struct.unpack_from('<I', data, base + 4 * i)[0]
                out.append(data[o:data.index(b'\0', o)].decode('ascii'))
            return out
    return []


class TextBox:
    __slots__ = ('pane', 'text', 'buf_bytes', 'font', 'width', 'height', 'size_x', 'size_y', 'text_id',
                 'section_pos')


def text_boxes(data):
    out = []
    for pos, magic, size in _sections(data):
        if magic != b'txt1':
            continue
        p = pos + 8
        t = TextBox()
        t.section_pos = pos
        t.pane = data[p + 4:p + 28].split(b'\0')[0].decode('ascii', 'replace')
        t.width, t.height = struct.unpack_from('<2f', data, p + 0x44)
        q = p + 0x4C
        buf_bytes, str_bytes, mat, font, tpos, align, flags, _, italic, str_off = \
            struct.unpack_from('<4H4BfI', data, q)
        t.buf_bytes = buf_bytes
        t.font = font
        t.size_x, t.size_y = struct.unpack_from('<2f', data, q + 0x1C)
        id_off = struct.unpack_from('<I', data, q + 0x2C)[0]
        t.text_id = ''
        if id_off:
            o = pos + id_off
            t.text_id = data[o:data.index(b'\0', o)].decode('ascii', 'replace')
        t.text = data[pos + str_off:pos + str_off + str_bytes].decode('utf-16le').rstrip('\0') if str_bytes else ''
        out.append(t)
    return out


def set_texts(data, texts):
    """texts: {pane name: new text}. Returns new BFLYT bytes."""
    out = bytearray(data[:struct.unpack_from('<H', data, 6)[0]])
    done = set()
    for pos, magic, size in _sections(data):
        sec = bytearray(data[pos:pos + size])
        if magic == b'txt1':
            name = sec[12:36].split(b'\0')[0].decode('ascii', 'replace')
            if name in texts:
                sec = _retext(sec, texts[name])
                done.add(name)
        out += sec
    struct.pack_into('<I', out, 0x0C, len(out))
    missing = set(texts) - done
    if missing:
        raise KeyError('no text box named %s' % ', '.join(sorted(missing)))
    return bytes(out)


def _retext(sec, text):
    """The string is stored at str_off; buf_bytes is the run-time buffer size. One Piece stores the whole buffer,
    DBZ USA stores only the string (padded to 4), so the stored room runs up to the text-id string or the end
    of the section, whichever comes first."""
    q = 8 + 0x4C
    buf_bytes, str_bytes = struct.unpack_from('<2H', sec, q)
    str_off = struct.unpack_from('<I', sec, q + 0x10)[0]
    id_off = struct.unpack_from('<I', sec, q + 0x2C)[0]
    if not text and not str_bytes:
        return sec  # no string stored (DBZ USA has such boxes): keep it that way
    end = id_off if id_off > str_off else len(sec)
    room = end - str_off
    enc = text.encode('utf-16le') + b'\0\0'
    grow = 0 if len(enc) <= room else (len(enc) - room + 3) // 4 * 4
    sec = sec[:str_off] + enc.ljust(room + grow, b'\0') + sec[end:]
    struct.pack_into('<2H', sec, q, max(buf_bytes, len(enc)), len(enc))
    if grow and id_off > str_off:
        struct.pack_into('<I', sec, q + 0x2C, id_off + grow)
    struct.pack_into('<I', sec, 4, len(sec))
    return sec


def set_widths(data, widths):
    """Return `data` with the width of the named panes (any pane kind: pan1, txt1, pic1, ...) set; sizes are
    floats right after the pane's name, user data, translation, rotation and scale (offset 0x44 of the pane)."""
    out = bytearray(data)
    for pos, magic, size in _sections(data):
        if magic in (b'pan1', b'txt1', b'pic1', b'wnd1', b'bnd1', b'prt1'):
            name = data[pos + 12:pos + 36].split(b'\0')[0].decode('ascii', 'replace')
            if name in widths:
                struct.pack_into('<f', out, pos + 8 + 0x44, float(widths[name]))
    return bytes(out)


def set_sizes(data, sizes):
    """Return `data` with the character size (size x, size y) of the named text boxes set: {pane: (x, y)}."""
    out = bytearray(data)
    for pos, magic, size in _sections(data):
        if magic == b'txt1':
            name = data[pos + 12:pos + 36].split(b'\0')[0].decode('ascii', 'replace')
            if name in sizes:
                struct.pack_into('<2f', out, pos + 8 + 0x4C + 0x1C, *map(float, sizes[name]))
    return bytes(out)


_PANES = (b'pan1', b'txt1', b'pic1', b'wnd1', b'bnd1', b'prt1')


def panes(data):
    """Every pane in file order: (kind, name, parent's name or None, section position)."""
    out, parents, last = [], [], None
    for pos, magic, size in _sections(data):
        if magic == b'pas1':
            parents.append(last)
        elif magic == b'pae1':
            parents.pop()
        elif magic in _PANES:
            last = data[pos + 12:pos + 36].split(b'\0')[0].decode('ascii', 'replace')
            out.append((magic.decode(), last, parents[-1] if parents else None, pos))
    return out


def groups(data):
    return {data[pos + 8:pos + 32].split(b'\0')[0].decode('ascii', 'replace')
            for pos, magic, size in _sections(data) if magic == b'grp1'}


def pictures(data):
    """The picture files a layout names (txl1)."""
    for pos, magic, size in _sections(data):
        if magic == b'txl1':
            n = struct.unpack_from('<H', data, pos + 8)[0]
            base = pos + 12
            out = []
            for i in range(n):
                o = base + struct.unpack_from('<I', data, base + 4 * i)[0]
                out.append(data[o:data.index(b'\0', o)].decode('ascii'))
            return out
    return []


# where a text box stands and how its text lies in it: (offset in the section, length): origin; translation,
# rotation, scale, size; text position, line alignment and flags; letter size; letter and line spacing
_PLACE = ((8 + 1, 1), (8 + 0x24, 0x28), (8 + 0x4C + 8, 3), (8 + 0x4C + 0x1C, 8), (8 + 0x4C + 0x24, 8))


def place(data, pos):
    return tuple(bytes(data[pos + o:pos + o + n]) for o, n in _PLACE)


def set_places(data, places):
    """places: {text box: (place(), run-time buffer bytes)}: put it there, the buffer never smaller than before."""
    out = bytearray(data)
    for kind, name, _, pos in panes(data):
        if kind == 'txt1' and name in places:
            for (o, n), v in zip(_PLACE, places[name][0]):
                out[pos + o:pos + o + n] = v
            q = pos + 8 + 0x4C
            struct.pack_into('<H', out, q, max(places[name][1], struct.unpack_from('<H', out, q)[0]))
    return bytes(out)


def keep_panes(new, old):
    """`new` (a layout with other panes) with every pane it shares with `old` standing as it stands in `old`."""
    out = bytearray(new)
    was = {m[1]: m for m in panes(old)}
    for kind, name, parent, pos in panes(new):
        if name in was and was[name][:3] == (kind, name, parent):
            at = was[name][3]
            out[pos + 9] = old[at + 9]
            out[pos + 8 + 0x24:pos + 8 + 0x4C] = old[at + 8 + 0x24:at + 8 + 0x4C]
    return bytes(out)


def move(data, by):
    """by: {pane: pixels to the right}."""
    out = bytearray(data)
    for _, name, _, pos in panes(data):
        if name in by:
            struct.pack_into('<f', out, pos + 8 + 0x24, struct.unpack_from('<f', data, pos + 8 + 0x24)[0] + by[name])
    return bytes(out)


def keep_frames(new, old):
    """`new` with the frame sizes (eight bytes) of `old`'s windows of the same name."""
    out = bytearray(new)
    was = {name: pos for kind, name, _, pos in panes(old) if kind == 'wnd1'}
    for kind, name, _, pos in panes(new):
        if kind == 'wnd1' and name in was:
            out[pos + 92:pos + 100] = old[was[name] + 92:was[name] + 100]
    return bytes(out)


def grow_buffers(data, least):
    """Run-time text room of the boxes inside part panes' overrides, in bytes: at least `least`. The program fills
    such a box with no more than that ("1st Title" showed as "1st Ti" in a room for the six Japanese letters)."""
    out = bytearray(data)
    for pos, magic, size in _sections(data):
        if magic == b'prt1':
            for _, _, (pane_off, _, _) in _prt_props(data, pos):
                if pane_off and data[pos + pane_off:pos + pane_off + 4] == b'txt1':
                    q = pos + pane_off + 8 + 0x4C
                    struct.pack_into('<H', out, q, max(least, struct.unpack_from('<H', data, q)[0]))
    return bytes(out)


def widen(data, widths):
    """Like set_widths for text boxes, but the edge (or middle) the text lies against stays where it is. Origin and
    text position count alike: low two bits 0 middle, 1 left, 2 right."""
    out = bytearray(set_widths(data, widths))
    part = {0: 0.0, 1: -0.5, 2: 0.5}
    for kind, name, _, pos in panes(data):
        if kind == 'txt1' and name in widths:
            p = pos + 8
            grow = float(widths[name]) - struct.unpack_from('<f', data, p + 0x44)[0]
            x, scale = struct.unpack_from('<f', data, p + 0x24)[0], struct.unpack_from('<f', data, p + 0x3C)[0]
            move = part.get(data[p + 1] & 3, 0.0) - part.get(data[p + 0x4C + 8] & 3, 0.0)
            struct.pack_into('<f', out, p + 0x24, x + grow * scale * move)
    return bytes(out)


# Part panes (prt1): the pane (0x4C), u32 property count, f32 magnify x, y, then per property: name[24], 4 flag
# bytes, u32 offsets (from the prt1 section start) of the override pane, its user data and its basic info; then
# the part layout's name (padded to 4); then the override sections themselves, each with its own size field.
_PRT_PROPS = 8 + 0x4C + 12


def _prt_props(data, pos):
    n = struct.unpack_from('<I', data, pos + 8 + 0x4C)[0]
    for k in range(n):
        e = pos + _PRT_PROPS + k * 0x28
        yield e, data[e:e + 24].split(b'\0')[0].decode('ascii', 'replace'), struct.unpack_from('<3I', data, e + 28)


def _user_label(data, i, key=b'LocalizeID'):
    """The string value of user-data entry `key` in the usd1 section at `i`, or None."""
    n = struct.unpack_from('<H', data, i + 8)[0]
    for k in range(n):
        e = i + 12 + k * 12
        name_off, data_off, length, kind = struct.unpack_from('<IIHB', data, e)
        if data[e + name_off:data.index(b'\0', e + name_off)] == key and kind == 0:
            return data[e + data_off:e + data_off + length].split(b'\0')[0].decode('ascii', 'replace')
    return None


def localize_ids(data):
    """{pane: label} of the panes whose user data has LocalizeID (the USA program fills those panes from that
    message label at layout load; the JP one does not). A part's override pane is named 'part/pane'."""
    out = {}
    last = None
    for pos, magic, size in _sections(data):
        if magic in (b'pan1', b'txt1', b'pic1', b'wnd1', b'bnd1', b'prt1'):
            last = data[pos + 12:pos + 36].split(b'\0')[0].decode('ascii', 'replace')
        if magic == b'usd1' and last:
            label = _user_label(data, pos)
            if label:
                out[last] = label
        if magic == b'prt1':
            for e, name, (pane_off, user_off, _) in _prt_props(data, pos):
                if user_off:
                    label = _user_label(data, pos + user_off)
                    if label:
                        out[last + '/' + name] = label
    return out


def part_text_boxes(data):
    """{'part/pane': TextBox} of the text boxes inside part panes' overrides."""
    out = {}
    for pos, magic, size in _sections(data):
        if magic != b'prt1':
            continue
        part = data[pos + 12:pos + 36].split(b'\0')[0].decode('ascii', 'replace')
        for e, name, (pane_off, _, _) in _prt_props(data, pos):
            if pane_off and data[pos + pane_off:pos + pane_off + 4] == b'txt1':
                sz = struct.unpack_from('<I', data, pos + pane_off + 4)[0]
                sec = data[pos + pane_off:pos + pane_off + sz]
                fake = b'FLYT\xff\xfe\x14\x00' + bytes(8) + struct.pack('<HH', 1, 0) + bytes(0)
                t = text_boxes(fake + sec)[0]
                out[part + '/' + name] = t
    return out


def set_part_sizes(data, sizes):
    """Return `data` with the character size of part override text boxes set: {'part/pane': (size x, size y)}."""
    out = bytearray(data)
    for pos, magic, size in _sections(data):
        if magic != b'prt1':
            continue
        part = data[pos + 12:pos + 36].split(b'\0')[0].decode('ascii', 'replace')
        for e, name, (pane_off, _, _) in _prt_props(data, pos):
            if pane_off and data[pos + pane_off:pos + pane_off + 4] == b'txt1' and part + '/' + name in sizes:
                struct.pack_into('<2f', out, pos + pane_off + 8 + 0x4C + 0x1C, *map(float, sizes[part + '/' + name]))
    return bytes(out)


def set_part_texts(data, texts):
    """Return `data` with the text of the named part override text boxes ({'part/pane': text}) set; the prt1
    section is rebuilt with its override sections moved as needed."""
    out = bytearray(data[:struct.unpack_from('<H', data, 6)[0]])
    done = set()
    for pos, magic, size in _sections(data):
        sec = bytearray(data[pos:pos + size])
        if magic == b'prt1':
            part = sec[12:36].split(b'\0')[0].decode('ascii', 'replace')
            props = list(_prt_props(data, pos))
            offs = sorted({o for _, _, three in props for o in three if o})
            if offs and any(part + '/' + name in texts for _, name, _ in props):
                head = sec[:offs[0]]
                blobs = {}
                for i, o in enumerate(offs):
                    end = offs[i + 1] if i + 1 < len(offs) else size
                    blobs[o] = bytearray(sec[o:end])
                for _, name, (pane_off, _, _) in props:
                    key = part + '/' + name
                    if key in texts and pane_off and blobs[pane_off][:4] == b'txt1':
                        n = struct.unpack_from('<I', blobs[pane_off], 4)[0]
                        new = _retext(blobs[pane_off][:n], texts[key])
                        blobs[pane_off] = new + blobs[pane_off][n:]
                        done.add(key)
                moved, at = {}, len(head)
                body = bytearray()
                for o in offs:
                    moved[o] = at
                    body += blobs[o]
                    at += len(blobs[o])
                sec = bytearray(head) + body
                for e, _, three in props:
                    struct.pack_into('<3I', sec, e - pos + 28, *[moved[o] if o else 0 for o in three])
                struct.pack_into('<I', sec, 4, len(sec))
        out += sec
    struct.pack_into('<I', out, 0x0C, len(out))
    missing = set(texts) - done
    if missing:
        raise KeyError('no part text box named %s' % ', '.join(sorted(missing)))
    return bytes(out)

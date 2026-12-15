"""HIP: Arc System Works' picture format (3DS games): to PNG and back for the kinds that hold pictures of text.

Header (16 bytes): u32 kind, u16 width, u16 height, u16 width, u16 height (the second pair is the canvas
for cropped sprites), u32 crop origin or 0. Kinds seen in One Piece (checked by decoding and looking):

| kind        | what                                                        | where                     | here |
|-------------|-------------------------------------------------------------|---------------------------|------|
| 0x40000001  | ETC1A4 (3DS tiled), after an unused 1024-byte palette block | menus, cockpit, title, bottom screen | yes |
| 0x00000041  | 8 bits per pixel, 256-colour RGBA palette, rows from the top | story portraits and icons | yes |
| 0x00000001  | as 0x41 (inferred: same size rule)                           | rare                      | yes |
| 0x22000401  | fighter/assist sprites: cropped and compressed (offset tables, run-length stream) | Char, support | no |
| 0x22000402  | the same with 16 colours                                     | one assist                | no |
| 0x00000002, 0x08000002 | 4 bits per pixel after a 64-byte block, the two system font sheets of ETC/Font.pac; pixel order not found (not linear, not 8x8 Morton) | ETC/Font.pac | no |
"""
import struct

import etc1
import png

KIND_ETC1A4 = 0x40000001


def info(data):
    kind, w, h, w2, h2, crop = struct.unpack_from('<I4HI', data, 0)
    return kind, w, h


def supported(data):
    kind, w, h = info(data)
    if kind == KIND_ETC1A4:
        return len(data) == 16 + 1024 + w * h
    if kind in (0x01, 0x41):
        return len(data) == 16 + 1024 + w * h
    return False


def decode(data):
    """Return (width, height, rgba bytes)."""
    if not supported(data):
        raise ValueError('unsupported HIP kind 0x%08x' % info(data)[0])
    kind, w, h = info(data)
    if kind == KIND_ETC1A4:
        return w, h, etc1.decode(data[16 + 1024:], w, h, True)
    pal = [data[16 + 4 * i:20 + 4 * i] for i in range(256)]
    return w, h, b''.join(pal[v] for v in data[16 + 1024:16 + 1024 + w * h])


def encode(template, w, h, rgba):
    """Make a HIP of the same kind and size as `template` from RGBA pixels."""
    kind, tw, th = info(template)
    if (tw, th) != (w, h):
        raise ValueError('size %dx%d differs from the original %dx%d' % (w, h, tw, th))
    if kind == KIND_ETC1A4:
        return bytes(template[:16 + 1024]) + etc1.encode(rgba, w, h, True)
    pal = [bytes(template[16 + 4 * i:20 + 4 * i]) for i in range(256)]
    old = template[16 + 1024:16 + 1024 + w * h]
    index = {}
    for i, c in enumerate(pal):
        index.setdefault(c, i)
    colours = {rgba[i:i + 4] for i in range(0, len(rgba), 4)}
    keep = colours <= set(index)
    if not keep:
        if len(colours) > 256:
            raise ValueError('%d colours, the picture allows 256' % len(colours))
        pal = sorted(colours) + [b'\0\0\0\0'] * (256 - len(colours))
        index = {c: i for i, c in enumerate(pal)}
    px = bytearray()
    for n in range(w * h):
        c = rgba[4 * n:4 * n + 4]
        px.append(old[n] if keep and pal[old[n]] == c else index[c])
    return bytes(template[:16]) + b''.join(pal) + bytes(px)


def main(argv):
    import sys
    if len(argv) < 3 or argv[0] not in ('topng', 'frompng'):
        sys.exit('usage: hip.py topng <hip> <png> | frompng <original hip> <png> <new hip>')
    if argv[0] == 'topng':
        w, h, rgba = decode(open(argv[1], 'rb').read())
        png.write(argv[2], w, h, rgba)
    else:
        w, h, rgba = png.read(argv[2])
        open(argv[3], 'wb').write(encode(open(argv[1], 'rb').read(), w, h, rgba))


if __name__ == '__main__':
    import sys
    main(sys.argv[1:])

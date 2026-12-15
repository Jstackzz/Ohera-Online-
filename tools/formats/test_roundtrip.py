"""Round-trip test of the format tools over a game's RomFS (no game data is written anywhere).

    python tools/formats/test_roundtrip.py <extracted game folder> [...]
    e.g. python tools/formats/test_roundtrip.py <your checkout>/game/op-jp/base \
             <your checkout>/game/op-jp/update

For every file under `<folder>/c0/romfs`:
  * FPAC: parse and build gives the same bytes, recursively for nested archives;
  * ZCMP: decompress and compress gives the same bytes;
  * GRTX message tables, their ASW2 glyph tables and ATF story tables (inside FPACs): parse and build gives the
    same bytes;
  * SARC (`.arc`, and inside `*_LZ.bin` after LZ11): parse and build gives the same bytes; LZ11 is checked by
    compressing again and decompressing (our compressor's bytes differ from Nintendo's, the content must not);
  * BFLYT text boxes: every txt1 pane reads; setting each text to itself gives the same bytes;
  * HIP pictures of the paletted kind: decode and encode gives the same bytes (ETC1A4 is lossy, only decoded).
Prints a count per check and every failure; exits 1 on any failure.
"""
import collections
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import atf  # noqa: E402
import bflyt  # noqa: E402
import fpac  # noqa: E402
import glyphs  # noqa: E402
import grtx  # noqa: E402
import hip  # noqa: E402
import lz11  # noqa: E402
import sarc  # noqa: E402
import zcmp  # noqa: E402

stats = collections.Counter()
failures = []


def check(kind, ok, where):
    stats[kind + (' ok' if ok else ' FAIL')] += 1
    if not ok:
        failures.append('%s: %s' % (kind, where))


def leaf(data, path):
    if grtx.is_grtx(data):
        check('GRTX', grtx.parse(data).build() == data, path)
    elif glyphs.is_abc(data):
        check('ASW2 glyph table', glyphs.parse(data).build() == data, path)
    elif atf.is_atf(data):
        check('ATF', atf.parse(data).build() == data, path)
    elif data[:4] == b'FLYT':
        try:
            boxes = bflyt.text_boxes(data)
            same = bflyt.set_texts(data, {b.pane: b.text for b in boxes}) == data if boxes else True
            # pane names can repeat; set_texts then writes the same text to each, still identical
            check('BFLYT text', same, path)
        except Exception as e:  # noqa: BLE001
            check('BFLYT text', False, '%s (%s)' % (path, e))
    elif path.endswith('.hip'):
        if hip.supported(data):
            kind = hip.info(data)[0]
            w, h, rgba = hip.decode(data)
            if kind == hip.KIND_ETC1A4:
                check('HIP ETC1A4 decode', len(rgba) == 4 * w * h, path)
            else:
                check('HIP paletted', hip.encode(data, w, h, rgba) == data, path)
        else:
            stats['HIP not handled (kind 0x%08x)' % hip.info(data)[0]] += 1


def walk(data, path, lz_check):
    if zcmp.is_zcmp(data):
        inner = zcmp.decompress(data)
        check('ZCMP', zcmp.compress(inner) == data, path)
        return walk(inner, path + '#zcmp', lz_check)
    if fpac.is_fpac(data):
        f = fpac.parse(data)
        check('FPAC', f.build() == data, path)
        for e in f.entries:
            walk(e.data, path + '/' + e.name, lz_check)
        return
    if data[:1] == b'\x11' and path.endswith('_LZ.bin'):
        inner = lz11.decompress(data)
        if lz_check:
            check('LZ11', lz11.decompress(lz11.compress(inner)) == inner, path)
        return walk(inner, path + '#lz11', lz_check)
    if sarc.is_sarc(data):
        s = sarc.parse(data)
        check('SARC', s.build() == data, path)
        for f in s.files:
            walk(f.data, path + '/' + f.name, lz_check)
        return
    leaf(data, path)


def main(argv):
    lz_check = '--lz11' in argv
    roots = [a for a in argv if not a.startswith('--')]
    if not roots:
        sys.exit(__doc__)
    for root in roots:
        romfs = os.path.join(root, 'c0', 'romfs')
        for dirpath, _, names in os.walk(romfs):
            for n in sorted(names):
                p = os.path.join(dirpath, n)
                rel = os.path.relpath(p, romfs).replace(os.sep, '/')
                walk(open(p, 'rb').read(), os.path.basename(root) + ':' + rel, lz_check)
    for k in sorted(stats):
        print('%-40s %d' % (k, stats[k]))
    for f in failures:
        print('FAIL', f)
    return 1 if failures else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))

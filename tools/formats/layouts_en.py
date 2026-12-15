"""English static labels in One Piece's layouts (used by build_english.py).

Table: text/en/layouts.txt, `<layout file>:<pane>|<English>`. Every layout container of the dump
(`data_n3ds/**/*_LZ.bin` = LZ11 + SARC, `*.arc` = SARC) that holds such a layout gets the English in that pane,
where the pane holds Japanese. A container present in both base and update is built from the update's copy
(both go to the same path of the mods folder).
Pictures listed in text/en/pictures.txt are redrawn in the same pass (redraw.py), with the same font.
"""
import os
import re

import bffnt
import bflim
import bflyt
import fpac
import hip
import lz11
import redraw
import sarc

JAPANESE = re.compile('[぀-ヺー-ヿ㐀-鿿]')


def read_table(path):
    out = {}
    with open(path, encoding='utf-8') as f:
        for n, line in enumerate(f, 1):
            line = line.rstrip('\n')
            if not line or line.startswith('#'):
                continue
            m = re.match(r'([\w.-]+\.bflyt):(\w+)\|(.*)$', line)
            if not m:
                raise SystemExit('%s:%d: expected <layout>.bflyt:<pane>|<English>' % (path, n))
            out[(m.group(1), m.group(2))] = m.group(3).replace('\\n', '\n')
    return out


class Font:
    def __init__(self, data):
        self.cmap = bffnt.char_map(data)
        self.w = bffnt.widths(data)
        self.info = bffnt.info(data)

    def width(self, text, size_x):
        """Widest line in pixels at the box's character width (inferred: scale = size_x / font width)."""
        scale = size_x / float(self.info['width'])
        best = 0
        for line in text.split('\n'):
            px = 0
            for ch in line:
                g = self.cmap.get(ord(ch))
                px += (self.w[g][2] if g is not None and g in self.w else self.info['width'])
            best = max(best, px * scale)
        return best

    def missing(self, text):
        return sorted({ch for ch in text if ch != '\n' and ord(ch) not in self.cmap})


def containers(game):
    """{relative path under romfs: (part, absolute path)}, the update's copy winning."""
    out = {}
    for part in ('base', 'update'):
        root = os.path.join(game, part, 'c0', 'romfs')
        for dp, _, names in os.walk(os.path.join(root, 'data_n3ds')):
            for n in names:
                if n.endswith('_LZ.bin') or n.endswith('.arc'):
                    p = os.path.join(dp, n)
                    out[os.path.relpath(p, root).replace(os.sep, '/')] = (part, p)
    return out


def unpack(data):
    if data[:1] == b'\x11':
        return lz11.decompress(data), True
    return data, False


def _picture_key(pictures, container, name):
    k = container.split('/')[-1] + '/' + name
    return k if k in pictures else (name if name in pictures else None)


def read_boxes(path):
    out = {}
    if path and os.path.exists(path):
        with open(path, encoding='utf-8') as f:
            for line in f:
                m = re.match(r'([\w.-]+\.bflyt):(\w+)\|([0-9.]+)\|', line)
                if m:
                    out.setdefault(m.group(1), {})[m.group(2)] = float(m.group(3))
    return out


def build(game, table_path, out_root, font_data, pictures_path=None, boxes_path=None):
    """Write changed containers under out_root (…/romfs). Returns (report lines, wide labels, problems)."""
    table = read_table(table_path)
    font = Font(font_data)
    pictures = redraw.read_table(pictures_path) if pictures_path else {}
    glyphs = bffnt.Glyphs(font_data) if pictures else None
    drawn = {}
    widths = read_boxes(boxes_path)
    used, report, problems = set(), [], []
    wide = []
    for rel, (part, path) in sorted(containers(game).items()):
        with open(path, 'rb') as f:
            raw = f.read()
        data, was_lz = unpack(raw)
        if not sarc.is_sarc(data):
            continue
        arc = sarc.parse(data)
        changed = {}
        for sf in arc.files:
            lay = sf.name.split('/')[-1]
            pk = _picture_key(pictures, rel, lay) if lay.endswith('.bflim') else None
            if pk:
                w, h, orig = bflim.decode(sf.data)
                items = pictures[pk]
                key = (pk, w, h, orig if redraw.needs_base(items) else None)
                if key not in drawn:
                    drawn[key] = redraw.render_all(glyphs, w, h, items, orig)
                changed[sf.name] = (bflim.encode(sf.data, drawn[key]), None)
                used.add(pk)
                continue
            if not lay.endswith('.bflyt'):
                continue
            boxes = bflyt.text_boxes(sf.data)
            texts = {}
            for b in boxes:
                e = table.get((lay, b.pane))
                if e is not None and JAPANESE.search(b.text):
                    texts[b.pane] = e
                    used.add((lay, b.pane))
                    if font.width(e, b.size_x) > b.width and font.width(e, b.size_x) > font.width(b.text, b.size_x):
                        wide.append('%s:%s (%.0f px in a %.0f px box)' % (lay, b.pane, font.width(e, b.size_x),
                                                                        b.width))
                    for ch in font.missing(e):
                        problems.append('%s:%s: LayoutFont has no %r' % (lay, b.pane, ch))
            if lay in widths:
                used.add(('boxes', lay))
                new = bflyt.set_widths(bflyt.set_texts(sf.data, texts) if texts else sf.data, widths[lay])
                changed[sf.name] = (new, texts)
            elif texts:
                changed[sf.name] = (bflyt.set_texts(sf.data, texts), texts)
        if not changed:
            continue
        for sf in arc.files:
            if sf.name in changed:
                sf.data = changed[sf.name][0]
        new = arc.build()
        out = lz11.compress(new) if was_lz else new
        dest = os.path.join(out_root, *rel.split('/'))
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        with open(dest, 'wb') as f:
            f.write(out)
        # check: read back with our tools
        back, _ = unpack(open(dest, 'rb').read())
        orig = {sf.name: sf.data for sf in sarc.parse(data).files}
        for sf in sarc.parse(back).files:
            if sf.name not in changed:
                if sf.data != orig[sf.name]:
                    problems.append('%s/%s changed' % (rel, sf.name))
                continue
            want = changed[sf.name][1]
            if want is None:  # a redrawn picture: same size and header, decodes
                w, h, px = bflim.decode(sf.data)
                ow, oh, _ = bflim.decode(orig[sf.name])
                if (w, h) != (ow, oh) or sf.data[-0x28:] != orig[sf.name][-0x28:] or len(sf.data) != len(
                        orig[sf.name]):
                    problems.append('%s/%s: redrawn picture differs in size or header' % (rel, sf.name))
                continue
            before = {b.pane: b.text for b in bflyt.text_boxes(orig[sf.name])}
            for b in bflyt.text_boxes(sf.data):
                expect = want.get(b.pane, before.get(b.pane))
                if b.text != expect:
                    problems.append('%s/%s:%s reads back wrong' % (rel, sf.name, b.pane))
        report.append('%s (%s): %s' % (rel, part, ', '.join(
            '%s %s' % (n.split('/')[-1], 'redrawn' if t is None else len(t)) for n, (_, t) in sorted(changed.items()))))
    # HIP pictures inside FPAC packs (`<pack under data_n3ds>/<name>.hip`), grouped by pack
    packs = {}
    for key in pictures:
        if key.endswith('.hip'):
            pack, _, name = key.rpartition('/')
            packs.setdefault(pack, []).append(name)
    for pack, names in sorted(packs.items()):
        src = next((os.path.join(game, part, 'c0', 'romfs', 'data_n3ds', *pack.split('/')) for part in ('update', 'base')
                    if os.path.exists(os.path.join(game, part, 'c0', 'romfs', 'data_n3ds', *pack.split('/')))), None)
        if src is None:
            continue
        data = open(src, 'rb').read()
        for name in names:
            old = fpac.get_file(data, name)
            w, h, orig = hip.decode(old)
            new = hip.encode(old, w, h, redraw.render_all(glyphs, w, h, pictures[pack + '/' + name], orig))
            data = fpac.replace_file(data, name, new)
            if hip.decode(fpac.get_file(data, name))[:2] != (w, h):
                problems.append('%s/%s: redrawn picture reads back wrong' % (pack, name))
            used.add(pack + '/' + name)
        dest = os.path.join(out_root, 'data_n3ds', *pack.split('/'))
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        with open(dest, 'wb') as f:
            f.write(data)
        report.append('data_n3ds/%s: %s redrawn' % (pack, ', '.join(names)))
    for key in sorted(k for k in set(table) - used if isinstance(k, tuple) and k[0] != 'boxes'):
        problems.append('layouts.txt: %s:%s found in no layout with Japanese text' % key)
    for lay in sorted(set(widths) - {k[1] for k in used if isinstance(k, tuple) and k[0] == 'boxes'}):
        problems.append('layout_boxes.txt: %s found in no container' % lay)
    for key in sorted(set(pictures) - used):
        problems.append('pictures.txt: %s found in no layout container' % key)
    return report, wide, problems

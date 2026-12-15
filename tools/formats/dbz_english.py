r"""Dragon Ball Z: Extreme Butoden JP 1.6.0 in English: the files besides the message table, laid in from the owner's
USA dump at build time (docs\formats\DBZ-TEXT.md). Nothing of either game is stored here.

Writes under <out>\0004000000163C00\romfs (the message table is build_english.py's, same folder):

1. **Language packs** at their JP paths: ETC\eng\{Cockpit, Cockpit_dynamicimg, Cockpit_img, Static_img}.pac
   -> ETC\, Bottom\eng\bt_bottom_cmn.pac -> Bottom\, Story\CG_eng\cg_pro01.pac -> Story\CG\. Left out: ETC\eng\Static.pac (the JP 1.6.0
   game stops at boot with it: a jump to address 0, seen in the harness 2026-12-05) and the
   support character's support_eng\sup_cic_*.pac (its script `sup_cic_scr.pac` changed in 1.6.0; the USA set is 1.0).
2. **The message font**: font\FontTex_00_ENG.hip and mapfile_ENG.bin -> font\FontTex_00.hip and mapfile.bin.
3. **Layout pictures**: for every JP layout arc (the update's copy first) that has a USA overlay layout_eng\<same
   name>, each picture of the overlay whose JP namesake has the same width and height is put in its place
   (re-encoded in the JP picture's format where the two differ), and every text box of a JP layout that holds
   Japanese takes the text of the same pane in the USA overlay's layout, else in the USA base layout. A layout 1.6.0
   left as it was in 1.0 is the USA one whole (usa_layouts); in one 1.6.0 changed, only the boxes it left alone take
   the USA box's place. A JP picture replaced this way (same name, same bytes) gets
   the same English wherever else it appears, in arcs without an overlay too (the 1.6.0 arcs' button hints).
   A text box still Japanese whose text is word for word a message-table string takes that string's USA English.
   Every box whose text changed takes the USA layout's width where wider, and its lines are broken between
   words where they are still too wide (Dragon Ball's layout font measures them), with smaller letters where the
   lines would not fit the box's height.
   The main menu's two row pictures of the mode 1.6.0 added are made from that mode's English heading (ROWS).
4. **The story**: for each of the 17 packs Story\Text\jpn\storytext_*.pac, the JP pack with `string.atf` rebuilt in
   English by label (the USA English row; else text\en\dbz_story.txt; else the USA English of the same Japanese
   speaker name elsewhere in the story) and `font.abc` taken from the USA English pack (storyfont.py checks
   that it draws every character our rows add beyond the USA English).

    python -I tools\formats\dbz_english.py --dbz-jp <game>\dbz-jp --dbz-usa <game>\dbz-usa --out <dir>
"""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import atf  # noqa: E402
import bflim  # noqa: E402
import bflyt  # noqa: E402
import fpac  # noqa: E402
import sarc  # noqa: E402
import layouts_en  # noqa: E402
import storyfont  # noqa: E402

TITLE = '0004000000163C00'
PACKS = [('ETC/eng/%s.pac' % n, 'ETC/%s.pac' % n)
         for n in ('Cockpit', 'Cockpit_dynamicimg', 'Cockpit_img', 'Static_img')] + [
    ('Bottom/eng/bt_bottom_cmn.pac', 'Bottom/bt_bottom_cmn.pac'),
    ('Story/CG_eng/cg_pro01.pac', 'Story/CG/cg_pro01.pac')]
FONT = [('font/FontTex_00_ENG.hip', 'font/FontTex_00.hip'), ('font/mapfile_ENG.bin', 'font/mapfile.bin')]
STORY_TABLE = os.path.join(HERE, '..', '..', 'text', 'en', 'dbz_story.txt')
LAYOUT_TABLE = os.path.join(HERE, '..', '..', 'text', 'en', 'layouts_dbz.txt')


def JA(text):
    return any('぀' <= ch <= 'ヿ' or '一' <= ch <= '鿿' for ch in text)


def romfs(game, part):
    return os.path.join(game, part, 'c0', 'romfs')


def jp_file(dbz_jp, rel):
    for part in ('update', 'base'):
        p = os.path.join(romfs(dbz_jp, part), *rel.split('/'))
        if os.path.exists(p):
            return p
    return None


def write(out, rel, data):
    p = os.path.join(out, TITLE, 'romfs', *rel.split('/'))
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'wb') as f:
        f.write(data)


def read(p):
    with open(p, 'rb') as f:
        return f.read()


def packs_and_font(a, report):
    usa = romfs(a.dbz_usa, 'base')
    for src, dst in [('data_n3ds/' + s, 'data_n3ds/' + d) for s, d in PACKS] + FONT:
        s = os.path.join(usa, *src.split('/'))
        if not os.path.exists(s) or not jp_file(a.dbz_jp, dst):
            sys.exit('missing: %s (USA) or %s (JP)' % (src, dst))
        if dst.endswith('.pac'):
            names_u = {e.name for e in fpac.parse(read(s)).entries}
            names_j = {e.name for e in fpac.parse(read(jp_file(a.dbz_jp, dst))).entries}
            if names_u != names_j:
                sys.exit('%s: other entries than the JP pack' % src)
        write(a.out, dst, read(s))
    report.append('language packs %d, message font 2 files' % len(PACKS))


def jp_layout_arcs(dbz_jp):
    """Every JP layout arc name, the update's copy first."""
    names = set()
    for part in ('update', 'base'):
        d = os.path.join(romfs(dbz_jp, part), 'data_n3ds', 'layout')
        if os.path.isdir(d):
            names.update(n for n in os.listdir(d) if n.endswith('.arc'))
    return sorted(names)


# 1.6.0's new mode has no USA row label on the main menu's list: its two row pictures (large, small) are made from the
# lettering of the mode's English heading, which the JP 1.6.0 game already has. The heading's letters stand at the
# large row's place and height (x 4, y 5, 13 high: checked); the small row takes them at its own size, read
# from the USA row pictures of the same kind.
ROWS = [('mainmenu_u.arc', 'timg/MODE_title_11.bflim', 'mainmenu_l.arc',
         [('timg/MODE_L_main_title_L08.bflim', 'timg/MODE_L_main_title_L07.bflim'),
          ('timg/MODE_L_main_title_S08.bflim', 'timg/MODE_L_main_title_S07.bflim')])]


def _lum(px):
    return [(px[i] * 77 + px[i + 1] * 150 + px[i + 2] * 29 >> 8) * px[i + 3] // 255 for i in range(0, len(px), 4)]


def _box(w, h, lum, thr=60):
    pts = [(x, y) for y in range(h) for x in range(w) if lum[y * w + x] > thr]
    return min(p[0] for p in pts), min(p[1] for p in pts), max(p[1] for p in pts)


def _lettering(title):
    """The heading's letters as luminance, its left-to-right fade evened out (each column scaled by the brightest
    letter pixel within 4 columns)."""
    w, h, px = bflim.decode(title)
    lum = _lum(px)
    peak = [max(lum[y * w + x] for y in range(h)) for x in range(w)]
    out = [0] * (w * h)
    for x in range(w):
        top = max(peak[max(0, x - 4):x + 5])
        if top >= 12:
            for y in range(h):
                out[y * w + x] = min(255, lum[y * w + x] * 255 // top)
    return w, h, out


def _scale(w, h, lum, f):
    """Shrink by f (<= 1), each new pixel the area-weighted mean of the old ones it covers."""
    nw, nh = max(1, round(w * f)), max(1, round(h * f))

    def weights(n, nn):
        out = []
        for i in range(nn):
            a, b = i / f, min(n, (i + 1) / f)
            out.append([(j, min(b, j + 1) - max(a, j)) for j in range(int(a), min(n, int(b) + 1)) if min(b, j + 1) > max(a, j)])
        return out
    wx, wy = weights(w, nw), weights(h, nh)
    res = []
    for ys in wy:
        for xs in wx:
            t = sum(lum[y * w + x] * a * b for y, b in ys for x, a in xs)
            res.append(min(255, round(t / sum(a * b for _, b in ys for _, a in xs))))
    return nw, nh, res


def title_credits(arcs, a):
    """The title's copyright lines: the USA base arc has them in English as a strip of its own laid over the foot of the
    picture; the JP picture (one piece, 1.6.0) takes that strip into it. Returns 1 when done."""
    entry = arcs['TIT_u1.arc']
    usa = sarc.parse(read(os.path.join(romfs(a.dbz_usa, 'base'), 'data_n3ds', 'layout', 'TIT_u1.arc')))
    w, h, strip = bflim.decode(usa.find('timg/Title_L_CR.bflim').data)
    f = entry[0].find('timg/Title_L.bflim')
    wj, hj, px = bflim.decode(f.data)
    if w != wj or h > hj:
        sys.exit('TIT_u1.arc: the USA copyright strip is not as wide as the title picture')
    f.data = bflim.encode(f.data, bytes(px[:(hj - h) * wj * 4]) + bytes(strip))
    entry[1] = True
    return 1


def mode_rows(arcs, a):
    """Make the new mode's row pictures (ROWS) in the parsed JP arcs; returns how many."""
    usa = os.path.join(romfs(a.dbz_usa, 'base'), 'data_n3ds', 'layout_eng')
    made = 0
    for top_arc, title, row_arc, rows in ROWS:
        if top_arc not in arcs or row_arc not in arcs or not os.path.exists(os.path.join(usa, row_arc)):
            continue
        heading = {f.name: f for f in arcs[top_arc][0].files}.get(title)
        files = {f.name: f for f in arcs[row_arc][0].files}
        usa_rows = {f.name: f.data for f in sarc.parse(read(os.path.join(usa, row_arc))).files}
        if heading is None:
            continue
        w, h, lett = _lettering(heading.data)
        x0, y0, y1 = _box(w, h, lett)
        for name, like in rows:
            if name not in files or like not in usa_rows:
                continue
            uw, uh, upx = bflim.decode(usa_rows[like])
            ux0, uy0, uy1 = _box(uw, uh, _lum(upx))
            f = (uy1 - uy0 + 1) / (y1 - y0 + 1)
            sw, sh, sl = _scale(w, h, lett, min(1.0, f))
            tw, th = bflim.info(files[name].data)['width'], bflim.info(files[name].data)['height']
            dx, dy = ux0 - round(x0 * f), uy0 - round(y0 * f)
            canvas = bytearray(tw * th * 4)
            for y in range(th):
                for x in range(tw):
                    sx, sy = x - dx, y - dy
                    v = sl[sy * sw + sx] if 0 <= sx < sw and 0 <= sy < sh else 0
                    canvas[(y * tw + x) * 4:(y * tw + x) * 4 + 4] = bytes((v, v, v, 255))
            files[name].data = bflim.encode(files[name].data, bytes(canvas))
            arcs[row_arc][1] = True
            made += 1
    return made


def wrap(font, text, width, size_x):
    """Break each line that is wider than the box between words (the layouts break inside a word)."""
    out = []
    for line in text.split('\n'):
        cur = ''
        for word in line.split(' '):
            trial = word if not cur else cur + ' ' + word
            if cur and font.width(trial, size_x) > width:
                out.append(cur)
                cur = word
            else:
                cur = trial
        out.append(cur)
    return '\n'.join(out)


# Ticker boxes: the game breaks a ticker's line where it passes the box width, even at the USA width, so the
# English hint line of the character select showed its last word on a second line (500 wide: "firm"). At 1000
# it scrolls as one line (seen 2026-12-09).
TICKERS = {('charasere_u.bflyt', 'TextBox_00'): 1000.0}


# One layout of 1.0 the USA one cannot stand in for: the program looks up its pane Count_Num by name
KEEP = {'card.bflyt'}
# The pause screen's control pages: the program writes their lines itself, at the Japanese game's places. The USA
# layout is needed for its pictures of the arrows (the USA font has no arrow), all else stays where it was.
# the staff roll's one box where the USA list has another company than the Japanese one
OTHER_CREDIT = {('STF_u.bflyt', 'Parts_96/NAME')}
# how much of the screen a staff roll box has, its far edge being outside: names to the right, what they did to the left
CREDIT_ROOM = {('STF_u.bflyt', 'NAME'): 252.0, ('STF_l.bflyt', 'NAME'): 168.0,
               ('STF_u.bflyt', 'SUB'): 117.0, ('STF_l.bflyt', 'SUB'): 112.0}
STAY = {'PAU_u.bflyt'}
# ... but three of the arrows then lie on the Japanese game's lines: moved left, (layout, pane): pixels
MOVED = {('PAU_u.bflyt', 'PAU_button_RIGHT_01_01'): -42.0, ('PAU_u.bflyt', 'PAU_button_RIGHT_01_02'): -42.0,
         ('PAU_u.bflyt', 'PAU_button_RIGHT_02_01'): -14.0}
# wider boxes where the English just misses the JP and the USA one alike: (arc, layout, pane): width
WIDE = {('EXT_option_l.arc', 'list.bflyt', 'TextBox_00'): 130.0,
        ('TKB_senseki_l.arc', 'TKB_senseki_l.bflyt', 'sentouryoku'): 110.0}
HEAD_WIDTH = 160.0   # the heading box of the lower screens: 125 in most, 150 and 160 where the USA layouts widened it


def japanese_left(data):
    return sum(JA(t.text) for t in bflyt.text_boxes(data) + list(bflyt.part_text_boxes(data).values()))


def usa_layouts(n, arc, a):
    """The USA screens are laid out anew for English: boxes wider and moved, plates longer, some pictures split.
    Lay that arrangement into the JP arc. A layout 1.6.0 left as it was in 1.0 is taken from the USA game whole
    (the overlay's, else the base arc's), with the pictures only it has and its moving parts; in a layout
    1.6.0 changed, each text box 1.6.0 left alone takes the USA box's place. Returns (whole, boxes,
    names of the layouts taken whole)."""
    def files(p):
        return {f.name: f.data for f in sarc.parse(read(p)).files} if os.path.exists(p) else {}
    usa = os.path.join(romfs(a.dbz_usa, 'base'), 'data_n3ds')
    base, over = files(os.path.join(usa, 'layout', n)), files(os.path.join(usa, 'layout_eng', n))
    first = files(os.path.join(romfs(a.dbz_jp, 'base'), 'data_n3ds', 'layout', n))
    have = {f.name: f for f in arc.files}
    whole = placed = 0
    entire = set()
    added = []
    for f in list(arc.files):
        new = over.get(f.name) or base.get(f.name)
        if not f.name.endswith('.bflyt') or new is None or new == f.data:
            continue
        lay = f.name.split('/')[-1]
        if f.data == first.get(f.name) and lay not in KEEP and not bflyt.groups(f.data) - bflyt.groups(new):
            for pic in bflyt.pictures(new):
                pic = 'timg/' + pic
                data = over.get(pic) or base.get(pic)
                if pic not in have and data:
                    have[pic] = sarc.SarcFile(pic, data)
                    added.append(have[pic])
                elif pic in over and pic in have and \
                        bflim.decode(over[pic])[:2] != bflim.decode(have[pic].data)[:2]:
                    have[pic].data = over[pic]
                elif not data and pic not in have:
                    sys.exit('%s: the USA %s names a picture nobody has: %s' % (n, lay, pic))
            old = f.data
            f.data = bflyt.keep_frames(new, old)   # 0 in the overlays, and the window's frame is gone then (seen)
            if f.name in over and f.name in base and japanese_left(new) and not japanese_left(base[f.name]):
                # the staff roll: its overlay is the Japanese list and the English one is the base arc's, with more pages.
                # 1.6.0 turns the Japanese pages and stands still on the first of the USA ones (seen 2026-12-15), so the
                # pages stay and the same numbered boxes take the USA text, with the Japanese one's empty last lines
                theirs = bflyt.part_text_boxes(base[f.name])
                f.data = bflyt.set_part_texts(f.data, {
                    k: theirs[k].text.strip().replace('\xf1', 'n') + '\n' * (len(t.text) - len(t.text.rstrip('\n')))
                    for k, t in bflyt.part_text_boxes(f.data).items()
                    if JA(t.text) and k in theirs and (lay, k) not in OTHER_CREDIT})
            if lay in STAY:
                f.data = bflyt.keep_panes(f.data, old)
                f.data = bflyt.move(f.data, {p: x for (one, p), x in MOVED.items() if one == lay})
            entire.add(f.name)
            whole += 1
            for g in arc.files:   # its moving parts: anim/<layout>_*.bflan
                if g.name.startswith('anim/' + lay[:-6] + '_') or g.name == 'anim/' + lay[:-6] + '.bflan':
                    if g.data == first.get(g.name) and g.name in base:
                        g.data = base[g.name]
            continue
        if lay in KEEP or f.name not in first:
            continue
        old = {m[1]: m for m in bflyt.panes(first[f.name])}
        theirs = {m[1]: m for m in bflyt.panes(new)}
        buf = {t.pane: t.buf_bytes for t in bflyt.text_boxes(new)}
        places = {}
        for kind, name, parent, pos in bflyt.panes(f.data):
            if kind != 'txt1' or name not in old or name not in theirs:
                continue
            if old[name][:3] != (kind, name, parent) or theirs[name][:3] != (kind, name, parent):
                continue
            here, there = bflyt.place(f.data, pos), bflyt.place(new, theirs[name][3])
            if here == bflyt.place(first[f.name], old[name][3]) and here != there:
                places[name] = (there, buf[name])
        if places:
            f.data = bflyt.set_places(f.data, places)
            placed += len(places)
    if added:   # the archive's name table is made anew; its files lie in the order of their names' hashes
        arc.files = sorted(arc.files + added, key=lambda g: sarc.name_hash(g.name, arc.key))
        arc.orig_data_offset = None
        for g in arc.files:
            g.attr = None
    return whole, placed, entire


def fit_boxes(arcs, original, a):
    """For every text box whose text was changed: take the USA layout's width where it is wider (the USA base
    layouts widen some boxes for English), then break lines that are still too wide between words, measured with
    Dragon Ball's layout font. Returns the number of boxes changed."""
    font = layouts_en.Font(read(jp_file(a.dbz_jp, 'data_n3ds/layout/FOT-NewRodinProDB.bffnt')))
    usa = romfs(a.dbz_usa, 'base')
    fitted = 0
    for n, entry in arcs.items():
        usa_w = {}
        for d in ('layout', 'layout_eng'):
            p = os.path.join(usa, 'data_n3ds', d, n)
            if os.path.exists(p):
                for g in sarc.parse(read(p)).files:
                    if g.name.endswith('.bflyt'):
                        for t in bflyt.text_boxes(g.data):
                            usa_w[(g.name, t.pane)] = max(usa_w.get((g.name, t.pane), 0), t.width)
        for f in entry[0].files:
            if not f.name.endswith('.bflyt'):
                continue
            before = {t.pane: t.text for t in bflyt.text_boxes(original[n][f.name])}
            widths, texts, sizes = {}, {}, {}
            roomy = bflyt.grow_buffers(f.data, 66)   # what the USA base layouts give such a box
            if roomy != f.data:
                f.data, entry[1] = roomy, True
            for t in bflyt.text_boxes(f.data):
                width = t.width
                if usa_w.get((f.name, t.pane), 0) > width:
                    # also for boxes filled at run time: the game breaks a line wider than its box (the character
                    # select's hint ticker, 409 wide in JP and 500 in USA, showed its last word on a second line)
                    width = widths[t.pane] = usa_w[(f.name, t.pane)]
                if f.name.endswith('/head.bflyt') and t.pane == 'TextBox_00' and width < HEAD_WIDTH:
                    width = widths[t.pane] = HEAD_WIDTH
                if (f.name.split('/')[-1], t.pane) in TICKERS:
                    widths[t.pane] = TICKERS[(f.name.split('/')[-1], t.pane)]
                key = (n, f.name.split('/')[-1], t.pane)
                if key in WIDE:
                    width = widths[t.pane] = WIDE[key]
                if t.text == before.get(t.pane) or not t.text:
                    continue
                # a box one line high is left whole: such lines scroll as tickers (the character select's hint
                # line, seen 2026-12-09: broken, its second line showed under the first)
                # ... but where its line is wider than the box by less than 40 %, smaller letters (the 3DS breaks a
                # wide line inside the box: the result screen's points label, seen 2026-12-09)
                if t.height < 1.5 * t.size_y:
                    k = width / max(1, font.width(t.text, t.size_x))
                    if 0.6 <= k < 1.0:
                        sizes[t.pane] = (t.size_x * k * 0.97, t.size_y * k * 0.97)
                    continue
                if ' ' in t.text and font.width(t.text, t.size_x) > width:
                    new = wrap(font, t.text, width, t.size_x)
                    # more lines than the box is high: smaller letters (each line takes about size y), re-broken
                    k = 1.0
                    while new.count('\n') + 1 > max(1, int(t.height / (t.size_y * k) + 0.25)) and k > 0.6:
                        k -= 0.05
                        new = wrap(font, t.text, width, t.size_x * k)
                    if k < 1.0:
                        sizes[t.pane] = (t.size_x * k, t.size_y * k)
                    if new != t.text:
                        texts[t.pane] = new
            small = {}
            for k, t in bflyt.part_text_boxes(f.data).items():
                room = CREDIT_ROOM.get((f.name.split('/')[-1], k.split('/')[-1]))
                wide = room and max(font.width(line, t.size_x) for line in t.text.split('\n'))
                if room and wide > room:
                    small[k] = (t.size_x * room / wide, t.size_y)
            if small:
                f.data = bflyt.set_part_sizes(f.data, small)
            if widths:
                f.data = bflyt.widen(f.data, widths)
            if sizes:
                f.data = bflyt.set_sizes(f.data, sizes)
            if texts:
                f.data = bflyt.set_texts(f.data, texts)
            if widths or texts or sizes:
                entry[1] = True
                fitted += len(set(widths) | set(texts))
    return fitted


def our_boxes(arcs, by_id):
    """Lay layouts_dbz.txt's English into the boxes still Japanese; returns how many."""
    import grtx
    table = {}
    for line in open(LAYOUT_TABLE, encoding='utf-8'):
        line = line.rstrip('\n')
        if line and not line.startswith('#'):
            key, _, value = line.partition('|')
            if value.startswith('@') or value.startswith('#'):
                e = by_id.get(grtx.label_hash(value[1:]) if value[0] == '@' else int(value[1:], 16))
                if not e:
                    sys.exit('layouts_dbz.txt: no USA English for ' + value)
                value = e[1].replace('^n;', '\n')
            else:
                value = value.replace('\\n', '\n')
            table[key] = value
    done = 0
    for n, entry in arcs.items():
        for f in entry[0].files:
            if not f.name.endswith('.bflyt'):
                continue
            lay = f.name.split('/')[-1]
            top = {t.pane: table[lay + ':' + t.pane] for t in bflyt.text_boxes(f.data)
                   if JA(t.text) and lay + ':' + t.pane in table}
            parts = {k: table[lay + ':' + k] for k, t in bflyt.part_text_boxes(f.data).items()
                     if JA(t.text) and lay + ':' + k in table}
            if top:
                f.data = bflyt.set_texts(f.data, top)
            if parts:
                f.data = bflyt.set_part_texts(f.data, parts)
            if top or parts:
                entry[1] = True
                done += len(top) + len(parts)
    return done


def pictures(a, report):
    usa = os.path.join(romfs(a.dbz_usa, 'base'), 'data_n3ds', 'layout_eng')
    pics = boxes = shared = localized_n = whole = placed = 0
    skipped = []
    import build_english
    import grtx
    by_id, by_text = build_english.official(a.dbz_usa)
    norm = lambda t: ''.join(t.replace('^n;', '').split())
    english_of = {}   # a message-table string's Japanese (spaces and breaks left out) -> its USA English
    for t, e in by_text.items():
        if '^' not in e.replace('^n;', '') and not e.startswith('['):
            english_of.setdefault(norm(t), e.replace('^n;', '\n'))
    arcs = {}         # arc name -> (parsed JP arc, changed)
    original = {}     # arc name -> {layout name: the JP bytes}
    learned = {}      # (picture name, JP bytes) -> the English bytes laid over it in an arc with a USA overlay
    for n in jp_layout_arcs(a.dbz_jp):
        arc = sarc.parse(read(jp_file(a.dbz_jp, 'data_n3ds/layout/' + n)))
        original[n] = {f.name: f.data for f in arc.files if f.name.endswith('.bflyt')}
        got = usa_layouts(n, arc, a)
        arcs[n] = [arc, any(got[:2])]
        whole += got[0]
        placed += got[1]
        # text boxes: the USA overlay's layout first, then the USA base layout (it has English in some panes too)
        english_u = {}    # layout name -> pane -> English (the overlay's wins)
        localized = {}    # layout name -> pane ('part/pane' inside part panes) -> English from its LocalizeID
        for d in (os.path.join(romfs(a.dbz_usa, 'base'), 'data_n3ds', 'layout'), usa):
            if os.path.exists(os.path.join(d, n)):
                for g in sarc.parse(read(os.path.join(d, n))).files:
                    if g.name.endswith('.bflyt'):
                        english_u.setdefault(g.name, {}).update(
                            {t.pane: t.text for t in bflyt.text_boxes(g.data) if t.text and not JA(t.text)})
                        for pane, label in bflyt.localize_ids(g.data).items():
                            e = by_id.get(grtx.label_hash(label))
                            if e and '^' not in e[1].replace('^n;', ''):
                                localized.setdefault(g.name, {})[pane] = e[1].replace('^n;', '\n')
        # a box 1.6.0 gave another text keeps out of the USA layout's: the record screen's internet record stands in the box
        # that was the power level's in 1.0 (seen 2026-12-15)
        first = os.path.join(romfs(a.dbz_jp, 'base'), 'data_n3ds', 'layout', n)
        if os.path.exists(first):
            old = {g.name: g.data for g in sarc.parse(read(first)).files if g.name.endswith('.bflyt')}
            for name, data in original[n].items():
                if name not in old or old[name] == data:
                    continue
                was = {t.pane: t.text for t in bflyt.text_boxes(old[name])}
                for t in bflyt.text_boxes(data):
                    if t.pane in was and was[t.pane] != t.text:
                        localized.get(name, {}).pop(t.pane, None)
                        english_u.get(name, {}).pop(t.pane, None)
        # the USA program's LocalizeID pass, done here: panes (part overrides included) still Japanese
        for f in arc.files:
            loc = localized.get(f.name)
            # the main menu's boxes are in another order than the USA one's (1.6.0 put Extreme Survival in row 4,
            # seen 2026-12-09); they take the message match and layouts_dbz.txt instead
            if not loc or f.name.endswith('mainmenu_u.bflyt'):
                continue
            # a box whose Japanese is word for word a message string keeps that string's English (later): the
            # USA main menu's labels are in another order than the JP boxes (seen 2026-12-09: Battle Mode showed
            # the versus description)
            # a USA layout taken whole: every box with a label, also where a sample stands in it ("Normal123")
            top = {t.pane: loc[t.pane] for t in bflyt.text_boxes(f.data) if t.pane in loc and t.text != loc[t.pane]
                   and (f.name in got[2] or JA(t.text) and norm(t.text) not in english_of)}
            parts = {k: loc[k] for k, t in bflyt.part_text_boxes(f.data).items()
                     if k in loc and t.text != loc[k] and (f.name in got[2] or JA(t.text))}
            if top:
                f.data = bflyt.set_texts(f.data, top)
            if parts:
                f.data = bflyt.set_part_texts(f.data, parts)
            if top or parts:
                arcs[n][1] = True
                localized_n += len(top) + len(parts)
        for f in arc.files:
            if f.name in english_u:
                english = english_u[f.name]
                texts = {t.pane: english[t.pane] for t in bflyt.text_boxes(f.data)
                         if JA(t.text) and t.pane in english}
                if texts:
                    f.data = bflyt.set_texts(f.data, texts)
                    arcs[n][1] = True
                    boxes += len(texts)
        if not os.path.exists(os.path.join(usa, n)):
            continue
        files_u = {f.name: f.data for f in sarc.parse(read(os.path.join(usa, n))).files}
        over = {k: v for k, v in files_u.items() if k.endswith('.bflim')}
        for f in arc.files:
            new = over.get(f.name)
            if new is None or new == f.data:
                continue
            if len(new) != len(f.data):
                # same name, another pixel format: re-encode the USA picture in the JP one's format and header
                wu, hu, rgba = bflim.decode(new)
                if (wu, hu) != bflim.decode(f.data)[:2]:
                    continue
                try:
                    new = bflim.encode(f.data, rgba)
                except ValueError:  # a JP format bflim.encode does not write yet
                    skipped.append(f.name)
                    continue
            learned.setdefault((f.name, f.data), set()).add(new)
            f.data = new
            arcs[n][1] = True
            pics += 1
    # the same JP picture elsewhere (the arcs new in 1.6.0, or an overlay that leaves it out) takes the same English,
    # when the overlays agree on one
    # (by its bytes); else, when every overlay gives the picture's name one and the same English and the sizes
    # match, that English (the 1.6.0 arcs' button hints are other bytes of the same pictures: checked 2026-12-09)
    by_name, english = {}, set()
    for (name, _), got in learned.items():
        by_name.setdefault(name, set()).update(got)
        english.update(got)
    for n, entry in arcs.items():
        for f in entry[0].files:
            if f.data in english:
                continue
            got = learned.get((f.name, f.data))
            if got and len(got) == 1:
                f.data = next(iter(got))
            elif len(by_name.get(f.name, ())) == 1:
                new = next(iter(by_name[f.name]))
                wu, hu, rgba = bflim.decode(new)
                if (wu, hu) != bflim.decode(f.data)[:2]:
                    continue
                if len(new) != len(f.data):
                    try:
                        new = bflim.encode(f.data, rgba)
                    except ValueError:
                        continue
                f.data = new
            else:
                continue
            entry[1] = True
            shared += 1
    # text boxes still Japanese whose text is, word for word, a message-table string: that string's USA English
    # (the USA program fills these panes at run time; the JP program leaves the layout's own text)
    matched = 0
    for n, entry in arcs.items():
        for f in entry[0].files:
            if f.name.endswith('.bflyt'):
                texts = {t.pane: english_of[norm(t.text)] for t in bflyt.text_boxes(f.data)
                         if JA(t.text) and norm(t.text) in english_of}
                if texts:
                    f.data = bflyt.set_texts(f.data, texts)
                    entry[1] = True
                    matched += len(texts)
    ours = our_boxes(arcs, by_id)
    fitted = fit_boxes(arcs, original, a)
    rows = mode_rows(arcs, a)
    title_credits(arcs, a)
    written = 0
    for n, (arc, changed) in arcs.items():
        if not changed:
            continue
        out = arc.build()
        if [g.name for g in sarc.parse(out).files] != [g.name for g in arc.files]:
            sys.exit(n + ': rebuilt arc reads back wrong')
        write(a.out, 'data_n3ds/layout/' + n, out)
        written += 1
    report.append('USA layouts taken whole %d, text boxes put in their USA place elsewhere %d' % (whole, placed))
    report.append('layout pictures %d from the overlays and %d the same elsewhere (%d left: format not written yet), '
                  'new mode rows %d, text boxes %d by LocalizeID, %d from USA layouts, %d by message text and %d from '
                  'layouts_dbz.txt (%d widened or broken between words), in %d arcs'
                  % (pics, shared, len(skipped), rows, localized_n, boxes, matched, ours, fitted, written))


def read_story_table():
    out = {}
    if os.path.exists(STORY_TABLE):
        for line in open(STORY_TABLE, encoding='utf-8'):
            line = line.rstrip('\n')
            if line and not line.startswith('#'):
                k, _, v = line.partition('|')
                out[k] = v
    return out


def story(a, report):
    jd = os.path.join(romfs(a.dbz_jp, 'base'), 'data_n3ds', 'Story', 'Text', 'jpn')
    ud = os.path.join(romfs(a.dbz_usa, 'base'), 'data_n3ds', 'Story', 'Text', 'eng')
    ours = read_story_table()
    packs = {}
    by_name = {}
    for n in sorted(os.listdir(jd)):
        jdata, udata = read(os.path.join(jd, n)), read(os.path.join(ud, n))
        J = atf.parse(fpac.get_file(jdata, 'string.atf')).rows
        E = dict(atf.parse(fpac.get_file(udata, 'string.atf')).rows)
        packs[n] = (jdata, udata, J, E)
        for label, t in J:
            if label.startswith('NAME_') and label in E:
                by_name.setdefault(t, E[label])
    rows_total = from_ours = from_name = 0
    for n, (jdata, udata, J, E) in packs.items():
        new = atf.Atf()
        for label, t in J:
            if label in E:
                e = E[label]
            elif label in ours:
                e, from_ours = ours[label], from_ours + 1
            elif label.startswith('NAME_') and t in by_name:
                e, from_name = by_name[t], from_name + 1
            else:
                sys.exit('%s %s: no English' % (n, label))
            new.rows.append((label, e))
        font_data = fpac.get_file(udata, 'font.abc')
        sf = storyfont.StoryFont(font_data)
        # only what our rows add: the USA English itself uses some codes the table maps to glyph 0
        lack = set(sf.missing(''.join(e for _, e in new.rows))) - set(sf.missing(''.join(E.values())))
        if lack:
            sys.exit('%s: the English story font lacks %r' % (n, ''.join(lack)))
        out = fpac.replace_file(jdata, 'string.atf', new.build())
        out = fpac.replace_file(out, 'font.abc', font_data)
        back = atf.parse(fpac.get_file(out, 'string.atf')).rows
        if [tuple(r) for r in back] != [tuple(r) for r in new.rows]:
            sys.exit(n + ': story text reads back wrong')
        write(a.out, 'data_n3ds/Story/Text/jpn/' + n, out)
        rows_total += len(new.rows)
    report.append('story %d packs, %d rows (%d ours, %d by speaker name)' % (len(packs), rows_total, from_ours,
                                                                              from_name))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--dbz-jp', required=True)
    ap.add_argument('--dbz-usa', required=True)
    ap.add_argument('--out', required=True)
    a = ap.parse_args(argv)
    report = []
    packs_and_font(a, report)
    pictures(a, report)
    story(a, report)
    print('== dbz extra files:', '; '.join(report))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

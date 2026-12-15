"""Build English replacement RomFS files for One Piece: Great Pirate Colosseum (JP 1.1.0) from the player's dumps.

    python tools/formats/build_english.py --op <op-jp folder> [--dbz-jp <dbz-jp folder>] [--dbz-usa <dbz-usa folder>] --out <folder>
        [--review <file.tsv>] [--no-official] [--no-glyphs]

    <op-jp folder>   holds base/ and update/ as extracted by the project's ROM tools (each with c0/romfs)
    <dbz-usa folder> holds base/ of DRAGON BALL Z Extreme Butoden USA (optional; official English for Dragon Ball's
                     own table only)
    <folder>         gets 000400000018EA00/romfs/... laid out for an emulator's mods folder

What it writes (only the files that change):
    000400000018EA00/romfs/data_n3ds/gr/gr_johchu_jpn.pac   the menu and system message table, in English
The game stays in its Japanese language setting; the Japanese table is replaced, so every screen that reads it
shows English. Strings without English stay Japanese.

One Piece's files never depend on an optional dump: two players whose text packs differ never meet online. Its
English comes from 1 and 3 and its glyphs from its own files; a string that has neither, or that only the USA dump
could supply, is a PROBLEM and the build fails (test_same_english.py compares whole builds).

Where each English string comes from, in this order (the first that has one wins; 3 only in the areas
names, menus and system of text/en/areas.txt):
  1. our tables text/en/{names,menus,system,shared}.txt and the rest (our own English, keyed by string id);
  2. Dragon Ball only: official English from the DBZ USA dump: same string id and the same Japanese text in DBZ
     USA's own Japanese table, or else the same Japanese text under another id;
  3. One Piece's own leftover English table (gr_johchu_eng.pac, from BlazBlue) for the ids in
     text/en/blazblue_ok.txt that were checked to say the same thing.
Nothing of the games' text is kept in git: official English is read from the dumps at build time.

The 28-pixel Japanese glyph table lacks some Latin characters (the apostrophe among them); the builder adds the
ones the English needs, with metrics from One Piece's own leftover English glyph table (for Dragon Ball: of
the USA dump first), see glyphs.py. --no-glyphs replaces those characters instead.

Afterwards it parses the written file back with the format tools, checks that every string left untouched is
byte-identical to the original and that the English is there, and prints coverage by area.
"""
import argparse
import collections
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fontmap  # noqa: E402
import fpac  # noqa: E402
import glyphs  # noqa: E402
import grtx  # noqa: E402
import layouts_en  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
TEXT = os.path.join(HERE, '..', '..', 'text', 'en')
OP_TITLE = '000400000018EA00'
PACK = 'data_n3ds/gr/gr_johchu_%s.pac'
TABLES = ('names.txt', 'menus.txt', 'system.txt', 'shared.txt')
# the rest of the One Piece table (Build a Pirate Crew, descriptions); read when present
EXTRA_OP_TABLES = ('crew.txt', 'descriptions.txt')
# official and leftover English is used only in the areas we translate; elsewhere (Build a Pirate Crew traits,
# items, titles...) a few matching words would mix English into Japanese sentences and crew titles (made of
# word pieces), and some do not fit (one title word has an unrelated Dragon Ball translation)
AREAS = ('names', 'menus', 'system')
# kana and kanji; the middle dot U+30FB counts as punctuation (English may use it as a bullet)
JAPANESE = re.compile('[\\u3040-\\u30fa\\u30fc-\\u30ff\\u3400-\\u9fff\\uff66-\\uff9f]')
# used only with --no-glyphs, or when no glyph table has the character
FALLBACK = {"'": '', '"': '”', '&': '＆', '*': '※', '<': '《', '>': '》', 'é': 'e',
            '#': 'No.', '[': '(', ']': ')', '~': '-', '@': 'at'}


# The message text is drawn with the game's own font (romfs/font/font.bcfna + FontTex_00.hip), not with
# pictures of the glyph table: a character missing from that font is not drawn whatever the table says.
# Checked in the running game with a test line: ' # * ‘ invisible, " drawn as a tick; ’ & [ ] “ ” ＆ drawn.
DRAWABLE = {"'": '’', '#': 'No.', '*': '※'}


# Dragon Ball is drawn with the USA message font (dbz_english.py lays it in), which has every ASCII character at its own
# width and ’ “ ” as wide as a Japanese letter; its layout font has ' and " but a '?' for “ « » — (seen 2026-12-15).
ASCII_DBZ = str.maketrans({'’': "'", '‘': "'", '“': '"', '”': '"', '«': '"', '»': '"', '—': '-'})


def drawable(text):
    out, left = [], True
    for ch in text:
        if ch == '"':
            out.append('“' if left else '”')
            left = not left
        else:
            out.append(DRAWABLE.get(ch, ch))
    return ''.join(out)


def read_table(name):
    out = {}
    with open(os.path.join(TEXT, name), encoding='utf-8') as f:
        for n, line in enumerate(f, 1):
            line = line.rstrip('\n')
            if not line or line.startswith('#'):
                continue
            m = re.match(r'([0-9a-f]{8})\|(.*)$', line)
            if not m:
                raise SystemExit('%s:%d: expected <id>|<English>' % (name, n))
            out[int(m.group(1), 16)] = m.group(2).replace('\\n', '\n')
    return out


def read_ids(name):
    with open(os.path.join(TEXT, name), encoding='utf-8') as f:
        return {int(l.split('|')[0], 16): (l.strip().split('|') + [''])[1]
                for l in f if re.match(r'[0-9a-f]{8}', l)}


MARKUP = re.compile(r'\^[a-zA-Z][^;]*;')
BREAK = re.compile(r'\^n;?|\n')


def read_wraps(game):
    """text/en/wrap.txt: [(width, ids)] for one game; ids from `<id>` or `@<table>:<section>` (a `# --- <section>`
    block of one of our tables)."""
    out = []
    with open(os.path.join(TEXT, 'wrap.txt'), encoding='utf-8') as f:
        for line in f:
            line = line.rstrip('\n')
            if not line or line.startswith('#'):
                continue
            g, what, width = line.split('|')[:3]
            if g != game:
                continue
            if what.startswith('@'):
                table, _, section = what[1:].partition(':')
                ids, cur = [], None
                for l in open(os.path.join(TEXT, table), encoding='utf-8'):
                    if l.startswith('# --- '):
                        cur = l[6:].strip()
                    elif cur == section and re.match(r'[0-9a-f]{8}\|', l):
                        ids.append(int(l[:8], 16))
                if not ids:
                    raise SystemExit('wrap.txt: no ids in %s' % what)
            else:
                ids = [int(what, 16)]
            out.append((float(width), ids))
    return out


def wrap_words(width_of, text, width):
    """Break each line of `text` wider than `width` between words, with the game's ^n; (its own breaks kept)."""
    out = []
    lines = BREAK.split(text)
    if all(width_of(MARKUP.sub('', line)) <= width for line in lines):
        return text
    for line in lines:
        cur = ''
        for word in line.split(' '):
            trial = word if not cur else cur + ' ' + word
            if cur and width_of(MARKUP.sub('', trial)) > width:
                out.append(cur)
                cur = word
            else:
                cur = trial
        out.append(cur)
    return '^n;'.join(out)


def apply_wraps(game, english, args):
    """Put line breaks between words into the strings of wrap.txt, measured with One Piece's LayoutFont at size 1
    (the gallery box breaks where a line passes 14.0 of it: seen 2026-12-10). Returns how many changed."""
    wraps = read_wraps(game) if os.path.exists(os.path.join(TEXT, 'wrap.txt')) else []
    if not wraps:
        return 0
    font = layouts_en.Font(read_romfs_file(args.op, 'data_n3ds/layout/LayoutFont.bffnt'))
    changed = 0
    for width, ids in wraps:
        for i in ids:
            if i in english:
                new = wrap_words(lambda t: font.width(t, 1.0), english[i], width)
                if new != english[i]:
                    english[i] = new
                    changed += 1
    return changed


def read_romfs_file(game, rel):
    for part in ('update', 'base'):
        p = os.path.join(game, part, 'c0', 'romfs', *rel.split('/'))
        if os.path.exists(p):
            with open(p, 'rb') as f:
                return f.read()
    raise SystemExit('%s: no %s' % (game, rel))


def read_limits(game):
    """text/en/limits.txt: {id: (most characters, where)} for one game."""
    out = {}
    with open(os.path.join(TEXT, 'limits.txt'), encoding='utf-8') as f:
        for line in f:
            if re.match(r'[0-9a-f]{8}\|', line):
                i, most, g, where = line.rstrip('\n').split('|', 3)
                if g == game:
                    out[int(i, 16)] = (int(most), where)
    return out


def romfs(game, part):
    return os.path.join(game, part, 'c0', 'romfs')


def load_pack(path):
    with open(path, 'rb') as f:
        data = f.read()
    return data, grtx.parse(fpac.get_file(data, grtx.TEXT_PATH))


def pick_pack(game, lang):
    for part in ('update', 'base'):
        p = os.path.join(romfs(game, part), PACK % lang)
        if os.path.exists(p):
            return p
    return None


def official(dbz_usa):
    """(by id, by Japanese text) English of the DBZ USA dump; placeholders like '[LABEL' are skipped."""
    pj, pe = pick_pack(dbz_usa, 'jpn'), pick_pack(dbz_usa, 'eng')
    if not pj or not pe:
        raise SystemExit('DBZ USA dump: no gr_johchu_jpn.pac / gr_johchu_eng.pac under ' + dbz_usa)
    uj, ue = load_pack(pj)[1].strings, load_pack(pe)[1].strings
    by_id, by_text = {}, {}
    for i, t in uj.items():
        e = ue.get(i)
        if not e or e.startswith('[') or not e.strip():
            continue
        by_id[i] = (t, e)
        by_text.setdefault(t, collections.Counter())[e] += 1
    return by_id, {t: c.most_common(1)[0][0] for t, c in by_text.items()}


def glyph_donors(*games):
    donors = []
    for game, lang in ((g, 'eng') for g in games):
        p = game and pick_pack(game, lang)
        if p:
            donors.append(glyphs.parse(fpac.get_file(load_pack(p)[0], grtx.GLYPH_PATH)))
    return donors


def line_width(abc, text):
    """Widest line in pixels with this glyph table (markup like ^mOK; counted as nothing)."""
    adv = {chr(g.code): g.advance for g in abc.glyphs}
    lines = [re.sub(r'\^[a-zA-Z][^;]*;', '', line) for line in re.split(r'\^n;?|\n', text)]
    return max(sum(adv.get(ch, abc.size) for ch in line) for line in lines)


GAMES = {
    # name: (title id, tables of our English, areas file, areas where official/leftover English is used)
    'op': ('000400000018EA00', TABLES + EXTRA_OP_TABLES, 'areas.txt', AREAS),
    'dbz': ('0004000000163C00', ('dbz.txt',), 'areas_dbz.txt', None),
}


def build_game(name, game, args, op_jp, by_id, by_text, bb, bb_ok, donors):
    """Build the English message pack of one game; returns the number of problems."""
    title, tables, areas_file, areas_ok = GAMES[name]
    src_path = pick_pack(game, 'jpn')
    if not src_path:
        raise SystemExit('%s dump: no %s under %s' % (name, PACK % 'jpn', game))
    pack, table = load_pack(src_path)
    jp = dict(table.strings)
    area = read_ids(areas_file)

    ours = {}
    for t in tables:
        if not os.path.exists(os.path.join(TEXT, t)):
            continue
        for i, e in read_table(t).items():
            if i not in jp:
                raise SystemExit('%s: id %08x is not in the %s table' % (t, i, name))
            ours[i] = e
    shared = {}
    if name == 'dbz' and op_jp:
        # strings the Dragon Ball table shares with One Piece (same id, same Japanese): One Piece's English
        for t in TABLES + EXTRA_OP_TABLES:
            if not os.path.exists(os.path.join(TEXT, t)):
                continue
            for i, e in read_table(t).items():
                if i in jp and op_jp.get(i) == jp[i] and i not in ours:
                    shared[i] = e

    # One Piece must come out the same with and without the optional dumps: the USA dump is only looked at to say
    # which string has no English of ours
    optional = []
    if name == 'op':
        optional = [i for i, t in jp.items() if area.get(i) in areas_ok and i not in ours and
                    ((i in by_id and by_id[i][0] == t) or t in by_text)]
        by_id, by_text = {}, {}

    english, source = {}, {}
    for i, t in jp.items():
        if i in ours:
            english[i], source[i] = ours[i], 'ours'
        elif areas_ok is not None and area.get(i) not in areas_ok:
            source[i] = 'latin' if not JAPANESE.search(t) else 'japanese'
        elif i in by_id and by_id[i][0] == t:
            english[i], source[i] = by_id[i][1], 'official'
        elif t in by_text:
            english[i], source[i] = by_text[t], 'official'
        elif i in shared:
            english[i], source[i] = shared[i], 'ours'
        elif i in bb_ok and bb.get(i) and (name == 'op' or op_jp.get(i) == t):
            english[i], source[i] = bb[i], 'blazblue'
        elif not JAPANESE.search(t):
            source[i] = 'latin'
        else:
            source[i] = 'japanese'

    # labels the table lacks that our app looks up (text/en/<game>_added.txt: <label>|@<label it copies>); the
    # game's own program never asks for them
    added_path = os.path.join(TEXT, name + '_added.txt')
    if os.path.exists(added_path):
        for line in open(added_path, encoding='utf-8'):
            line = line.strip()
            if not line or line.startswith('#'):
                continue
            label, _, value = line.partition('|')
            i, src = grtx.label_hash(label), grtx.label_hash(value.lstrip('@'))
            if i in jp or src not in english:
                raise SystemExit('%s: %s is in the table already, or %s has no English'
                                 % (added_path, label, value))
            english[i], source[i], jp[i] = english[src], 'added', jp[src]

    # characters the game's message font cannot draw (checked in the running game: ' # * and the left single
    # quote are not drawn, a straight " comes out as a tick) become ones it draws
    for i, e in english.items():
        english[i] = e.translate(ASCII_DBZ) if name == 'dbz' else drawable(e)

    # boxes that break a long line between any two letters: break ours between words first (text/en/wrap.txt)
    wrapped = apply_wraps(name, english, args)

    # characters: the Japanese glyph table must have every character we write
    abc = glyphs.parse(fpac.get_file(pack, grtx.GLYPH_PATH))
    if ord('’') not in abc.codes():
        glyphs.add_like(abc, '’', ',')
    have = {chr(c) for c in abc.codes()} | {'\n'}
    needed = sorted({ch for e in english.values() for ch in e} - have)
    added, replaced = [], []
    if needed and not args.no_glyphs:
        rest = needed
        for donor in donors:
            before = set(rest)
            rest = glyphs.add_glyphs(abc, donor, rest)
            added += sorted(before - set(rest))
        needed = rest
    # what no donor has and the message font draws anyway: an entry of the comma's width (Dragon Ball's table gets
    # its comma from a donor, so not before; without this every ' of its English was lost)
    for ch in [c for c in needed if name == 'dbz' and c in '\'"#*<>[]~@']:
        if ord(',') in abc.codes():
            glyphs.add_like(abc, ch, ',')
            needed = [c for c in needed if c != ch]
            added.append(ch)
    if needed:
        for i, e in english.items():
            english[i] = ''.join(ch if ch not in needed else FALLBACK.get(ch, '?') for ch in e)
        replaced = needed

    new_strings = dict(jp)
    new_strings.update(english)
    table.strings = new_strings
    new_pack = fpac.replace_file(pack, grtx.TEXT_PATH, table.build())
    if added:
        new_pack = fpac.replace_file(new_pack, grtx.GLYPH_PATH, abc.build())

    out_path = os.path.join(args.out, title, 'romfs', *(PACK % 'jpn').split('/'))
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, 'wb') as f:
        f.write(new_pack)

    # check: parse back with our tools
    back_pack, back = load_pack(out_path)
    problems = []
    if set(back.strings) != set(jp):
        problems.append('string ids changed')
    if name == 'op':
        for i in optional:
            problems.append('%08x has English only in the optional USA dump: write ours (text/en/shared.txt)' % i)
        for i in jp:
            if source[i] == 'japanese':
                problems.append('%08x has no English' % i)
    for i, t in jp.items():
        if back.strings.get(i) != english.get(i, t):
            problems.append('%08x reads back wrong' % i)
    for i, (most, where) in read_limits(name).items():
        if i in english and len(english[i]) > most:
            problems.append('%08x is %d characters, the game holds %d (%s)' % (i, len(english[i]), most, where))
    back_abc = glyphs.parse(fpac.get_file(back_pack, grtx.GLYPH_PATH))
    have = {chr(c) for c in back_abc.codes()} | {'\n'}
    for i, e in english.items():
        lost = set(e) - have
        if lost:
            problems.append('%08x uses characters without a glyph: %r' % (i, ''.join(sorted(lost))))
        if JAPANESE.search(e):
            problems.append('%08x: the English still has Japanese characters' % i)
    old = {e.name: e.data for e in fpac.parse(pack).entries}
    changed = {e.name for e in fpac.parse(back_pack).entries if e.data != old.get(e.name)}
    if changed - {'font.pac'}:
        problems.append('unexpected changed entries: %s' % sorted(changed))
    inner_old = {e.name: e.data for e in fpac.parse(fpac.get_file(pack, 'font.pac')).entries}
    for e in fpac.parse(fpac.get_file(back_pack, 'font.pac')).entries:
        if e.name != 'text.fontpac' and e.data != inner_old.get(e.name):
            problems.append('font.pac/%s changed' % e.name)

    # English much wider than the Japanese it replaces (same glyph table): to look at on screen
    wider = sorted(i for i, e in english.items() if line_width(back_abc, e) > 1.5 * line_width(back_abc, jp[i]))

    print('== %s: wrote %s' % (name, out_path))
    print('source table:', src_path)
    print('broken between words (text/en/wrap.txt): %d strings' % wrapped)
    print('glyphs added: %s' % (''.join(added) or 'none'), '| replaced: %s' % (''.join(replaced) or 'none'))
    per = collections.defaultdict(collections.Counter)
    for i in jp:
        per[area.get(i, '?')][source[i]] += 1
    cols = ('ours', 'official', 'blazblue', 'latin', 'japanese')
    print('%-22s %6s ' % ('area', 'total') + ' '.join('%9s' % c for c in cols) + '  english%')
    tot = collections.Counter()
    for a in sorted(per, key=lambda a: -sum(per[a].values())):
        c = per[a]
        n = sum(c.values())
        tot.update(c)
        print('%-22s %6d ' % (a, n) + ' '.join('%9d' % c[k] for k in cols) +
              '  %6.1f' % (100.0 * (n - c['japanese']) / n))
    n = sum(tot.values())
    print('%-22s %6d ' % ('all', n) + ' '.join('%9d' % tot[k] for k in cols) +
          '  %6.1f' % (100.0 * (n - tot['japanese']) / n))
    print('English more than 1.5 times as wide as its Japanese (look at these on screen): %d strings' % len(wider))

    if args.review:
        root, ext = os.path.splitext(args.review)
        with open('%s_%s%s' % (root, name, ext or '.tsv'), 'w', encoding='utf-8', newline='\n') as f:
            for i in sorted(jp):
                ratio = '%.2f' % (line_width(back_abc, english[i]) / max(1, line_width(back_abc, jp[i]))) \
                    if i in english else ''
                f.write('%08x\t%s\t%s\t%s\t%s\t%s\n' % (i, area.get(i, '?'), source[i], ratio,
                                                        jp[i].replace('\n', '\\n'),
                                                        english.get(i, '').replace('\n', '\\n')))
    for p in problems:
        print('PROBLEM', p)
    print('check:', 'ok' if not problems else '%d problems' % len(problems))
    return len(problems)


def narrow_apostrophe(game, out_romfs):
    """The message font gives ’ a cell as wide as a quote mark, so "demo’s" shows a gap: write the player's
    font/mapfile.bin with the cell of , for it."""
    for part in ('update', 'base'):
        p = os.path.join(romfs(game, part), 'font', 'mapfile.bin')
        if os.path.exists(p):
            break
    else:
        print('PROBLEM font/mapfile.bin not found')
        return 1
    with open(p, 'rb') as f:
        new = fontmap.narrow(f.read(), '’', ',')
    if new is None:
        print('PROBLEM mapfile.bin has no ’ or ,')
        return 1
    os.makedirs(os.path.join(out_romfs, 'font'), exist_ok=True)
    with open(os.path.join(out_romfs, 'font', 'mapfile.bin'), 'wb') as f:
        f.write(new)
    print('== message font: ’ narrowed to the width of , (font/mapfile.bin)')
    return 0


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--op', help='folder with base/ and update/ of One Piece JP')
    ap.add_argument('--dbz-jp', help='folder with base/ and update/ of DBZ Extreme Butoden JP')
    ap.add_argument('--dbz-usa', help='folder with base/ of DBZ Extreme Butoden USA (official English, Dragon Ball only)')
    ap.add_argument('--out', required=True)
    ap.add_argument('--review', help='write id, area, source, width ratio, Japanese and English side by side '
                                     '(one file per game, stays local)')
    ap.add_argument('--no-official', action='store_true', help='use only our tables')
    ap.add_argument('--no-glyphs', action='store_true', help='replace missing characters instead of adding glyphs')
    args = ap.parse_args(argv)
    if not args.op and not args.dbz_jp:
        ap.error('give --op and/or --dbz-jp')

    by_id, by_text = ({}, {}) if args.no_official or not args.dbz_usa else official(args.dbz_usa)
    bb_ok = set(read_ids('blazblue_ok.txt'))
    bb, op_jp = {}, {}
    if args.op:
        op_jp = load_pack(pick_pack(args.op, 'jpn'))[1].strings
        p = os.path.join(romfs(args.op, 'base'), PACK % 'eng')
        if not args.no_official and os.path.exists(p):
            bb = load_pack(p)[1].strings
    problems = 0
    if args.op:
        problems += build_game('op', args.op, args, op_jp, by_id, by_text, bb, bb_ok,
                               glyph_donors(args.op))
    if args.op:
        font = os.path.join(romfs(args.op, 'base'), 'data_n3ds', 'layout', 'LayoutFont.bffnt')
        with open(font, 'rb') as f:
            report, wide, lp = layouts_en.build(args.op, os.path.join(TEXT, 'layouts.txt'),
                                                os.path.join(args.out, GAMES['op'][0], 'romfs'), f.read(),
                                                os.path.join(TEXT, 'pictures.txt'),
                                                os.path.join(TEXT, 'layout_boxes.txt'))
        print('== op layouts and pictures: %d containers written' % len(report))
        for line in report:
            print('  ', line)
        print('labels wider than their box (look at these on screen): %d' % len(wide))
        for line in wide:
            print('  ', line)
        for line in lp:
            print('PROBLEM', line)
        print('check:', 'ok' if not lp else '%d problems' % len(lp))
        problems += len(lp)
        problems += narrow_apostrophe(args.op, os.path.join(args.out, GAMES['op'][0], 'romfs'))
    if args.dbz_jp:
        problems += build_game('dbz', args.dbz_jp, args, op_jp, by_id, by_text, bb, bb_ok,
                               glyph_donors(args.dbz_usa, args.op))
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))

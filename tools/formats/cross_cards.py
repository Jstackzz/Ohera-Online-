r"""Lay the bottom-screen cards a cross battle asks for into mods overlays, from the owner's dumps.

Why: on the VERSUS screen of a cross battle a program loads the local team's cards (docs\engine\CROSS.md); the
loader asks again every half second for ever when a file is missing. One Piece's program asks, for Dragon Ball
ids:

- a fighter in its cross-battle (EX) form: `Bottom/char/ch_P_<code>_EX.hip`; without that form (id below 500):
  `Bottom/char/ch_P_<code>.hip`;
- an assist (ids 0x19..0x9A): `Bottom/char/ch_A_<code>.hip`.

One Piece's files have none of them. Dragon Ball's own files have them (checked 2026-12-04 and 2026-12-09,
docs\formats\DBZ-TEXT.md section 7):

- `ch_P_<code>.hip`: all 25 fighters, in the Dragon Ball JP base (`data_n3ds/Bottom/char/`);
- `ch_P_<code>_EX.hip`: 21 fighters, in the 1.6.0 update only; BIL, BUJ, GKG and SGS have none. For those four this
  tool lays the plain card under the `_EX` name as a stand-in (the same size and format; marked in its report);
- `ch_A_<code>.hip`: 122 assists, 102 in the base and 20 more in the update (the update's copy is taken first);
- all in the same format as One Piece's own cards (`Bottom/op_char/char_B_<name>.hip`): HIP, ETC1A4 kind
  0x40000001.

The other way round (--op): Dragon Ball's program is the same source built with another game byte, and its
VERSUS card loader does not test that byte (docs\engine\CROSS.md), so for a One Piece guest it asks for
`Bottom/op_char/char_B_<name>.hip` and `char_A_<name>.hip`, which Dragon Ball's files lack (inferred from the
code notes; not seen in a run). With --op the tool copies One Piece's whole `Bottom/op_char/` (125 files, in the
One Piece JP base) into a Dragon Ball overlay.

Since round 30 it also lays Dragon Ball's other stages there, so a cross battle can be played on them
(docs\engine\CROSS.md, "The stages of a cross battle"). One Piece's files have three of Dragon Ball's sixteen
stages; the other thirteen are `data_n3ds/BG/<name>.bch` in the Dragon Ball JP base, `ucyuichi.bch` in its 1.6.0
update alone. They go to `BG/` of the One Piece overlay under their own names, and their names for our list of
stages, which no table of One Piece's has, into `cross-stages.txt` beside `romfs` (a line `<file>=<name>` each:
our own English, or with --dbz-usa that dump's own, label `Stage_Name<nn>` of its message table). A stage
whose file the dump lacks or has in another size is left out, and then the app offers none of the thirteen.

Since round 31 it lays the pictures of those thirteen stages too, for the app's own drawing of a cross battle's
stage select (Zakuro's stage_art.rs; docs/engine/CROSS.md, "The pictures of the stage select"): Dragon Ball's own
stage select has one picture a stage, `timg/stageSS<nn>.bflim` (nn the stage's place in its list, 352 x 184,
ETC1) in the layout archive `data_n3ds/layout/StageSelect_u.arc`, a SARC; the 1.6.0 update's copy has all
sixteen, the base's fifteen. They go to `cross-stage-pictures/<file>.bflim` beside `romfs`, as they are: outside
what the game reads and outside what two players compare, so a mods folder without them plays the same matches
and its list shows a plain plate on those rows.

The files are copied as they are; nothing of them is in git.

    python -I tools\formats\cross_cards.py --dbz-jp <game>\dbz-jp [--dbz-usa <game>\dbz-usa] [--op <game>\op-jp] --out <dir>

writes `<dir>\000400000018EA00\romfs\data_n3ds\Bottom\char\` (50 fighter cards + 122 assist cards = 172 files)
and, with --op, `<dir>\0004000000163C00\romfs\data_n3ds\Bottom\op_char\` (125 files). Use the same --out as
build_english.py, and `tools\build\make_play.py --english <dir>` copies them into Zakuro's mods folder; or point
a harness's `--data <d>` at a folder holding `mods\<title>` made from it.
"""
import argparse
import os
import shutil
import sys

ONE_PIECE = '000400000018EA00'
DRAGON_BALL = '0004000000163C00'
CARDS = 'data_n3ds/Bottom/char'
OP_CARDS = 'data_n3ds/Bottom/op_char'
STAGES = 'data_n3ds/BG'
# Dragon Ball's stages that One Piece's files do not have: the file's name, its place in Dragon Ball's own list of
# stages (from 1, the number in the label of its name) and its size (Zakuro's zakuro-fs cross.rs names the same)
OTHER_STAGES = [('iwaba', 1, 103400), ('kotou', 3, 123564), ('shigaichi', 4, 102204), ('tenkaich05', 5, 163688),
                ('shinden', 7, 98892), ('seishintoki', 8, 104760), ('nameck2', 9, 180616), ('nameckend', 10, 68432),
                ('kaiousei', 11, 88504), ('kaioushinkai', 12, 67496), ('hebi', 13, 98528),
                ('babidySpaceShip', 14, 56344), ('ucyuichi', 16, 105504)]
STAGE_NAMES = 'cross-stages.txt'
# Dragon Ball's own pictures of its stages: the archive, a picture's name in it by the stage's number, where they
# go beside romfs, and what one must be (width, height, format ETC1, laid on its side)
STAGE_PICTURES = 'data_n3ds/layout/StageSelect_u.arc'
STAGE_PICTURE = 'timg/stageSS%02d.bflim'
STAGE_PICTURE_FOLDER = 'cross-stage-pictures'
STAGE_PICTURE_IS = (352, 184, 10, 8)
# our own English for those stages (no game text): what the list says when the USA dump is not given, or has no
# name for one (the last stage came with the Japanese update only)
OUR_STAGE_NAMES = {'iwaba': 'Rocky Field', 'kotou': 'Lonely Island', 'shigaichi': 'City',
                   'tenkaich05': 'Martial Arts Tournament', 'shinden': 'The Lookout',
                   'seishintoki': 'Room of Spirit and Time', 'nameck2': 'Namek', 'nameckend': 'Dying Namek',
                   'kaiousei': "Kaio's Planet", 'kaioushinkai': 'World of the Kais', 'hebi': 'Serpent Road',
                   'babidySpaceShip': "Babidi's Ship", 'ucyuichi': 'Universe Tournament'}
HIP_KIND = b'\x01\x00\x00\x40'


def folder(game, part, rel):
    return os.path.join(game, part, 'c0', 'romfs', *rel.split('/'))


def find(game, name):
    for part in ('update', 'base'):
        p = os.path.join(folder(game, part, CARDS), name)
        if os.path.exists(p):
            return p, part
    return None, None


def label_id(label):
    h = 0
    for c in label.encode('ascii'):
        h = (h * 0x89 + c) & 0xFFFFFFFF
    return h


def stage_names(dbz_usa):
    """the thirteen stages' names by file: the USA dump's English when it is given and has the name, else ours"""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import build_english as b
    pack = b.pick_pack(dbz_usa, 'eng') if dbz_usa else None
    table = b.load_pack(pack)[1].strings if pack else {}
    names = dict(OUR_STAGE_NAMES)
    for name, number, _size in OTHER_STAGES:
        text = table.get(label_id('Stage_Name%02d' % number), '').replace('^n', ' ').strip()
        if text and not text.startswith('['):
            names[name] = text
    return names


def copy_stages(dbz_jp, dbz_usa, out):
    dest = os.path.join(out, ONE_PIECE, 'romfs', *STAGES.split('/'))
    os.makedirs(dest, exist_ok=True)
    copied = []
    for name, _number, size in OTHER_STAGES:
        for part in ('update', 'base'):
            src = os.path.join(folder(dbz_jp, part, STAGES), name + '.bch')
            if os.path.isfile(src) and os.path.getsize(src) == size:
                shutil.copyfile(src, os.path.join(dest, name + '.bch'))
                copied.append(name)
                break
    names = stage_names(dbz_usa)
    with open(os.path.join(out, ONE_PIECE, STAGE_NAMES), 'w', encoding='utf-8', newline='\n') as f:
        for name in copied:
            if name in names:
                f.write('%s=%s\n' % (name, names[name]))
    print('%d of Dragon Ball\'s %d other stages in %s, %d of them named' % (len(copied), len(OTHER_STAGES), dest,
                                                                         sum(name in names for name in copied)))


def copy_stage_pictures(dbz_jp, out):
    """Dragon Ball's own pictures of the thirteen stages, out of its stage select's archive, beside romfs"""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import bflim
    import sarc
    archives = []
    for part in ('update', 'base'):
        src = folder(dbz_jp, part, STAGE_PICTURES)
        if os.path.isfile(src):
            with open(src, 'rb') as f:
                data = f.read()
            if sarc.is_sarc(data):
                archives.append({f.name: f.data for f in sarc.parse(data).files})
    dest = os.path.join(out, ONE_PIECE, STAGE_PICTURE_FOLDER)
    os.makedirs(dest, exist_ok=True)
    laid = 0
    for name, number, _size in OTHER_STAGES:
        target = os.path.join(dest, name + '.bflim')
        if os.path.exists(target):
            os.remove(target)
        for files in archives:
            picture = files.get(STAGE_PICTURE % number)
            try:
                info = bflim.info(picture) if picture else None
            except ValueError:
                info = None
            if info and (info['width'], info['height'], info['format'], info['swizzle']) == STAGE_PICTURE_IS:
                with open(target, 'wb') as f:
                    f.write(picture)
                laid += 1
                break
    print('%d of the %d pictures of those stages in %s' % (laid, len(OTHER_STAGES), dest))


def copy_card(src, dest, name):
    with open(src, 'rb') as f:
        if f.read(4) != HIP_KIND:
            sys.exit('%s: not an ETC1A4 HIP like One Piece\'s cards' % src)
    shutil.copyfile(src, os.path.join(dest, name))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--dbz-jp', required=True, help='the Dragon Ball JP dump (base, update)')
    ap.add_argument('--dbz-usa', help='the Dragon Ball USA dump: the English names of the stages')
    ap.add_argument('--op', help='the One Piece JP dump: also lay its op_char cards into a Dragon Ball overlay')
    ap.add_argument('--out', required=True)
    a = ap.parse_args(argv)
    base_dir = folder(a.dbz_jp, 'base', CARDS)
    if not os.path.isdir(base_dir):
        sys.exit('no %s under %s' % (CARDS, a.dbz_jp))
    codes = sorted(n[5:-4] for n in os.listdir(base_dir) if n.startswith('ch_P_') and n.endswith('.hip')
                   and not n.endswith('_EX.hip'))
    dest = os.path.join(a.out, ONE_PIECE, 'romfs', *CARDS.split('/'))
    os.makedirs(dest, exist_ok=True)
    stand_in = []
    for code in codes:
        plain, _ = find(a.dbz_jp, 'ch_P_%s.hip' % code)
        ex, _ = find(a.dbz_jp, 'ch_P_%s_EX.hip' % code)
        if ex is None:
            ex = plain
            stand_in.append(code)
        copy_card(plain, dest, 'ch_P_%s.hip' % code)
        copy_card(ex, dest, 'ch_P_%s_EX.hip' % code)
    assists = set()
    for part in ('base', 'update'):
        d = folder(a.dbz_jp, part, CARDS)
        if os.path.isdir(d):
            assists.update(n for n in os.listdir(d) if n.startswith('ch_A_') and n.endswith('.hip'))
    for name in sorted(assists):
        copy_card(find(a.dbz_jp, name)[0], dest, name)
    print('%d fighters and %d assists: %d files in %s' % (len(codes), len(assists), 2 * len(codes) + len(assists),
                                                         dest))
    if stand_in:
        print('no _EX card in the dump (the plain card stands in):', ', '.join(stand_in))
    copy_stages(a.dbz_jp, a.dbz_usa, a.out)
    copy_stage_pictures(a.dbz_jp, a.out)
    if a.op:
        dest_op = os.path.join(a.out, DRAGON_BALL, 'romfs', *OP_CARDS.split('/'))
        os.makedirs(dest_op, exist_ok=True)
        for part in ('base', 'update'):
            d = folder(a.op, part, OP_CARDS)
            if os.path.isdir(d):
                for name in sorted(os.listdir(d)):
                    if name.endswith('.hip'):
                        copy_card(os.path.join(d, name), dest_op, name)
        n = len(os.listdir(dest_op))
        if not n:
            sys.exit('no %s under %s' % (OP_CARDS, a.op))
        print('%d One Piece cards in %s' % (n, dest_op))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

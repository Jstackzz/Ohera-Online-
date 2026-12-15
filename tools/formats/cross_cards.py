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

The files are copied as they are; nothing of them is in git.

    python -I tools\formats\cross_cards.py --dbz-jp <game>\dbz-jp [--op <game>\op-jp] --out <dir>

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
HIP_KIND = b'\x01\x00\x00\x40'


def folder(game, part, rel):
    return os.path.join(game, part, 'c0', 'romfs', *rel.split('/'))


def find(game, name):
    for part in ('update', 'base'):
        p = os.path.join(folder(game, part, CARDS), name)
        if os.path.exists(p):
            return p, part
    return None, None


def copy_card(src, dest, name):
    with open(src, 'rb') as f:
        if f.read(4) != HIP_KIND:
            sys.exit('%s: not an ETC1A4 HIP like One Piece\'s cards' % src)
    shutil.copyfile(src, os.path.join(dest, name))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--dbz-jp', required=True, help='the Dragon Ball JP dump (base, update)')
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

r"""What One Piece's own message table holds of Dragon Ball's, group by group (docs\formats\DBZ-TEXT.md section 9).

Groups are the top 12 bits of the string id; Dragon Ball keeps each kind of string in its own group (the fighter
and speaker names, each move-name kind with one row per fighter, the title words, ...). For each group it counts
the Dragon Ball JP ids that One Piece has with the same Japanese, with other Japanese (One Piece uses the id for its
own string), or not at all, and how many of them the USA dump has English for. Prints counts only, no game text.

    python -I tools\formats\dbz_in_op.py --op <game>\op-jp --dbz-jp <game>\dbz-jp --dbz-usa <game>\dbz-usa [--min 10]
"""
import argparse
import collections
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_english as b  # noqa: E402


def strings(game, lang):
    p = b.pick_pack(game, lang)
    if not p:
        sys.exit('no %s message pack under %s' % (lang, game))
    return b.load_pack(p)[1].strings


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--op', required=True)
    ap.add_argument('--dbz-jp', required=True)
    ap.add_argument('--dbz-usa', required=True)
    ap.add_argument('--min', type=int, default=10, help='show groups with at least this many strings')
    a = ap.parse_args(argv)
    op, db, ue = strings(a.op, 'jpn'), strings(a.dbz_jp, 'jpn'), strings(a.dbz_usa, 'eng')
    groups = collections.defaultdict(list)
    for i in db:
        groups[i >> 20].append(i)
    print('group  strings  op-same  op-other  op-none  usa-english')
    tot = collections.Counter()
    for k, ids in sorted(groups.items()):
        c = collections.Counter('same' if op.get(i) == db[i] else 'other' if i in op else 'none' for i in ids)
        en = sum(1 for i in ids if ue.get(i) and not ue[i].startswith('['))
        tot.update(c)
        if len(ids) >= a.min:
            print('%03x    %7d  %7d  %8d  %7d  %11d' % (k, len(ids), c['same'], c['other'], c['none'], en))
    print('all    %7d  %7d  %8d  %7d' % (len(db), tot['same'], tot['other'], tot['none']))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

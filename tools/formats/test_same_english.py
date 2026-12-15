"""One Piece's English files must be the same for every player, whatever optional dumps they own: the app hashes the
mods folder, and two players with different files never meet.

    python -I tools/formats/test_same_english.py --op <op-jp folder> --dbz-usa <dbz-usa folder> [--dbz-jp <dbz-jp folder>]

Builds One Piece's English alone and with each optional dump (build_english.py, each build in a temporary folder of
its own that is deleted), compares every file and prints each build's hash. With --dbz-jp it also runs cross_cards.py
and says which files that dump adds: only the cards (the app leaves them, and the cost table make_play.py and build.py
copy, out of the pairing). Exits 1 on any other difference.
"""
import argparse
import hashlib
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
OP_TITLE = '000400000018EA00'
CARDS = 'romfs/data_n3ds/Bottom/char/ch_'


def tree(folder):
    """{path: sha256} of One Piece's files under `folder`"""
    out, top = {}, os.path.join(folder, OP_TITLE)
    for base, _dirs, names in os.walk(top):
        for n in names:
            p = os.path.join(base, n)
            with open(p, 'rb') as f:
                out[os.path.relpath(p, top).replace('\\', '/')] = hashlib.sha256(f.read()).hexdigest()
    return out


def whole(files):
    return hashlib.sha256(''.join('%s %s\n' % (files[k], k) for k in sorted(files)).encode()).hexdigest()


def run(script, *words):
    p = subprocess.run([sys.executable, '-I', os.path.join(HERE, script), *words], stdout=subprocess.PIPE,
                       stderr=subprocess.STDOUT, text=True, encoding='utf-8', errors='replace',
                       env=dict(os.environ, PYTHONIOENCODING='utf-8'))
    if p.returncode:
        print('\n'.join(line for line in p.stdout.splitlines() if 'PROBLEM' in line) or p.stdout[-2000:])
        print('FAIL: %s ended with %d' % (script, p.returncode))
    return p.returncode == 0


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--op', required=True)
    ap.add_argument('--dbz-usa', required=True)
    ap.add_argument('--dbz-jp')
    a = ap.parse_args(argv)
    kinds = [('One Piece alone', []), ('with --dbz-usa', ['--dbz-usa', a.dbz_usa])]
    if a.dbz_jp:
        kinds.append(('with --dbz-jp', ['--dbz-jp', a.dbz_jp]))
    good, first = True, None
    for what, words in kinds:
        with tempfile.TemporaryDirectory() as out:
            good &= run('build_english.py', '--op', a.op, *words, '--out', out)
            files = tree(out)
            print('%-16s %3d files  %s' % (what, len(files), whole(files)))
            first = first or files
            for n in sorted(set(first) | set(files)):
                if first.get(n) != files.get(n):
                    good = False
                    print('FAIL: differs:', n)
            if '--dbz-jp' in words:
                good &= run('cross_cards.py', '--dbz-jp', a.dbz_jp, '--out', out)
                after = tree(out)
                new = [n for n in after if n not in files]
                print('cross_cards.py adds %d files' % len(new))
                for n in [n for n in files if after.get(n) != files[n]] + [n for n in new if not n.startswith(CARDS)]:
                    good = False
                    print('FAIL: cross_cards.py writes', n)
    print('check:', 'ok' if good else 'FAILED')
    return 0 if good else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))

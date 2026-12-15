#!/usr/bin/env python3
"""Find every signature of sigs.json in a 3DS code.bin.

  python -I tools/sig/find.py <code.bin>                 table of name, address, status
  python -I tools/sig/find.py <code.bin> --check         also compare with the addresses recorded in sigs.json
                                                         (only meaningful on the binary they were made from)
  python -I tools/sig/find.py <code.bin> --json out.json  write {name: address} for the runtime / overrides
  python -I tools/sig/find.py <code.bin> --names out.tsv  write "addr<TAB>name<TAB>kind" for tools/ghidra/ApplyNames.java

Status: ok (one match), none (no match), ambiguous (several matches: the first is printed).
Exit code 1 when --check finds a difference, or when a signature is missing/ambiguous and --strict is given.
"""
import argparse
import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sig as S  # noqa: E402


def run(img, sigs):
    rows = []
    for s in sigs:
        align = 2 if s.get('thumb') else 4
        hits = S.find_all(img, s['pattern'], align=align, limit=3)
        if not hits:
            rows.append((s, None, 'none'))
            continue
        addr, err = S.resolve(img, s, hits[0])
        if err:
            rows.append((s, None, 'bad: ' + err))
            continue
        status = 'ok'
        if len(hits) > 1:
            # several places may load the same global: still fine if they all resolve to one address
            others = {S.resolve(img, s, h)[0] for h in hits[1:]}
            status = 'ok' if others == {addr} and 'read' in s else 'ambiguous'
        rows.append((s, addr, status))
    return rows


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('code_bin')
    ap.add_argument('--sigs', default=os.path.join(os.path.dirname(os.path.abspath(__file__)), 'sigs.json'))
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--strict', action='store_true')
    ap.add_argument('--json')
    ap.add_argument('--names')
    ap.add_argument('--quiet', action='store_true')
    a = ap.parse_args()

    with open(a.sigs, encoding='utf-8') as f:
        db = json.load(f)
    img = S.Image(a.code_bin, int(db.get('base', '0x100000'), 16))
    sha = hashlib.sha1(img.data).hexdigest()
    rows = run(img, db['sigs'])
    bad = 0
    counts = {}
    if not a.quiet:
        print('# %s  sha1 %s%s' % (a.code_bin, sha, '  (the binary the signatures were made from)'
                                   if sha == db.get('sha1') else ''))
    for s, addr, status in rows:
        note = ''
        if a.check and addr is not None and addr != int(s['addr'], 16):
            note = '  DIFFERS from recorded %s' % s['addr']
            bad += 1
        if status != 'ok':
            if a.check or a.strict:
                bad += 1
        counts[status.split(':')[0]] = counts.get(status.split(':')[0], 0) + 1
        if not a.quiet:
            print('%-44s %-5s %s  %s%s' % (s['name'], s.get('kind', 'func'),
                                          '%08X' % addr if addr is not None else '--------', status, note))
    print('# %d signatures: %s' % (len(rows), ', '.join('%s %d' % kv for kv in sorted(counts.items()))))
    if a.json:
        with open(a.json, 'w', encoding='utf-8') as f:
            json.dump({'sha1': sha, 'addresses': {s['name']: '0x%08X' % addr for s, addr, st in rows
                                                  if addr is not None and st == 'ok'}}, f, indent=1)
    if a.names:
        with open(a.names, 'w', encoding='utf-8') as f:
            for s, addr, st in rows:
                if addr is not None and st == 'ok':
                    f.write('%08X\t%s\t%s\n' % (addr, s['name'], s.get('kind', 'func')))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())

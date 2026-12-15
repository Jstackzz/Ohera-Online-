#!/usr/bin/env python3
"""Compare the functions of sigs.json between the binary they were made on and another code.bin.

  python -I tools/sig/compare.py <source code.bin> <other code.bin> [--sizes funcs.tsv] [--out table.tsv]

For every signature it finds the address in the other binary (as find.py does) and, for an ARM function,
walks both copies word by word from the entry and counts how many words are the same code. Two words are
the same when they are equal, or differ only in what a relink changes:
  - the offset of b / bl / blx
  - the offset of a pc-relative load or adr
  - a word that is an address inside the image on both sides (literal pools, tables)
`--sizes` is a table "address<TAB>size in bytes, hex<TAB>..." of the source binary's functions (the Ghidra
export funcs.tsv); with it the walk stops at the function's end and the result says whether the whole
body is the same. Without it the walk stops at the first difference or after 4096 words.

Output, one line per signature: name, kind, source address, other address ('-' = not found), and for
functions 'same N/M' (N of M words the same from the entry; N == M: the whole function) or 'thumb'.
The table holds addresses and counts only.
"""
import argparse
import json
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sig as S  # noqa: E402

SLACK = 0x200000  # bss follows the file


def word(img, a):
    o = a - S.BASE
    if o < 0 or o + 4 > len(img.data):
        return None
    return struct.unpack_from('<I', img.data, o)[0]


def inside(img, v):
    return S.BASE <= v < S.BASE + len(img.data) + SLACK


def same(ia, wa, ib, wb):
    if wa == wb:
        return True
    if (wa & 0x0E000000) == 0x0A000000 and (wa >> 24) == (wb >> 24):      # b / bl
        return True
    if (wa & 0xFE000000) == 0xFA000000 and (wb & 0xFE000000) == 0xFA000000:  # blx
        return True
    if (wa & 0x0F7F0000) == 0x051F0000 and (wa & 0xFFFFF000) == (wb & 0xFFFFF000):  # ldr rX,[pc,#]
        return True
    if (wa & 0x0F6F0000) == 0x020F0000 and (wa & 0xFFFFF000) == (wb & 0xFFFFF000):  # adr
        return True
    if (wa & 0x0F3F0000) == 0x0D1F0000 and (wa & 0xFFFFFF00) == (wb & 0xFFFFFF00):  # vldr [pc,#]
        return True
    return inside(ia, wa) and inside(ib, wb)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('source')
    p.add_argument('other')
    p.add_argument('--sigs', default=os.path.join(os.path.dirname(os.path.abspath(__file__)), 'sigs.json'))
    p.add_argument('--sizes')
    p.add_argument('--out')
    a = p.parse_args()
    ia, ib = S.Image(a.source), S.Image(a.other)
    sigs = json.load(open(a.sigs))
    sigs = sigs['sigs'] if isinstance(sigs, dict) else sigs
    sizes = {}
    if a.sizes:
        for line in open(a.sizes):
            f = line.split('\t')
            try:
                sizes[int(f[0], 16)] = int(f[1], 16)
            except (ValueError, IndexError):
                pass
    def label(path):
        parts = os.path.abspath(path).replace(os.sep, '/').split('/')
        return ' '.join(parts[-4:-2]) if len(parts) >= 4 else path
    out = ['# name	kind	%s	%s	code' % (label(a.source), label(a.other))]
    stat = {'found': 0, 'none': 0, 'whole': 0, 'part': 0}
    for s in sigs:
        hits = S.find_all(ib, s['pattern'], align=2 if s.get('thumb') else 4, limit=2)
        src = int(s['addr'], 16)
        if len(hits) != 1:
            stat['none'] += 1
            out.append('%s\t%s\t%08X\t-\t-' % (s['name'], s['kind'], src))
            continue
        dst, err = S.resolve(ib, s, hits[0])
        if dst is None:
            stat['none'] += 1
            out.append('%s	%s	%08X	-	-' % (s['name'], s['kind'], src))
            continue
        stat['found'] += 1
        note = '-'
        if s['kind'] == 'func':
            if s.get('thumb'):
                note = 'thumb'
            else:
                total = sizes.get(src, 4096 * 4) // 4
                n = 0
                while n < total:
                    wa, wb = word(ia, src + n * 4), word(ib, dst + n * 4)
                    if wa is None or wb is None or not same(ia, wa, ib, wb):
                        break
                    n += 1
                note = 'same %d/%d' % (n, total) if src in sizes else 'same %d' % n
                if src in sizes:
                    stat['whole' if n == total else 'part'] += 1
        out.append('%s\t%s\t%08X\t%08X\t%s' % (s['name'], s['kind'], src, dst, note))
    text = '\n'.join(out) + '\n'
    if a.out:
        with open(a.out, 'w', newline='\n') as f:
            f.write(text)
    else:
        sys.stdout.write(text)
    print('# %d found, %d not found; functions with a size: %d the same in whole, %d in part'
          % (stat['found'], stat['none'], stat['whole'], stat['part']), file=sys.stderr)


if __name__ == '__main__':
    main()

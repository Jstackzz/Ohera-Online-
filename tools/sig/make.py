#!/usr/bin/env python3
"""Make or refresh signatures in sigs.json from the binary they are defined on.

Input: a list file (tools/sig/addresses.tsv), one address per line:

    <name> <TAB> func <TAB> <address>                        a function (pattern starts at its entry)
    <name> <TAB> data <TAB> <address> <TAB> <site>           a global: <site> is an ARM instruction
                                                             'ldr rX,[pc,#..]' that loads <address>(+add)
    append "<TAB>thumb" for Thumb code; '#' starts a comment.

For each entry the pattern grows from the start address, 4 bytes at a time (2 for Thumb), until it matches
exactly once in the binary, then a few more bytes for safety. What is wildcarded, so the pattern survives a
relink and small changes elsewhere:
  - the offset of b/bl/blx
  - the offset of pc-relative loads and adr (literal pool distance)
  - any word that is an address inside the image (literal pools, tables)
Everything else (opcodes, registers, structure offsets, constants) stays, which is what makes it specific.

  python -I tools/sig/make.py <code.bin> [--list tools/sig/addresses.tsv] [--out tools/sig/sigs.json]
"""
import argparse
import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sig as S  # noqa: E402

IMAGE_TOP_SLACK = 0x200000  # bss follows the file; addresses up to here count as "inside the image"


def arm_tokens(img, addr):
    w = img.u32(addr)
    b = ['%02X' % ((w >> (8 * i)) & 0xFF) for i in range(4)]
    cond = w >> 28
    if (w & 0x0E000000) == 0x0A000000:                      # b / bl / blx imm
        return ['??', '??', '??', b[3]]
    if img.base <= w < img.end + IMAGE_TOP_SLACK and cond < 0xE and (w & 3) in (0, 1):
        return ['??'] * 4                                    # an address (cond 0..D never starts with 0x00)
    if img.base <= w < img.end + IMAGE_TOP_SLACK:
        return ['??'] * 4
    if (w & 0x0F7F0000) == 0x051F0000:                      # ldr rX,[pc,#imm]
        return ['??', b[1][0] + '?', b[2], b[3]]
    if (w & 0x0F7F0000) == 0x055F0000 or (w & 0x0F7F0000) == 0x05DF0000:  # ldrb [pc]
        return ['??', b[1][0] + '?', b[2], b[3]]
    if (w & 0x0FEF0000) == 0x028F0000 or (w & 0x0FEF0000) == 0x024F0000:  # add/sub rX,pc,#imm (adr)
        return ['??', b[1][0] + '?', b[2], b[3]]
    if (w & 0x0F3F0E00) == 0x0D1F0A00:                      # vldr s/d,[pc,#imm]
        return ['??', b[1], b[2], b[3]]
    return b


def thumb_tokens(img, addr):
    h = img.u16(addr)
    b = ['%02X' % (h & 0xFF), '%02X' % (h >> 8)]
    if (h & 0xF000) == 0xF000 or (h & 0xF800) == 0xE800:    # bl / blx pair halves
        return ['??', b[1][0] + '?']
    if (h & 0xF800) == 0x4800 or (h & 0xF800) == 0xA000:    # ldr [pc] / adr
        return ['??', b[1]]
    if (h & 0xF000) == 0xD000 or (h & 0xF800) == 0xE000:    # b<cond> / b
        return ['??', b[1]]
    return b


def make_pattern(img, addr, thumb=False, min_len=16, max_len=160, margin=8):
    step = 2 if thumb else 4
    toks = []
    a = addr
    unique_at = None
    while len(toks) < max_len and img.has(a, step):
        toks += thumb_tokens(img, a) if thumb else arm_tokens(img, a)
        a += step
        if len(toks) < min_len:
            continue
        if unique_at is None:
            fixed = sum(1 for t in toks if '?' not in t)
            if fixed >= 8 and len(S.find_all(img, ' '.join(toks), align=step, limit=2)) == 1:
                unique_at = len(toks)
        elif len(toks) >= unique_at + margin:
            break
    # do not end on wildcards
    while toks and toks[-1] == '??':
        toks.pop()
    return ' '.join(toks), unique_at is not None


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('code_bin')
    ap.add_argument('--list', default=os.path.join(here, 'addresses.tsv'))
    ap.add_argument('--out', default=os.path.join(here, 'sigs.json'))
    ap.add_argument('--binary-name', default='op-jp update (One Piece 1.1.0)')
    a = ap.parse_args()
    img = S.Image(a.code_bin)
    sigs, problems, seen = [], [], set()
    for ln, line in enumerate(open(a.list, encoding='utf-8'), 1):
        line = line.split('#')[0].rstrip()
        if not line.strip():
            continue
        p = [x.strip() for x in line.split('\t') if x.strip()]
        name, kind, addr = p[0], p[1], int(p[2], 16)
        thumb = 'thumb' in p[3:]
        if name in seen:
            problems.append('%s: duplicate name (line %d)' % (name, ln))
            continue
        seen.add(name)
        if kind == 'func':
            pat, uniq = make_pattern(img, addr, thumb)
            s = {'name': name, 'kind': 'func', 'addr': '0x%08X' % addr, 'pattern': pat}
        else:
            site = int(p[3], 16)
            lit = S.thumb_ldr_literal(img, site) if thumb else S.arm_ldr_literal(img, site)
            if lit is None:
                problems.append('%s: %08X is not a pc-relative ldr' % (name, site))
                continue
            val = img.u32(lit)
            # start the pattern a little before the load so it carries context, but stay on instructions
            start = site
            pat, uniq = make_pattern(img, start, thumb)
            s = {'name': name, 'kind': 'data', 'addr': '0x%08X' % addr, 'pattern': pat,
                 'read': {'via': 'ldr', 'at': site - start}}
            if val != addr:
                s['read']['add'] = addr - val
            if not uniq:
                # several sites may load the same global with the same code: accept if all agree
                hits = S.find_all(img, pat, align=2 if thumb else 4, limit=8)
                vals = {S.resolve(img, s, h)[0] for h in hits}
                uniq = vals == {addr}
        if thumb:
            s['thumb'] = True
        if not uniq:
            problems.append('%s: no unique pattern at %s' % (name, s['addr']))
        sigs.append(s)
    db = {'binary': a.binary_name, 'sha1': hashlib.sha1(img.data).hexdigest(), 'base': '0x%08X' % img.base,
          'sigs': sigs}
    with open(a.out, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(db, f, indent=1)
        f.write('\n')
    print('%d signatures written to %s' % (len(sigs), a.out))
    for p in problems:
        print('PROBLEM', p)
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(main())

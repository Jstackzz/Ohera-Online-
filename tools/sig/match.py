#!/usr/bin/env python3
"""Match every function of one code.bin to its counterpart in another build of the same engine.

  python -I tools/sig/match.py --a <code.bin> --a-out <export dir> --b <code.bin> --b-out <export dir>
                               [--names addresses.tsv] [--out map.tsv] [--table names.tsv]

The export dirs are what tools/ghidra/ExportAll.java writes (funcs.tsv and calls.tsv are read). It needs no
signatures: it works on the whole program.

How a pair is found (the "how" column):
  same   the two functions are the same code word for word, apart from what a relink changes (branch
         offsets, addresses in literal pools), and no other function in either program has that code
  call   called from the same place of a function pair that is the same code ("same" parent, n-th call)
  ptr    its address stands at the same place in the literal pool of a "same" pair
  vtab   same slot of a table (vtable, callback table) whose two addresses were paired
  sig    given by --seeds (a signature of tools/sig found it)
  order  left over between two pairs that follow each other in both programs, in link order: the same
         code (a copy that exists more than once), or alike enough
  graph  the bodies differ too much to compare: the one function left on the other side that is called
         by the same paired functions and calls the same paired functions (checked both ways)
  callx  called at the matching place of a pair that is NOT the same code (calls lined up around the
         calls already paired); accepted only when the two bodies are alike enough
For every pair that is not "same" the table gives how alike the bodies are (0..100, on words normalised as
above). Data addresses (globals, tables) are paired by their place in the literal pools of paired functions.

--names: a table "name<TAB>kind<TAB>address ..." (tools/sig/addresses.tsv); --table then gets one line per
name: name, kind, address in a, address in b ('-' = no counterpart found), how, alike, words a, words b.
Only addresses and counts are written.
"""
import argparse
import difflib
import os
import struct
import sys
from collections import defaultdict

BASE = 0x00100000
SLACK = 0x200000


class Prog:
    def __init__(self, code, out):
        self.data = open(code, 'rb').read()
        self.end = BASE + len(self.data)
        self.funcs = {}
        for line in open(os.path.join(out, 'funcs.tsv')):
            f = line.rstrip('\n').split('\t')
            try:
                self.funcs[int(f[0], 16)] = (int(f[1], 16), f[2] == '1')
            except (ValueError, IndexError):
                pass
        self.text_end = max(self.funcs) + 4
        self.calls = defaultdict(list)
        for line in open(os.path.join(out, 'calls.tsv')):
            f = line.split('\t')
            try:
                self.calls[int(f[0], 16)].append((int(f[1], 16), int(f[2], 16)))
            except (ValueError, IndexError):
                pass
        for v in self.calls.values():
            v.sort()
        self._norm = {}
        self._sites = None

    def word(self, a):
        o = a - BASE
        if o < 0 or o + 4 > len(self.data):
            return None
        return struct.unpack_from('<I', self.data, o)[0]

    def inside(self, v):
        return BASE <= v < self.end + SLACK

    def norm(self, a, n=None):
        """Normalised words of an ARM function, its raw words, and its address literals (place, value).
        n: take this many words in place of the function's own size (the analysis sometimes cuts a body
        in two; a pair is then compared over the longer of its two sizes)."""
        key = a if n is None else (a, n)
        r = self._norm.get(key)
        if r is None:
            if n is None:
                n = self.funcs[a][0] // 4
            n = min(n, 20000)
            ws = struct.unpack_from('<%dI' % n, self.data, a - BASE) if a - BASE + n * 4 <= len(self.data) else ()
            out, lits = [], []
            for i, w in enumerate(ws):
                if (w & 0x0E000000) == 0x0A000000:                       # b / bl
                    out.append(w & 0xFF000000)
                elif (w & 0xFE000000) == 0xFA000000:                     # blx
                    out.append(0xFA000000)
                elif (w & 0x0F7F0000) == 0x051F0000:                     # ldr rX,[pc,#]: the literal counts
                    off = w & 0xFFF
                    v = self.word(a + i * 4 + 8 + (off if w & 0x00800000 else -off))
                    if v is not None and self.inside(v):
                        lits.append((len(out), v))
                        v = 1
                    out.append((w & 0xFFFFF000, v))
                elif (w & 0x0FEF0000) == 0x028F0000:                     # adr (add rX,pc,#): a string counts
                    rot = ((w >> 8) & 0xF) * 2
                    imm = w & 0xFF
                    imm = ((imm >> rot) | (imm << (32 - rot))) & 0xFFFFFFFF if rot else imm
                    t = a + i * 4 + 8 + imm - BASE
                    s = self.data[t:t + 48].split(b'\0')[0] if 0 <= t < len(self.data) else b''
                    ok = len(s) >= 4 and all(32 <= c < 127 for c in s)
                    out.append((w & 0xFFFFF000, s if ok else None))
                elif self.inside(w):
                    out.append(1)
                else:
                    out.append(w)
            r = (tuple(out), ws, lits)
            self._norm[key] = r
        return r

    def calls_in(self, a, n):
        """Callees of the calls in [a, a + n words), in order."""
        import bisect
        if self._sites is None:
            self._sites = sorted((s, c) for v in self.calls.values() for s, c in v)
        i = bisect.bisect_left(self._sites, (a, 0))
        j = bisect.bisect_left(self._sites, (a + n * 4, 0))
        return [c for _, c in self._sites[i:j]]

    def callees(self, a):
        return [c for _, c in self.calls.get(a, ())]


def span(A, a, B, b):
    return max(A.funcs[a][0], B.funcs[b][0]) // 4


def alike(A, a, B, b):
    n = min(span(A, a, B, b), 3000)
    na, nb = A.norm(a, n)[0], B.norm(b, n)[0]
    if not na or not nb:
        return 0
    return int(round(100 * difflib.SequenceMatcher(None, na, nb, autojunk=False).ratio()))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for k in ('a', 'b'):
        p.add_argument('--' + k, required=True)
        p.add_argument('--%s-out' % k, required=True)
    p.add_argument('--names')
    p.add_argument('--out')
    p.add_argument('--table')
    p.add_argument('--seeds', help='a table of compare.py: its pairs are taken as given (how: sig)')
    p.add_argument('--min-alike', type=int, default=40)
    o = p.parse_args()
    A, B = Prog(o.a, o.a_out), Prog(o.b, o.b_out)

    fmap, rmap, how = {}, {}, {}
    dvote = defaultdict(lambda: defaultdict(int))
    conflicts = 0

    def pair(a, b, h):
        nonlocal conflicts
        if a not in A.funcs or b not in B.funcs:
            return False
        if a in fmap or b in rmap:
            if fmap.get(a) != b:
                conflicts += 1
            return False
        fmap[a], rmap[b], how[a] = b, a, h
        return True

    # 1. the same code, and the only one of its kind on both sides
    ha, hb = defaultdict(list), defaultdict(list)
    for P, h in ((A, ha), (B, hb)):
        for a, (size, thumb) in P.funcs.items():
            if not thumb and size >= 20:
                h[P.norm(a)[0]].append(a)
    for k, la in ha.items():
        lb = hb.get(k)
        if lb and len(la) == 1 and len(lb) == 1:
            pair(la[0], lb[0], 'same')
    if o.seeds:
        for line in open(o.seeds):
            c = line.split('\t')
            if len(c) >= 4 and c[1] == 'func' and c[3] != '-':
                pair(int(c[2], 16), int(c[3], 16), 'sig')
    sa, sb = sorted(A.funcs), sorted(B.funcs)
    ia, ib = {x: i for i, x in enumerate(sa)}, {x: i for i, x in enumerate(sb)}

    def order_pass():
        """Functions left between two pairs that follow each other on both sides, taken in link order."""
        got = False
        i = 0
        while i < len(sa):
            if sa[i] in fmap:
                i += 1
                continue
            j = i
            while j < len(sa) and sa[j] not in fmap:
                j += 1
            if i > 0 and j < len(sa):
                lo, hi = ib[fmap[sa[i - 1]]], ib[fmap[sa[j]]]
                ga, gb = sa[i:j], [x for x in sb[lo + 1:hi] if x not in rmap] if lo < hi else []
                if gb and len(ga) <= 400 and len(gb) <= 400:
                    ka = [A.norm(x)[0] if not A.funcs[x][1] else x for x in ga]
                    kb = [B.norm(x)[0] if not B.funcs[x][1] else -x for x in gb]
                    pi = pj = 0
                    blocks = difflib.SequenceMatcher(None, ka, kb, autojunk=False).get_matching_blocks()
                    for bi, bj, n in blocks:
                        if bi - pi == bj - pj and 0 < bi - pi <= 8:
                            for x, y in zip(ga[pi:bi], gb[pj:bj]):
                                if A.funcs[x][1] == B.funcs[y][1] and alike(A, x, B, y) >= max(o.min_alike, 50):
                                    got |= pair(x, y, 'order')
                        for x, y in zip(ga[bi:bi + n], gb[bj:bj + n]):
                            got |= pair(x, y, 'order')
                        pi, pj = bi + n, bj + n
            i = j
        return got

    def identical(a, b):
        if A.funcs[a][1] or B.funcs[b][1]:
            return False
        n = span(A, a, B, b)
        return n > 0 and A.norm(a, n)[0] == B.norm(b, n)[0]

    done_lit, done_tab = set(), set()
    dmap = {}

    def lit_pair(va, vb, new):
        if va < A.text_end and vb < B.text_end:
            if (va & ~1) in A.funcs and (vb & ~1) in B.funcs:
                new.append((va & ~1, vb & ~1))
        elif va >= A.text_end and vb >= B.text_end:
            dvote[va][vb] += 1

    def literals(a, b):
        """Address literals at the same place of two functions that are the same code."""
        new = []
        n = span(A, a, B, b)
        for (i, va), (j, vb) in zip(A.norm(a, n)[2], B.norm(b, n)[2]):
            lit_pair(va, vb, new)
        return new

    def literals_x(a, b):
        """The same for a pair that is not the same code: only literals inside stretches that are."""
        n = span(A, a, B, b)
        if not n or n > 4000 or A.funcs[a][1] or B.funcs[b][1]:
            return
        na, nb = A.norm(a, n)[0], B.norm(b, n)[0]
        la, lb = dict(A.norm(a, n)[2]), dict(B.norm(b, n)[2])
        for i, j, n in difflib.SequenceMatcher(None, na, nb, autojunk=False).get_matching_blocks():
            if n >= 6:
                for k in range(n):
                    if i + k in la and j + k in lb:
                        lit_pair(la[i + k], lb[j + k], [])

    def table(da, db):
        """Walk two paired tables slot by slot while both hold function addresses."""
        new = []
        for k in range(0, 4096, 4):
            wa, wb = A.word(da + k), B.word(db + k)
            if wa is None or wb is None:
                break
            if k and (da + k in dmap or db + k in dmap_r):
                break
            fa, fb = wa & ~1, wb & ~1
            if fa in A.funcs and fb in B.funcs and wa < A.text_end and wb < B.text_end:
                if fmap.get(fa, fb) != fb or rmap.get(fb, fa) != fa:
                    break
                new.append((fa, fb))
            elif k == 0 and wa == 0 and wb == 0:
                continue
            else:
                break
        return new

    callers_a, callers_b = defaultdict(set), defaultdict(set)
    for P, cs in ((A, callers_a), (B, callers_b)):
        for f, v in P.calls.items():
            for _, c in v:
                cs[c].add(f)

    def graph_pass():
        """What is left: the one function on the other side with the same paired callers and callees."""
        got = False
        for a in sa:
            if a in fmap:
                continue
            up = {fmap[x] for x in callers_a.get(a, ()) if x in fmap}
            down = {fmap[x] for x in A.callees(a) if x in fmap}
            if len(up) + len(down) < 3:
                continue
            score = defaultdict(int)
            for x in up:
                for g in B.callees(x):
                    if g not in rmap:
                        score[g] += 2
            for x in down:
                for g in callers_b.get(x, ()):
                    if g not in rmap:
                        score[g] += 1
            if not score:
                continue
            best = sorted(score.items(), key=lambda kv: -kv[1])[:2]
            g, n = best[0]
            if n >= 4 and (len(best) == 1 or n >= 2 * best[1][1]) and g in B.funcs:
                # the reverse must hold too: a is what g's paired neighbours point at
                back = defaultdict(int)
                for x in callers_b.get(g, ()):
                    if x in rmap:
                        for h in A.callees(rmap[x]):
                            if h not in fmap:
                                back[h] += 2
                for x in B.callees(g):
                    if x in rmap:
                        for h in callers_a.get(rmap[x], ()):
                            if h not in fmap:
                                back[h] += 1
                if back and max(back.items(), key=lambda kv: kv[1])[0] == a:
                    got |= pair(a, g, 'graph')
        return got

    dmap_r = {}
    changed = True
    rounds = 0
    while changed:
        changed = False
        rounds += 1
        for a, b in list(fmap.items()):
            same = identical(a, b)
            n = span(A, a, B, b)
            ca, cb = A.calls_in(a, n), B.calls_in(b, n)
            if same:
                if (a, b) not in done_lit:
                    done_lit.add((a, b))
                    for fa, fb in literals(a, b):
                        changed |= pair(fa, fb, 'ptr')
                if len(ca) == len(cb):
                    for x, y in zip(ca, cb):
                        if x not in fmap and y not in rmap:
                            changed |= pair(x, y, 'call')
            else:
                if (a, b) not in done_lit:
                    done_lit.add((a, b))
                    literals_x(a, b)
            if not same and ca and cb:
                ta = [fmap.get(x, -x) for x in ca]
                sm = difflib.SequenceMatcher(None, ta, cb, autojunk=False)
                pi = pj = 0
                for i, j, n in sm.get_matching_blocks():
                    if i - pi == j - pj and 0 < i - pi <= 4:
                        for x, y in zip(ca[pi:i], cb[pj:j]):
                            if x not in fmap and y not in rmap and x in A.funcs and y in B.funcs:
                                if alike(A, x, B, y) >= o.min_alike:
                                    changed |= pair(x, y, 'callx')
                    pi, pj = i + n, j + n
        # data pairs voted by the literal pools, then the tables behind them
        for va, votes in dvote.items():
            if va in dmap:
                continue
            vb, n = max(votes.items(), key=lambda kv: kv[1])
            if n * 4 >= sum(votes.values()) * 3 and vb not in dmap_r:
                dmap[va], dmap_r[vb] = vb, va
        for da, db in list(dmap.items()):
            if (da, db) in done_tab or da >= A.end or db >= B.end:
                continue
            done_tab.add((da, db))
            for fa, fb in table(da, db):
                changed |= pair(fa, fb, 'vtab')
        if not changed and rounds < 40:
            changed = order_pass()
        if not changed and rounds < 40:
            changed = graph_pass()

    kinds = defaultdict(int)
    for a in fmap:
        kinds[how[a]] += 1
    print('# functions: a %d, b %d; paired %d (%s); data addresses paired %d; refused %d; rounds %d' % (
        len(A.funcs), len(B.funcs), len(fmap), ', '.join('%s %d' % kv for kv in sorted(kinds.items())),
        len(dmap), conflicts, rounds))

    def row(a):
        b = fmap.get(a)
        if b is None:
            return '-', '-', '-', A.funcs[a][0] // 4, '-'
        h = how[a]
        al = 100 if (h == 'same' or identical(a, b)) else min(alike(A, a, B, b), 99)
        return '%08X' % b, h, al, A.funcs[a][0] // 4, B.funcs[b][0] // 4

    if o.out:
        with open(o.out, 'w', newline='\n') as f:
            f.write('# a\tb\thow\talike\twords a\twords b\n')
            for a in sorted(A.funcs):
                f.write('%08X\t%s\n' % (a, '\t'.join(str(x) for x in row(a))))
            f.write('# data\n')
            for da in sorted(dmap):
                f.write('%08X\t%08X\tdata\n' % (da, dmap[da]))
    if o.names and o.table:
        stat = defaultdict(int)
        with open(o.table, 'w', newline='\n') as f:
            f.write('# name\tkind\ta\tb\thow\talike\twords a\twords b\n')
            for line in open(o.names):
                c = line.rstrip('\n').split('\t')
                if len(c) < 3 or line.startswith('#'):
                    continue
                try:
                    a = int(c[2], 16)
                except ValueError:
                    continue
                if c[1] == 'func':
                    r = row(a) if a in A.funcs else ('-', 'nofunc', '-', '-', '-')
                    stat['func ' + ('none' if r[0] == '-' else 'same' if r[2] == 100 else 'changed')] += 1
                    f.write('%s\tfunc\t%08X\t%s\n' % (c[0], a, '\t'.join(str(x) for x in r)))
                else:
                    b = dmap.get(a)
                    stat['data ' + ('none' if b is None else 'found')] += 1
                    f.write('%s\tdata\t%08X\t%s\t%s\t-\t-\t-\n' % (
                        c[0], a, '-' if b is None else '%08X' % b, '-' if b is None else 'lit'))
        print('# names: ' + ', '.join('%s %d' % kv for kv in sorted(stat.items())))


if __name__ == '__main__':
    sys.exit(main())

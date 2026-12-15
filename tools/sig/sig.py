"""Shared code of find.py and make.py: patterns, masks, the 3DS code.bin image.

A pattern is a string of byte tokens separated by spaces. Each token is two hex digits; a '?' stands for a
wildcard nibble ("??" a whole byte, "E?" the high nibble fixed). Patterns always start at the address they
name (a function entry) or at an instruction inside a function (data signatures).
"""
import re
import struct

BASE = 0x00100000


class Image:
    def __init__(self, path, base=BASE):
        with open(path, 'rb') as f:
            self.data = f.read()
        self.base = base
        self.end = base + len(self.data)

    def u32(self, addr):
        return struct.unpack_from('<I', self.data, addr - self.base)[0]

    def u16(self, addr):
        return struct.unpack_from('<H', self.data, addr - self.base)[0]

    def has(self, addr, n=4):
        return self.base <= addr and addr + n <= self.end


def compile_pattern(pattern):
    """Pattern string -> compiled bytes regex."""
    out = []
    for tok in pattern.split():
        if len(tok) != 2:
            raise ValueError('bad token %r' % tok)
        hi, lo = tok[0], tok[1]
        if hi == '?' and lo == '?':
            out.append(b'.')
        elif hi == '?':
            out.append(b'[' + b''.join(re.escape(bytes([(h << 4) | int(lo, 16)])) for h in range(16)) + b']')
        elif lo == '?':
            h = int(hi, 16) << 4
            out.append(b'[' + re.escape(bytes([h])) + b'-' + re.escape(bytes([h | 15])) + b']')
        else:
            out.append(re.escape(bytes([int(tok, 16)])))
    return re.compile(b''.join(out), re.DOTALL)


def find_all(img, pattern, align=4, limit=None, lo=None, hi=None):
    """All addresses where the pattern matches at the given alignment (overlapping matches included)."""
    rx = compile_pattern(pattern)
    res = []
    pos = 0 if lo is None else lo - img.base
    stop = len(img.data) if hi is None else hi - img.base
    while True:
        m = rx.search(img.data, pos, stop)
        if not m:
            break
        if m.start() % align == 0:
            res.append(img.base + m.start())
            if limit and len(res) >= limit:
                break
        pos = m.start() + 1
    return res


def arm_ldr_literal(img, addr):
    """Decode 'ldr rX,[pc,#imm]' (ARM) at addr -> address of the literal word, or None."""
    w = img.u32(addr)
    if (w & 0x0F7F0000) != 0x051F0000:
        return None
    imm = w & 0xFFF
    return addr + 8 + (imm if w & 0x00800000 else -imm)


def thumb_ldr_literal(img, addr):
    h = img.u16(addr)
    if (h & 0xF800) != 0x4800:
        return None
    return ((addr + 4) & ~3) + (h & 0xFF) * 4


def arm_bl_target(img, addr):
    """Decode ARM b/bl/blx imm at addr -> target, or None."""
    w = img.u32(addr)
    if (w & 0x0E000000) != 0x0A000000:
        return None
    off = w & 0x00FFFFFF
    if off & 0x800000:
        off -= 0x1000000
    t = addr + 8 + off * 4
    if (w >> 28) == 0xF:  # blx imm: H bit adds 2, target is Thumb
        t += ((w >> 24) & 1) * 2
    return t & 0xFFFFFFFF


def resolve(img, sig, match):
    """Address a signature stands for, given where its pattern matched. Returns (address, error)."""
    kind = sig.get('kind', 'func')
    if kind == 'func' and 'read' not in sig:
        return match + sig.get('offset', 0), None
    rd = sig['read']
    at = match + rd.get('at', 0)
    via = rd.get('via', 'ldr')
    thumb = sig.get('thumb', False)
    if via == 'ldr':
        lit = thumb_ldr_literal(img, at) if thumb else arm_ldr_literal(img, at)
        if lit is None or not img.has(lit):
            return None, 'no ldr literal at %08X' % at
        val = img.u32(lit)
    elif via == 'word':
        val = img.u32(at)
    elif via == 'bl':
        val = arm_bl_target(img, at)
        if val is None:
            return None, 'no branch at %08X' % at
    else:
        return None, 'unknown via %r' % via
    # optional second hop: the literal holds the address of a pointer variable; keep it as is (we name the
    # variable, not what it points to at run time)
    return (val + rd.get('add', 0)) & 0xFFFFFFFF, None

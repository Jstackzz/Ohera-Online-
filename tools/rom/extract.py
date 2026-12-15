"""Extract every decrypted NCCH of a 3DS cart image (.3ds/.cci) or package (.cia).

Usage: python -I extract.py <image> <outdir> [--list-only]

For each content N it writes <outdir>/c<N>/:
  exheader.bin   the extended header (if the content has one)
  code.bin       the program, decompressed (if the content has one)
  exefs/<name>   the other ExeFS files (icon, banner, logo)
  romfs/...      every RomFS file
  files.txt      size, first 16 bytes (hex) and path of every RomFS file
Nothing written by this tool may be committed: it is the game.
"""
import os
import struct
import sys

al = lambda x: (x + 63) & ~63


def blz(data):
    """Backward LZ, the compression of a 3DS .code."""
    top_bottom, extra = struct.unpack_from("<II", data, len(data) - 8)
    out = bytearray(data) + bytearray(extra)
    index = len(data) - ((top_bottom >> 24) & 0xFF)
    stop = len(data) - (top_bottom & 0xFFFFFF)
    o = len(out)
    while index > stop:
        index -= 1
        control = data[index]
        for _ in range(8):
            if index <= stop or index <= 0 or o <= 0:
                break
            if control & 0x80:
                index -= 2
                seg = data[index] | (data[index + 1] << 8)
                size = ((seg >> 12) & 15) + 3
                off = (seg & 0xFFF) + 2
                for _ in range(size):
                    b = out[o + off]
                    o -= 1
                    out[o] = b
            else:
                o -= 1
                index -= 1
                out[o] = data[index]
            control = (control << 1) & 0xFF
    return bytes(out)


def sigsize(d):
    t = struct.unpack_from(">I", d, 0)[0]
    return {0x10000: 0x240, 0x10001: 0x140, 0x10002: 0x7C, 0x10003: 0x240, 0x10004: 0x140, 0x10005: 0x7C}[t]


def contents(f):
    """Return [(index, offset)] of each NCCH in the file."""
    f.seek(0)
    h = f.read(0x4000)
    res = []
    if h[0x100:0x104] == b"NCSD":
        for i in range(8):
            off, ln = struct.unpack_from("<II", h, 0x120 + i * 8)
            if ln:
                res.append((i, off * 0x200))
        return res
    hs, typ, ver, cert, tik, tmd, meta, content = struct.unpack_from("<IHHIIIIQ", h, 0)
    o_tmd = al(hs) + al(cert) + al(tik)
    f.seek(o_tmd)
    tmdd = f.read(tmd)
    b = sigsize(tmdd)
    cnt = struct.unpack_from(">H", tmdd, b + 0x9E)[0]
    crec = b + 0xC4 + 0x24 * 64
    pos = al(o_tmd + tmd)
    for i in range(cnt):
        cid, idx, ctype, csize = struct.unpack_from(">IHHQ", tmdd, crec + i * 0x30)
        if h[0x20 + (idx >> 3)] & (0x80 >> (idx & 7)):
            res.append((idx, pos))
            pos += al(csize)
    return res


def romfs_files(f, rb):
    """Return [(path, size, file offset)] of a RomFS that starts at rb, or None if it is not readable."""
    f.seek(rb)
    iv = f.read(0x60)
    if iv[:4] != b"IVFC":
        return None
    mh = struct.unpack_from("<I", iv, 8)[0]
    l3 = rb + ((0x60 + mh + 0xFFF) & ~0xFFF)
    f.seek(l3)
    _, dho, dhl, dmo, dml, fho, fhl, fmo, fml, fdo = struct.unpack("<10I", f.read(0x28))
    f.seek(l3 + dmo)
    dm = f.read(dml)
    f.seek(l3 + fmo)
    fm = f.read(fml)
    files = []
    stack = [(0, "")]
    while stack:
        doff, pre = stack.pop()
        parent, sib, child, ffile, nh, nl = struct.unpack_from("<6I", dm, doff)
        name = dm[doff + 24:doff + 24 + nl].decode("utf-16le")
        p = pre + name + ("/" if doff else "")
        fo = ffile
        while fo != 0xFFFFFFFF:
            fp, fs, do, ds, fnh, fnl = struct.unpack_from("<IIQQII", fm, fo)
            files.append((p + fm[fo + 32:fo + 32 + fnl].decode("utf-16le"), ds, l3 + fdo + do))
            fo = fs
        c = child
        while c != 0xFFFFFFFF:
            stack.append((c, p))
            c = struct.unpack_from("<I", dm, c + 4)[0]
    return sorted(files)


def safe_join(root, rel):
    parts = [x for x in rel.replace("\\", "/").split("/") if x not in ("", ".")]
    if any(x == ".." or ":" in x for x in parts):
        raise ValueError("unsafe path in RomFS: %r" % rel)
    return os.path.join(root, *parts)


def copy_out(f, off, size, dest):
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    f.seek(off)
    with open(dest, "wb") as w:
        left = size
        while left:
            chunk = f.read(min(left, 1 << 22))
            if not chunk:
                raise IOError("image ends inside %s" % dest)
            w.write(chunk)
            left -= len(chunk)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    list_only = "--list-only" in sys.argv
    if len(args) != 2:
        sys.exit(__doc__)
    image, outdir = args
    with open(image, "rb") as f:
        for idx, off in contents(f):
            f.seek(off)
            n = f.read(0x200)
            if n[0x100:0x104] != b"NCCH":
                print("content %d: not a readable NCCH (still encrypted?)" % idx)
                continue
            cdir = os.path.join(outdir, "c%d" % idx)
            prod = n[0x150:0x160].rstrip(b"\0").decode("ascii", "replace")
            prog = struct.unpack_from("<Q", n, 0x118)[0]
            exh_size = struct.unpack_from("<I", n, 0x180)[0]
            exefs_off, exefs_len = struct.unpack_from("<II", n, 0x1A0)
            romfs_off, romfs_len = struct.unpack_from("<II", n, 0x1B0)
            print("content %d: %s program %016X" % (idx, prod, prog))
            if not list_only:
                os.makedirs(cdir, exist_ok=True)
            compressed = 0
            if exh_size:
                f.seek(off + 0x200)
                ex = f.read(0x800)
                compressed = ex[0xD] & 1
                t_addr, _, t_size = struct.unpack_from("<III", ex, 0x10)
                r_addr, _, r_size = struct.unpack_from("<III", ex, 0x20)
                d_addr, _, d_size = struct.unpack_from("<III", ex, 0x30)
                bss = struct.unpack_from("<I", ex, 0x3C)[0]
                print("  exheader %r remaster %d  text %08X+%X  rodata %08X+%X  data %08X+%X  bss %X" % (
                    ex[:8].rstrip(b"\0"), struct.unpack_from("<H", ex, 0xE)[0], t_addr, t_size, r_addr, r_size, d_addr, d_size, bss))
                if not list_only:
                    with open(os.path.join(cdir, "exheader.bin"), "wb") as w:
                        w.write(ex)
            if exefs_len:
                eb = off + exefs_off * 0x200
                f.seek(eb)
                et = f.read(0x200)
                for j in range(10):
                    name = et[j * 16:j * 16 + 8].rstrip(b"\0").decode("ascii", "replace")
                    if not name:
                        continue
                    o, l = struct.unpack_from("<II", et, j * 16 + 8)
                    f.seek(eb + 0x200 + o)
                    blob = f.read(l)
                    if name == ".code":
                        if compressed:
                            blob = blz(blob)
                        print("  code.bin 0x%X bytes" % len(blob))
                        dest = os.path.join(cdir, "code.bin")
                    else:
                        dest = safe_join(os.path.join(cdir, "exefs"), name)
                    if not list_only:
                        os.makedirs(os.path.dirname(dest), exist_ok=True)
                        with open(dest, "wb") as w:
                            w.write(blob)
            if romfs_len:
                files = romfs_files(f, off + romfs_off * 0x200)
                if files is None:
                    print("  romfs not readable (still encrypted?)")
                    continue
                print("  romfs %d files, %.1f MB" % (len(files), sum(s for _, s, _ in files) / 1e6))
                if list_only:
                    for p, s, o in files:
                        print("    %10d  %s" % (s, p))
                    continue
                lines = []
                for p, s, o in files:
                    f.seek(o)
                    lines.append("%10d  %-32s %s\n" % (s, f.read(min(16, s)).hex(), p))
                    copy_out(f, o, s, safe_join(os.path.join(cdir, "romfs"), p))
                with open(os.path.join(cdir, "files.txt"), "w", encoding="utf-8") as w:
                    w.writelines(lines)


if __name__ == "__main__":
    main()

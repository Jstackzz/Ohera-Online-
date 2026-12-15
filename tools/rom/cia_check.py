"""Identify CIA files: title id, version, contents, whether contents are decrypted, and NCCH details. Usage: cia2.py <dir>"""
import struct, sys, os, hashlib, glob

al = lambda x: (x + 63) & ~63

def sigsize(d):
    t = struct.unpack_from(">I", d, 0)[0]
    return {0x10000: 0x240, 0x10001: 0x140, 0x10002: 0x7C, 0x10003: 0x240, 0x10004: 0x140, 0x10005: 0x7C}[t]

def ncch_info(f, off, size):
    f.seek(off); n = f.read(0x200)
    if n[0x100:0x104] != b"NCCH":
        return None
    flags = n[0x188:0x190]
    nocrypto = bool(flags[7] & 4)
    prod = n[0x150:0x160].rstrip(b"\0").decode("ascii", "replace")
    prog = struct.unpack_from("<Q", n, 0x118)[0]
    exh_size = struct.unpack_from("<I", n, 0x180)[0]
    exefs_off, exefs_len = struct.unpack_from("<II", n, 0x1A0)
    romfs_off, romfs_len = struct.unpack_from("<II", n, 0x1B0)
    info = "NCCH %s prog %016X %s exefs %.1fMB romfs %.1fMB" % (prod, prog, "NoCrypto-flag" if nocrypto else "crypto-flag(%02X/%02X)" % (flags[3], flags[7]), exefs_len * 0x200 / 1e6, romfs_len * 0x200 / 1e6)
    if exh_size:
        f.seek(off + 0x200); ex = f.read(0x40)
        name = ex[:8]
        plain = all(32 <= c < 127 or c == 0 for c in name) and name[0] != 0
        info += " | exheader name %r remaster %d %s" % (name.rstrip(b"\0"), struct.unpack_from("<H", ex, 0xE)[0], "(readable => decrypted)" if plain else "(garbage => still encrypted)")
    if exefs_len:
        f.seek(off + exefs_off * 0x200); et = f.read(0x200)
        names = [et[j * 16:j * 16 + 8].rstrip(b"\0") for j in range(10)]
        ok = names[0] in (b".code", b"icon", b"banner", b"logo")
        info += " | exefs %s" % ("readable: " + ",".join(x.decode("ascii", "replace") for x in names if x) + " code=0x%X" % struct.unpack_from("<I", et, 12)[0] if ok else "encrypted")
    if romfs_len:
        f.seek(off + romfs_off * 0x200); m = f.read(4)
        info += " | romfs %s" % ("readable (IVFC)" if m == b"IVFC" else "encrypted")
    return info

for path in sorted(glob.glob(os.path.join(sys.argv[1], "*.cia"))):
    size = os.path.getsize(path)
    print("==", os.path.basename(path).encode("ascii", "replace").decode(), "(%d bytes)" % size)
    with open(path, "rb") as f:
        h = f.read(0x2020)
        hs, typ, ver, cert, tik, tmd, meta, content = struct.unpack_from("<IHHIIIIQ", h, 0)
        o_tik = al(hs) + al(cert)
        f.seek(o_tik); tikd = f.read(tik)
        b = sigsize(tikd)
        issuer = tikd[b:b + 0x40].rstrip(b"\0").decode()
        tik_tid = tikd[b + 0x9C:b + 0xA4].hex().upper()
        console_id = tikd[b + 0x98:b + 0x9C].hex()
        o_tmd = o_tik + al(tik)
        f.seek(o_tmd); tmdd = f.read(tmd)
        b = sigsize(tmdd)
        tid = tmdd[b + 0x4C:b + 0x54].hex().upper()
        tver = struct.unpack_from(">H", tmdd, b + 0x9C)[0]
        cnt = struct.unpack_from(">H", tmdd, b + 0x9E)[0]
        print("  title %s  ticket for %s  titleVersion %d = v%d.%d.%d  contents %d  ticket issuer %s consoleId %s" % (
            tid, tik_tid, tver, tver >> 10, (tver >> 4) & 0x3F, tver & 0xF, cnt, issuer, console_id))
        crec = b + 0xC4 + 0x24 * 64
        o_content = al(o_tmd + tmd)
        # which contents are present: bitmap in CIA header at 0x20
        present = lambda idx: bool(h[0x20 + (idx >> 3)] & (0x80 >> (idx & 7)))
        pos = o_content; total = 0; npresent = 0
        for i in range(cnt):
            cid, idx, ctype, csize = struct.unpack_from(">IHHQ", tmdd, crec + i * 0x30)
            want = tmdd[crec + i * 0x30 + 0x10: crec + i * 0x30 + 0x30]
            here = present(idx)
            line = "   content %08X idx %d type %04X(%s%s) size %d %s" % (cid, idx, ctype, "enc-flag" if ctype & 1 else "plain-flag", ",optional" if ctype & 0x4000 else "", csize, "" if here else "NOT IN FILE")
            if here:
                npresent += 1
                info = ncch_info(f, pos, csize)
                # verify SHA-256 only meaningful if stored plain
                if info and csize < 400e6:
                    f.seek(pos); hsh = hashlib.sha256()
                    left = csize
                    while left:
                        chunk = f.read(min(left, 1 << 22)); hsh.update(chunk); left -= len(chunk)
                    info += " | sha256 %s" % ("MATCHES TMD" if hsh.digest() == want else "differs from TMD")
                line += "\n      " + (info or "not readable as NCCH (encrypted content)")
                pos += al(csize); total += csize
            if i < 6 or i >= cnt - 1:
                print(line)
            elif i == 6:
                print("   ...")
        print("  contents present %d/%d, %d bytes; file ends at %d, expected %d (+meta %d)" % (npresent, cnt, total, size, pos, meta))

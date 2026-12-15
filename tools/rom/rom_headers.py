import struct, sys, zipfile, os

def ncsd(path):
    print("==", os.path.basename(path))
    with open(path, "rb") as f:
        h = f.read(0x4000)
        if h[0x100:0x104] != b"NCSD":
            print("  not NCSD"); return
        size = struct.unpack_from("<I", h, 0x104)[0] * 0x200
        mediaid = struct.unpack_from("<Q", h, 0x108)[0]
        print("  NCSD size 0x%X mediaId %016X" % (size, mediaid))
        used = 0
        for i in range(8):
            off, ln = struct.unpack_from("<II", h, 0x120 + i * 8)
            if not ln:
                continue
            off *= 0x200; ln *= 0x200
            used = max(used, off + ln)
            f.seek(off)
            n = f.read(0x200)
            magic = n[0x100:0x104]
            pid = struct.unpack_from("<Q", n, 0x108)[0]
            prog = struct.unpack_from("<Q", n, 0x118)[0]
            ver = struct.unpack_from("<H", n, 0x112)[0]
            prod = n[0x150:0x160].rstrip(b"\0").decode("ascii", "replace")
            flags = n[0x188:0x190]
            crypto = "NoCrypto" if flags[7] & 0x4 else "ENCRYPTED(flag7=%02X, flag3=%02X)" % (flags[7], flags[3])
            exefs_off, exefs_len = struct.unpack_from("<II", n, 0x1A0)
            romfs_off, romfs_len = struct.unpack_from("<II", n, 0x1B0)
            print("  part%d off 0x%X len 0x%X %s programId %016X product %s ncchVer %d %s exefs 0x%X romfs 0x%X" % (
                i, off, ln, magic, prog, prod, ver, crypto, exefs_len * 0x200, romfs_len * 0x200))
            if i == 0 and (flags[7] & 0x4):
                # exheader: title name + remaster version
                f.seek(off + 0x200)
                ex = f.read(0x400)
                print("   exheader name:", ex[0:8], "remaster ver:", struct.unpack_from("<H", ex, 0xE)[0])
                # exefs file table
                f.seek(off + exefs_off * 0x200)
                et = f.read(0x200)
                for j in range(10):
                    name = et[j * 16:j * 16 + 8].rstrip(b"\0")
                    if name:
                        o, l = struct.unpack_from("<II", et, j * 16 + 8)
                        print("   exefs:", name.decode(), "size 0x%X" % l)
        print("  used bytes 0x%X" % used)

def cia(path):
    print("==", os.path.basename(path))
    with open(path, "rb") as f:
        d = f.read()
    hs, typ, ver, cert, tik, tmd, meta, content = struct.unpack_from("<IHHIIIIQ", d, 0)
    print("  header %X cert %X tik %X tmd %X meta %X content %X" % (hs, cert, tik, tmd, meta, content))
    al = lambda x: (x + 63) & ~63
    o = al(hs) + al(cert)
    tikd = d[o:o + tik]
    # ticket: sig type 4 bytes, RSA-2048 => 0x140 header
    sigtype = struct.unpack_from(">I", tikd, 0)[0]
    base = {0x10004: 0x140, 0x10003: 0x240, 0x10005: 0x7C}.get(sigtype, 0x140)
    print("  tik sigtype %X issuer %s titleId %s ticketVer %d" % (
        sigtype, tikd[base:base + 0x40].rstrip(b"\0").decode("ascii", "replace"),
        tikd[base + 0x9C:base + 0xA4].hex(), struct.unpack_from(">H", tikd, base + 0xA6)[0]))
    o2 = o + al(tik)
    tmdd = d[o2:o2 + tmd]
    sigtype = struct.unpack_from(">I", tmdd, 0)[0]
    base = {0x10004: 0x140, 0x10003: 0x240, 0x10005: 0x7C}.get(sigtype, 0x140)
    tid = tmdd[base + 0x4C:base + 0x54].hex()
    tver = struct.unpack_from(">H", tmdd, base + 0x9C)[0]
    cnt = struct.unpack_from(">H", tmdd, base + 0x9E)[0]
    print("  tmd titleId %s titleVersion %d (v%d.%d.%d) contentCount %d" % (tid, tver, tver >> 10, (tver >> 4) & 0x3F, tver & 0xF, cnt))
    crec = base + 0xC4 + 0x24 * 64
    total = 0
    for i in range(cnt):
        cid, idx, ctype, csize = struct.unpack_from(">IHHQ", tmdd, crec + i * 0x30)
        total += csize
        if i < 5 or i >= cnt - 2:
            print("   content id %08X idx %d type %04X size %d" % (cid, idx, ctype, csize))
    print("  total content size declared by TMD: %d bytes; content actually in CIA: %d bytes" % (total, content))

def zl(path):
    print("==", os.path.basename(path))
    try:
        with zipfile.ZipFile(path) as z:
            for i in z.infolist():
                print("  ", ascii(i.filename), i.file_size, "encrypted" if i.flag_bits & 1 else "")
    except Exception as e:
        print("  err", e)

for a in sys.argv[1:]:
    kind, p = a.split("=", 1)
    {"ncsd": ncsd, "cia": cia, "zip": zl}[kind](p)

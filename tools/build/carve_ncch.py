r"""Cut the program content (content 0, an NCCH) out of a decrypted dump, as a bare .cxi.

Usage: python -I carve_ncch.py <dump> <out.cxi>

Two uses, both because the tools refuse the dump as it is although its content is readable:

1. A cart image (.3ds/.cci) whose partition 0 is decrypted but whose NCCH flags still say
   "encrypted" (crypto method not 0, the NoCrypto bit clear). Many "Decrypted.3ds" dumps are
   like that, the One Piece one here included. Zakuro and 3dsrecomp go by the flags and
   refuse it. The copy gets the flags a decrypted NCCH should have (crypto method 0,
   NoCrypto set). The other partitions (manual, system update) are left out.

2. An update .cia. 3dsrecomp refuses it ("this .cia is an update, not a game") but reads a
   bare NCCH, and the update's content 0 is exactly that: the updated exheader, the updated
   program and the update's RomFS. The NCCH of an update carries the update's own id
   (0004000E........); Zakuro names recompiled code by the id of the game it runs
   (00040000........), so the copy gets the game's id in the "program id" field at 0x118.

Nothing else is changed. The output is game data: it goes under build\, never in git.
"""
import struct
import sys

CHUNK = 1 << 20


def align(x):
    return (x + 63) & ~63


def locate(f, src):
    """(offset, size) of content 0 in a cart image or a .cia."""
    head = f.read(0x200)
    if head[0x100:0x104] == b"NCSD":
        off, size = struct.unpack_from("<II", head, 0x120)
        return off * 0x200, size * 0x200
    header_size, _type, _ver, cert, ticket, tmd, _meta, _content = struct.unpack_from("<IHHIIIIQ", head, 0)
    if header_size != 0x2020:
        sys.exit(f"{src}: neither a cart image nor a .cia")
    tmd_at = align(header_size) + align(cert) + align(ticket)
    f.seek(tmd_at)
    t = f.read(tmd)
    sig = struct.unpack_from(">I", t, 0)[0]
    body = {0x10003: 0x240, 0x10004: 0x140, 0x10005: 0x80}[sig]
    records = body + 0xC4 + 64 * 0x24
    # content 0 is the first one in the file; its record says how long it is
    _cid, index, _ctype, size = struct.unpack_from(">IHHQ", t, records)
    if index != 0:
        sys.exit(f"{src}: the first content is not content 0")
    return tmd_at + align(tmd), size


def main():
    src, dst = sys.argv[1], sys.argv[2]
    with open(src, "rb") as f:
        at, size = locate(f, src)
        f.seek(at)
        header = bytearray(f.read(0x200))
        if header[0x100:0x104] != b"NCCH":
            sys.exit(f"{src}: content 0 is not an NCCH")
        # a readable ExeFS starts with a file name, ".code" or "icon"/"banner"/"logo"
        exefs = at + struct.unpack_from("<I", header, 0x1A0)[0] * 0x200
        f.seek(exefs)
        name = f.read(8)
        if name.rstrip(b"\0") not in (b".code", b"icon", b"banner", b"logo"):
            sys.exit(f"{src}: content 0 is still encrypted (its ExeFS does not read)")
        notes = []
        program_id = struct.unpack_from("<Q", header, 0x118)[0]
        game_id = (program_id & 0xFFFFFFFF) | 0x0004000000000000
        if game_id != program_id:
            struct.pack_into("<Q", header, 0x118, game_id)
            notes.append(f"program id {program_id:016X} written as {game_id:016X}")
        if header[0x188 + 3] != 0 or not header[0x188 + 7] & 0x04:
            notes.append(f"crypto flags {header[0x188 + 3]:02X}/{header[0x188 + 7]:02X} written as decrypted")
            header[0x188 + 3] = 0
            header[0x188 + 7] |= 0x04
        f.seek(at + 0x200)
        left = size - 0x200
        with open(dst, "wb") as out:
            out.write(header)
            while left:
                block = f.read(min(CHUNK, left))
                if not block:
                    sys.exit(f"{src}: content 0 is cut short")
                out.write(block)
                left -= len(block)
    print(f"{dst}: program {game_id:016X}, {size} bytes" + "".join(f"; {n}" for n in notes))


if __name__ == "__main__":
    main()

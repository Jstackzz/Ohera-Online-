r"""Make the fixed netplay save of One Piece: Great Pirate Colosseum (JP 1.1.0) from a save the game made.

    python -I tools\save\mksave.py IN            show what is in the save
    python -I tools\save\mksave.py IN OUT        write the netplay save

IN is `OP_SAVEDATA.DAT`, or a folder that holds one somewhere below it (a save folder of Zakuro, for
example `...\user\savedata\000400000018EA00`). It should be the save of a first boot (boot the game once,
answer the dialogs, close it): then the result is the same 0x8000 bytes on every PC, and the tool says so
by comparing a SHA-256. OUT is a file, or a folder: then `OP_SAVEDATA.DAT` is written into it.

What the tool changes in block 0 of the save (layout: docs\engine\SAVE.md; nothing else is touched):

    0xDC..0xEB   fighter and assist bits 0..124 set: all 23 fighters and all 102 assists unlocked
    0x9F0        first-boot flag = 1: no dialogs at the next boot
    0x04         the save's random number = a fixed value
    0x7FF8..     the last 8 bytes = 0 (they are not save data, see SAVE.md)
    0x00         the checksum

The tool holds nothing from the game: every byte it does not set comes from the save it is given.
Exit code: 0 written and the bytes are the expected ones (or only shown); 1 not a save of this game;
2 written with --force although the bytes are not the expected ones.
"""
import argparse
import hashlib
import os
import struct
import sys

NAME = "OP_SAVEDATA.DAT"
BLOCK = 0x8000
VERSION = 0x1770            # the save version of One Piece 1.1.0 (file offset 0x10)
RANDOM = 0x4F504647         # the fixed value for the save's random number
BITS = 125                  # ids 500..624: 23 fighters, 102 assists
# SHA-256 of the netplay save made from a first boot's save, by save version.
EXPECTED = {
    0x1770: "9b8eaed0d1c9456f89d5233c1d6124b7a17cecba997ddedd78423d1ed9ce9b42",
}


def checksum(block):
    """16-bit end-around-carry sum of the block's 0x4000 words; 0xFFFF for a valid block."""
    s = 0
    for (w,) in struct.iter_unpack("<H", block):
        s += w
        s = (s & 0xFFFF) + (s >> 16)
    return s


def find(path):
    if os.path.isfile(path):
        return path
    hits = [os.path.join(d, NAME) for d, _, files in os.walk(path) if NAME in files]
    if len(hits) != 1:
        sys.exit(f"{path}: {len(hits)} files named {NAME} below it, need exactly one")
    return hits[0]


def load(path):
    data = open(path, "rb").read()
    if len(data) < BLOCK:
        sys.exit(f"{path}: {len(data)} bytes, a save has at least {BLOCK}")
    d = bytearray(data[:BLOCK])
    magic, size, version = struct.unpack_from("<4sII", d, 8)
    if magic != b"Save" or size != BLOCK:
        sys.exit(f"{path}: not a save block of this game")
    if checksum(d) != 0xFFFF:
        sys.exit(f"{path}: the checksum of block 0 is wrong (sum {checksum(d):#06x})")
    if version not in EXPECTED:
        sys.exit(f"{path}: save version {version:#x}, this tool knows {', '.join(map(hex, EXPECTED))}")
    return d, version


def show(d):
    u16 = lambda o: struct.unpack_from("<H", d, o)[0]
    u32 = lambda o: struct.unpack_from("<I", d, o)[0]
    bits = [n for n in range(u32(0x4DC) * 8) if d[0xDC + (n >> 3)] >> (n & 7) & 1]
    items = [u16(0x59E0 + i * 4) for i in range(0x180)]
    print(f"  version {u32(0x10):#x}, random {u32(4):#010x}, first-boot flag {u32(0x9F0)}, flags {u32(0x9EC):#x}")
    print(f"  fighters unlocked: {sum(1 for n in bits if n < 23)} of 23 (ids {[500 + n for n in bits if n < 23]})")
    print(f"  assists unlocked:  {sum(1 for n in bits if 23 <= n < BITS)} of 102")
    print(f"  money {u32(0x98)}, items owned {sum(1 for i in items if i != 0xFFFF)}, "
          f"crews {sum(1 for i in range(100) if d[0x9FE + i * 0xBC])}, "
          f"saved teams {sum(1 for i in range(3) if d[0x5FE0 + i * 0x16])}")
    print(f"  sha256 {hashlib.sha256(d).hexdigest()}")


def make(d):
    for n in range(BITS):
        d[0xDC + (n >> 3)] |= 1 << (n & 7)
    struct.pack_into("<I", d, 0x9F0, 1)
    struct.pack_into("<I", d, 4, RANDOM)
    d[BLOCK - 8:BLOCK] = bytes(8)
    d[0:2] = b"\0\0"
    struct.pack_into("<H", d, 0, checksum(d) ^ 0xFFFF)
    assert checksum(d) == 0xFFFF
    return d


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("input", metavar="IN")
    p.add_argument("output", metavar="OUT", nargs="?")
    p.add_argument("--force", action="store_true", help="write even when the result is not the expected bytes")
    a = p.parse_args()

    src = find(a.input)
    d, version = load(src)
    print(src)
    show(d)
    if not a.output:
        return 0

    make(d)
    digest = hashlib.sha256(d).hexdigest()
    same = digest == EXPECTED[version]
    if not same and not a.force:
        print(f"not written: the result would not be the fixed netplay save (sha256 {digest},\n"
              f"expected {EXPECTED[version]}). The input is not a first boot's save: it holds settings,\n"
              "records or progress of its own. Make one with a new save folder, or pass --force.")
        return 1
    out = os.path.join(a.output, NAME) if os.path.isdir(a.output) else a.output
    with open(out, "wb") as f:
        f.write(d)
    print(out)
    show(d)
    print("the fixed netplay save" if same else "written with --force: NOT the fixed netplay save")
    return 0 if same else 2


if __name__ == "__main__":
    sys.exit(main())

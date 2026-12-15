r"""How far a hash range's memory is written in a fight: hash it and what lies around it in small pieces.

    python -I netplay\tools\span.py <run name> --range rules=0x51670C>0x56DFC:0x1388 [--range ...]
        [--before 0x100] [--after 0x400] [--piece 0x40] [--game dbz-jp] [--load STATE] [--frames N]
        [--from FRAME] [--env K=V ...]

Each range is cut into pieces of `--piece` bytes, from `--before` bytes before its start to `--after` bytes
past its end, and the run writes every piece's hash after every frame from `--from` on (ZAKURO_HASH_REGIONS;
an address may be a pointer chain `a>b>c`). Printed for each range: the pieces that changed at least once,
with the number of frames they changed in. A piece past the end that changes means the range is too short
for what the game writes there; nothing changing past the end, and the last pieces inside changing, is a
range of the right length (or one that ends before memory nobody writes).
"""
import argparse
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
WORK = r"<your checkout>/work\opfg-rollback"


def parse_range(spec):
    name, _, rest = spec.partition("=")
    addr, _, length = rest.rpartition(":")
    chain = addr.split(">")
    return name, chain, int(length, 0)


def chain_text(chain, delta):
    *head, last = chain
    return ">".join(head + [hex(int(last, 0) + delta)])


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("name")
    p.add_argument("--range", action="append", required=True)
    p.add_argument("--before", type=lambda v: int(v, 0), default=0x100)
    p.add_argument("--after", type=lambda v: int(v, 0), default=0x400)
    p.add_argument("--piece", type=lambda v: int(v, 0), default=0x40)
    p.add_argument("--game", default="dbz-jp")
    p.add_argument("--load", default=os.path.join(WORK, "dbz", "states", "versus.state"))
    p.add_argument("--frames", type=int, default=16000)
    p.add_argument("--from", dest="first", type=int, default=13100)
    p.add_argument("--env", action="append", default=[])
    p.add_argument("--keep", action="store_true")
    a = p.parse_args()

    pieces = []  # (range name, offset from the range's start, column name)
    regions = []
    for spec in a.range:
        name, chain, length = parse_range(spec)
        start = -min(a.before, int(chain[-1], 0)) if len(chain) == 1 else -a.before
        for at in range(start, length + a.after, a.piece):
            column = f"{name}{'m' if at < 0 else 'p'}{abs(at):x}"
            regions.append(f"{column}={chain_text(chain, at)}:{hex(a.piece)}")
            pieces.append((name, at, length, column))
    hashes = os.path.join(WORK, a.name + ".hash")
    cmd = [sys.executable, "-I", os.path.join(HERE, "rb.py"), a.name, "--fresh", "--game", a.game, "--frames", str(a.frames),
           "--env", f"ZAKURO_HASH={hashes}", "--env", "ZAKURO_HASH_REGIONS=" + ";".join(regions),
           "--env", f"ZAKURO_HASH_FROM={a.first}"]
    if a.load:
        cmd += ["--load", a.load]
    for kv in a.env:
        cmd += ["--env", kv]
    out = subprocess.run(cmd, capture_output=True, text=True).stdout
    print("\n".join(line for line in out.splitlines() if "outcome" in line or "exit" in line))

    with open(hashes) as f:
        head = f.readline().split()
        rows = [line.split() for line in f if len(line.split()) == len(head)]
    for name in dict.fromkeys(piece[0] for piece in pieces):
        changed = []
        for _, at, length, column in (piece for piece in pieces if piece[0] == name):
            i = head.index(column)
            n = sum(1 for prev, now in zip(rows, rows[1:]) if prev[i] != now[i])
            if n:
                changed.append((at, n))
        length = next(piece[2] for piece in pieces if piece[0] == name)
        inside = [at for at, _ in changed if 0 <= at < length]
        past = [(at, n) for at, n in changed if at >= length]
        before = [(at, n) for at, n in changed if at < 0]
        print(f"{name}: length {length:#x}; pieces of {a.piece:#x} that changed: {len(inside)} inside"
              f" (last from {max(inside):#x})" if inside else f"{name}: length {length:#x}; nothing inside changed")
        for label, group in (("before the start", before), ("past the end", past)):
            if group:
                print(f"  {label}: " + ", ".join(f"{at:+#x} ({n} frames)" for at, n in group))
            else:
                print(f"  {label}: nothing changed")
    if not a.keep:
        os.remove(hashes)
        import shutil
        shutil.rmtree(os.path.join(WORK, a.name), ignore_errors=True)


if __name__ == "__main__":
    main()

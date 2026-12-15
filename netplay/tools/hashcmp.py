r"""Compare the per-frame hash files two runs of the harness wrote (ZAKURO_HASH).

    python -I netplay\tools\hashcmp.py a.hash b.hash [c.hash ...]

Prints, for every column, how many frames both files have and the first frame at which it differs.
Exit code 0 only if every column of every file agrees with the first file on every common frame.
"""
import sys


def load(path):
    with open(path) as f:
        head = f.readline().split()
        rows = {}
        for line in f:
            parts = line.split()
            if len(parts) == len(head):
                rows[int(parts[0])] = parts[1:]
    return head[1:], rows


def main():
    names, base = load(sys.argv[1])
    bad = False
    for other in sys.argv[2:]:
        names2, rows = load(other)
        if names2 != names:
            sys.exit(f"{other}: other columns")
        common = sorted(set(base) & set(rows))
        if not common:
            sys.exit(f"{other}: no frame in common")
        print(f"{other}: frames {common[0]}..{common[-1]} ({len(common)} in common)")
        for i, name in enumerate(names):
            first = next((f for f in common if base[f][i] != rows[f][i]), None)
            count = sum(base[f][i] != rows[f][i] for f in common)
            if first is None:
                print(f"  {name:8} same on every frame")
            else:
                bad = True
                print(f"  {name:8} DIFFERS first at frame {first}, on {count} frames")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())

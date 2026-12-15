r"""Every fighter and assist of the other game, at least once, in a session of each program (round 13, item 2).

    python -I netplay\tools\sweep.py list  op|dbz
    python -I netplay\tools\sweep.py play  op|dbz [--only 0,5] [--tag w] [--port 7800] [--lag 30:10:20]
    python -I netplay\tools\sweep.py play  mixed [--count 32] [--only ...] [--tag m] [--port 7800]

`op`: the One Piece program with Dragon Ball's 25 fighters as guests (200..224, the EX form) and its 122 assists
(25..154 less the 8 empty places): each pair is two teams of one guest and four Dragon Ball assists, 16 pairs.
`dbz`: the Dragon Ball program with One Piece's 23 fighters (500..522) and 102 assists (523..624): two teams of
one One Piece fighter and four One Piece assists, 13 pairs. Both cycle through the ids so every id is in a team
at least once (the last pairs repeat a few). A pair passes as `net.py pair` says: both sides end Left, the same
winner, the words and the state hash before every frame equal. Set OPFG_RECOMP for the One Piece library (the
real-cards build loads Dragon Ball's assist cards); the Dragon Ball program takes net.py's own.

`mixed` (round 15): the One Piece program with mixed teams, One Piece fighters (500..522) and Dragon Ball
fighters (200..224) on one team, 1 to 3 fighters, assists of either game in the columns left (two a column); most teams hold both games.
Drawn from a fixed seed, so `--count N` gives the same pairs every time. Each pair has its own stage (0..5, a
cross battle's), made up players (mash seeds) and one of four lags (30:10:20 to 200:80:300, the deeper ones
forcing more frames run again). A failed pair's lines that name a desync are printed with it.
"""
import argparse
import os
import random
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DBZ_EMPTY = {49, 50, 104, 110, 122, 123, 126, 134}   # dbzteams.EMPTY_ASSISTS
PROGRAMS = {
    # the real-cards library (OPFG_RECOMP=...\recomp-real) needs formats-text's cards as a mods folder on both
    # sides and the start state made with it (n2m.state, round 12); without them no fight loads
    "op": dict(game="op-jp", fighters=list(range(200, 225)),
               assists=[i for i in range(25, 155) if i not in DBZ_EMPTY], stages=7, frames=5200,
               extra=["--state", "n2m.state", "--mods", r"<your checkout>/work\opfg-rollback\cards"]),
    "dbz": dict(game="dbz-jp", fighters=list(range(500, 523)), assists=list(range(523, 625)), stages=6, frames=4400,
                extra=[]),
}
PROGRAMS["mixed"] = dict(PROGRAMS["op"], stages=6)
LAGS = ["30:10:20", "60:20:50", "120:40:150", "200:80:300"]


def mixed_plan(count):
    """(stage, teams, lag, seeds) of `count` pairs of mixed teams, the same every time."""
    rng = random.Random(15)
    games = {"op": (list(range(500, 523)), list(range(523, 625))),
             "db": (list(range(200, 225)), PROGRAMS["op"]["assists"])}
    pairs = []
    for n in range(count):
        sides = []
        for side in range(2):
            k = rng.randint(1, 3)
            kinds = [rng.choice("op db".split()) for _ in range(k)]
            if k > 1 and len(set(kinds)) == 1 and rng.random() < 0.8:
                kinds[-1] = "db" if kinds[0] == "op" else "op"
            fighters = []
            for kind in kinds:
                fighters.append(rng.choice([f for f in games[kind][0] if f not in fighters]))
            assists = []
            for _ in range(rng.randint(0, 2 * (3 - k))):   # three columns: a fighter or two assists each
                pool = games[rng.choice("op db".split())][1]
                assists.append(rng.choice([s for s in pool if s not in assists]))
            team = "+".join(map(str, fighters)) + ("/" + "+".join(map(str, assists)) if assists else "")
            sides.append(team)
        pairs.append((n % 6, ";".join(sides), LAGS[n % 4], f"{2 * n + 11},{2 * n + 12}"))
    return pairs


def plan(prog):
    p = PROGRAMS[prog]
    f, s = p["fighters"], p["assists"]
    teams_needed = max(len(f), -(-len(s) // 4))
    teams_needed += teams_needed % 2
    pairs = []
    for n in range(teams_needed // 2):
        sides = []
        for k in (2 * n, 2 * n + 1):
            assists = [s[(4 * k + j) % len(s)] for j in range(4)]
            sides.append(f"{f[k % len(f)]}/" + "+".join(map(str, assists)))
        pairs.append((n % p["stages"], ";".join(sides)))
    return pairs


def pair(prog, stage, teams, lag, port, tag, seeds=None):
    p = PROGRAMS[prog]
    cmd = [sys.executable, "-I", os.path.join(HERE, "net.py"), "pair", "--game", p["game"], "--teams", teams,
           "--stage", str(stage), "--time", "30", "--lag", lag, "--hash", "1", "--frames", str(p["frames"]),
           "--port", str(port), "--tag", tag, *p["extra"], *(["--seeds", seeds] if seeds else [])]
    run = subprocess.run(cmd, capture_output=True, text=True)
    out = run.stdout + run.stderr
    hashes = re.findall(r"match \d+: (\d+) state hashes on both sides: (.*)", out)
    winners = re.search(r"winners: side 0 saw (\[.*\]), side 1 saw (\[.*\])", out)
    passed = "pair: PASSED" in out
    told = [line for line in out.splitlines() if re.search(r"desync|differ|panick|did not load", line, re.I)][:4]
    tail = "" if passed else " | " + " / ".join(told + out.strip().splitlines()[-3:])
    return passed, (f"{'PASSED' if passed else 'FAILED'}: hashes {hashes}, winners "
                    f"{winners.groups() if winners else '?'}{tail}")


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("what", choices=["list", "play"])
    a.add_argument("prog", choices=sorted(PROGRAMS))
    a.add_argument("--lag", default="30:10:20")
    a.add_argument("--port", type=int, default=7800)
    a.add_argument("--only", default="")
    a.add_argument("--tag", default="w")
    a.add_argument("--count", type=int, default=32, help="mixed: how many pairs")
    a = a.parse_args()
    pairs = mixed_plan(a.count) if a.prog == "mixed" else [(stage, teams, a.lag, None) for stage, teams in plan(a.prog)]
    only = [int(n) for n in a.only.split(",") if n] or range(len(pairs))
    ok = True
    for n in only:
        stage, teams, lag, seeds = pairs[n]
        about = f"{n}: {teams}, stage {stage}" + (f", lag {lag}, seeds {seeds}" if seeds else "")
        if a.what == "list":
            print(about)
            continue
        passed, text = pair(a.prog, stage, teams, lag, a.port, a.tag, seeds)
        ok &= passed
        print(f"{about}: {text}", flush=True)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())

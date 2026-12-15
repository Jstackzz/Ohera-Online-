r"""Dragon Ball's own netplay: every shape of team, and worse lines (as One Piece's rounds 3, 4 and 8).

    python -I netplay\tools\dbzteams.py list
    python -I netplay\tools\dbzteams.py play [--only 0,5] [--tag a] [--port 7700] [--lag 30:10:20]
    python -I netplay\tools\dbzteams.py lines [--tag l] [--port 7760]

`play`: the nine shapes a pick can give (1, 2 or 3 fighters, 0 to (3 - fighters) * 2 assists), each against a
full team (1 + 4, 2 + 2 or 3 + 0) once on each side, and 1 + 0 against itself: 19 pairs of `net.py pair --game
dbz-jp`. `lines`: three against three over 60:20:50, 120:40:150 and 200:80:300. Dragon Ball's ids: fighters
0..24, assists 25..154 (`opfg_ids` of `overrides\dbz-jp`). A pair passes as `net.py pair` says: both sides
end Left, the same winner, the words and the state hash before every frame equal.
"""
import argparse
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SHAPES = [(1, 0), (1, 1), (1, 2), (1, 3), (1, 4), (2, 0), (2, 1), (2, 2), (3, 0)]
FULL = [(1, 4), (2, 2), (3, 0)]
FRAMES = {1: 3600, 2: 4400, 3: 5200}
FIGHTERS, ASSISTS, FIRST_ASSIST, STAGES = 25, 130, 25, 6


# the 8 empty places of the assist code table (docs\engine\DBZ-NET.md section 7): the loader waits for ever on
# their files, the team rule (`opfg_ids`) refuses them; a team here steps over them to the next id
EMPTY_ASSISTS = {49, 50, 104, 110, 122, 123, 126, 134}


def team(shape, first_fighter, first_assist):
    fighters, assists = shape
    text = "+".join(str((first_fighter + i) % FIGHTERS) for i in range(fighters))
    picked, at = [], first_assist
    while len(picked) < assists:
        assist = FIRST_ASSIST + at % ASSISTS
        at += 1
        if assist not in EMPTY_ASSISTS:
            picked.append(assist)
    if picked:
        text += "/" + "+".join(map(str, picked))
    return text


def plan():
    pairs = []
    for n, shape in enumerate(SHAPES):
        full = FULL[n % 3]
        for side in (0, 1):
            number = len(pairs)
            mine, theirs = team(shape, 3 * number, 7 * number), team(full, 3 * number + 11, 7 * number + 50)
            teams = (mine, theirs) if side == 0 else (theirs, mine)
            what = "{}+{} against {}+{}".format(*((shape + full) if side == 0 else (full + shape)))
            pairs.append((number % STAGES, ";".join(teams), FRAMES[max(shape[0], full[0])], what))
    pairs.append((len(pairs) % STAGES, team((1, 0), 5, 0) + ";" + team((1, 0), 9, 0), FRAMES[1], "1+0 against 1+0"))
    return pairs


def pair(stage, teams, frames, lag, port, tag):
    cmd = [sys.executable, "-I", os.path.join(HERE, "net.py"), "pair", "--game", "dbz-jp", "--teams", teams, "--stage", str(stage),
           "--time", "30", "--lag", lag, "--hash", "1", "--frames", str(frames), "--port", str(port), "--tag", tag]
    out = subprocess.run(cmd, capture_output=True, text=True).stdout
    hashes = re.findall(r"match \d+: (\d+) state hashes on both sides: (.*)", out)
    winners = re.search(r"winners: side 0 saw (\[.*\]), side 1 saw", out)
    passed = "pair: PASSED" in out
    return passed, f"{'PASSED' if passed else 'FAILED'}: hashes {hashes}, winners {winners.group(1) if winners else '?'}"


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("what", choices=["list", "play", "lines"])
    p.add_argument("--lag", default="30:10:20")
    p.add_argument("--port", type=int, default=7700)
    p.add_argument("--only", default="")
    p.add_argument("--tag", default="a")
    a = p.parse_args()
    if a.what == "lines":
        runs = [(1, "0+1+2;3+4+5", 5200, lag) for lag in ("60:20:50", "120:40:150", "200:80:300")]
        results = [pair(stage, teams, frames, lag, a.port, a.tag) for stage, teams, frames, lag in runs]
        for (_, teams, _, lag), (_, text) in zip(runs, results):
            print(f"{teams} over {lag}: {text}")
        return 0 if all(ok for ok, _ in results) else 1
    pairs = plan()
    only = [int(n) for n in a.only.split(",") if n] or range(len(pairs))
    ok = True
    for n in only:
        stage, teams, frames, what = pairs[n]
        if a.what == "list":
            print(f"{n}: {what}: {teams}, stage {stage}, {frames} frames")
            continue
        passed, text = pair(stage, teams, frames, a.lag, a.port, a.tag)
        ok &= passed
        print(f"{n}: {what} ({teams}, stage {stage}): {text}", flush=True)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())

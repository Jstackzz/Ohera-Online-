r"""Every shape of team a pick can end with, in a session. One Piece: Great Pirate Colosseum JP 1.1.0.

    python -I netplay\tools\teams.py list                 the plan
    python -I netplay\tools\teams.py play [--only 0,5] [--tag s] [--port 7501] [--lag 30:10:20]

With the rule "when the pick clock runs out, what is in the slots is the team", a team can be any shape the
select's three columns allow: 1, 2 or 3 fighters and 0 to (3 - fighters) * 2 assists, nine shapes, six of them
with a column empty or half filled. `play` runs each shape against a full team (1 + 4, 2 + 2 or 3 + 0), once on
each side, and the smallest team against itself: 19 pairs of the harness through `System::session_start`
(`net.py pair`, the header as it is), over a line with lag. A pair passes as in `unlocks.py play`: both sides
loaded the teams asked for (and nobody in the slots past them), the confirmed words and the state hash before
every frame are equal, both saw the same winner.

Needs the start state (`net.py start`). Everything the runs write stays in `work\opfg-rollback\`.
"""
import argparse
import sys
import os

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import unlocks  # noqa: E402

SHAPES = [(1, 0), (1, 1), (1, 2), (1, 3), (1, 4), (2, 0), (2, 1), (2, 2), (3, 0)]
FULL = [(1, 4), (2, 2), (3, 0)]
FRAMES = {1: 4500, 2: 5500, 3: 7000}   # a run long enough for the result on a clock of 30, by the most fighters a side


def team(shape, first_fighter, first_assist):
    fighters, assists = shape
    text = "+".join(str(unlocks.FIRST + (first_fighter + i) % unlocks.FIGHTERS) for i in range(fighters))
    if assists:
        text += "/" + "+".join(str(unlocks.FIRST + unlocks.FIGHTERS + (first_assist + i) % unlocks.ASSISTS) for i in range(assists))
    return text


def plan():
    """(stage, teams, frames, what) of every pair"""
    pairs = []
    for n, shape in enumerate(SHAPES):
        full = FULL[n % 3]
        for side in (0, 1):
            number = len(pairs)
            mine = team(shape, 3 * number, 7 * number)
            theirs = team(full, 3 * number + 11, 7 * number + 50)
            teams = (mine, theirs) if side == 0 else (theirs, mine)
            what = "{}+{} against {}+{}".format(*((shape + full) if side == 0 else (full + shape)))
            pairs.append((number % unlocks.STAGES, ";".join(teams), FRAMES[max(shape[0], full[0])], what))
    pairs.append((len(pairs) % unlocks.STAGES, team((1, 0), 5, 0) + ";" + team((1, 0), 9, 0), FRAMES[1], "1+0 against 1+0"))
    return pairs


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("what", choices=["list", "play"])
    p.add_argument("--lag", default="30:10:20")
    p.add_argument("--port", type=int, default=7501)
    p.add_argument("--only", default="", help="only these pairs of the plan, `3,6,8`")
    p.add_argument("--tag", default="s", help="the letter in the runs' names (two `play` at once need two)")
    a = p.parse_args()
    pairs = plan()
    if a.what == "list":
        for number, (stage, teams, frames, what) in enumerate(pairs):
            print(f"pair {number}: {what}: stage {stage}, {teams}, {frames} frames")
        return 0
    result = unlocks.cmd_play(a, [pair[:3] for pair in pairs], a.tag)
    print("teams: " + result)
    return 1 if "FAILED" in result else 0


if __name__ == "__main__":
    sys.exit(main())

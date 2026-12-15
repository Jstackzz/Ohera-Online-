"""Phase 3's ground: a Dragon Ball team in the One Piece program, in a session (round 10).

    python -I netplay\\tools\\cross.py probe [--teams "500+501+502;200+201+202"] [--stage 4] [--type 0] [--frames 2600]
    python -I netplay\\tools\\cross.py pair  [--teams ...] [--stage 4] [--type 0] [--role same] [--lag 30:10:20]

A Dragon Ball fighter n travels as 200 + n (the game's own way: `setup_from_session` makes it n with the EX-form
flag and colour 7). The game takes a fight as a cross battle when the session's type byte (`session + 0x28A`,
`0x00666FFA`) is 5 or 0xF (`docs\\engine\\CROSS.md`). Since round 11 the library writes 5 itself when either
team holds an id from 200 to 224 (`overrides\\op-jp\\opfg_net.c`, `start_net_fight`). `--type N` still pokes
the byte before every frame of the loading, the same on both sides (default 0: not poked), for a library
without that. `probe` is one straight run with two made-up players, the words written after every frame: the
type byte, the cross-battle flag (`setup + 0x2A0C`), the fight's mode. `pair` is `net.py pair` (with the pokes
when asked).
"""

import argparse
import os
import re
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import net  # noqa: E402

TYPE = "0x666FFA"
WATCH = "stype=0x666FFA;cross=0x684DC4;mode=0x6823C4;objmgr=0x52419C"


def pokes(kind, first, last):
    return "ZAKURO_POKE=" + ";".join(f"{frame}:{TYPE}:{kind}:1" for frame in range(first, last))


def cmd_probe(a):
    net.need_state()
    name = "n2x-cross"
    env = [*net.fight_env(a), "OPFG_TEST_MASH=1,2", "OPFG_TEST_HASH=0", f"OPFG_TEST_LOG={net.path(name, 'net.log')}",
           f"ZAKURO_HASH={net.path(name + '.hash')}", "ZAKURO_HASH_REGIONS=rng=0x520CE0>0:0x1398", f"ZAKURO_WATCH={WATCH}"]
    if a.type:
        # the run starts at the state's frame; the fight loads in the LOADING frames after it
        env.append(pokes(a.type, net.STATE_AT, net.STATE_AT + net.LOADING))
    out = net.from_state(name, a.frames, env=env)
    print(net.report_lines(out, "outcome", "panicked", "ERROR", "link:"))
    print("\n".join(note for note in net.notes_of(os.path.join(net.WORK, name, "net.log")) if "# tick" not in note))
    head, rows = net.load_columns(net.path(name + ".hash"))
    last = None
    for frame in sorted(rows):
        now = tuple(rows[frame][head.index(c)] for c in ("stype", "cross", "mode", "objmgr"))
        now = now[:3] + (now[3] != "00000000",)
        if now != last:
            print(f"frame {frame}: type {now[0]} cross {now[1]} mode {now[2]} fight {'up' if now[3] else 'none'}")
            last = now
    if not a.keep:
        shutil.rmtree(os.path.join(net.WORK, name), ignore_errors=True)
        os.remove(net.path(name + ".hash"))
    return "probe: done"


def cmd_pair(a):
    cmd = [sys.executable, "-I", os.path.join(net.HERE, "net.py"), "pair", "--teams", a.teams, "--stage", str(a.stage),
           "--time", str(a.time), "--lag", a.lag, "--hash", "1", "--role", a.role, "--frames", str(a.frames), "--port", str(a.port)]
    if a.type:
        # a pair's run starts at frame 0 with the start state loaded; greeting and loading take a few hundred frames.
        # the byte stays 5 through the fight once set (probe), so writing it again changes nothing
        cmd += ["--env", pokes(a.type, 0, 1500)]
    text = subprocess.run(cmd, capture_output=True, text=True).stdout
    print(text)
    return "cross pair: PASSED" if "pair: PASSED" in text else "cross pair: FAILED"


# `real`: the real cards (each console on its own team, the cards folder on both sides, the start state made with
# it, the library with overrides\op-jp\real-cards). Cross battle, mixed team, and both teams mixed, over the worse
# lines, then a series of two of each over 30:10:20
REAL_TEAMS = {"cross": ("500+501+502;200+201+202", 4), "mixed": ("503+504+505;218+510+201", 3),
              "both mixed": ("205+504+206;218+510+201", 5)}
REAL_LINES = ("60:20:50", "120:40:150", "200:80:300")


def real_pair(teams, stage, lag, frames, after, a):
    cmd = [sys.executable, "-I", os.path.join(net.HERE, "net.py"), "pair", "--teams", teams, "--stage", str(stage),
           "--time", "30", "--lag", lag, "--hash", "1", "--role", "own", "--frames", str(frames), "--port", str(a.port),
           "--tag", "x", "--state", a.state, "--mods", a.mods]
    if after:
        cmd += ["--after", after]
    env = dict(os.environ, OPFG_RECOMP=a.recomp)
    out = subprocess.run(cmd, capture_output=True, text=True, env=env).stdout
    hashes = re.findall(r"match \d+: (\d+) state hashes on both sides: (.*)", out)
    winners = re.search(r"winners: side 0 saw (\[.*\]), side 1 saw (\[.*\])", out)
    ends = re.findall(r"side \d ended: (.*)", out)
    # the ticks each side ran and how many of them waited (for the other side's words: the window full)
    ran = re.findall(r"outcome:\s+\w+ after (\d+) frames", out)
    waited = re.findall(r"waited (\d+) \(greeting (\d+), window (\d+)", out)
    ok = "pair: PASSED" in out
    return ok, (f"{'PASSED' if ok else 'FAILED'}: hashes {hashes}, winners {winners.groups() if winners else '?'}, ends {ends}, "
                f"ticks run {ran} of {frames + net.LOADING + 1500}, waited (all, greeting, window) {waited}")


def cmd_real(a):
    # a run has `frames` + 2,100 ticks, and over 200:80:300 a third of them and more wait on a full window: 8,000
    runs = [(what, lag, 8000 if lag == "200:80:300" else 5200, "") for lag in REAL_LINES for what in REAL_TEAMS]
    runs += [(what, "30:10:20", 9000, "again,leave") for what in REAL_TEAMS]
    if a.only:
        runs = [runs[int(n)] for n in a.only.split(",")]
    ok = True
    for what, lag, frames, after in runs:
        teams, stage = REAL_TEAMS[what]
        passed, text = real_pair(teams, stage, lag, frames, after, a)
        ok &= passed
        print(f"{what} ({teams}, stage {stage}) over {lag}{', a series of two' if after else ''}: {text}", flush=True)
    return "real: PASSED" if ok else "real: FAILED"


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("what", choices=["probe", "pair", "real"])
    p.add_argument("--state", default="n2m.state", help="real: the start state made with the cards folder")
    p.add_argument("--mods", default=os.path.join(net.WORK, "cards"), help="real: the cards folder")
    p.add_argument("--recomp", default=os.path.join(net.WORK, "recomp-real"), help="real: the library with the real cards")
    p.add_argument("--only", default="", help="real: the runs to play, by number")
    p.add_argument("--teams", default="500+501+502;200+201+202")
    p.add_argument("--stage", type=int, default=4)
    p.add_argument("--time", type=int, default=30)
    p.add_argument("--type", type=int, default=0)
    p.add_argument("--frames", type=int, default=2600)
    p.add_argument("--lag", default="30:10:20")
    p.add_argument("--role", default="same")
    p.add_argument("--port", type=int, default=7541)
    p.add_argument("--rounds", type=int, default=0)
    p.add_argument("--keep", action="store_true")
    a = p.parse_args()
    result = globals()["cmd_" + a.what](a)
    print(result)
    return 1 if "FAILED" in result else 0


if __name__ == "__main__":
    sys.exit(main())

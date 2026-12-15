"""A fight played from a feed of both players' words: the core's watch mode (System::watch_start), tried in the harness.

    python -I netplay\\tools\\watch.py play [--only replay,seek,late,cut,stall,other] [--teams "A;B"] [--after again,leave]
    python -I netplay\\tools\\watch.py assists      the same on a fight with assists called by touches (2 + 2 against 1 + 4)
    python -I netplay\\tools\\watch.py names        two sides whose start states differ: the greeting says what differs
    python -I netplay\\tools\\watch.py size LOG     how big a session's log is as a feed

`play` first records a fight: a pair of the harness over a line with lag (`net.py pair`, a state hash before every
frame), by default three fighters a side and two matches. Side 0's log is the feed. Then one watcher per check, each
a harness run started with the feed's file and nothing else of the pair:

    replay  the whole file, not followed: every hash of the feed against the watcher's own, the end `Left`
    seek    the same with the first 2000 frames of the first match run without being shown
    late    the file grows while the watcher plays, at 60 ticks a second: 1500 frames are there when it starts
            (joined late), then pieces of 5 to 90 frames, some cut in the middle of a line, and two stalls of 3 s
    cut     the file ends in the middle of a line, not followed: the end is `Gone`, every hash up to there equal
    stall   the same file followed, and nothing more comes: `Gone` after 10 s
    other   the feed's record names another start state and other mods: refused before a frame runs, with the reason

Needs the start state (`net.py start`). Everything the runs write is in `work\\opfg-rollback\\` and is deleted at the
end unless `--keep` is given.
"""

import argparse
import os
import random
import re
import shutil
import subprocess
import sys
import time
import zlib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import net  # noqa: E402

HERE, WORK, path = net.HERE, net.WORK, net.path
TEAMS = "500+501+502;503+504+505"
ASSIST_TEAMS = "500+501/523+524;503/530+531+532+533"
# --game, --state, --mods: what the pair is told, and the mods folder the watcher lays in
MORE_PAIR = []
MODS = ""


def record(a, tag, teams, after, inputs=None):
    """A pair whose logs are kept; side 0's log."""
    cmd = [sys.executable, "-I", os.path.join(HERE, "net.py"), "pair", "--lag", a.lag, "--teams", teams, "--stage", str(a.stage),
           "--time", str(a.time), "--frames", str(a.frames), "--hash", "1", "--after", after, "--port", str(a.port), "--tag", tag, "--keep"]
    if inputs:
        cmd += ["--seeds", "idle,idle", "--inputs", inputs]
    cmd += MORE_PAIR
    text = subprocess.run(cmd, capture_output=True, text=True).stdout
    print("\n".join(line for line in text.splitlines() if line.startswith(("match ", "winners", "pair:", "side "))))
    if "pair: PASSED" not in text:
        sys.exit("the pair that was to be watched did not pass:\n" + text)
    return os.path.join(WORK, f"n2u{tag}0", "net.log")


def feed_lines(log):
    """The lines of a log that are the feed's, as bytes."""
    with open(log, "rb") as f:
        return [line for line in f if line[:2] in (b"f ", b"m ", b"w ", b"h ", b"e ")]


def start(name, feed, follow=0, behind=0, more=(), frames=30000):
    net.new_run(name)
    shutil.copyfile(os.path.join(WORK, net.START_STATE), os.path.join(WORK, name, "start.state"))
    if MODS:   # the watcher lays the same mods folder in as the players did
        shutil.copytree(MODS, os.path.join(WORK, name, "data", "mods"), dirs_exist_ok=True)
    env = [f"OPFG_TEST_WATCH={feed},{follow},{behind},0", f"OPFG_TEST_STATE={path(name, 'start.state')}",
           f"OPFG_TEST_LOG={path(name, 'watch.log')}", *more]
    return subprocess.Popen(net.rb_cmd(name, frames, "--data", path(name, "data"), env=env), stdout=subprocess.PIPE, text=True)


def judge(name, out, feed_log, want, upto=None, least=0.98):
    """What the watcher's run says against the feed. `upto`: the feed's lines the watcher got (a cut feed)."""
    log = os.path.join(WORK, name, "watch.log")
    notes = net.notes_of(log)
    ends = re.findall(r"session: frame \d+: Ended\((.*)\)", out)
    end = ends[-1] if ends else None
    print(f"  ended: {end}" + ("" if end and end.startswith(want) else f"  (wanted {want})"))
    ok = bool(end) and end.startswith(want)
    watched = next((note for note in notes if note.startswith("# watched:")), None)
    print("  " + (watched or "no line of what was watched"))
    desync = [note for note in notes if "DESYNC" in note]
    if desync:
        print("  " + desync[0])
    if upto is not None:
        cut = os.path.join(WORK, name, "feed.cut")
        with open(cut, "wb") as f:
            f.writelines(upto)
        feed_log = cut
    theirs, mine = net.matches_of(feed_log), net.matches_of(log)
    ok &= len(theirs) == len(mine) or want.startswith("Refused")
    for number, ((_, their_words, their_hashes), (_, my_words, my_hashes)) in enumerate(zip(theirs, mine), 1):
        words = sum(1 for frame in my_words if their_words.get(frame) != my_words[frame])
        common = sorted(set(their_hashes) & set(my_hashes))
        differ = [frame for frame in common if their_hashes[frame] != my_hashes[frame]]
        # the last frame of a feed has its words and its hash, and a hash is compared once its frame was played
        print(f"  match {number}: {len(my_words)} of the feed's {len(their_words)} frames played ({words} with other words), "
              f"{len(common)} of the feed's {len(their_hashes)} state hashes held against the watcher's: "
              + ("all equal" if not differ else f"{len(differ)} differ, first before frame {differ[0]}"))
        ok &= not differ and not words and len(common) >= len(their_hashes) * least and len(my_words) == len(their_words)
    winners = re.findall(r"session: frame \d+: Result \{ number: (\d+), winner: (\w+(?:\(\d\))?)", out)
    watching = re.findall(r"session: frame \d+: (Watching.*)", out)
    return ok, winners, watching


def clean(name, a):
    if not a.keep:
        shutil.rmtree(os.path.join(WORK, name), ignore_errors=True)


def check_replay(a, feed, more=(), name="n2w-replay", label="replay"):
    print(f"{label}: the whole file")
    out = start(name, feed, more=more).communicate()[0]
    ok, winners, _ = judge(name, out, feed, "Left")
    print(f"  results the watcher showed: {winners}")
    clean(name, a)
    return ok, winners


def check_seek(a, feed):
    ok, _ = check_replay(a, feed, more=["OPFG_TEST_SEEK=2000"], name="n2w-seek", label="seek (the first 2000 frames not shown)")
    return ok


def check_late(a, feed):
    print("late: the file grows while the watcher plays, 60 ticks a second, 30 frames behind")
    name = "n2w-late"
    lines = feed_lines(feed)
    net.new_run(name)   # start() makes it again: the growing file lies beside it
    growing = os.path.join(WORK, "n2w-late.feed")
    rng = random.Random(9)
    # frames of the first match that are there when the watcher starts
    first = next(i for i, line in enumerate(lines) if line.startswith(b"w 1500 "))
    with open(growing, "wb") as f:
        f.writelines(lines[:first])
        f.flush()
        run = start(name, growing.replace("\\", "/"), follow=1, behind=30, more=["OPFG_TEST_PACE=1"], frames=60000)
        at, pieces, halves, stalls, began = first, 0, 0, 0, time.time()
        frames_written = 0
        while at < len(lines):
            count = rng.randint(5, 90)
            piece = lines[at:at + count]
            at += len(piece)
            frames = sum(1 for line in piece if line.startswith(b"w "))
            data = b"".join(piece)
            if pieces % 3 == 0 and len(data) > 20:
                # the piece ends in the middle of a line; the rest comes a little later
                half = len(data) - 7
                f.write(data[:half])
                f.flush()
                time.sleep(0.05)
                f.write(data[half:])
                halves += 1
            else:
                f.write(data)
            f.flush()
            pieces += 1
            frames_written += frames
            if frames_written > (stalls + 1) * 1800 and stalls < 2:
                stalls += 1
                time.sleep(3.0)    # the line stalls; what was due in that time comes at once after it
                burst = lines[at:at + 400]
                at += len(burst)
                f.write(b"".join(burst))
                f.flush()
            else:
                time.sleep(frames / 60)
        out = run.communicate()[0]
    print(f"  the feed came in {pieces} pieces over {time.time() - began:.0f} s, {halves} of them cut in the middle of a line, {stalls} stalls of 3 s")
    ok, winners, watching = judge(name, out, feed, "Left")
    waited = sum(1 for line in watching if "waiting: true" in line)
    caught = sum(1 for line in watching if "catching_up: true" in line)
    print(f"  the watcher went to waiting {waited} times and to catching up {caught} times; results it showed: {winners}")
    ok &= waited >= 1 and caught >= 1
    clean(name, a)
    if not a.keep:
        os.remove(growing)
    return ok


def cut_feed(feed, share=0.6):
    """The feed up to somewhere in a match, the last line cut in its middle; (bytes, the whole lines)."""
    lines = feed_lines(feed)
    end = int(len(lines) * share)
    while not lines[end].startswith(b"w "):
        end += 1
    return b"".join(lines[:end]) + lines[end][:9], lines[:end]


def check_cut(a, feed, follow):
    name = "n2w-stall" if follow else "n2w-cut"
    print(("stall: the file is followed and nothing more comes" if follow else "cut: the file ends in the middle of a line"))
    data, whole = cut_feed(feed)
    net.new_run(name)
    file = os.path.join(WORK, name + ".feed")
    with open(file, "wb") as f:
        f.write(data)
    began = time.time()
    out = start(name, file.replace("\\", "/"), follow=follow).communicate()[0]
    took = time.time() - began
    # a hash is held against the feed's once its frame was played, and the last frame's never is
    ok, _, watching = judge(name, out, None, "Gone", upto=whole)
    if follow:
        waited = [line for line in watching if "waiting: true" in line]
        print(f"  the run took {took:.0f} s; the watcher waited from: {waited[-1] if waited else None}")
        ok &= bool(waited) and took > 10
    clean(name, a)
    if not a.keep:
        os.remove(file)
    return ok


def check_other(a, feed):
    print("other: a feed whose record names another start state")
    ok = True
    for what, change, want in (
        ("other mods", lambda line: re.sub(rb"start=\w+", b"start=0123456789abcdef", re.sub(rb"mods=\w+", b"mods=00000000000000aa", line)),
         "the fight was played with other mods"),
        ("the same names", lambda line: re.sub(rb"start=\w+", b"start=0123456789abcdef", line),
         "the fight was played with another start state, with the same mods, 3D setting"),
        ("no names (a core before them)", lambda line: re.sub(rb" (mods|3d)=\w+", b"", re.sub(rb"start=\w+", b"start=0123456789abcdef", line)),
         "the fight was played from another start state or with other settings"),
        ("another build", lambda line: re.sub(rb"build=\w+", b"build=0000000000000000", line), "the fight was played on build 0000000000000000"),
    ):
        name = "n2w-other"
        lines = [change(line) if line.startswith(b"f ") else line for line in feed_lines(feed)]
        net.new_run(name)
        file = os.path.join(WORK, name + ".feed")
        with open(file, "wb") as f:
            f.writelines(lines)
        out = start(name, file.replace("\\", "/")).communicate()[0]
        ends = re.findall(r"session: frame \d+: Ended\((.*)\)", out)
        played = len(net.matches_of(os.path.join(WORK, name, "watch.log")))
        print(f"  {what}: {ends[-1] if ends else None}; matches begun: {played}")
        ok &= bool(ends) and ends[-1].startswith("Refused") and want in ends[-1] and played == 0
        clean(name, a)
        if not a.keep:
            os.remove(file)
    return ok


def size_of(log):
    lines = feed_lines(log)
    data = b"".join(lines)
    frames = sum(1 for line in lines if line.startswith(b"w "))
    hashes = sum(1 for line in lines if line.startswith(b"h "))
    every30 = b"".join(line for line in lines if not line.startswith(b"h ") or int(line.split()[1]) % 30 == 0)
    packed = len(zlib.compress(every30, 6))
    return (f"{frames} frames ({frames / 60:.0f} s), {hashes} hashes: {len(data)} bytes as it is; with a hash every 30th frame {len(every30)} bytes "
            f"({len(every30) / max(frames, 1):.1f} a frame, {len(every30) * 60 / max(frames, 1) / 1024:.2f} KiB a second), deflated {packed} bytes "
            f"({packed / max(frames, 1):.2f} a frame)")


CHECKS = {"replay": lambda a, feed: check_replay(a, feed)[0], "seek": check_seek, "late": check_late,
          "cut": lambda a, feed: check_cut(a, feed, 0), "stall": lambda a, feed: check_cut(a, feed, 1), "other": check_other}


def cmd_play(a, tag="w", teams=None, inputs=None):
    net.need_state()
    feed = a.feed or record(a, tag, teams or a.teams, a.after, inputs)
    print("the feed: " + size_of(feed))
    with open(feed, encoding="utf-8") as f:
        print("  " + next(line.strip() for line in f if line.startswith("f ")))
    failed = []
    for check in (a.only.split(",") if a.only else CHECKS):
        if not CHECKS[check](a, feed):
            failed.append(check)
    if not a.keep:
        for side in (0, 1):
            shutil.rmtree(os.path.join(WORK, f"n2u{tag}{side}"), ignore_errors=True)
    return "watch: PASSED" if not failed else f"watch: FAILED ({', '.join(failed)})"


def cmd_assists(a):
    """A fight with assists called by touches on the cards, as the app's card buttons send them."""
    teams = [[part.split("+") if part else [] for part in (team + "/").split("/")[:2]] for team in ASSIST_TEAMS.split(";")]
    last = a.frames + net.LOADING + 1500
    scripts = [net.assist_script(side, len(teams[side][0]), last)[0] for side in (0, 1)]
    a.only, a.after = a.only or "replay,late", "leave"
    result = cmd_play(a, tag="v", teams=ASSIST_TEAMS, inputs=";".join(scripts))
    return result.replace("watch:", "watch with assists:")


def cmd_names(a):
    """Two sides whose start states differ (side 1's is the start state run 2 frames further), each saying what its
    start state is made of: the session is refused on both sides with what differs."""
    net.need_state()
    other = os.path.join(WORK, "n2w-other.state")
    net.new_run("n2w-make")
    net.rb("n2w-make", net.STATE_AT + 3, "--load", path("n2.state"), "--data", path("n2w-make", "data"), "--save", f"{net.STATE_AT + 2}:{path('n2w-other.state')}")
    shutil.rmtree(os.path.join(WORK, "n2w-make"), ignore_errors=True)
    if not os.path.exists(other):
        sys.exit("the other start state was not made")
    ok = True
    cases = (
        ("a file more in side 1's mods folder", [(), ()], True, "the other side has other mods (the files in the mods folder)"),
        ("another save named by the app", [("OPFG_TEST_NAMES=save:1,game:7",), ("OPFG_TEST_NAMES=save:2,game:7",)], False, "the other side has another save"),
        ("nothing named differs", [("OPFG_TEST_NAMES=save:1",), ("OPFG_TEST_NAMES=save:1",)], False,
         "the other side has another start state, with the same mods, 3D setting, save"),
    )
    for what, more, mods, want in cases:
        runs = []
        for side in (0, 1):
            name = f"n2w-n{side}"
            net.new_run(name)
            shutil.copyfile(other if side else os.path.join(WORK, "n2.state"), os.path.join(WORK, name, "start.state"))
            if mods and side:
                folder = os.path.join(WORK, name, "data", "mods", "000400000018EA00", "romfs")
                os.makedirs(folder)
                with open(os.path.join(folder, "never-opened.bin"), "wb") as f:
                    f.write(b"one file more")
            start_spec = f"{side},{a.port + side},127.0.0.1:{a.port + 1 - side},2,{20261202 + side},0,0,30"
            env = [f"OPFG_TEST_START={start_spec}", "OPFG_TEST_TEAM=" + ("500", "501")[side], f"OPFG_TEST_STATE={path(name, 'start.state')}",
                   f"OPFG_TEST_LOG={path(name, 'net.log')}", "OPFG_TEST_PACE=1", *more[side]]
            runs.append(subprocess.Popen(net.rb_cmd(name, 4000, "--data", path(name, "data"), env=env), stdout=subprocess.PIPE, text=True))
        outs = [run.communicate()[0] for run in runs]
        ends = [(re.findall(r"session: frame \d+: Ended\((.*)\)", out) or [None])[-1] for out in outs]
        print(f"{what}:\n  side 0: {ends[0]}\n  side 1: {ends[1]}")
        ok &= all(end and end.startswith("Refused") and want in end for end in ends)
        for side in (0, 1):
            clean(f"n2w-n{side}", a)
    if not a.keep:
        os.remove(other)
    return "names: PASSED" if ok else "names: FAILED"


def cmd_size(a):
    return size_of(a.log)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("what", choices=["play", "assists", "names", "size"])
    p.add_argument("log", nargs="?")
    p.add_argument("--only", default="")
    p.add_argument("--feed", default="", help="play: a log kept from an earlier run instead of a new pair")
    p.add_argument("--teams", default=TEAMS)
    p.add_argument("--after", default="again,leave")
    p.add_argument("--stage", type=int, default=5)
    p.add_argument("--time", type=int, default=30)
    p.add_argument("--frames", type=int, default=9500)
    p.add_argument("--lag", default="30:10:20")
    p.add_argument("--port", type=int, default=7521)
    p.add_argument("--keep", action="store_true")
    p.add_argument("--game", default="op-jp", choices=["op-jp", "dbz-jp"], help="the program (as net.py's)")
    p.add_argument("--state", default="", help="the start state of the pair and the watcher (default as net.py's)")
    p.add_argument("--mods", default="", help="a mods folder in the pair's and the watcher's data folders")
    a = p.parse_args()
    global MORE_PAIR, MODS
    if a.game == "dbz-jp":
        net.GAME, net.START_STATE, net.START_DATA = "dbz-jp", os.path.join("dbz", "d2.state"), os.path.join("dbz", "d2.data0")
        os.environ.setdefault("OPFG_RECOMP", os.path.join(WORK, "dbz", "recomp-net"))
        MORE_PAIR += ["--game", "dbz-jp"]
    if a.state:
        net.START_STATE = a.state
        MORE_PAIR += ["--state", a.state]
    if a.mods:
        MODS = a.mods
        MORE_PAIR += ["--mods", a.mods]
    result = globals()["cmd_" + a.what](a)
    print(result)
    return 1 if "FAILED" in result else 0


if __name__ == "__main__":
    sys.exit(main())

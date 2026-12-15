#!/usr/bin/env python3
"""Assists by motion with the app's recogniser (cards.rs) in the loop: two real apps in a session.

    python -I netplay\\tools\\cards_app.py run [--lag 30:10:20] [--teams "A;B"] [--time 30] [--port 7481] [--keep]
    python -I netplay\\tools\\cards_app.py read      the logs of a kept run again
    python -I netplay\\tools\\cards_app.py field     a kept run's confirmed words played straight in the harness
                                                    from the apps' own start state, with the characters'
                                                    field bytes watched (run does it too)

`run` starts two zakuro.exe of the shared build the way the runtime session's tools\\build\\link_test.py does
(that file is imported, not changed), in a folder of its own (work\\opfg-rollback\\cards-app: its own app data,
the netplay save the app makes there), over a line with lag added by the core. Each game gets a key script
(`keys seq=`) of quarter circles and the cards' buttons CARD2 / CARD3, with other buttons in between: the
buttons go through the app's `Cards::frame`, which turns them into a touch, and the core's `encode` puts the
touch into the frame's word.

What is checked:
- both sides' logs have the same confirmed words and the same state hash before every frame, the same winner;
- on each side, what the recogniser says each press came to (the `opfg::cards` lines of the app's log) is, in
  the same order, the touches that begin in that side's confirmed words (bits 8 to 10: 2 / 3 the upper and
  lower half of the second card, 4 / 5 of the third);
- the other side's log has those very words (it is the same list), so it saw every call in the same frame;
- the confirmed words played straight in the harness, from the apps' own start state on the library the apps
  ran, give the apps' state hashes, and in that run every assist comes onto the field, each time in the frame
  after a touch of its half of its card (`field`).

The folder is deleted at the end unless --keep. Keep the hands off the keyboard and the pad while it runs.
"""
import argparse
import glob
import importlib.util
import os
import random
import re
import shutil
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import net  # noqa: E402  (the harness tool of this folder: paths and log readers)

WORK = os.path.join(net.WORK, "cards-app")
FIRST = 330          # frames after the keys are taken before the first motion: the fight's opening
STEP = 60            # frames between two calls
# what a press comes to -> the number its spot has in a word (bits 8 to 10: the core's zone, counted from 1: the first
# card, the second card's upper and lower half, the third's; the game's own touch actions count 2, 4 and 3, 5)
UPPER, LOWER = {2: 2, 3: 4}, {2: 3, 3: 5}


def link_test():
    spec = importlib.util.spec_from_file_location("link_test", os.path.join(net.MAIN, "tools", "build", "link_test.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def script(side, fighters, last):
    """A player's buttons, as names the app's key script takes; each is held six frames. Every 60 frames a call:
    a quarter circle (down, down + way, way) and then the button of a card; some calls are the button alone. Between
    them buttons that change every 6 frames. Returns (script, number of card presses)."""
    rng = random.Random(2000 + side)
    forward, back = ("RIGHT", "LEFT") if side == 0 else ("LEFT", "RIGHT")
    entries, quiet, number = [], set(), 0
    for at in range(FIRST + 37 * side, last - 40, STEP):
        number += 1
        way = forward if number % 2 else back
        card = 3 if fighters == 2 else (2 if (number // 2) % 2 else 3)
        if fighters == 2 and number % 4 == 0:
            entries.append(f"{at + 14}:CARD2")              # a fighter's card: the switch
        elif number % 7 == 0:
            entries.append(f"{at + 14}:CARD{card}")         # alone on a card of assists: nothing
        else:
            entries += [f"{at}:DOWN", f"{at + 4}:DOWN+{way}", f"{at + 8}:{way}", f"{at + 14}:CARD{card}"]
        quiet.update(range(at - 12, at + 24))
    for at in range(FIRST, last, 6):
        if at not in quiet:
            pick = rng.choice(["Y", "X", "A", "B", forward, forward, back, "UP", "DOWN", forward + "+Y", "DOWN+X", ""])
            if pick:
                entries.append(f"{at}:{pick}")
    entries.sort(key=lambda entry: int(entry.split(":")[0]))
    return ",".join(entries), number


def presses_of(log):
    """the recogniser's lines of an app's log, in order: (card, what)"""
    out = []
    with open(log, encoding="utf-8", errors="replace") as f:
        for line in f:
            found = re.search(r"the button of card (\d): (.*)$", line.rstrip())
            if found:
                out.append((int(found.group(1)), found.group(2)))
    return out


def action_of(card, what):
    """the touch action a press comes to, None for a press that touches nothing"""
    if "nothing" in what:
        return None
    if "the switch to the first fighter" in what:
        return 1    # the card's own fighter is in play: the app touches the first card (the runtime's round 17)
    return LOWER[card] if "lower" in what else UPPER[card]


def touches_of(words, side):
    """[(frame, action)] where this side's confirmed word begins a touch on a card"""
    out, before = [], 0
    for frame in sorted(words):
        action = int(words[frame][side], 16) >> 8 & 7
        if action and action != before:
            out.append((frame, action))
        before = action
    return out


def read():
    ok = True
    logs = [os.path.join(WORK, f"s{i}", "net-c1.log") for i in (1, 2)]
    both = [net.matches_of(log)[0] for log in logs]
    for i, log in enumerate(logs):
        for note in net.notes_of(log):
            if note.startswith(("# session:", "# agreed:")) or "went back" in note:
                print(f"  game {i + 1}: {note[:230]}")
    words = [m[1] for m in both]
    hashes = [m[2] for m in both]
    common = sorted(set(words[0]) & set(words[1]))
    differ = [f for f in common if words[0][f] != words[1][f]]
    hcommon = sorted(set(hashes[0]) & set(hashes[1]))
    hdiffer = [f for f in hcommon if hashes[0][f] != hashes[1][f]]
    print(f"confirmed words: {len(words[0])} and {len(words[1])} frames, {len(common)} on both, {len(differ)} differ; "
          f"state hashes: {len(hcommon)} on both, {len(hdiffer)} differ")
    ok &= len(common) > 1000 and not differ and len(hcommon) > 100 and not hdiffer
    for side in (0, 1):
        said = presses_of(os.path.join(WORK, f"s{side + 1}", "game.log"))
        kinds = {}
        for _, what in said:
            kind = re.sub(r" \(.*", "", what)
            kinds[kind] = kinds.get(kind, 0) + 1
        want = [action_of(card, what) for card, what in said]
        want = [action for action in want if action]
        have = touches_of(words[0], side)
        got = [action for _, action in have]
        theirs = [action for _, action in touches_of(words[1], side)]
        # presses after the last confirmed frame of the log (the result screen) are not in the words
        same = got == want[:len(got)] and len(want) - len(got) <= 3
        assists = sum(1 for card, what in said[:len(said)] if "assist" in what and "nothing" not in what)
        print(f"side {side + 1}: the recogniser took {len(said)} presses: " + "; ".join(f"{n} x {kind}" for kind, n in sorted(kinds.items())))
        print(f"  {len(want)} of them touch a card; its confirmed words begin {len(got)} touches on a card "
              f"(actions {''.join(map(str, got))}); in the recogniser's order: {'yes' if same else 'NO'} "
              f"(the recogniser: {''.join(map(str, want))}); the other game's log has the same touches in the same frames: "
              f"{'yes' if theirs == got and touches_of(words[1], side) == have else 'NO'}")
        ok &= same and theirs == got and assists >= 8
    return ok


def run(a):
    lt = link_test()
    # a copy of the shared exe and library (kept.py's), so the runtime session can build while this runs
    import kept
    exe, recomp = kept.binaries()
    args = argparse.Namespace(zakuro=os.path.join(net.MAIN, "external", "zakuro"), exe=exe, build=None, recomp=recomp, watch=False,
                              cmd=False, silent=True, shots=False, lag=a.lag, port=a.port, time=a.time, picks=[5, 9],
                              stages=[2, 1], stage_key="DOWN", keep=a.keep)
    t = lt.Test(args)
    t.work = WORK
    shutil.rmtree(WORK, ignore_errors=True)
    t.prepare()
    # small windows: the play build's settings have the window at three times the size
    settings = os.path.join(WORK, "appdata", "zakuro", "settings.toml")
    with open(settings, encoding="utf-8") as f:
        text = f.read()
    with open(settings, "w", encoding="utf-8", newline="\n") as f:
        f.write(re.sub(r"(?m)^scale = \d+$", "scale = 1", text, count=1))
    teams = a.teams.split(";")
    fighters = [len(team.split("/")[0].split("+")) for team in teams]
    last = FIRST + a.time * 120 + 400
    scripts = [script(side, fighters[side], last) for side in (0, 1)]
    ok = False
    try:
        print("boot (a new app data folder: the app makes the netplay save and its states first, two boots)")
        both = t.pair({"OPFG_TEST_LOCAL": "hid"}, {"OPFG_TEST_LOCAL": "hid"})
        if both:
            t.check_save()
            for session, line in zip(both, t.starts("c1", f"time={a.time} stage={a.stage} p1={teams[0]} p2={teams[1]}")):
                lt.write_cmd(session, line)
            if t.wait(both, "in_match match=c1$", 120, "the match on"):
                for side, session in enumerate(both):
                    print(f"  game {side + 1}: {scripts[side][1]} card presses scripted")
                    lt.write_cmd(session, "keys seq=" + scripts[side][0])
                lines = t.wait(both, "result winner=", a.time * 2 + 150, "the result")
                for session in both:
                    lt.write_cmd(session, "keys seq=")
                if lines:
                    t.same_winner(lines, "the match")
                    time.sleep(1)
                    ok = True
    finally:
        t.stop()
    for failed in t.failed:
        print("FAILED:", failed)
    ok = ok and not t.failed and read() and field(a)
    if not a.keep:
        shutil.rmtree(WORK, ignore_errors=True)
    return ok


def field(a):
    """The session's confirmed words played straight in the harness (boot.exe of the shared build, the library the
    apps ran, the apps' own start state on the apps' kept save, with the app's mods folder: the state has files of
    it open): its state hashes against the apps', and the characters' field bytes after every frame: which calls
    brought a member onto the field."""
    os.environ["OPFG_RECOMP"] = os.path.join(net.MAIN, "build", "op-jp", "recomp")
    os.environ.setdefault("OPFG_ZAKURO", os.path.join(net.MAIN, "external", "zakuro"))
    log = os.path.join(WORK, "s1", "net-c1.log")
    b = argparse.Namespace(teams=None, stage=0, time=0, side=0, quiet=None, rounds=3, keep=False, lag=a.lag)
    b.teams, b.stage, b.time = net.fight_of(log)
    seeds, words, hashes = net.matches_of(log)[0]
    words_file = os.path.join(WORK, "c1.words").replace("\\", "/")
    with open(words_file, "w", encoding="utf-8") as f:
        for frame in sorted(words):
            f.write(f"w {frame} {' '.join(words[frame])}\n")
    name = "cards-replay"
    watch = ";".join(f"c{i}={net.CHARS}>{i * 0xF3E0 + 0x18:#x}" for i in range(10))
    more = [f"OPFG_SIM={net.library_sim()}", f"ZAKURO_HASH={net.path(name + '.hash')}", f"ZAKURO_HASH_REGIONS={net.SIM}",
            f"ZAKURO_WATCH={watch}"]
    run = os.path.join(net.WORK, name)
    shutil.rmtree(run, ignore_errors=True)
    kept = os.path.join(WORK, "appdata", "zakuro", "netplay", "000400000018EA00")
    state = glob.glob(os.path.join(kept, "start-*.state"))[0]
    shutil.copytree(glob.glob(os.path.join(kept, "save-*"))[0], os.path.join(run, "data", "user"))
    shutil.copytree(os.path.join(WORK, "appdata", "zakuro", "mods"), os.path.join(run, "data", "mods"))
    env = [*net.fight_env(b, 0), "OPFG_TEST_HASH=1", f"OPFG_TEST_LOG={net.path(name, 'net.log')}", f"OPFG_TEST_WORDS={words_file}",
           "OPFG_TEST_SEEDS=" + ",".join("0x" + seed for seed in seeds), *more]
    net.rb(name, net.STATE_AT + len(words) + 302, "--load", state, "--data", net.path(name, "data"), env=env)
    straight = net.log_lines(os.path.join(run, "net.log"), "h")
    notes = net.notes_of(os.path.join(net.WORK, name, "net.log"))
    loaded = int(re.search(r"loaded at frame (\d+)", "\n".join(notes)).group(1))
    common = sorted(set(hashes) & set(straight))
    differ = [f for f in common if hashes[f] != straight[f]]
    print(f"the apps' {len(words)} confirmed frames played straight in the harness ({b.teams}, stage {b.stage}, clock {b.time}): "
          f"{len(common)} of the apps' state hashes against it, " + ("all equal" if not differ else f"{len(differ)} differ, first before frame {differ[0]}"))
    ok = len(common) > 100 and not differ
    head, rows = net.load_columns(net.path(name + ".hash"))
    frames = sorted(rows)
    teams = [[part.split("+") if part else [] for part in (team + "/").split("/")[:2]] for team in b.teams.split(";")]
    for team in (0, 1):
        fighters, assists = len(teams[team][0]), len(teams[team][1])
        touches = touches_of(words, team)
        # which member a touch calls: a card after the fighters' holds two assists, upper first
        print(f"team {team + 1} ({fighters} + {assists}): {len(touches)} touches on a card begin in its confirmed words")
        total = 0
        for member in range(fighters + assists):
            column = head.index(f"c{team * 5 + member}")
            # the byte is 8 while the member is off the field and 1 on it (0 before the fight and after it)
            on = [int(rows[frame][column], 16) & 0xFF == 1 for frame in frames]
            off = [int(rows[frame][column], 16) & 0xFF == 8 for frame in frames]
            came = [frames[i] - loaded for i in range(1, len(frames)) if off[i - 1] and on[i]]
            if member < fighters:
                if fighters == 1:
                    continue
                # a fighter's card is touched whole: the first card is zone 1, the second 2 or 3, the third 4 or 5
                codes, what = ((1,), (2, 3), (4, 5))[member], f"fighter {teams[team][0][member]} (the switch)"
            else:
                card, half = fighters + 1 + (member - fighters) // 2, (member - fighters) % 2
                codes, what = ((LOWER if half else UPPER)[card],), f"assist {teams[team][1][member - fighters]} (card {card}, {'lower' if half else 'upper'} half)"
            mine = [frame for frame, action in touches if action in codes]
            after = [min((at - frame for frame in mine if 0 <= at - frame), default=None) for at in came]
            tied = [d for d in after if d is not None and d <= 3]
            print(f"  {what}: {len(mine)} touches of its card{'' if member < fighters else ' half'} in the words; came onto the field "
                  f"{len(came)} times (fight frames {came}), {len(tied)} of them {min(tied, default='-')} to {max(tied, default='-')} "
                  "frames after such a touch")
            if member >= fighters:
                # the game refuses a call on its own rules (the assist is not back yet, the fighter is being hit):
                # how often one comes is the fight's matter, that each coming follows its touch is the test's
                total += len(came)
                ok &= len(tied) == len(came)
        ok &= total >= 4
    if not a.keep:
        shutil.rmtree(os.path.join(net.WORK, name), ignore_errors=True)
        os.remove(net.path(name + ".hash"))
    return ok


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("what", choices=["run", "read", "field"])
    p.add_argument("--lag", default="30:10:20")
    p.add_argument("--teams", default="500+501/523+524;503/530+531+532+533")
    p.add_argument("--stage", type=int, default=1)
    p.add_argument("--time", type=int, default=30)
    p.add_argument("--port", type=int, default=7481)
    p.add_argument("--keep", action="store_true")
    a = p.parse_args()
    if a.what == "run":
        ok = run(a)
    elif a.what == "read":
        ok = read()
    else:
        ok = field(a)
    print(f"cards_app {a.what}: {'PASSED' if ok else 'FAILED'}")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()

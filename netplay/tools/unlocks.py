r"""Is everything open on the netplay save? One Piece: Great Pirate Colosseum JP 1.1.0.

    python -I netplay\tools\unlocks.py check [SAVE]   the save file alone: exit code 1 when a fighter or an assist is locked
    python -I netplay\tools\unlocks.py lists          a run of the game on the netplay save, counted against the game's own tables
    python -I netplay\tools\unlocks.py play           pairs over a line with lag: every fighter, assist and stage in a session

`check` reads block 0 of `OP_SAVEDATA.DAT` (a file, or a folder with one below it; default: the save folder of the
start state, `work\opfg-rollback\n2.data0`) and fails when one of the bits of the fighters (ids 500..522) and
assists (523..624) is clear, when the block is not a save of this game, or when the bytes are not the fixed netplay
save's. `net.py start` runs it on the save it makes.

`lists` boots the game on a copy of that save to VS Battle's character select, the one an online match is picked
on, and reads from the running game:
  - how many fighters and assists the game's character table has (the two count bytes `roster_list` loops over)
    and how many names its two name tables hold (0x005239F8, 0x00523DF4);
  - the list the select built for each tab, with no Grand Power filter: every id of the table must be in it;
  - then it presses A on every entry of both lists, one after the other (and A again to take it off): every id
    must come onto a plate of the team;
  - a second run, from the start state (the stage select): the stage table (0x00522B7C: stage files and three
    floor files) against the positions the cursor reaches.

`play` runs pairs of the harness through `System::session_start` (`net.py pair`), 1 + 4 against 1 + 4, so that
every fighter and every assist is in a team once and every stage is played once; then two matches of three
fighters, one of them the same three on both sides. A pair passes when both sides loaded the stage and the teams
asked for, the confirmed words and the state hash before every frame are equal and both saw the same winner.

Needs the start state (`net.py start`). Everything the runs write stays in `work\opfg-rollback\`.
"""
import argparse
import hashlib
import os
import re
import shutil
import struct
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import net  # noqa: E402  (the harness runs and the start state)

NAME = "OP_SAVEDATA.DAT"
BLOCK = 0x8000
FIGHTERS, ASSISTS = 23, 102     # ids 500..522 and 523..624; `lists` checks both numbers against the running game
STAGES = 15                     # positions of the stage select; `lists` checks it against the game's stage table
FIRST = 500
NETPLAY_SAVE = "9b8eaed0d1c9456f89d5233c1d6124b7a17cecba997ddedd78423d1ed9ce9b42"

# the character select (docs\engine\TEAMS.md, SAVE.md): g_charsel 0x005269C8; `plates` = *(charsel + 0x240):
# byte 0 the list's length, byte 5 the Grand Power filter, byte 7 the tab (1 fighters, 0x10 assists), nine s16 ids
# of the team from +0x0C, the list from +0x20 (4 bytes an entry: cost, -, u16 id); *(charsel + 0x28C) the character
# table, its bytes 4 and 5 the numbers of fighters and assists
PLATES = "0x5269C8>0x240"
TABLE = "0x5269C8>0x28C"
TO_SELECT = "1560:START,1800:START,2040:DOWN,2060:DOWN,2100:A,2280:A,2460:A,2520:START,2640:A"
SELECT_AT = 2880                # the character select has been up for some 150 frames
STEP = 60                       # frames an entry gets: A, 20 frames, A, 20 frames, DOWN
FIGHTER_NAMES, ASSIST_NAMES = 0x5239F8, 0x523DF4   # the name tables: a pointer to a short lower-case name for each id
# the stage select (class 0x00503460, object *0x00526A58): +0x240 the cursor's row, +0x241 the list's scroll,
# +0x23F the number of entries; the stage table 0x00522B7C ends where the cross battle's begins, 0x00522BC4
STAGE_OBJECT = "0x526A58"
STAGE_TABLE, STAGE_TABLE_END = 0x522B7C, 0x522BC4
STAGE_NAMES = (0x50D150, 0x2A0)
# the fight setup (docs\engine\SCREEN.md): the stage, and each team's fighter and assist ids
SETUP_STAGE = 0x6828C4
SETUP_FIGHTERS, SETUP_ASSISTS, SETUP_TEAM = 0x6825F4, 0x68260C, 0x174


def find_save(where):
    if os.path.isfile(where):
        return where
    hits = [os.path.join(d, NAME) for d, _, files in os.walk(where) if NAME in files]
    if len(hits) != 1:
        sys.exit(f"{where}: {len(hits)} files named {NAME} below it, need exactly one")
    return hits[0]


def check_save(where, say=print):
    """True when the save has every fighter and assist and is the fixed netplay save."""
    file = find_save(where)
    data = open(file, "rb").read()
    say(file)
    if len(data) < BLOCK or data[8:12] != b"Save":
        say("FAILED: not a save of this game")
        return False
    block = data[:BLOCK]
    total = 0
    for (word,) in struct.iter_unpack("<H", block):
        total += word
        total = (total & 0xFFFF) + (total >> 16)
    open_bits = [n for n in range(FIGHTERS + ASSISTS) if block[0xDC + (n >> 3)] >> (n & 7) & 1]
    fighters = sum(1 for n in open_bits if n < FIGHTERS)
    assists = len(open_bits) - fighters
    locked = [FIRST + n for n in range(FIGHTERS + ASSISTS) if n not in open_bits]
    digest = hashlib.sha256(block).hexdigest()
    say(f"  fighters open: {fighters} of {FIGHTERS}; assists open: {assists} of {ASSISTS}"
        + (f"; LOCKED ids: {locked}" if locked else ""))
    say(f"  checksum {'right' if total == 0xFFFF else 'WRONG'}; sha256 {digest}: "
        + ("the fixed netplay save" if digest == NETPLAY_SAVE else "NOT the fixed netplay save"))
    ok = not locked and total == 0xFFFF and digest == NETPLAY_SAVE
    say("save: " + ("everything open" if ok else "FAILED"))
    return ok


def cmd_check(a):
    return "check: PASSED" if check_save(a.save or os.path.join(net.WORK, "n2.data0")) else "check: FAILED"


def columns(file):
    """The harness's hash file: {name: [value of every line]}, frames as numbers, words as numbers or None."""
    with open(file) as f:
        head = f.readline().split()
        rows = [line.split() for line in f]
    out = {"frame": [int(row[0]) for row in rows]}
    for i, name in enumerate(head[1:], 1):
        out[name] = [int(row[i], 16) if re.fullmatch(r"[0-9a-fA-F]+", row[i]) else None for row in rows]
    return out


def dump_of(run, chain, frame=None):
    name = "-".join(f"0x{int(part, 16):08X}" for part in chain.split(">"))
    return open(os.path.join(net.WORK, run, "tmp", f"zakuro-dump-{name}{'' if frame is None else f'-{frame}'}.bin"), "rb").read()


def text_at(strings, base, address):
    if not base <= address < base + len(strings):
        return None
    return strings[address - base:].split(b"\0")[0].decode("ascii", "replace")


def list_of(plates):
    return [struct.unpack_from("<H", plates, 0x20 + 4 * i + 2)[0] for i in range(plates[0])], [plates[0x20 + 4 * i] for i in range(plates[0])]


def lists_select(a, out):
    run = "unl"
    net.new_run(run)
    fighters_at = SELECT_AT
    luffy_at = fighters_at + STEP * FIGHTERS + 40
    assists_at = luffy_at + 120
    end = assists_at + STEP * ASSISTS + 40
    script = [TO_SELECT]
    for start, count in ((fighters_at, FIGHTERS), (assists_at, ASSISTS)):
        for i in range(count):
            script += [f"{start + STEP * i}:A", f"{start + STEP * i + 20}:A", f"{start + STEP * i + 40}:DOWN"]
    script += [f"{luffy_at}:A", f"{luffy_at + 40}:R"]     # the first fighter stays on its plate, then the Assist tab
    shots = (luffy_at - 10, assists_at - 10)
    # one entry more than each table should have: the name after the last must not be one of the table's kind
    name_entries = [table + 4 * i for table, count in ((FIGHTER_NAMES, FIGHTERS), (ASSIST_NAMES, ASSISTS)) for i in range(count + 1)]
    watch = ";".join([f"c0={PLATES}>0", f"c4={PLATES}>4"] + [f"p{i}={PLATES}>{0xC + 4 * i:#x}" for i in range(5)]
                     + [f"table={TABLE}>4", "sums=0x527D84>0x250"])
    log = net.rb(run, end, "--data", net.path(run, "data"), "--input", ",".join(script), env=[
        f"ZAKURO_HASH={net.path(run, 'w.hash')}", "ZAKURO_HASH_REGIONS=x=0x5269C8:4", f"ZAKURO_WATCH={watch}",
        f"ZAKURO_DUMP_AT={shots[0]},{shots[1]}", "ZAKURO_DUMP_MEM_AT=1",
        f"ZAKURO_DUMP_MEM={PLATES}>0,0x440;" + ";".join(f"{entry:#x}>0,8" for entry in name_entries)])
    if "Completed" not in log:
        out("the run did not complete:\n" + log[-2000:])
        return False
    ok = True

    # 1. the game's own tables
    w = columns(os.path.join(net.WORK, run, "w.hash"))
    at = w["frame"].index(shots[0])
    table_fighters, table_assists = w["table"][at] & 0xFF, w["table"][at] >> 8 & 0xFF
    def named(table, count):
        names = []
        for i in range(count + 1):
            try:
                name = dump_of(run, f"{table + 4 * i:x}>0").split(bytes(1))[0].decode("ascii", "replace")
            except OSError:
                name = ""
            if not re.fullmatch(r"[a-z0-9]{3,4}", name):
                break
            names.append(name)
        return len(set(names))
    fighters_named, assists_named = named(FIGHTER_NAMES, FIGHTERS), named(ASSIST_NAMES, ASSISTS)
    out(f"the game's character table: {table_fighters} fighters, {table_assists} assists; its name tables: "
        f"{fighters_named} fighters, {assists_named} assists")
    ok &= (table_fighters, table_assists) == (FIGHTERS, ASSISTS) == (fighters_named, assists_named)

    # 2. the two lists the select built
    for what, shot, count, first, tab in (("fighters", shots[0], FIGHTERS, FIRST, 1), ("assists", shots[1], ASSISTS, FIRST + FIGHTERS, 0x10)):
        plates = dump_of(run, PLATES + ">0", shot)
        ids, costs = list_of(plates)
        whole = ids == list(range(first, first + count)) and plates[7] == tab and plates[5] == 0
        out(f"the select's list of {what}: {len(ids)} of {count}" + ("" if whole else f" NOT the whole table: {ids}")
            + f"; Grand Power {min(costs)} to {max(costs)}")
        ok &= whole

    # 3. every entry picked once
    plates_of = [[v for i in range(5) for v in ((w[f"p{i}"][n] or 0) & 0xFFFF, (w[f"p{i}"][n] or 0) >> 16)][:9] for n in range(len(w["frame"]))]
    seen = {tab: set() for tab in (1, 0x10)}
    for n, frame in enumerate(w["frame"]):
        if frame < fighters_at or w["c4"][n] is None:
            continue
        tab = w["c4"][n] >> 24
        if tab == 1 and frame < luffy_at:
            seen[1] |= {v for v in plates_of[n][:3] if v}
        elif tab == 0x10:
            seen[0x10] |= {v for v in plates_of[n][3:] if v}
    for what, tab, count, first in (("fighters", 1, FIGHTERS, FIRST), ("assists", 0x10, ASSISTS, FIRST + FIGHTERS)):
        missing = sorted(set(range(first, first + count)) - seen[tab])
        out(f"{what} that came onto a plate when A was pressed on them: {len(seen[tab] & set(range(first, first + count)))} of {count}"
            + (f"; NOT: {missing}" if missing else ""))
        ok &= not missing
    left = [v for v in plates_of[-1] if v]
    out(f"on the plates at the end: {left} (each was taken off again with A)")
    ok &= left == [FIRST]
    if not a.keep:
        shutil.rmtree(os.path.join(net.WORK, run), ignore_errors=True)
    return ok


def lists_stages(a, out):
    net.need_state()
    run = "uns"
    net.new_run(run)
    presses = STAGES + 3
    first = net.STATE_AT + 20
    script = ",".join(f"{first + 20 * i}:DOWN" for i in range(presses))
    watch = f"count={STAGE_OBJECT}>0x23C;cursor={STAGE_OBJECT}>0x240"
    log = net.rb(run, first + 20 * presses + 20, "--load", net.path("n2.state"), "--data", net.path(run, "data"), "--input", script, env=[
        f"ZAKURO_HASH={net.path(run, 'w.hash')}", "ZAKURO_HASH_REGIONS=x=0x5269C8:4", f"ZAKURO_WATCH={watch}",
        f"ZAKURO_DUMP_MEM={STAGE_TABLE:#x},{STAGE_TABLE_END - STAGE_TABLE:#x};{STAGE_NAMES[0]:#x},{STAGE_NAMES[1]:#x}"])
    if "Completed" not in log:
        out("the run did not complete:\n" + log[-2000:])
        return False
    table, strings = dump_of(run, f"{STAGE_TABLE:x}"), dump_of(run, f"{STAGE_NAMES[0]:x}")
    files = [text_at(strings, STAGE_NAMES[0], word) for word in struct.unpack_from(f"<{len(table) // 4}I", table)]
    stages = [f for f in files if f and not f.endswith("_floor.bch")]
    floors = [f for f in files if f and f.endswith("_floor.bch")]
    w = columns(os.path.join(net.WORK, run, "w.hash"))
    walk = []
    for word in w["cursor"]:
        if word is None:
            continue
        position = (word & 0xFF) + (word >> 8 & 0xFF)
        if not walk or walk[-1] != position:
            walk.append(position)
    count = (w["count"][0] or 0) >> 24
    out(f"the game's stage table: {len(files)} files, {len(stages)} stages ({', '.join(f[:-4] for f in stages)}) and {len(floors)} floors "
        f"({', '.join(f[:-4] for f in floors)})")
    out(f"the stage select: {count} entries; the cursor went {walk}")
    ok = len(stages) == STAGES == count and walk[:STAGES + 1] == list(range(STAGES)) + [0] and len(files) == len(stages) + len(floors)
    out(f"stages the cursor reaches: {len(set(walk))} of {len(stages)}")
    if not a.keep:
        shutil.rmtree(os.path.join(net.WORK, run), ignore_errors=True)
    return ok


def cmd_lists(a):
    ok = check_save(os.path.join(net.WORK, "n2.data0"))
    ok &= lists_select(a, print)
    ok &= lists_stages(a, print)
    return "lists: PASSED" if ok else "lists: FAILED"


def plan():
    """(stage, teams, frames) of every pair: each fighter and assist in a team once, each stage once."""
    fighters = list(range(FIRST, FIRST + FIGHTERS))
    assists = list(range(FIRST + FIGHTERS, FIRST + FIGHTERS + ASSISTS))
    pairs = []
    for n in range(-(-ASSISTS // 8)):
        teams = []
        for side in (0, 1):
            four = [assists[(8 * n + 4 * side + i) % ASSISTS] for i in range(4)]
            teams.append(f"{fighters[(2 * n + side) % FIGHTERS]}/" + "+".join(map(str, four)))
        pairs.append((n % STAGES, ";".join(teams), 4500))
    stage = len(pairs)
    # three fighters a side take longer to beat, also on a short clock
    pairs.append((stage % STAGES, "520+521+522;503+504+505", 6500))
    pairs.append(((stage + 1) % STAGES, "500+501+502;500+501+502", 6500))   # the same three on both sides
    return pairs


def ids_of(teams):
    out = []
    for team in teams.split(";"):
        front, _, back = team.partition("/")
        out.append(([int(i) for i in front.split("+")], [int(i) for i in back.split("+")] if back else []))
    return out


def cmd_play(a, pairs=None, tag="x"):
    """`pairs`: another plan than every fighter, assist and stage (teams.py: the shapes of a team)"""
    net.need_state()
    own = pairs is None
    pairs = plan() if own else pairs
    watch = [f"stage={SETUP_STAGE:#x}"]
    for t in (0, 1):
        watch += [f"f{t}{i}={SETUP_FIGHTERS + t * SETUP_TEAM + 4 * i:#x}" for i in range(3)]
        watch += [f"a{t}{i}={SETUP_ASSISTS + t * SETUP_TEAM + 4 * i:#x}" for i in range(4)]
    done = {"fighters": set(), "assists": set(), "stages": set()}
    frames = went_back = again = 0
    deepest = 0
    failed = []
    spare = set()
    only = [int(n) for n in a.only.split(',')] if a.only else []
    for number, (stage, teams, length) in enumerate(pairs):
        if only and number not in only:
            continue
        cmd = [sys.executable, "-I", os.path.join(HERE, "net.py"), "pair", "--lag", a.lag, "--teams", teams, "--stage", str(stage),
               "--rounds", "1", "--time", "30", "--frames", str(length), "--hash", "1", "--port", str(a.port), "--tag", tag,
               "--watch", ";".join(watch)]
        text = subprocess.run(cmd, capture_output=True, text=True).stdout
        ok = "pair: PASSED" in text
        # what both sides had in the fight setup while the fight ran
        loaded = []
        for side in (0, 1):
            file = os.path.join(net.WORK, f"n2u{tag}{side}.hash")
            w = columns(file)
            os.remove(file)
            n = len(w["frame"]) * 2 // 3
            loaded.append((w["stage"][n], [[w[f"f{t}{i}"][n] for i in range(3)] for t in (0, 1)], [[w[f"a{t}{i}"][n] for i in range(4)] for t in (0, 1)]))
        want = ids_of(teams)
        for side in (0, 1):
            got_stage, got_fighters, got_assists = loaded[side]
            for t in (0, 1):
                ok &= got_fighters[t][:len(want[t][0])] == want[t][0] and got_assists[t][:len(want[t][1])] == want[t][1]
                # the slots past the team: nobody of the roster in them
                rest = got_fighters[t][len(want[t][0]):] + got_assists[t][len(want[t][1]):]
                spare |= set(rest)
                ok &= not any(FIRST <= (who & 0xFFFF) < FIRST + FIGHTERS + ASSISTS for who in rest)
            ok &= got_stage == stage
        equal = re.findall(r"match 1: (\d+) (words|state hashes) on both sides: all equal", text)
        backs = [(int(b), int(f), int(d)) for b, f, d in re.findall(r"went back (\d+) times and ran (\d+) frames again \(most (\d+)\)", text)]
        if ok and len(equal) == 2:
            for t in (0, 1):
                done["fighters"] |= set(want[t][0])
                done["assists"] |= set(want[t][1])
            done["stages"].add(stage)
            frames += int(equal[0][0])
        else:
            failed.append(number)
        went_back += sum(b for b, _, _ in backs)
        again += sum(f for _, f, _ in backs)
        deepest = max([deepest] + [d for _, _, d in backs])
        winners = re.search(r"winners: (.*)", text)
        print(f"pair {number}: stage {stage}, {teams}: " + ("passed" if number not in failed else "FAILED")
              + f"; {equal[0][0] if equal else '?'} frames; {winners.group(1) if winners else ''}", flush=True)
        if number in failed:
            print(text[-3000:])
    print(f"in a session, loaded on both sides and played to the result with every hash equal: "
          f"fighters {len(done['fighters'])} of {FIGHTERS}, assists {len(done['assists'])} of {ASSISTS}, stages {len(done['stages'])} of {STAGES}")
    print(f"{frames} frames in all; the sides went back {went_back} times ({again} frames again, {deepest} at most)")
    if not own:
        print("the slots past a team hold: " + ", ".join(f"{who:#x}" for who in sorted(spare)))
        return f"FAILED (pairs {failed})" if failed else "PASSED"
    whole = (len(done["fighters"]), len(done["assists"]), len(done["stages"])) == (FIGHTERS, ASSISTS, STAGES)
    if failed:
        return f"play: FAILED (pairs {failed})"
    return "play: PASSED" if whole or only else "play: FAILED (not everything was played)"


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("what", choices=["check", "lists", "play"])
    p.add_argument("save", nargs="?", help="check: the save file or a folder with one below it")
    p.add_argument("--lag", default="30:10:20")
    p.add_argument("--port", type=int, default=7471)
    p.add_argument("--only", default="", help="play: only these pairs of the plan, `3,6,8`")
    p.add_argument("--keep", action="store_true")
    a = p.parse_args()
    result = globals()["cmd_" + a.what](a)
    print(result)
    return 1 if "FAILED" in result else 0


if __name__ == "__main__":
    sys.exit(main())

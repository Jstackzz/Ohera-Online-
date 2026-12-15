r"""The network-versus fight fed by the host (mode 5, docs\ROLLBACK.md): make the start state every PC makes for
itself, play a fight straight, put it through the sync test, through a session with a made up player on a bad
line, and through sessions of two instances started with the call the app uses.

    python -I netplay\tools\net.py start     first boot -> the fixed netplay save (tools\save\mksave.py) -> the
                                             menus on that save up to versus CPU's stage select: n2.state, n2.data0
    python -I netplay\tools\net.py straight  two made up players, played straight: the reference (run n2a)
    python -I netplay\tools\net.py sync [--back 8] [--quiet link|link2]
                                             the same fight with every frame taken back and run again
    python -I netplay\tools\net.py ghost --lag 60:20:50 [--quiet link] [--delay 2] [--window 8] [--side 0]
                                             a session against a made up player over a line with that delay and
                                             jitter (ms) and loss (in a thousand), then its confirmed words played
                                             straight, and the two compared
    python -I netplay\tools\net.py rematch --lag 60:20:50
                                             a session of two matches (both say "again" after the first, "leave"
                                             after the second), each compared with its words played straight, then
                                             A through the result screen (picture: n2x\sheet.png)
    python -I netplay\tools\net.py replay --lag 30:10:20 [--teams A;B] [--after again,leave]
                                             a pair, then each side's log played again straight from the start state,
                                             the fight (teams, stage, clock, seeds) read from the log alone
    python -I netplay\tools\net.py pair --lag 30:10:20 [--port 7411] [--role own|same] [--after again,leave]
                                        [--break build|team|desync:FRAME|gone:FRAME|quit:FRAME]
                                             two instances of the harness, one a side, each started with
                                             System::session_start on its own copy of the start state, talking over
                                             UDP on this PC with that lag added, at 60 ticks a second: the words and
                                             the state hashes of the two compared match by match, and how each ended.
                                             --break: side 1 greets with another build id, or flips a bit of its
                                             random state before that frame, or its process dies at that frame of
                                             its run (gone), or it ends the session there (quit); team: the
                                             teams given are not ones the game allows, both sides must refuse
    python -I netplay\tools\net.py sound --lag 60:20:50 [--quiet link] [--plain]
                                             a session as `ghost`, with every run of every frame's samples written
                                             out, then its words played straight: what was heard against what the
                                             fight played (frames and samples that differ, how large, the steps
                                             where the corrected sound takes over). --plain: no smoothing there
    python -I netplay\tools\net.py flicker --lag 30:10:20 [--quiet link] [--show skip] [--dump FRAMES --keep]
                                             a session as `ghost`, the top screen after every tick against the same
                                             words played straight: black, out-of-row and old pictures counted
    python -I netplay\tools\net.py assists --lag 30:10:20 [--teams "A;B"] [--time 30]
                                             a pair in which both sides play what the app's card buttons come to
                                             (a quarter circle's directions, then a touch on the card; the second
                                             card's touch alone on a team of two fighters), with other buttons
                                             changing every 6 frames between: the members that came onto the field
                                             as each side saw them, the corrections during the motions, the words
                                             and the state hash before every frame of the two sides
    python -I netplay\tools\net.py probe --input SCRIPT   no players: the word the game makes of the buttons held

pair also takes --inputs "S0;S1" (a script of held buttons and touches for each side, with --seeds idle,idle),
--wide 0|1|0,1 (the sides that draw the wider view), --screens and --watch NAME=ADDR;... (each side writes what
its top screen shows and those memory words after every tick). OPFG_ZAKURO=DIR runs another Zakuro tree's harness
(the shared build: external\zakuro).

The fight: --teams "A;B" (each fighter+fighter+fighter/assist+assist+assist+assist by id; default: what the menus
of the start state chose), --stage N, --rounds N (rounds to win), --time SECONDS. `pair` gives each side its own
team of the two. Common: --frames N (frames of the fight, default 2880), --seeds a,b (the made up players;
in pair `idle` is a player who holds nothing),
--keep (leave the run folders). Everything is written under work\opfg-rollback\ of the main checkout.

What is compared:
  sync            every frame, the hash columns of the harness (all memory, the simulation's blocks, the data and
                  bss sections) against the straight run. Without --quiet all must be equal. With --quiet the
                  frames run again skip the game's drawing: the simulation columns must be equal, the rest is
                  reported.
  ghost, rematch  the state hash before every confirmed frame (the simulation's blocks with --quiet, else all
                  writable memory) against the same words played straight.
  pair            the two sides' confirmed words and their hashes of the simulation's blocks (the library's own
                  list), frame by frame.
"""
import argparse
import os
import re
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
MAIN = os.environ.get("OPFG_MAIN") or r"<your checkout>/"
WORK = os.path.join(MAIN, "work", "opfg-rollback")

# a first boot: its four dialogs, and the game writes its first save
FIRST_BOOT = "400:A,520:A,640:UP,700:A"
FIRST_BOOT_FRAMES = 1500
# on the netplay save (no dialogs): through VS CPU's character select to its stage select, which stays up
MENUS = ("1560:START,1800:START,2040:DOWN,2060:DOWN,2100:A,2280:A,2460:A,"
         "2520:START,2640:A,2880:DOWN,2920:A,2980:START,3070:A")
STATE_AT = 3400   # the stage select has been up since frame 3260; the next A ends it
LOADING = 600     # more frames than the game needs from the stage select's exit to the battle scene's wait

# the simulation: object manager, characters, objects, both random states, camera, the small block beside it
SIM = ("objmgr=0x52419C>0:0x581C4;chars=0x52419C>0x56D8C>0:0x986D0;objs=0x52419C>0x56D88>0:0x66C10;"
       "rng=0x520CE0>0:0x1398;camera=0x68AA04:0xA40;misc=0x68A9E0:0x24")
REGIONS = SIM + ";data=0x519000:0x36000;bss=0x54F000:0x1BC000"
SIM_COLUMNS = ("objmgr", "chars", "objs", "rng", "camera", "misc")
WATCH = "mode=0x6823C4;round=0x52419C>0x56D98;phase=0x52419C>0x56DB4"


# the program (--game): One Piece's start state and save, or Dragon Ball's (`dbz\d2.state`, its versus stage select,
# made in round 11 from the runtime's main menu state; `dbz\d2.data0`, the save it was made on). `pair` and
# `replay` know both; the other commands are One Piece's
GAME = "op-jp"
START_STATE = "n2.state"
START_DATA = "n2.data0"


def path(*parts):
    return os.path.join(WORK, *parts).replace("\\", "/")


def rb_cmd(name, frames, *args, env=()):
    cmd = [sys.executable, "-I", os.path.join(HERE, "rb.py"), name, "--hw", "--game", GAME, "--frames", str(frames), *args]
    for kv in env:
        cmd += ["--env", kv]
    return cmd


def rb(name, frames, *args, env=()):
    return subprocess.run(rb_cmd(name, frames, *args, env=env), capture_output=True, text=True).stdout


def new_run(name):
    """A run folder with its own copy of the one save folder: the fixed save both sides of a session play on."""
    run = os.path.join(WORK, name)
    shutil.rmtree(run, ignore_errors=True)
    os.makedirs(run)
    shutil.copytree(os.path.join(WORK, START_DATA), os.path.join(run, "data"))
    return run


def fight_env(a, side=0):
    """What a run played from the start state needs to get into the fight by itself."""
    env = [f"OPFG_TEST_NET={side}", "OPFG_TEST_PRESS=1"]
    if a.teams:
        env += [f"OPFG_TEST_TEAMS={a.teams}", f"OPFG_TEST_STAGE={a.stage}"]
    if a.rounds:
        env.append(f"OPFG_TEST_ROUNDS={a.rounds}")
    if a.time:
        env.append(f"OPFG_TEST_TIME={a.time}")
    return env


def from_state(name, frames, *args, env=()):
    new_run(name)
    return rb(name, STATE_AT + LOADING + frames, "--load", path("n2.state"), "--data", path(name, "data"), *args, env=env)


def hashes_env(name):
    return [f"ZAKURO_HASH={path(name + '.hash')}", f"ZAKURO_HASH_REGIONS={REGIONS}", f"ZAKURO_WATCH={WATCH}"]


def load_columns(file):
    with open(file, encoding="utf-8") as f:
        head = f.readline().split()
        rows = {}
        for line in f:
            parts = line.split()
            rows[int(parts[0])] = parts[1:]
    return head[1:], rows


def compare_columns(a, b):
    """{column: (frames that differ, first frame)} over the frames both runs have."""
    (head, rows_a), (head_b, rows_b) = load_columns(a), load_columns(b)
    assert head == head_b, (head, head_b)
    frames = sorted(set(rows_a) & set(rows_b))
    result = {}
    for index, column in enumerate(head):
        differ = [f for f in frames if rows_a[f][index] != rows_b[f][index]]
        result[column] = (len(differ), differ[0] if differ else None)
    return len(frames), result


def log_lines(file, kind):
    out = {}
    with open(file, encoding="utf-8") as f:
        for line in f:
            parts = line.split()
            if parts and parts[0] == kind:
                out[int(parts[1])] = parts[2:]
    return out


def notes_of(log):
    with open(log, encoding="utf-8") as f:
        return [line.rstrip() for line in f if line.startswith("#")]


def report_lines(out, *keys):
    return "\n".join(line for line in out.splitlines() if any(key in line for key in keys))


def link_counts(out, *names):
    line = report_lines(out, "link:")
    return ", ".join(f"{name} {m.group(1)}" for name in names if (m := re.search(rf"\b{name}: (\d+)", line)))


def need_state():
    if not os.path.exists(os.path.join(WORK, START_STATE)):
        sys.exit(f"no {START_STATE}: run `net.py start` first" if GAME == "op-jp" else f"no {START_STATE}")


def key_of(a):
    return f"{a.teams}|{a.stage}|{a.rounds}|{a.time}|{a.seeds}|{a.frames}"


def need_reference(a):
    need_state()
    file, key = os.path.join(WORK, "n2a.hash"), os.path.join(WORK, "n2a.key")
    if not (os.path.exists(file) and os.path.exists(key) and open(key).read() == key_of(a)):
        print(cmd_straight(a))
    return file


def save_tool():
    for root in (REPO, MAIN, os.path.join(os.path.dirname(REPO), "engine-map")):
        tool = os.path.join(root, "tools", "save", "mksave.py")
        if os.path.exists(tool):
            return tool
    sys.exit(r"no tools\save\mksave.py")


def start_with_mods(a):
    """`start --mods DIR --state NAME`: the menus again on the netplay save that is there (n2.data0), with a mods folder
    in the data folder, to a start state of its own (a state holds open files of the mods layer, round 7)."""
    if not os.path.exists(os.path.join(WORK, START_DATA)):
        sys.exit("no n2.data0: run `net.py start` first")
    new_run("n2mboot")
    shutil.copytree(a.mods, os.path.join(WORK, "n2mboot", "data", "mods"), dirs_exist_ok=True)
    out = rb("n2mboot", STATE_AT + 1, "--data", path("n2mboot", "data"), "--input", MENUS, "--save", f"{STATE_AT}:{path(a.state)}")
    if "stage select 1" not in report_lines(out, "pick:"):
        sys.exit("the game did not come to its stage select:\n" + out)
    if not a.keep:
        shutil.rmtree(os.path.join(WORK, "n2mboot"), ignore_errors=True)
    return f"the game stands at its stage select with the mods folder: {path(a.state)}\n" + report_lines(out, "pick:", "saved the state", "mods")


def cmd_start(a):
    if a.mods:
        return start_with_mods(a)
    # 1. a first boot writes the game's first save
    rb("n2first", FIRST_BOOT_FRAMES, "--fresh", "--input", FIRST_BOOT)
    shutil.rmtree(os.path.join(WORK, "n2.data0"), ignore_errors=True)
    shutil.copytree(os.path.join(WORK, "n2first", "data"), os.path.join(WORK, "n2.data0"))
    # 2. the fixed netplay save from it: the same bytes on every PC, everything unlocked
    made = subprocess.run([sys.executable, "-I", save_tool(), os.path.join(WORK, "n2first", "data"), os.path.join(WORK, "n2.save")],
                          capture_output=True, text=True)
    print(made.stdout.strip())
    if made.returncode != 0:
        sys.exit("the netplay save could not be made:\n" + made.stderr)
    saves = [os.path.join(d, "OP_SAVEDATA.DAT") for d, _, files in os.walk(os.path.join(WORK, "n2.data0")) if "OP_SAVEDATA.DAT" in files]
    assert len(saves) == 1, saves
    shutil.copyfile(os.path.join(WORK, "n2.save"), saves[0])
    os.remove(os.path.join(WORK, "n2.save"))
    # a save with a fighter or an assist locked, or other bytes than the fixed ones, is no netplay save
    checked = subprocess.run([sys.executable, "-I", os.path.join(HERE, "unlocks.py"), "check", os.path.join(WORK, "n2.data0")],
                             capture_output=True, text=True)
    print(checked.stdout.strip())
    if checked.returncode != 0:
        sys.exit("the netplay save has something locked or is not the fixed one: no start state made")
    # 3. the menus on that save, up to the stage select
    new_run("n2boot")
    out = rb("n2boot", STATE_AT + 1, "--data", path("n2boot", "data"), "--input", MENUS, "--save", f"{STATE_AT}:{path('n2.state')}")
    if "stage select 1" not in report_lines(out, "pick:"):
        sys.exit("the game did not come to its stage select:\n" + out)
    with open(saves[0], "rb") as f, open(saves[0].replace("n2.data0", os.path.join("n2boot", "data")), "rb") as g:
        same = f.read() == g.read()
    if not a.keep:
        shutil.rmtree(os.path.join(WORK, "n2first"), ignore_errors=True)
        shutil.rmtree(os.path.join(WORK, "n2boot"), ignore_errors=True)
    return (f"the game stands at its stage select: {path('n2.state')}\n" + report_lines(out, "pick:", "saved the state")
            + f"\nthe save file after the menus: {'as the tool wrote it' if same else 'CHANGED by the game'}")


def cmd_straight(a):
    need_state()
    out = from_state("n2a", a.frames, env=[*fight_env(a), f"OPFG_TEST_MASH={a.seeds}", "OPFG_TEST_HASH=0",
                                         f"OPFG_TEST_LOG={path('n2a', 'net.log')}", *hashes_env("n2a")])
    notes = notes_of(os.path.join(WORK, "n2a", "net.log"))
    with open(os.path.join(WORK, "n2a.key"), "w") as f:
        f.write(key_of(a))
    with open(os.path.join(WORK, "n2a.notes"), "w", encoding="utf-8") as f:
        f.write("\n".join(notes))
    if not a.keep:
        shutil.rmtree(os.path.join(WORK, "n2a", "data"), ignore_errors=True)
    return "straight: " + report_lines(out, "outcome") + "\n" + "\n".join(note for note in notes if "# tick" not in note)


def loaded_frame():
    """The console frame the straight run's fight was loaded at."""
    with open(os.path.join(WORK, "n2a.notes"), encoding="utf-8") as f:
        return int(re.search(r"loaded at frame (\d+)", f.read()).group(1))


def cmd_sync(a):
    reference = need_reference(a)
    name = "n2s" + (a.quiet or "")
    env = [*fight_env(a), f"OPFG_TEST_MASH={a.seeds}", "OPFG_TEST_HASH=0", f"OPFG_SYNCTEST={a.back}",
           f"OPFG_SYNCTEST_FROM={loaded_frame() + 2}", f"OPFG_ROLLBACK_LOG={path(name, 'sync.log')}", *hashes_env(name)]
    if a.quiet:
        env.append(f"OPFG_QUIET={a.quiet}")
    out = from_state(name, a.frames, env=env)
    print(report_lines(out, "outcome", "ROLLBACK", "SYNC"))
    print("the library counted: " + link_counts(out, "skipped", "kept16", "event16"))
    frames, columns = compare_columns(reference, os.path.join(WORK, name + ".hash"))
    print(f"against the straight run, {frames} frames:")
    ok = frames > 0
    for column, (count, first) in columns.items():
        must = not a.quiet or column in SIM_COLUMNS
        print(f"  {column:8} {'equal' if count == 0 else f'{count} frames differ, first {first}'}{'' if must or count == 0 else '   (not simulation)'}")
        ok &= count == 0 or not must
    if not a.keep:
        shutil.rmtree(os.path.join(WORK, name), ignore_errors=True)
        os.remove(os.path.join(WORK, name + ".hash"))
    return "sync: PASSED" if ok else "sync: FAILED"


def session_env(a, name, after=None):
    seeds = a.seeds.split(",")
    env = [*fight_env(a, a.side), f"OPFG_TEST_SESSION=ghost:{a.lag}:{seeds[1]}", f"OPFG_TEST_LOCAL=mash:{seeds[0]}",
           f"OPFG_TEST_DELAY={a.delay}", f"OPFG_TEST_WINDOW={a.window}", "OPFG_TEST_HASH=1", f"OPFG_TEST_LOG={path(name, 'net.log')}"]
    if after:
        env.append(f"OPFG_TEST_AFTER={after}")
    if a.quiet:
        env += [f"OPFG_QUIET={a.quiet}", f"OPFG_SIM={SIM}"]
    return env


def straight_again(a, name, words_file, seeds=None, more=(), notes=None):
    """The words of a log played straight; {frame: hash}. `notes`: a list that gets the run's own notes."""
    env = [*fight_env(a, a.side), "OPFG_TEST_HASH=1", f"OPFG_TEST_LOG={path(name, 'net.log')}", f"OPFG_TEST_WORDS={words_file}", *more]
    if seeds:
        env.append("OPFG_TEST_SEEDS=" + ",".join("0x" + seed for seed in seeds))
    if a.quiet:
        env.append(f"OPFG_SIM={SIM}")
    with open(words_file, encoding="utf-8") as f:
        count = sum(1 for line in f if line.startswith("w "))
    from_state(name, count + 2 - LOADING + 300, env=env)
    hashes = log_lines(os.path.join(WORK, name, "net.log"), "h")
    if notes is not None:
        notes += notes_of(os.path.join(WORK, name, "net.log"))
    if not a.keep and not any("ZAKURO_DUMP_AT" in item for item in more):
        shutil.rmtree(os.path.join(WORK, name), ignore_errors=True)
    return hashes


def cmd_ghost(a):
    need_state()
    tag = a.lag.replace(":", "-") + (a.quiet or "") + (f"s{a.side}" if a.side else "")
    name, again = "n2g" + tag, "n2r" + tag
    out = from_state(name, a.frames, env=session_env(a, name))
    print(report_lines(out, "outcome", "ROLLBACK going back", "ROLLBACK frame run again", "ROLLBACK   of it the GPU"))
    log = os.path.join(WORK, name, "net.log")
    notes = notes_of(log)
    print("\n".join(notes[:1] + notes[-1:]))
    if any("FAILED" in note or "DESYNC" in note for note in notes):
        return "ghost: FAILED"
    words, hashes = log_lines(log, "w"), log_lines(log, "h")
    # the same words straight: the role is a setting of the start, not of the words
    straight_hashes = straight_again(a, again, path(name, "net.log"))
    common = sorted(set(hashes) & set(straight_hashes))
    differ = [f for f in common if hashes[f] != straight_hashes[f]]
    print(f"{len(words)} confirmed frames, {len(common)} state hashes compared with the same words played straight: "
          + ("all equal" if not differ else f"{len(differ)} differ, first before frame {differ[0]}"))
    if not a.keep:
        shutil.rmtree(os.path.join(WORK, name), ignore_errors=True)
    return "ghost: PASSED" if common and not differ and len(common) > len(words) * 0.9 else "ghost: FAILED"


def sound_of(file):
    """{frame: [samples of its first run, samples of each run again...]} from an OPFG_TEST_SOUND file."""
    import numpy
    with open(file, "rb") as f:
        data = f.read()
    runs, at = {}, 0
    while at + 12 <= len(data):
        frame, again, count = (int.from_bytes(data[at + i:at + i + 4], "little") for i in (0, 4, 8))
        samples = numpy.frombuffer(data, dtype="<i2", count=count * 2, offset=at + 12).reshape(-1, 2).astype(numpy.int32)
        at += 12 + count * 4
        if again:
            runs.setdefault(frame, [None]).append(samples)
        else:
            runs.setdefault(frame, [None])[0] = samples
    return runs


def stretches(frames):
    """[(first, length)] of runs of frames that follow each other."""
    out = []
    for frame in sorted(frames):
        if out and out[-1][0] + out[-1][1] == frame:
            out[-1][1] += 1
        else:
            out.append([frame, 1])
    return out


def cmd_sound(a):
    """What a session puts out against the same words played straight, frame by frame, sample by sample."""
    import numpy
    need_state()
    tag = a.lag.replace(":", "-") + (a.quiet or "") + ("p" if a.plain else "")
    name, again = "n2v" + tag, "n2w" + tag
    heard_file, straight_file = path(name + ".snd"), path(again + ".snd")
    env = [*session_env(a, name), f"OPFG_TEST_SOUND={heard_file}"] + (["OPFG_TEST_SEAM=0"] if a.plain else [])
    from_state(name, a.frames, env=env)
    notes = notes_of(os.path.join(WORK, name, "net.log"))
    print(notes[-1])
    straight_again(a, again, path(name, "net.log"), more=[f"OPFG_TEST_SOUND={straight_file}"])
    session, straight = sound_of(heard_file), sound_of(straight_file)
    frames = sorted(f for f in set(session) & set(straight) if session[f][0] is not None)
    rms = lambda x: float(numpy.sqrt(numpy.mean(numpy.square(x.astype(numpy.float64))))) if len(x) else 0.0
    same = lambda x, y: x.shape == y.shape and bool((x == y).all())
    median = lambda values: sorted(values)[len(values) // 2]
    total = sum(len(straight[f][0]) for f in frames)
    level = rms(numpy.concatenate([straight[f][0] for f in frames]))
    print(f"{len(frames)} frames, {total} samples ({total / 32728:.1f} s), level of the straight run {level:.0f} rms of 32768")

    # 1. what the fight played in the end (the last run of each frame) against the straight run
    final = [f for f in frames if not same(session[f][-1], straight[f][0])]
    # a frame never run again whose first samples the core smoothed after a correction is the straight run's but for those
    smoothed = [f for f in final if len(session[f]) == 1 and same(session[f][0][SEAM_SKIP:], straight[f][0][SEAM_SKIP:])]
    final = [f for f in final if f not in smoothed]
    print(f"the last run of each frame against the straight run: {len(final)} frames differ"
          + (f" ({len(smoothed)} more only in the {SEAM_SKIP} samples smoothed after a correction)" if smoothed else ""))
    if final:
        # the same sound at another time shows as a negative peak in the difference's autocorrelation, at the shift
        shifts = []
        for first, length in stretches(final):
            if length < 4 or any(session[f][-1].shape != straight[f][0].shape for f in range(first, first + length)):
                continue
            d = numpy.concatenate([session[f][-1] - straight[f][0] for f in range(first, first + length)])[:, 0].astype(numpy.float64)
            spectrum = numpy.fft.rfft(d, 2 * len(d))
            auto = numpy.fft.irfft(spectrum * numpy.conj(spectrum))[:len(d)] / (d @ d + 1)
            lag = int(numpy.argmin(auto[20:len(d) // 2])) + 20
            shifts.append((lag, float(auto[lag])))
        near = [lag for lag, peak in shifts if peak < -0.25 and min(lag % 160, 160 - lag % 160) <= 2]
        other = [lag for lag, peak in shifts if peak < -0.25 and lag not in near]
        print(f"  {len(stretches(final))} stretches, {len(shifts)} of 4 frames and more: in {len(near)} the difference is a sound moved by whole "
              f"DSP frames of 160 samples ({sorted(set(round(lag / 160) for lag in near))} frames), in {len(other)} by another "
              f"distance, in {len(shifts) - len(near) - len(other)} no such sign")

    # 2. what was heard (the first run of each frame) against what the fight played in the end
    differ = [f for f in frames if not same(session[f][0], session[f][-1])]
    rows, wrong = [], 0
    for first, length in stretches(differ):
        heard = numpy.concatenate([session[f][0] for f in range(first, first + length)])
        right = numpy.concatenate([session[f][-1] for f in range(first, first + length)])
        if heard.shape != right.shape:
            rows.append((first, length, 0, -1.0, rms(heard), rms(right)))
            continue
        off = numpy.any(heard != right, axis=1)
        wrong += int(off.sum())
        rows.append((first, length, int(off.sum()), rms((heard - right)[off]), rms(heard), rms(right)))
    again_frames = sum(1 for f in frames if len(session[f]) > 1)
    print(f"what was heard against what the fight played in the end: {len(differ)} frames differ of {again_frames} that were run again, "
          f"in {len(rows)} places; {wrong} samples ({100 * wrong / total:.2f} % of all, {wrong / 32.728:.0f} ms)")
    if rows:
        lengths, sizes = [row[1] for row in rows], [row[3] for row in rows]
        louder = sum(1 for row in rows if row[4] > row[5] * 1.1)
        quieter = sum(1 for row in rows if row[5] > row[4] * 1.1)
        print(f"  a place is {median(lengths)} frames (median), {max(lengths)} at most; the difference there is {median(sizes):.0f} rms (median), "
              f"{max(sizes):.0f} (largest)")
        print(f"  heard louder than right by a tenth and more (a sound that was not to be): {louder} places; quieter (a sound missed): "
              f"{quieter}; about as loud: {len(rows) - louder - quieter}")
        for row in sorted(rows, key=lambda row: -row[3])[:4]:
            print("    frame %d, %d frames: %d samples differ by %.0f rms; heard %.0f rms, right %.0f rms" % row)

    # 3. the seams: where a frame heard wrong is followed by the corrected fight's sound
    steps, plain_steps = [], []
    for first, length in stretches(differ):
        f = first + length - 1
        if f + 1 not in session or session[f + 1][0] is None or not len(session[f][0]) or not len(session[f + 1][0]):
            continue
        steps.append(int(numpy.abs(session[f + 1][0][0] - session[f][0][-1]).max()))
        plain_steps.append(int(numpy.abs(session[f][-1][-1] - session[f][0][-1]).max()))
    typical = numpy.concatenate([numpy.abs(numpy.diff(straight[f][0], axis=0)).max(axis=1) for f in frames])
    if steps:
        print(f"  the step from the last sample heard wrong to the next: {median(steps)} (median), {max(steps)} (largest), "
              f"{sum(1 for step in steps if step > 3500)} over 3500; between the two sounds at that moment: {median(plain_steps)} (median), "
              f"{max(plain_steps)} (largest), {sum(1 for step in plain_steps if step > 3500)} over 3500")
    print(f"  the step from one sample to the next in the straight run: {numpy.percentile(typical, 50):.0f} (median), "
          f"{numpy.percentile(typical, 99):.0f} (99 %), {typical.max()} (largest)")
    if not a.keep:
        shutil.rmtree(os.path.join(WORK, name), ignore_errors=True)
        os.remove(heard_file)
        os.remove(straight_file)
    return "sound: PASSED" if frames and (a.quiet or not final) else "sound: FAILED (the last runs differ from the straight run)"


SEAM_SKIP = 128   # the samples the core smooths after a correction


def screens_of(file):
    """[(frame of the run, frame of the fight or None, hash, 40 x 24 grey picture, frames run again so far)] from a
    ZAKURO_SCREEN_LOG file."""
    import numpy
    with open(file, "rb") as f:
        data = f.read()
    out = []
    for at in range(0, len(data) - 979, 980):
        run, fight, again = (int.from_bytes(data[at + i:at + i + 4], "little") for i in (0, 4, 8))
        picture = numpy.frombuffer(data, dtype=numpy.uint8, count=960, offset=at + 20).astype(numpy.int16)
        out.append((run, None if fight == 0xFFFFFFFF else fight, data[at + 12:at + 20], picture, again))
    return out


def shown(records, reference=None):
    """What a row of pictures shown one after the other looks like: a line of counts, and the bad ones.

    A picture is bad when it is black between pictures that are not, when it is far from the one before and the
    one after while those two are close to each other (one picture out of the row: an empty buffer, two pictures
    taking turns), or when it is the very picture of 2 to 12 ticks before and not the one before it (an old
    buffer). With a reference ({fight frame: picture} of the same fight played straight) the line also counts the
    pictures an older frame of the straight run fits much better than their own frame's or the next one's (a tick
    that waits shows the next frame early): what a wrong guess looks like until it is corrected, not a bad picture."""
    import numpy
    far = lambda x, y: float(numpy.abs(x - y).mean())
    pictures = [record[3] for record in records]
    steps = [far(a, b) for a, b in zip(pictures, pictures[1:])]
    same = sum(1 for a, b in zip(records, records[1:]) if a[2] == b[2])
    bad = {}
    for i in range(1, len(records) - 1):
        before, here, after = pictures[i - 1], pictures[i], pictures[i + 1]
        if here.mean() < 8 and before.mean() > 24 and after.mean() > 24:
            bad[i] = "black"
        elif min(steps[i - 1], steps[i]) > 6 and far(before, after) < 0.4 * min(steps[i - 1], steps[i]):
            bad[i] = f"out of the row ({steps[i - 1]:.0f} from the one before, {steps[i]:.0f} from the one after, those two {far(before, after):.0f} apart)"
    keys = [record[2] for record in records]
    for i in range(2, len(records)):
        back = next((back for back in range(2, 13) if i >= back and keys[i] == keys[i - back]), None)
        if back and keys[i] != keys[i - 1] and i not in bad:
            bad[i] = f"the picture of {back} ticks before again"
    off = older = 0
    if reference:
        for i, (_, fight, key, picture, _) in enumerate(records):
            if fight is None or fight not in reference:
                continue
            own = min(far(picture, reference[at][1]) for at in (fight, fight + 1) if at in reference)
            off += key != reference[fight][0]
            fits = [(far(picture, reference[fight - back][1]), back) for back in range(2, 13) if fight - back in reference]
            best = min(fits, default=(own, 0))
            older += own > 6 and best[0] < 0.4 * own
    line = (f"{len(records)} pictures: {same} the same as the one before; from one to the next {numpy.median(steps):.1f} grey levels "
            f"(median), {numpy.percentile(steps, 99):.1f} (99 %), {max(steps):.1f} (most)")
    if reference:
        line += f"; {off} not the straight run's picture of the same frame, {older} of them nearer an older frame's (a wrong guess)"
    return line, bad


def cmd_flicker(a):
    """What the top screen shows after every tick of a session, against the same words played straight."""
    need_state()
    tag = a.lag.replace(":", "-") + (a.quiet or "") + f"d{a.delay}" + a.show + ("p" if a.plain else "")
    name, again = "n2f" + tag, "n2e" + tag
    seen, straight_file = path(name + ".scr"), path(again + ".scr")
    env = [*session_env(a, name), f"ZAKURO_SCREEN_LOG={seen}"] + ([f"OPFG_TEST_SHOW={a.show}"] if a.show else [])
    if a.plain:
        env.append("OPFG_TEST_SEAM=0")
    if a.dump:
        env.append(f"ZAKURO_DUMP_AT={a.dump}")
    from_state(name, a.frames, env=env)
    notes = notes_of(os.path.join(WORK, name, "net.log"))
    print(notes[-1])
    more = [f"ZAKURO_SCREEN_LOG={straight_file}"] + ([f"ZAKURO_DUMP_AT={a.dump}"] if a.dump else [])
    straight_again(a, again, path(name, "net.log"), more=more)
    session = [record for record in screens_of(seen) if record[1] is not None]
    straight = [record for record in screens_of(straight_file) if record[1] is not None]
    reference = {fight: (key, picture) for _, fight, key, picture, _ in straight}
    last = min(session[-1][1], straight[-1][1]) - 5
    session, straight = [r for r in session if r[1] <= last], [r for r in straight if r[1] <= last]
    result = True
    own = set()   # the fight frames at which the game's own picture is out of the row (a flash, a cut)
    for what, records, against in (("played straight, no session", straight, None), ("the session", session, reference)):
        line, bad = shown(records, against)
        print(f"{what}: {line}")
        if against is None:
            own = {records[i][1] for i in bad}
            print(f"  pictures out of the row or shown again: {len(bad)} (the game's own: flashes, cuts, its flicker at the start)")
            continue
        games = {i for i, why in bad.items() if why != "black" and records[i][1] in own}
        black = sum(1 for why in bad.values() if why == "black")
        rest = {i: why for i, why in bad.items() if i not in games}
        print(f"  BAD pictures: {len(rest)} ({black} black), and {len(games)} that are the game's own at the same frames"
              + ("" if not rest else "; the first: " + "; ".join(
                  f"run frame {records[i][0]} (fight frame {records[i][1]}): {why}" for i, why in sorted(rest.items())[:8])))
        result &= not rest
        if rest:   # where in the fight, as runs of frames
            frames, runs = sorted({records[i][1] for i in rest}), []
            for frame in frames:
                if runs and frame <= runs[-1][1] + 1:
                    runs[-1][1] = frame
                else:
                    runs.append([frame, frame])
            print(f"  at fight frames ({len(runs)} runs): " + ", ".join(str(a) if a == b else f"{a}-{b}" for a, b in runs[:40])
                  + (" ..." if len(runs) > 40 else ""))
        # by how many frames the picture's tick ran again (0: no correction in it), and for those w/o one by how
        # many the tick b4 it did
        depths, after = {}, {}
        for i in range(2, len(records)):
            here, before = records[i][4] - records[i - 1][4], records[i - 1][4] - records[i - 2][4]
            for count in (depths.setdefault(here, [0, 0, 0]), *([after.setdefault(before, [0, 0, 0])] if here == 0 else [])):
                count[0] += 1
                count[1] += i in rest
                count[2] += rest.get(i) == "black"
        for what, counts in (("by frames run again in the picture's tick", depths), ("no frame run again, by frames run again in the tick before", after)):
            print(f"  {what}: " + "; ".join(
                f"{depth}: {ticks} ticks, {bad} bad ({black} black)" for depth, (ticks, bad, black) in sorted(counts.items())))
    if not a.keep:
        shutil.rmtree(os.path.join(WORK, name), ignore_errors=True)
        os.remove(seen)
        os.remove(straight_file)
    return "flicker: PASSED" if result else "flicker: FAILED"


def matches_of(log):
    """[(seeds, {frame: words}, {frame: hash})] for the matches of a session's log."""
    out = []
    with open(log, encoding="utf-8") as f:
        for line in f:
            parts = line.split()
            if not parts:
                continue
            if parts[0] == "m":
                out.append((parts[2:6], {}, {}))
            elif parts[0] in ("w", "h") and out:
                out[-1][1 if parts[0] == "w" else 2][int(parts[1])] = parts[2:]
    return out


def cmd_rematch(a):
    need_state()
    name = "n2x"
    frames = max(a.frames, 8800)   # frames run in all, both matches and what follows
    last = STATE_AT + LOADING + frames
    # A from the time the second match can be over: the session takes no buttons, the result screen after it does
    presses = ",".join(f"{frame}:A" for frame in range(STATE_AT + LOADING + 2400, last, 45))
    env = [*session_env(a, name, after="again,leave"),
           "ZAKURO_DUMP_AT=" + ",".join(str(frame) for frame in range(last - 1500, last, 100))]   # numbered by frames run
    out = from_state(name, frames, "--input", presses, env=env)
    print(report_lines(out, "outcome", "link:"))
    log = os.path.join(WORK, name, "net.log")
    notes = notes_of(log)
    print("\n".join(note for note in notes if "# tick" not in note))
    print(notes[-1])
    matches = matches_of(log)
    ok = len(matches) == 2 and any("the session ends" in note for note in notes) and "exits: 0" not in out
    for index, (match_seeds, words, hashes) in enumerate(matches):
        words_file = path(name, f"m{index + 1}.words")
        with open(words_file, "w", encoding="utf-8") as f:
            for frame in sorted(words):
                f.write(f"w {frame} {' '.join(words[frame])}\n")
        straight_hashes = straight_again(a, f"{name}r{index + 1}", words_file, match_seeds)
        # another match starts from the kept state of the first, which still has the first match's seeds in the
        # header and the round records: the library writes the new ones in frame 0. So its hash before frame 0 is
        # not the straight run's, which got its seeds while loading.
        common = sorted(f for f in set(hashes) & set(straight_hashes) if f > 0 or index == 0)
        differ = [f for f in common if hashes[f] != straight_hashes[f]]
        print(f"match {index + 1}, seeds {' '.join(match_seeds)}: {len(words)} confirmed frames, {len(common)} state hashes compared "
              "with the same words played straight" + (" (from frame 1 on)" if index else "") + ": "
              + ("all equal" if not differ else f"{len(differ)} differ, first before frame {differ[0]}"))
        ok &= bool(common) and not differ and len(common) > len(words) * 0.9
    subprocess.run([sys.executable, "-I", os.path.join(HERE, "sheet.py"), name, "--cols", "5"], capture_output=True)
    if not a.keep:
        shutil.rmtree(os.path.join(WORK, name, "data"), ignore_errors=True)
    return "rematch: PASSED" if ok else "rematch: FAILED"


def cmd_pair(a):
    need_state()
    seeds = a.seeds.split(",")
    teams = (a.teams or "500;501").split(";")
    names = [f"n2u{a.tag}0", f"n2u{a.tag}1"]
    kind, _, at = (a.breaks or "").partition(":")
    runs = []
    for side, name in enumerate(names):
        new_run(name)
        # a mods folder in the data folder (`--mods DIR`, DIR holding `<title>\romfs\...`), on the sides asked for
        if a.mods and str(side) in a.mods_sides.split(","):
            shutil.copytree(a.mods, os.path.join(WORK, name, "data", "mods"), dirs_exist_ok=True)
        # each side its own copy of the start state, as each PC has its own
        shutil.copyfile(os.path.join(WORK, START_STATE), os.path.join(WORK, name, "start.state"))
        start = f"{side},{a.port + side},127.0.0.1:{a.port + 1 - side},{a.delay},{a.seed + side},{a.stage},{a.rounds},{a.time}"
        env = [f"OPFG_TEST_START={start}", f"OPFG_TEST_TEAM={teams[side]}", f"OPFG_TEST_STATE={path(name, 'start.state')}",
               f"OPFG_TEST_LOG={path(name, 'net.log')}", f"OPFG_TEST_LAG={a.lag}",
               "OPFG_TEST_LOCAL=" + ("hid" if seeds[side] == "idle" else f"mash:{seeds[side]}"),
               f"OPFG_TEST_WINDOW={a.window}", f"OPFG_TEST_HASH={a.hash}", "OPFG_TEST_PACE=1", f"OPFG_TEST_ROLE={a.role}"]
        if a.quiet:   # frames run again skip the game's draw (a session draws them since the flicker was found)
            env.append(f"OPFG_QUIET={a.quiet}")
        if a.after:
            env.append(f"OPFG_TEST_CHOOSE={a.after}")
        if a.sim:
            env.append(f"OPFG_SIM={a.sim}")
        if a.dump and side == a.dump_side:
            env.append(f"ZAKURO_DUMP_AT={a.dump}")
        if a.wide and str(side) in a.wide.split(","):   # the wider view (the GPU squeezes the draw), on that side only
            env.append("ZAKURO_WIDE=426.67")
        if a.screens:
            env.append(f"ZAKURO_SCREEN_LOG={path(name + '.scr')}")
        if a.watch:   # memory words written after every tick (n2u<tag><side>.hash)
            env += [f"ZAKURO_HASH={path(name + '.hash')}", "ZAKURO_HASH_REGIONS=rng=0x520CE0>0:0x1398", f"ZAKURO_WATCH={a.watch}"]
        env += getattr(a, "env", None) or []   # more switches for both sides, as given
        more = ["--input", a.inputs.split(";")[side]] if a.inputs else []
        if side == 1 and kind == "build":
            env.append("OPFG_TEST_BUILD=another-build")
        if side == 1 and kind == "desync":
            env.append(f"OPFG_TEST_DESYNC={at}")
        if side == 1 and kind == "gone":
            env.append(f"OPFG_TEST_DIE_AT={at}")
        if side == 1 and kind == "quit":
            env.append(f"OPFG_TEST_END_AT={at}")
        cmd = rb_cmd(name, a.frames + LOADING + 1500, "--data", path(name, "data"), *more, env=env)
        runs.append(subprocess.Popen(cmd, stdout=subprocess.PIPE, text=True))
    outs = [run.communicate()[0] for run in runs]
    ok = True
    sides = []
    a.reports = []
    for name, out in zip(names, outs):
        a.reports.append(notes_of(os.path.join(WORK, name, "net.log"))[-1])
        print(name + ": " + report_lines(out, "outcome"))
        print(report_lines(out, "session:", "panicked"))
        log = os.path.join(WORK, name, "net.log")
        notes = notes_of(log)
        print("\n".join(note for note in notes if "# tick" not in note))
        print(notes[-1])
        print("the library counted: " + link_counts(out, "skipped", "kept16", "event16", "results", "exits"))
        ends = re.findall(r"session: frame \d+: Ended\((.*)\)", out)
        sides.append((matches_of(log), ends[-1] if ends else None, re.findall(r"session: frame \d+: (Result.*)", out)))
    for side in (0, 1):
        print(f"side {side} ended: {sides[side][1]}")
    if kind in ("build", "team"):
        ok &= all(end and end.startswith("Refused") for _, end, _ in sides) and not any(matches for matches, _, _ in sides)
        ok &= sides[0][1] == sides[1][1] or kind == "build"
    elif kind == "desync":
        frames = [re.search(r"Desync \{ frame: (\d+) \}", end or "") for _, end, _ in sides]
        ok &= all(frames) and frames[0].group(1) == frames[1].group(1) and int(frames[0].group(1)) >= int(at)
    elif kind in ("gone", "quit"):
        ok &= sides[0][1] == "Gone"
    else:
        ok &= all(end == "Left" for _, end, _ in sides)
        wanted = len(a.after.split(",")) if a.after else 1
        ok &= len(sides[0][0]) == len(sides[1][0]) == wanted
        winners = [[re.search(r"winner: (\w+(?:\(\d\))?)", line).group(1) for line in results if "mine: None, theirs: None" in line] for _, _, results in sides]
        print(f"winners: side 0 saw {winners[0]}, side 1 saw {winners[1]}")
        ok &= winners[0] == winners[1] and len(winners[0]) == wanted
    for number, (mine, theirs) in enumerate(zip(sides[0][0], sides[1][0]), 1):
        for what, index in (("words", 1), ("state hashes", 2)):
            common = sorted(set(mine[index]) & set(theirs[index]))
            differ = [f for f in common if mine[index][f] != theirs[index][f]]
            print(f"match {number}: {len(common)} {what} on both sides: " + ("all equal" if not differ else f"{len(differ)} differ, first at frame {differ[0]}"))
            if kind != "desync":
                ok &= not differ and (bool(common) or kind in ("gone", "quit"))
    if a.dump:
        subprocess.run([sys.executable, "-I", os.path.join(HERE, "sheet.py"), names[a.dump_side], "--cols", "5"], capture_output=True)
    if not a.keep:
        for name in names:
            shutil.rmtree(os.path.join(WORK, name, "data"), ignore_errors=True)
            os.remove(os.path.join(WORK, name, "start.state"))
            if not (a.dump and name == names[a.dump_side]):
                shutil.rmtree(os.path.join(WORK, name), ignore_errors=True)
    return "pair: PASSED" if ok else "pair: FAILED"


def library_sim():
    """The memory a session's state hash covers: the library's own list (`opfg_sim` in overrides\\op-jp\\opfg_net.c)."""
    with open(os.path.join(REPO, "overrides", "op-jp", "opfg_net.c"), encoding="utf-8") as f:
        text = f.read()
    return "".join(re.findall(r'"([^"]*)"', text[text.index("opfg_sim[]"):].split(";\n")[0]))


def record_of(log):
    """The fight's record of a session's log, its `f 1 key=value ...` line, as a dict (None: a log of a core before
    round 8)."""
    with open(log, encoding="utf-8") as f:
        for line in f:
            parts = line.split()
            if parts[:2] == ["f", "1"]:
                return dict(part.split("=", 1) for part in parts[2:])
    return None


def fight_of(log):
    """What a session's log says was fought: both teams in the game's order, the stage, the clock. From the
    record line; a log without one (an older core) is read from the line written for people."""
    record = record_of(log)
    if record:
        return f"{record['p1']};{record['p2']}", int(record["stage"]), int(record["time"])
    agreed = next(note for note in notes_of(log) if note.startswith("# agreed:"))
    teams = []
    for fighters, assists in re.findall(r"fighters: \[([^\]]*)\].*?assists: \[([^\]]*)\]", agreed):
        front, back = ([i for i in map(int, ids.split(",")) if i != 0xFFFF] for ids in (fighters, assists))
        teams.append("+".join(map(str, front)) + ("/" + "+".join(map(str, back)) if back else ""))
    return ";".join(teams), int(re.search(r"stage: (\d+)", agreed).group(1)), int(re.search(r"time: (\d+)", agreed).group(1))


def cmd_replay(a):
    """A pair over a line with lag, then each side's log played again straight from the start state: the fight
    (teams, stage, clock) and each match's seeds are read from the log, nothing is taken from the pair's command."""
    keep, a.keep = a.keep, True
    ok = "PASSED" in cmd_pair(a)
    a.keep = keep
    names = [f"n2u{a.tag}0", f"n2u{a.tag}1"]
    for side, name in enumerate(names):
        log = os.path.join(WORK, name, "net.log")
        b = argparse.Namespace(**vars(a))
        b.teams, b.stage, b.time = fight_of(log)
        b.side, b.quiet, b.rounds, b.keep = 0, None, 0, False
        print(f"side {side}'s log: {b.teams}, stage {b.stage}, clock {b.time}")
        record = record_of(log)
        if record:
            print("  its record: " + " ".join(f"{key}={value}" for key, value in record.items()))
            if int(record["x1"] + record["x2"], 16):
                print("  colours or assist values in the record: this tool cannot set them")
                ok = False
        else:
            print("  NO record line in the log (a core before round 8)")
            ok = False
        for index, (seeds, words, hashes) in enumerate(matches_of(log)):
            words_file = path(name, f"m{index + 1}.words")
            with open(words_file, "w", encoding="utf-8") as f:
                for frame in sorted(words):
                    f.write(f"w {frame} {' '.join(words[frame])}\n")
            notes = []
            straight = straight_again(b, f"{name}r{index + 1}", words_file, seeds, more=[f"OPFG_SIM={library_sim()}"], notes=notes)
            if record and index == 0:
                # the replay's own build and start state against the record's
                plays = dict(part.split("=", 1) for note in notes if note.startswith("# plays from:") for part in note.split()[3:])
                same = plays.get("build") == record["build"] and plays.get("start") == record["start"]
                print(f"  the replay plays from build {plays.get('build')}, start state {plays.get('start')}: "
                      + ("the record's" if same else "NOT the record's"))
                ok &= same
            # another match of a session gets its seeds in frame 0 (see cmd_rematch)
            common = sorted(f for f in set(hashes) & set(straight) if f > 0 or index == 0)
            differ = [f for f in common if hashes[f] != straight[f]]
            print(f"  match {index + 1}, seeds {' '.join(seeds)}: {len(words)} confirmed frames, {len(common)} state hashes against the "
                  "words played straight" + (" (from frame 1 on)" if index else "") + ": "
                  + ("all equal" if not differ else f"{len(differ)} differ, first before frame {differ[0]}"))
            ok &= bool(common) and not differ and len(common) > len(words) * 0.9
    if not keep:
        for name in names:
            shutil.rmtree(os.path.join(WORK, name), ignore_errors=True)
    return "replay: PASSED" if ok else "replay: FAILED"


# where a card's button touches the bottom screen (the app's cards.rs): the second and third card, upper and lower half
CARD_SPOTS = {(2, "upper"): "@162x70", (2, "lower"): "@162x150", (3, "upper"): "@266x70", (3, "lower"): "@266x150"}
CHARS = "0x52419C>0x56D8C"   # the characters: ten of 0xF3E0 bytes, five a team, fighters first; +0x18 is 8 while off the field
ASSISTS_FROM = 560           # frame of a pair's run from which the scripts play (its fight begins near frame 240, FIGHT is some 280 later)


def assist_script(side, fighters, last):
    """What a player with the card buttons sends, as the app hands it to the core: every 120 frames a quarter circle
    forward (down, down + forward, forward: 3 frames each) and then the touch the card's button comes to, 60 frames
    later a quarter circle back and the other half; between them buttons that change every 6 frames. On a team of two
    fighters every fourth call is the second card's button alone: the switch. Returns (script, [(frame, what)])."""
    import random
    rng = random.Random(1000 + side)
    forward, back = ("RIGHT", "LEFT") if side == 0 else ("LEFT", "RIGHT")
    entries, calls, quiet = [], [], set()
    number = 0
    for at in range(ASSISTS_FROM + 37 * side, last - 40, 60):
        number += 1
        half = "upper" if number % 2 else "lower"
        card = 3 if fighters == 2 else (2 if (number // 2) % 2 else 3)
        if fighters == 2 and number % 4 == 0:
            entries.append(f"{at + 9}:{CARD_SPOTS[(2, 'upper')]}")
            calls.append((at + 9, "the second card's button alone"))
        else:
            entries += [f"{at}:DOWN", f"{at + 3}:{forward if half == 'upper' else back}", f"{at + 9}:{CARD_SPOTS[(card, half)]}"]
            calls.append((at + 9, f"quarter circle {'forward' if half == 'upper' else 'back'}, card {card}"))
        quiet.update(range(at - 6, at + 18))
    for at in range(ASSISTS_FROM, last, 6):
        if at not in quiet:
            pick = rng.choice(["Y", "X", "A", "B", forward, forward, back, "UP", "DOWN", forward + "+Y", "DOWN+X", ""])
            if pick:
                entries.append(f"{at}:{pick}")
    return ",".join(entries), calls


def cmd_assists(a):
    """Assists by motion in a session: two harness instances over a line with lag, each fed what the app's card
    buttons come to (a motion's directions, then a touch on the card). Both sides write the characters' field bytes
    after every tick: which calls came out, and that each side saw them in the same frame of the fight (the side
    that learns of a call by a correction sees it that correction late; the state hash before every frame says the
    rest)."""
    need_state()
    a.teams = a.teams or "500+501/523+524;502+503/530+531"
    teams = [[part.split("+") if part else [] for part in (team + "/").split("/")[:2]] for team in a.teams.split(";")]
    last = a.frames + LOADING + 1500
    scripts = [assist_script(side, len(teams[side][0]), last) for side in (0, 1)]
    a.inputs, a.seeds, a.hash, a.screens, keep, a.keep, a.tag = ";".join(s for s, _ in scripts), "idle,idle", 1, True, a.keep, True, a.tag or "c"
    a.watch = ";".join([f"c{i}={CHARS}>{i * 0xF3E0 + 0x18:#x}" for i in range(10)] + ([a.watch] if a.watch else []))
    names = [f"n2u{a.tag}0", f"n2u{a.tag}1"]
    result = cmd_pair(a)
    print(result)
    ok = result.endswith("PASSED")
    words = matches_of(os.path.join(WORK, names[0], "net.log"))[0][1]
    seen = []   # per side {(member, fight frame it was first seen on the field)}
    for side, name in enumerate(names):
        records = screens_of(path(name + ".scr"))
        again = {record[0]: record[4] for record in records}
        label = {record[0]: record[1] for record in records}   # frame of the run -> frames of the fight run by then
        during = sum(1 for at, what in scripts[side][1] if "quarter" in what and again.get(at + 6, 0) > again.get(at - 10, 0))
        motions = sum(1 for _, what in scripts[side][1] if "quarter" in what)
        print(f"side {side}: {len(scripts[side][1])} card presses scripted, {motions} after a motion; the side went back during {during} of those motions")
        ok &= during > motions // 4
        head, rows = load_columns(path(name + ".hash"))
        frames = [frame for frame in sorted(rows) if label.get(frame) is not None]
        came = set()
        for member in range(10):
            column = head.index(f"c{member}")
            off = [int(rows[frame][column], 16) & 0xFF == 8 for frame in frames]
            for i in range(1, len(frames) - 10):
                # off the field, then on it for ten ticks and more (a wrong guess is put right sooner)
                if off[i - 1] and not any(off[i:i + 10]):
                    came.add((member, label[frames[i]] - 1))
        seen.append(came)
    for team in (0, 1):
        fighters = len(teams[team][0])
        members = range(team * 5 + 1, team * 5 + fighters + len(teams[team][1]))
        # the frames in which this team's word begins a touch on a card (action 1 to 5 in bits 8 to 10)
        touches = [f for f in sorted(words) if int(words[f][team], 16) >> 8 & 7 and not (f and int(words[f - 1][team], 16) >> 8 & 7)]
        mine = sorted((frame, member) for member, frame in seen[team] if member in members)
        theirs = sorted((frame, member) for member, frame in seen[1 - team] if member in members)
        apart = [min((abs(frame - other) for other, m in theirs if m == member), default=None) for frame, member in mine]
        both = sum(1 for d in apart if d is not None and d <= a.window)
        assists = sum(1 for _, member in mine if member - team * 5 >= fighters)
        tied = sum(1 for frame, _ in mine if any(0 <= frame - touch <= 12 for touch in touches))
        print(f"team {team} ({fighters} + {len(teams[team][1])}): {len(touches)} touches on a card in its confirmed words; its own side saw a "
              f"member come onto the field {len(mine)} times ({assists} assists, {len(mine) - assists} switches; members "
              f"{sorted({member - team * 5 for _, member in mine})}), {tied} within 12 frames after a touch; the other side saw "
              f"{len(theirs)}, {both} of them in the same frame of the fight or within its corrections "
              f"(apart by {sorted(d for d in apart if d is not None)[-1] if both else '-'} frames at most); first at fight frames {[frame for frame, _ in mine[:8]]}")
        ok &= assists >= 4 and both == len(mine) == len(theirs)
    if not keep:
        for name in names:
            shutil.rmtree(os.path.join(WORK, name), ignore_errors=True)
            for ending in (".scr", ".hash"):
                if os.path.exists(path(name + ending)):
                    os.remove(path(name + ending))
    return "assists: PASSED" if ok else "assists: FAILED"


def cmd_probe(a):
    need_state()
    out = from_state("n2p", a.frames, "--input", a.input, env=[*fight_env(a), f"OPFG_TEST_LOG={path('n2p', 'net.log')}"])
    with open(os.path.join(WORK, "n2p", "net.log"), encoding="utf-8") as f:
        text = f.read()
    if not a.keep:
        shutil.rmtree(os.path.join(WORK, "n2p"), ignore_errors=True)
    return text + report_lines(out, "link:")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("what", choices=["start", "straight", "sync", "ghost", "rematch", "pair", "replay", "probe", "sound", "flicker", "assists"])
    p.add_argument("--frames", type=int, default=2880)
    p.add_argument("--seeds", default="1,2")
    p.add_argument("--teams", default="")
    p.add_argument("--stage", type=int, default=0)
    p.add_argument("--rounds", type=int, default=0)
    p.add_argument("--time", type=int, default=0)
    p.add_argument("--seed", type=int, default=20261202, help="pair: the match seed side 0 gives (side 1 gives another)")
    p.add_argument("--back", type=int, default=8)
    p.add_argument("--quiet", choices=["link", "link2"])
    p.add_argument("--lag", default="60:20:50")
    p.add_argument("--delay", type=int, default=2)
    p.add_argument("--window", type=int, default=8)
    p.add_argument("--side", type=int, default=0, choices=[0, 1])
    p.add_argument("--input", default="")
    p.add_argument("--port", type=int, default=7411)
    p.add_argument("--hash", type=int, default=30)
    p.add_argument("--role", default="own", choices=["own", "same"])
    p.add_argument("--after", default="leave")
    p.add_argument("--sim", default="", help="pair: the memory the state hash covers, instead of the library's own list")
    p.add_argument("--break", dest="breaks", default="")
    p.add_argument("--dump", default="", help="pair: frames of the run to take pictures at (side --dump-side)")
    p.add_argument("--dump-side", type=int, default=0, choices=[0, 1])
    p.add_argument("--tag", default="", help="pair: a word for the run folders' names, for pairs run at the same time (with another --port)")
    p.add_argument("--show", default="", help="flicker: OPFG_TEST_SHOW for the session's run")
    p.add_argument("--plain", action="store_true", help="sound: without the smoothing after a correction")
    p.add_argument("--keep", action="store_true")
    p.add_argument("--inputs", default="", help="pair: a script of held buttons and touches for each side, `S0;S1` (with --seeds idle,idle)")
    p.add_argument("--wide", default="", help="pair: the sides that draw the wider view, `0`, `1` or `0,1`")
    p.add_argument("--watch", default="", help="pair: memory words each side writes after every tick, `name=addr;...` (n2u<tag><side>.hash)")
    p.add_argument("--env", action="append", default=[], help="pair: a switch K=V for both sides' runs (more than once)")
    p.add_argument("--screens", action="store_true", help="pair: each side writes what its top screen shows (n2u<tag><side>.scr)")
    p.add_argument("--mods", default="", help="pair: a mods folder (holding <title>\\romfs\\...) copied into the sides' data folders")
    p.add_argument("--mods-sides", default="0,1", help="pair: the sides that get --mods, `0,1`, `0` or `1`")
    p.add_argument("--game", default="op-jp", choices=["op-jp", "dbz-jp"],
                   help="pair, replay: the program; dbz-jp plays from dbz\\d2.state on dbz\\d2.data0 with the library in dbz\\recomp-net")
    p.add_argument("--state", default="", help="start (with --mods): the state file to make; pair: the start state to play from (default n2.state)")
    a = p.parse_args()
    global GAME, START_STATE, START_DATA
    if a.state and a.what == "pair":
        START_STATE = a.state
    if a.game == "dbz-jp":
        GAME, START_STATE, START_DATA = "dbz-jp", os.path.join("dbz", "d2.state"), os.path.join("dbz", "d2.data0")
        os.environ.setdefault("OPFG_RECOMP", os.path.join(WORK, "dbz", "recomp-net"))
    result = globals()["cmd_" + a.what](a)
    print(result)
    return 1 if "FAILED" in result else 0


if __name__ == "__main__":
    sys.exit(main())

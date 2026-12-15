r"""Kept netplay states: is the state the app made on one start the state it makes on another?

    python -I netplay\tools\kept.py make NAME [--set key=value ...] [--mods play|none|extra] [--again]
    python -I netplay\tools\kept.py all                 every variant of VARIANTS, then the table
    python -I netplay\tools\kept.py table               every NAME made so far against `base`
    python -I netplay\tools\kept.py diff A B [--state start]
    python -I netplay\tools\kept.py pair A B [--lag 30:10:20] [--expect play|refused]
    python -I netplay\tools\kept.py clean

`make` starts the real app (a copy of the shared `zakuro.exe` and of the shared library, so the runtime session
can build while this runs) with the launcher's link on a new data folder `work\opfg-rollback\kept\NAME`: the
play build's settings with the sound off and the window at scale 1, changed by `--set`; the play build's mods
folder, none, or with one more file the game never opens. The app makes its netplay save and its four states
there; `make` waits for `ready`, quits it and notes each state's SHA-256, whole and by part (a state file is a
header and five LZ4 parts: everything but memory, FCRAM, VRAM, the DSP's memory, AXI WRAM). `--again` starts the
app once more on the same folder: the states have to be taken as they are, not made again.

`pair` plays a session of two apps, each on the data folder of a `make` (so one side's states can be kept ones and
the other's new ones, or made under other settings), over the line `--lag`, and reads both sides' logs: the start
state each side named in its greeting, the words and state hashes, or the refusal.

Everything it writes is game output and stays in `work\`; `clean` deletes it.
"""
import argparse
import glob
import hashlib
import importlib.util
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import net  # noqa: E402

WORK = os.path.join(net.WORK, "kept")
BIN = os.path.join(WORK, "bin")
PLAY = os.path.join(net.MAIN, "dist", "op-jp", "appdata", "zakuro")
SHARED_EXE = os.path.join(net.MAIN, "external", "zakuro", "target", "release", "zakuro.exe")
SHARED_RECOMP = os.path.join(net.MAIN, "build", "op-jp", "recomp")
GAME = os.path.join(net.MAIN, "build", "op-jp", "game", "op-jp-base.cxi")
STATES = ("hold", "online", "select", "start")
PARTS = ("rest", "fcram", "vram", "dsp", "axi")
SAVE = "OP_SAVEDATA.DAT"

# name, settings changed against the play build's (sound off, scale 1), mods
VARIANTS = [
    ("base", {}, "play"),
    ("base2", {}, "play"),
    ("base3", {}, "play"),
    ("narrow", {"wide": "false"}, "play"),
    ("stacked", {"layout": '"stacked"'}, "play"),
    ("scale3", {"scale": "3"}, "play"),
    ("sharp", {"filter": '"sharp"', "integer_scale": "true"}, "play"),
    ("sound", {"mute": "false", "volume": "0.02"}, "play"),
    ("software", {"hardware_rasterizer": "false"}, "play"),
    ("res1", {"resolution": "1"}, "play"),
    ("opengl", {"renderer": '"opengl"'}, "play"),
    ("nopacks", {"texture_packs": "false"}, "play"),
    ("between", {"frame_interpolation": "true"}, "play"),
    ("stereo", {"stereo": '"side_by_side"', "depth_3d": "80"}, "play"),
    ("japanese", {"language": '"japanese"'}, "play"),
    ("name", {"nickname": '"Somebody"', "console_id": "1234567890123"}, "play"),
    ("nomods", {}, "none"),
    ("extra", {}, "extra"),
]


def link_test():
    spec = importlib.util.spec_from_file_location("link_test", os.path.join(net.MAIN, "tools", "build", "link_test.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def binaries():
    """a copy of the shared exe and library of its own (times kept: the states' key reads the exe's size and time)"""
    exe = os.path.join(BIN, "zakuro.exe")
    recomp = os.path.join(BIN, "recomp")
    def same(a, b):
        return os.path.isfile(b) and (os.path.getsize(a), int(os.path.getmtime(a))) == (os.path.getsize(b), int(os.path.getmtime(b)))
    if not same(SHARED_EXE, exe):
        # the first time, and when the runtime session has built a new one
        os.makedirs(recomp, exist_ok=True)
        shutil.copy2(SHARED_EXE, exe)
        for file in glob.glob(os.path.join(SHARED_RECOMP, "*")):
            if file.endswith((".dll", ".buildid", ".hints")):
                shutil.copy2(file, recomp)
    return exe, recomp


def build_id():
    files = glob.glob(os.path.join(BIN, "recomp", "*.buildid"))
    if not files:
        return "?"
    with open(files[0], encoding="utf-8", errors="replace") as f:
        found = re.search(r"\b[0-9a-f]{16}\b", f.read())
    return found.group(0) if found else "?"


def settings_of(changes):
    with open(os.path.join(PLAY, "settings.toml"), encoding="utf-8") as f:
        text = f.read()
    head, mark, tail = text.partition("\n[")
    for key, value in {"mute": "true", "scale": "1", **changes}.items():
        line = f"{key} = {value}"
        head, count = re.subn(rf"(?m)^{key} = .*$", line, head, count=1)
        if not count:
            head += "\n" + line
    return head + mark + tail


def parts_of(file):
    """the five LZ4 parts of a state file, as they lie in it (the same bytes give the same part)"""
    with open(file, "rb") as f:
        data = f.read()
    if data[:8] != b"ZAKUROST":
        raise SystemExit(f"{file} is not a saved state")
    at = 8
    (length,) = struct.unpack_from("<I", data, at)
    at += 4 + length + 8
    parts = []
    for _ in PARTS:
        (length,) = struct.unpack_from("<Q", data, at)
        parts.append(data[at + 8:at + 8 + length])
        at += 8 + length
    return data, parts


def unpack(part):
    """LZ4 block with the length in front, as lz4_flex writes it"""
    (size,) = struct.unpack_from("<I", part, 0)
    out = bytearray()
    at, end = 4, len(part)
    while at < end:
        token = part[at]
        at += 1
        length = token >> 4
        if length == 15:
            while True:
                more = part[at]
                at += 1
                length += more
                if more != 255:
                    break
        out += part[at:at + length]
        at += length
        if at >= end:
            break
        offset = part[at] | part[at + 1] << 8
        at += 2
        length = token & 15
        if length == 15:
            while True:
                more = part[at]
                at += 1
                length += more
                if more != 255:
                    break
        length += 4
        start = len(out) - offset
        if offset >= length:
            out += out[start:start + length]
        else:
            piece = bytes(out[start:])
            out += (piece * (length // offset + 1))[:length]
    if len(out) != size:
        raise SystemExit(f"a part unpacks to {len(out)} bytes, {size} expected")
    return bytes(out)


def folder(name):
    return os.path.join(WORK, name)


def netplay_dir(name):
    found = glob.glob(os.path.join(folder(name), "appdata", "zakuro", "netplay", "*"))
    return found[0] if found else None


def state_file(name, state):
    found = glob.glob(os.path.join(netplay_dir(name) or "", f"{state}-*.state"))
    return found[0] if len(found) == 1 else None


def facts(name):
    """the key, each state's SHA-256 whole and by part, the kept save's"""
    out = {"states": {}}
    for state in STATES:
        file = state_file(name, state)
        if not file:
            return None
        out["key"] = os.path.basename(file)[len(state) + 1:-len(".state")]
        data, parts = parts_of(file)
        out["states"][state] = {"file": hashlib.sha256(data).hexdigest(), "size": len(data), "time": os.path.getmtime(file),
                                **{part: hashlib.sha256(bytes(body)).hexdigest() for part, body in zip(PARTS, parts)}}
    saves = glob.glob(os.path.join(netplay_dir(name), "save-*", "**", SAVE), recursive=True)
    out["save"] = [hashlib.sha256(open(save, "rb").read()).hexdigest() for save in saves]
    return out


def run_app(name, seconds=300):
    """the app on that data folder till `ready`, then quit. Returns (seconds to ready, the game's log)"""
    lt = link_test()
    exe, recomp = binaries()
    session = os.path.join(folder(name), "s")
    shutil.rmtree(session, ignore_errors=True)
    os.makedirs(session)
    appdata = os.path.join(folder(name), "appdata")
    env = {key: value for key, value in os.environ.items() if not key.startswith(("OPFG_", "OP_NET"))}
    env.update(APPDATA=appdata, LOCALAPPDATA=os.path.join(appdata, "local"), OPFG_NET="1", OPFG_GAME="op",
               OPFG_SESSION_DIR=session, OPFG_CMD=os.path.join(session, "cmd.txt"),
               OPFG_STATUS=os.path.join(session, "status.txt"), OPFG_LOG=os.path.join(session, "game.log"),
               OPFG_INSTANCE="1", OP_NET_LOG=os.path.join(session, "net-{match}.log"))
    began = time.monotonic()
    process = subprocess.Popen([exe, GAME, "--recompiled", recomp], env=env, cwd=session,
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    took = None
    try:
        while time.monotonic() - began < seconds:
            line = lt.status(session)
            if line == "ready":
                took = time.monotonic() - began
                break
            if process.poll() is not None or line.startswith(("error", "dead")):
                print(f"  {name}: the app ended or failed, status `{line}`")
                break
            time.sleep(0.1)
        if process.poll() is None:
            lt.write_cmd(session, "quit")
            try:
                process.wait(20)
            except subprocess.TimeoutExpired:
                pass
    finally:
        if process.poll() is None:
            subprocess.run(["taskkill", "/PID", str(process.pid), "/T", "/F"], capture_output=True, check=False)
    logs = glob.glob(os.path.join(session, "game.log")) + glob.glob(os.path.join(appdata, "zakuro", "zakuro.log"))
    text = ""
    for log in logs:
        with open(log, encoding="utf-8", errors="replace") as f:
            text += f.read()
    return took, text


def make(name, changes, mods, again=False, prepare=False):
    if not again:
        shutil.rmtree(folder(name), ignore_errors=True)
        data = os.path.join(folder(name), "appdata", "zakuro")
        os.makedirs(data)
        with open(os.path.join(data, "settings.toml"), "w", encoding="utf-8", newline="\n") as f:
            f.write(settings_of(changes))
        if mods != "none":
            shutil.copytree(os.path.join(PLAY, "mods"), os.path.join(data, "mods"))
        if mods == "extra":
            title = glob.glob(os.path.join(data, "mods", "*", "romfs"))[0]
            with open(os.path.join(title, "kept_test_never_opened.bin"), "wb") as f:
                f.write(b"a file no game opens\n")
    if again and changes:
        # the settings change under states that are kept
        with open(os.path.join(folder(name), "appdata", "zakuro", "settings.toml"), "w", encoding="utf-8", newline="\n") as f:
            f.write(settings_of(changes))
    if prepare:
        print(f"  {name}: a data folder with no states yet")
        return {}
    before = facts(name) if again else None
    took, log = run_app(name)
    result = facts(name)
    made = "making the states of this build" in log or "making the netplay save" in log
    said = re.findall(r"settings: .*", log)
    if took is None or not result:
        print(f"  {name}: FAILED, no states ({'ready' if took else 'never ready'})")
        return None
    result.update(name=name, changes=changes, mods=mods, seconds=round(took, 1), made=made, build=build_id(),
                  settings=said[-1] if said else "")
    if again:
        same = all(before["states"][s]["file"] == result["states"][s]["file"] and before["states"][s]["time"] == result["states"][s]["time"]
                   for s in STATES)
        result["again"] = {"made": made, "same_files": same, "seconds": round(took, 1)}
        print(f"  {name} started again: ready after {took:.1f} s, states {'MADE AGAIN' if made else 'taken as kept'}, "
              f"files {'untouched' if same else 'CHANGED'}")
        with open(os.path.join(folder(name), "result.json"), encoding="utf-8") as f:
            first = json.load(f)
        first["again"] = result["again"]
        if changes:
            first["again"]["changes"] = changes
        result = first
    else:
        print(f"  {name}: ready after {took:.1f} s, key {result['key']}, start state {result['states']['start']['file'][:16]}")
    with open(os.path.join(folder(name), "result.json"), "w", encoding="utf-8") as f:
        json.dump(result, f, indent=1)
    return result


def results():
    out = []
    for file in sorted(glob.glob(os.path.join(WORK, "*", "result.json")), key=os.path.getmtime):
        with open(file, encoding="utf-8") as f:
            out.append(json.load(f))
    return out


def table():
    all_ = results()
    base = next((r for r in all_ if r["name"] == "base"), None)
    if not base:
        print("no `base` made yet")
        return False
    print(f"library build {base['build']}; the netplay save: {sorted({s for r in all_ for s in r['save']})}")
    print(f"{'name':10} {'key':16} {'s':>5}  parts that differ from `base`, by state (- none)   changed")
    for r in all_:
        cells = []
        for state in STATES:
            differ = [part for part in PARTS if r["states"][state][part] != base["states"][state][part]]
            cells.append(f"{state}: {'+'.join(differ) if differ else '-'}")
        what = ", ".join(f"{k}={v}" for k, v in r["changes"].items()) or ""
        if r["mods"] != "play":
            what = (what + " " if what else "") + f"mods: {r['mods']}"
        again = r.get("again")
        if again:
            what += f" | again: {'made again' if again['made'] else 'kept'}, {again['seconds']} s"
        print(f"{r['name']:10} {r['key']} {r['seconds']:5}  {'; '.join(cells)}   {what}")
    return True


def diff(a, b, state):
    """where two states differ, part by part"""
    one, two = parts_of(state_file(a, state))[1], parts_of(state_file(b, state))[1]
    for part, x, y in zip(PARTS, one, two):
        if x == y:
            print(f"{part}: equal ({len(x):,} bytes packed)")
            continue
        x, y = unpack(bytes(x)), unpack(bytes(y))
        if len(x) != len(y):
            print(f"{part}: {len(x):,} against {len(y):,} bytes")
            continue
        import numpy
        places = numpy.nonzero(numpy.frombuffer(x, numpy.uint8) != numpy.frombuffer(y, numpy.uint8))[0]
        runs, start, last = [], None, None
        for place in places.tolist():
            if start is None or place > last + 64:
                if start is not None:
                    runs.append((start, last))
                start = place
            last = place
        if start is not None:
            runs.append((start, last))
        print(f"{part}: {len(places):,} of {len(x):,} bytes differ, in {len(runs)} stretches")
        for first, end in runs[:24]:
            print(f"    0x{first:08X}..0x{end:08X}  {x[first:first + 16].hex()} | {y[first:first + 16].hex()}")
        if len(runs) > 24:
            print(f"    ... {len(runs) - 24} more")


def pair(a):
    """a session of two apps, game 1 on A's data folder and game 2 on B's"""
    lt = link_test()
    exe, recomp = binaries()
    args = argparse.Namespace(zakuro=None, exe=exe, build=None, recomp=recomp, watch=False, cmd=False, silent=True, shots=False,
                              lag=a.lag, port=a.port, time=a.time, picks=[5, 9], stages=[2, 1], stage_key="DOWN", keep=False)
    t = lt.Test(args)
    t.work = os.path.join(WORK, "pair")
    shutil.rmtree(t.work, ignore_errors=True)
    os.makedirs(t.work)
    extra = []
    for name in (a.a, a.b):
        appdata = os.path.join(folder(name), "appdata")
        extra.append({"APPDATA": appdata, "LOCALAPPDATA": os.path.join(appdata, "local"), "OPFG_INSTANCE": "1",
                      "OPFG_TEST_KEYS": "1", "OPFG_TEST_LAG": a.lag, "OPFG_TEST_HASH": str(a.hash)})
    before = [facts(a.a), facts(a.b)]
    ok = False
    try:
        s1, _ = t.start_game(1, {**extra[0], "OPFG_TEST_LOCAL": "mash:11"})
        s2, _ = t.start_game(2, {**extra[1], "OPFG_TEST_LOCAL": "mash:22"})
        both = (s1, s2)
        if t.wait(both, "ready$", 300, "boot"):
            p1, p2 = a.teams.split(";")
            for session, line in zip(both, t.starts("k1", f"time={a.time} stage={a.stage} p1={p1} p2={p2}")):
                lt.write_cmd(session, line)
            if a.expect == "refused":
                t.wait(both, "error ", 60, "the refusal", bad=("never",))
                time.sleep(2)
                lines = [lt.status(session) for session in both]
                print("  after the start:", lines)
                ok = True
            elif t.wait(both, "in_match match=k1$", 120, "the match on"):
                lines = t.wait(both, "result winner=", a.time * 2 + 150, "the result")
                if lines:
                    t.same_winner(lines, "the match")
                    time.sleep(1)
                    ok = True
                for number in range(2, a.matches + 1):
                    # another match of the series: the session goes on
                    ok = False
                    for session in both:
                        lt.write_cmd(session, f"rematch seed={654320 + number} match=k{number}")
                    if not (t.wait(both, f"starting match=k{number}$", 20, "rematch taken")
                            and t.wait(both, f"in_match match=k{number}$", 90, f"match {number} on")):
                        break
                    lines = t.wait(both, "result winner=", a.time * 2 + 150, f"the result of match {number}")
                    if not lines:
                        break
                    t.same_winner(lines, f"match {number}")
                    time.sleep(1)
                    ok = True
    finally:
        t.stop()
    after = [facts(a.a), facts(a.b)]
    for name, x, y in zip((a.a, a.b), before, after):
        if not x:
            print(f"  {name}: had no states, this start made them" + (f" (start state {y['states']['start']['file'][:16]})" if y else ": NONE"))
            ok = ok and bool(y)
            continue
        same = all(x["states"][s]["file"] == y["states"][s]["file"] and x["states"][s]["time"] == y["states"][s]["time"] for s in STATES)
        print(f"  {name}: its kept states were {'not touched' if same else 'WRITTEN AGAIN'} by this start")
        ok = ok and same
    logs = [os.path.join(t.work, f"s{n}", "net-k1.log") for n in (1, 2)]
    tokens, ends, words, hashes = [], [], [], []
    for log in logs:
        text = open(log, encoding="utf-8", errors="replace").read() if os.path.isfile(log) else ""
        tokens.append(re.findall(r"build (\S+), start state ([0-9a-f]+)", text))
        ends.append(re.findall(r"# the session ends.*", text))
        # a session's log holds every match of it: `m <number> <seeds>` begins one
        mine_w, mine_h, number = {}, {}, 0
        for line in text.splitlines():
            parts = line.split()
            if parts[:1] == ["m"]:
                number = int(parts[1])
            elif parts[:1] == ["w"]:
                mine_w[(number, parts[1])] = parts[2:]
            elif parts[:1] == ["h"]:
                mine_h[(number, parts[1])] = parts[2]
        words.append(mine_w)
        hashes.append(mine_h)
        print(f"  side {len(words)}: {number} match(es) in its log; " + "; ".join(re.findall(r"(?m)^f 1 .*$", text)[:1] or ["no record line (the app's core is from before it)"]))
        for line in re.findall(r"(?m)^# DESYNC.*$", text):
            print("    " + line[:400])
    print(f"  the greeting, side 1: {tokens[0]}, side 2: {tokens[1]}")
    for n, session in enumerate((os.path.join(t.work, "s1"), os.path.join(t.work, "s2"))):
        log = os.path.join(session, "game.log")
        text = open(log, encoding="utf-8", errors="replace").read() if os.path.isfile(log) else ""
        for line in re.findall(r".*(?:another state|another build|Refused|refused).*", text)[:3]:
            print(f"  game {n + 1}: {line.strip()[:200]}")
    print(f"  ends: {ends}")
    common = set(words[0]) & set(words[1])
    hcommon = set(hashes[0]) & set(hashes[1])
    wdiff = sum(words[0][f] != words[1][f] for f in common)
    hdiff = sum(hashes[0][f] != hashes[1][f] for f in hcommon)
    print(f"  confirmed frames in both logs: {len(common)}, {wdiff} differ; state hashes in both: {len(hcommon)}, {hdiff} differ")
    if a.expect == "play":
        ok = ok and len(common) > 1000 * a.matches and len(hcommon) > 30 * a.matches and wdiff == 0 and hdiff == 0 and tokens[0] == tokens[1] and not t.failed
    else:
        ok = ok and len(common) == 0 and tokens[0] != tokens[1]
    for failed in t.failed:
        print("  FAILED:", failed)
    print("PASSED" if ok else "FAILED")
    shutil.rmtree(t.work, ignore_errors=True)
    return ok


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="what", required=True)
    m = sub.add_parser("make")
    m.add_argument("name")
    m.add_argument("--set", action="append", default=[])
    m.add_argument("--mods", default="play", choices=("play", "none", "extra"))
    m.add_argument("--again", action="store_true")
    m.add_argument("--prepare", action="store_true", help="the data folder only: the app makes the states when a pair starts on it")
    a_ =sub.add_parser("all")
    a_.add_argument("--only", default="")
    sub.add_parser("table")
    d = sub.add_parser("diff")
    d.add_argument("a")
    d.add_argument("b")
    d.add_argument("--state", default="start")
    q = sub.add_parser("pair")
    q.add_argument("a")
    q.add_argument("b")
    q.add_argument("--lag", default="30:10:20")
    q.add_argument("--port", type=int, default=7491)
    q.add_argument("--time", type=int, default=20)
    q.add_argument("--expect", default="play", choices=("play", "refused"))
    q.add_argument("--teams", default="500+501/523+524;503/530+531+532+533")
    q.add_argument("--stage", type=int, default=2)
    q.add_argument("--matches", type=int, default=1, help="a series: that many matches in the one session")
    q.add_argument("--hash", type=int, default=30, help="a state hash every that many frames (the app's own: 30)")
    sub.add_parser("clean")
    a = p.parse_args()
    if a.what == "make":
        ok = make(a.name, dict(change.split("=", 1) for change in a.set), a.mods, a.again, a.prepare) is not None
    elif a.what == "all":
        only = set(filter(None, a.only.split(",")))
        ok = True
        for name, changes, mods in VARIANTS:
            if not only or name in only:
                ok = make(name, changes, mods) is not None and ok
        ok = table() and ok
    elif a.what == "table":
        ok = table()
    elif a.what == "diff":
        diff(a.a, a.b, a.state)
        ok = True
    elif a.what == "pair":
        ok = pair(a)
    else:
        shutil.rmtree(WORK, ignore_errors=True)
        ok = not os.path.exists(WORK)
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()

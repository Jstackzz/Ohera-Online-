r"""Determinism over a whole match: play it once, replay it from boot, replay it from a state taken at fight start,
and compare the per-frame hashes of the three runs.

    python -I netplay\tools\match.py <match> [--frames N] [--keep] [--extra-env K=V ...]

A match is a menu script (from a new save folder to the fight), a seed for the harness's made up player
(`ZAKURO_PLAY`), and optionally memory pokes. Runs, all under `work\opfg-rollback\` of the main checkout:

    <match>a   from boot: menu script + player; inputs recorded to <match>.inputs, hashes to <match>a.hash
    <match>s   from boot, replaying <match>.inputs up to the frame the fight starts; state -> <match>.state,
               its save folder -> <match>.data0 (the save file is an input of the game: a resumed run needs it)
    <match>b   from boot, replaying <match>.inputs; hashes to <match>b.hash
    <match>c   from <match>.state with a copy of <match>.data0; hashes to <match>c.hash

Exit code 0 only if b and c agree with a on every frame and every column.
"""
import argparse
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
MAIN = os.environ.get("OPFG_MAIN") or r"<your checkout>/"
WORK = os.path.join(MAIN, "work", "opfg-rollback")

# from a new save folder to the character select of VS CPU, Luffy picked (frames as in docs\BUILD.md)
TO_SELECT = "400:A,520:A,640:UP,700:A,1560:START,1800:START,2040:DOWN,2060:DOWN,2100:A,2280:A,2460:A"

# what is hashed each frame besides all writable memory (addresses: op-jp update, docs\engine\MAP.md)
REGIONS = ("objmgr=0x52419C>0:0x581C4;chars=0x52419C>0x56D8C>0:0x986D0;objs=0x52419C>0x56D88>0:0x66C10;"
           "rng=0x520CE0>0:0x1398;data=0x519000:0x36000;bss=0x54F000:0x1BC000")
WATCH = "mode=0x6823C4;round=0x52419C>0x56D98;phase=0x52419C>0x56DB4;timer=0x52419C>0x57E44"

MATCHES = {
    # Luffy against the CPU's Zoro, first stage
    "m1": dict(script=TO_SELECT + ",2520:START,2640:A,2880:DOWN,2920:A,2980:START,3070:A,3420:A,3540:A",
               seed=1, play_from=4240, frames=9000),
    # Luffy, Zoro, Bartolomeo against the CPU's Zoro and Law, second stage; the player switches fighters by touch
    "m2": dict(script=TO_SELECT + ",2500:DOWN,2560:A,2620:DOWN,2680:A,2760:A,2940:A,3000:DOWN,3060:A,3120:DOWN,3180:DOWN,"
                                  "3240:A,3320:START,3400:A,3640:DOWN,3700:A,3820:A,3900:A",
               seed=7, play_from=4000, frames=16000),
    # Luffy and Law with two assists against the CPU's Zoro and Bartolomeo with one assist. A new save has no assist
    # unlocked and only four fighters, so the teams are written into the fight setup (g_battle_setup, MAP.md section 6)
    # while the stage select is up: fighter ids 500 Luffy, 501 Zoro, 510 Bartolomeo, 515 Law; assist ids from 523.
    "m3": dict(script=TO_SELECT + ",2520:START,2640:A,2880:DOWN,2920:A,2980:START,3070:A,3420:DOWN,3450:DOWN,3480:A,3600:A",
               seed=3, play_from=4240, frames=16000,
               env=["ZAKURO_POKE=3350:0x6825F8:515;3350:0x68262C:2:2;3350:0x68260C:523;3350:0x682610:524;3350:0x68262E:2:2;"
                    "3350:0x68276C:510;3350:0x6827A0:2:2;3350:0x682780:525;3350:0x6827A2:1:2"]),
}


def rb(name, frames, *args):
    cmd = [sys.executable, "-I", os.path.join(HERE, "rb.py"), name, "--hw", "--frames", str(frames), *args]
    return subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)


def finish(proc, label):
    out = proc.communicate()[0]
    line = next((l for l in out.splitlines() if l.startswith("outcome")), out.strip().splitlines()[-1] if out.strip() else "?")
    print(f"  {label}: {line.strip()}")
    if proc.returncode != 0 or "panicked" in out:
        print(out)
        sys.exit(f"run {label} failed")


def hash_env(path, extra):
    env = ["--env", f"ZAKURO_HASH={path}", "--env", "ZAKURO_HASH_FROM=3000", "--env", f"ZAKURO_HASH_REGIONS={REGIONS}",
           "--env", f"ZAKURO_WATCH={WATCH}"]
    for kv in extra:
        env += ["--env", kv]
    return env


def load_hash(path):
    with open(path) as f:
        head = f.readline().split()
        return head, [line.split() for line in f]


def main():
    p = argparse.ArgumentParser()
    p.add_argument("match")
    p.add_argument("--frames", type=int)
    p.add_argument("--keep", action="store_true", help="keep the run folders (out.txt, save folders)")
    p.add_argument("--extra-env", action="append", default=[])
    a = p.parse_args()
    m = MATCHES[a.match]
    frames = a.frames or m["frames"]
    extra = list(m.get("env", [])) + a.extra_env
    n = a.match
    f = lambda name: os.path.join(WORK, name)

    print(f"{n}: run a (from boot, script + player seed {m['seed']} from frame {m['play_from']}, {frames} frames)")
    finish(rb(n + "a", frames, "--fresh", "--input", m["script"], "--env", f"ZAKURO_PLAY={m['seed']}:{m['play_from']}",
              "--env", f"ZAKURO_RECORD={f(n + '.inputs')}", *hash_env(f(n + "a.hash"), extra)), "a")

    head, rows = load_hash(f(n + "a.hash"))
    phase, mode = head.index("phase"), head.index("mode")
    fight = [int(r[0]) for r in rows if r[phase] == "00000003"]
    if not fight:
        sys.exit("the fight never started (phase 3 not seen): look at the menu script")
    start = fight[0]
    battle = [int(r[0]) for r in rows if r[phase] != "00000000"]
    print(f"  fight: phase 3 on frames {fight[0]}..{fight[-1]} ({len(fight)} frames), battle scene alive {battle[0]}..{battle[-1]}, "
          f"modes seen {sorted({r[mode] for r in rows})}")

    print(f"{n}: run s (state at frame {start - 1}), then b (replay from boot) and c (replay from the state)")
    finish(rb(n + "s", start, "--fresh", "--save", f"{start - 1}:{f(n + '.state')}", "--env", f"ZAKURO_REPLAY={f(n + '.inputs')}",
              *sum((["--env", kv] for kv in extra), [])), "s")
    if os.path.isdir(f(n + ".data0")):
        shutil.rmtree(f(n + ".data0"))
    shutil.copytree(os.path.join(f(n + "s"), "data"), f(n + ".data0"))
    if os.path.isdir(f(n + "c")):
        shutil.rmtree(f(n + "c"))
    shutil.copytree(f(n + ".data0"), os.path.join(f(n + "c"), "data"))
    b = rb(n + "b", frames, "--fresh", "--env", f"ZAKURO_REPLAY={f(n + '.inputs')}", *hash_env(f(n + "b.hash"), extra))
    c = rb(n + "c", frames, "--load", f(n + ".state"), "--env", f"ZAKURO_REPLAY={f(n + '.inputs')}", *hash_env(f(n + "c.hash"), extra))
    finish(b, "b")
    finish(c, "c")

    code = subprocess.run([sys.executable, "-I", os.path.join(HERE, "hashcmp.py"), f(n + "a.hash"), f(n + "b.hash"), f(n + "c.hash")]).returncode
    if not a.keep:
        for run in "abcs":
            shutil.rmtree(f(n + run), ignore_errors=True)
    print(f"{n}: {'SAME on every frame' if code == 0 else 'DIFFERENT'}")
    return code


if __name__ == "__main__":
    sys.exit(main())

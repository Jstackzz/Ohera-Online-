r"""Run the rollback session's Zakuro harness without a window.

    python -I netplay\tools\rb.py <run name> --frames N [options]

It runs `boot.exe` of the rollback Zakuro tree (`external\zakuro-rollback` of the main checkout, or
`--zakuro DIR` / `OPFG_ZAKURO`) on the prepared images in `build\op-jp\` of the main checkout and writes
everything into `work\opfg-rollback\<run name>\` there (`out.txt` and whatever the switches ask for).
Everything it writes is game output: it stays in `work\`.

Options:
    --input SCRIPT      `300:A,420:DOWN+A` each entry is held for 6 frames; `300-420:RIGHT` holds for the range
    --data DIR          save folder (default: a folder of this run's own, so every run is a first boot)
    --load FILE         start from a saved state
    --save FRAME:FILE   save a state at that frame
    --hw                draw on the GPU (Vulkan) instead of in software
    --env K=V           any ZAKURO_* / OPFG_* switch of the harness (see docs\ROLLBACK.md)
    --main DIR          the main checkout (default <your checkout>/, or OPFG_MAIN)
    --exe NAME          another example of the tree instead of `boot`
    --recomp DIR        the folder of the recompiled library (default: work/opfg-rollback/recomp of the main
                        checkout when there is one: the library with this session's overrides; else
                        build/op-jp/recomp; or OPFG_RECOMP)
"""
import argparse
import glob
import os
import shutil
import subprocess
import sys

CLOCK = "3900000000000"  # the same fixed start clock as tools\build\drive.py


def expand_input(specs):
    out = []
    for spec in specs:
        for entry in filter(None, (e.strip() for e in spec.split(","))):
            frames, buttons = entry.split(":", 1)
            if "-" in frames:
                first, last = map(int, frames.split("-"))
                out += [f"{f}:{buttons}" for f in range(first, last + 1, 6)]
            else:
                out.append(f"{int(frames)}:{buttons}")
    return ",".join(out)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("name")
    p.add_argument("--frames", type=int, required=True)
    p.add_argument("--zakuro")
    p.add_argument("--main")
    p.add_argument("--input", action="append", default=[])
    p.add_argument("--data")
    p.add_argument("--load")
    p.add_argument("--save")
    p.add_argument("--hw", action="store_true")
    p.add_argument("--env", action="append", default=[])
    p.add_argument("--exe", default="boot")
    p.add_argument("--recomp")
    p.add_argument("--fresh", action="store_true", help="delete the run folder first")
    p.add_argument("--game", default="op-jp", choices=("op-jp", "dbz-jp"),
                   help="the program: dbz-jp takes its library from work/opfg-rollback/dbz/recomp-net (overrides\\dbz-jp of this branch; its network overrides act only in a session)")
    a = p.parse_args()

    root = os.path.abspath(a.main or os.environ.get("OPFG_MAIN") or r"<your checkout>/")
    game = os.path.join(root, "build", a.game)
    base = os.path.join(game, "game", f"{a.game}-base.cxi")
    zakuro = os.path.abspath(a.zakuro or os.environ.get("OPFG_ZAKURO") or os.path.join(root, "external", "zakuro-rollback"))
    exe = os.path.join(zakuro, "target", "release", "examples", a.exe + ".exe")
    for need in (base, exe):
        if not os.path.exists(need):
            sys.exit(f"missing {need}")
    run = os.path.join(root, "work", "opfg-rollback", a.name)
    if a.fresh and os.path.isdir(run):
        shutil.rmtree(run)
    tmp = os.path.join(run, "tmp")
    os.makedirs(tmp, exist_ok=True)

    env = dict(os.environ)
    env.update(TMP=tmp, TEMP=tmp, ZAKURO_CLOCK=CLOCK)
    env["ZAKURO_DATA"] = os.path.abspath(a.data) if a.data else os.path.join(run, "data")
    env["ZAKURO_UPDATE"] = os.path.join(game, "game", f"{a.game}-update.cia")
    own = os.path.join(root, "work", "opfg-rollback", "recomp" if a.game == "op-jp" else "dbz/recomp-net")
    recomp = a.recomp or os.environ.get("OPFG_RECOMP") or (own if glob.glob(os.path.join(own, "*.dll")) or a.game != "op-jp" else os.path.join(game, "recomp"))
    libs = glob.glob(os.path.join(recomp, "*.dll"))
    if not libs:
        sys.exit(f"no recompiled library in {recomp}")
    env["ZAKURO_RECOMPILED"] = libs[0]
    if a.hw:
        env["ZAKURO_RASTERIZER"] = "hardware"
    script = expand_input(a.input)
    if script:
        env["ZAKURO_INPUT"] = script
    if a.load:
        env["ZAKURO_LOAD"] = os.path.abspath(a.load)
    if a.save:
        frame, _, file = a.save.partition(":")
        env["ZAKURO_SAVE_AT"] = f"{frame}:{os.path.abspath(file)}"
    for kv in a.env:
        k, _, v = kv.partition("=")
        env[k] = v

    with open(os.path.join(run, "out.txt"), "wb") as out:
        code = subprocess.run([exe, base, str(a.frames)], env=env, cwd=run, stdout=out, stderr=subprocess.STDOUT).returncode
    with open(os.path.join(run, "out.txt"), encoding="utf-8", errors="replace") as f:
        for line in f:
            if any(k in line for k in ("outcome", "frame times", "ROLLBACK", "SYNC", "HASH", "saved the state", "loaded the state",
                                       "panicked", "ERROR", "fatal", "link:", "# tick", "session:", "pick:")):
                print(line.rstrip()[:1500])
    print(f"exit {code}; {run}")
    return code


if __name__ == "__main__":
    sys.exit(main())

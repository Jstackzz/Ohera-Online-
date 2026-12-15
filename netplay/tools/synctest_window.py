r"""The sync test in the app's window, at full speed: start Zakuro's app (the rollback tree's) from a match's
fight-start state with `OPFG_SYNCTEST=N`, hold keys in its window so the fight is played, take pictures, close it,
and print what the sync test wrote.

    python -I netplay\tools\synctest_window.py <match> [--back N] [--seconds S] [--scale K] [--sound]

Needs `<match>.state` and `<match>.data0` from `match.py`, the app built in the rollback tree
(`cargo build --release --locked -p zakuro` in `external\zakuro-rollback`), and the runtime session's
`tools\build\window_test.ps1` in the main checkout, which posts the keys to the window and takes the pictures.
Everything is written to `work\opfg-rollback\<match>win\` (settings, log, save folder, pictures, `sync.log`).

The window is 400x480 times `--scale`, muted unless `--sound`, and open for `--seconds` (default 60).
"""
import argparse
import os
import random
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import match as M  # noqa: E402


def main():
    p = argparse.ArgumentParser()
    p.add_argument("match")
    p.add_argument("--back", type=int, default=8)
    p.add_argument("--seconds", type=int, default=60)
    p.add_argument("--scale", type=int, default=1)
    p.add_argument("--sound", action="store_true")
    a = p.parse_args()
    f = lambda name: os.path.join(M.WORK, name)
    run = f(a.match + "win")
    zakuro = os.environ.get("OPFG_ZAKURO") or os.path.join(M.MAIN, "external", "zakuro-rollback")
    exe = os.path.join(zakuro, "target", "release", "zakuro.exe")
    game = os.path.join(M.MAIN, "build", "op-jp")
    for need in (exe, f(a.match + ".state"), os.path.join(M.MAIN, "tools", "build", "window_test.ps1")):
        if not os.path.exists(need):
            sys.exit(f"missing {need}")
    shutil.rmtree(run, ignore_errors=True)
    shutil.copytree(f(a.match + ".data0"), os.path.join(run, "data"))
    os.makedirs(os.path.join(run, "appdata", "local"))
    log = os.path.join(run, "sync.log")
    cmd = os.path.join(run, "play.cmd")
    with open(cmd, "w", newline="\r\n") as out:
        out.write("@echo off\nsetlocal\n")
        out.write(f'set "APPDATA={os.path.join(run, "appdata")}"\n')
        out.write(f'set "LOCALAPPDATA={os.path.join(run, "appdata", "local")}"\n')
        out.write(f'set "OPFG_SYNCTEST={a.back}"\n')
        out.write(f'set "OPFG_ROLLBACK_LOG={log}"\n')
        out.write(f'start "" "{exe}" "{os.path.join(game, "game", "op-jp-base.cxi")}" --recompiled "{os.path.join(game, "recomp")}" '
                  f'--data "{os.path.join(run, "data")}" --rasterizer hardware --scale {a.scale} %OPFG_PLAY_ARGS%\n')
    # a fight played by keys held in the window: directions and the four attack buttons, the same ones for a match
    rng = random.Random(a.match)
    steps = ["wait:4", "shot:start"]
    left = a.seconds - 4
    shots = {left * 2 // 3: "middle", 3: "end"}
    while left > 0:
        key = rng.choice(["ArrowRight", "ArrowRight", "ArrowLeft", "KeyX", "KeyZ", "KeyS", "KeyA", "KeyA", "ArrowDown"])
        steps += [f"hold:{key}:{rng.choice([120, 200, 400])}", "wait:0.4"]
        left -= 1
        if left in shots:
            steps.append("shot:" + shots[left])
    args = f"--state-load {f(a.match + '.state').replace(os.sep, '/')}" + ("" if a.sound else " --mute")
    out = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
                          os.path.join(M.MAIN, "tools", "build", "window_test.ps1"), "-Out", os.path.join(run, "shots"),
                          "-Cmd", cmd, "-ZakuroArgs", args, "-Steps", ";".join(steps)],
                         stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True).stdout
    print(out.strip()[-600:])
    if not os.path.exists(log):
        sys.exit("the sync test wrote no log: is the app built from the rollback tree?")
    lines = open(log, encoding="utf-8", errors="replace").read().splitlines()
    wrong = [l for l in lines if "SYNC frame" in l]
    for l in wrong[:12]:
        print(l[:260])
    # the app is closed from outside, so the last report is the one written every 600 checked frames
    last = max((i for i, l in enumerate(lines) if l.startswith("ROLLBACK checkpoints")), default=None)
    if last is None:
        sys.exit("no report in the log yet (fewer than 600 frames checked)")
    print("\n".join(l for l in lines[last:] if "SYNC frame" not in l))
    print(f"{len(wrong)} lines of differences in {log}; pictures in {os.path.join(run, 'shots')}")
    return 1 if wrong else 0


if __name__ == "__main__":
    sys.exit(main())

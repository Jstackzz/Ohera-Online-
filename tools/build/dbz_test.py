#!/usr/bin/env python3
"""A real Dragon Ball game played by a script of presses, checked by what the app writes in its log.

    python -I tools\\build\\dbz_test.py [--keep] [--keys SCRIPT --frames N]

It makes a play build of Dragon Ball in work\\opfg-runtime\\dbz-test (tools\\build\\make_play.py --game dbz-jp
--dist there: the settings, a new player's save made by a headless first boot, the English files when
build\\dbz-jp\\english is there), starts the app on it as dist\\Play Dragon Ball.cmd does, with the presses in
OPFG_TEST_INPUT (by the game's frame), and reads the log: the title with our note, the main menu, the versus menu,
the character select and the stage select as lists of ours beside the top screen (their rows and cursors),
the character select with the game's box drawn by the app, the stage select, a fight with its pause menu as a list of ours and the box of
its first row (the CPU wins the fight: nothing else is pressed), the character select again, and B back to the main menu. Every one of these has to be there in
that order, and the log may never say that both screens are shown.

The window opens (a game needs one) and nothing looks at it: with no monitor on, a picture of it is white
(docs\\RUNTIME.md round 18 item 7). What a screen looks like is seen in the harness instead:
    python -I tools\\build\\drive.py <run> --game dbz-jp --hw ... --env "ZAKURO_BOTTOM_ON_TOP=0x512E64,0x7C,0x80"
"""
import argparse
import os
import shutil
import subprocess
import sys
import time

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
WORK = os.path.join(ROOT, "work", "opfg-runtime", "dbz-test")

# by the game's frame, on the save make_play.py prepares: Start leaves the opening, Start, A, A go through the
# title (new game, the first save); Down four times and A: Free Battle; A: against the CPU; A picks the first
# fighter, Start asks "go with these?", A says OK, the same for the CPU's team; A takes the first stage; the fight
# is paused w/ Start, Down goes to its first row (back to the character select), A asks, A answers Cancel (where
# the cursor is), Start goes on; the fight is lost w/o a press; then the game is on the character select again,
# and B leads back to the main menu
KEYS = ("2300:START,3500:START,3800:A,4100:A,4420:DOWN,4450:DOWN,4480:DOWN,4510:DOWN,4570:A,4870:A,"
        "5220:A,5370:START,5620:A,5820:A,5970:START,6220:A,6520:A,6820:A,8000:START,8200:DOWN,8300:A,8600:A,8900:START,21000:B")
# (a fight nobody plays ends by the clock at the latest: 215 seconds, seen 108 in the harness and 193 in the app)
FRAMES = 21800
SAYS = [
    "a note of ours",
    "the menu's scene is of class 0x004F4B80",
    "the top screen w/ our list beside it",
    "our list: MAIN MENU, 8 rows, the cursor on row 0 (Z STORY)",
    "our list: MAIN MENU, 8 rows, the cursor on row 4 (FREE BATTLE)",
    "our list: FREE BATTLE, 2 rows, the cursor on row 0 (FREE BATTLE)",
    "our list: TEAM 1    FIGHTERS, 25 rows, the cursor on row 0 (Chara_NameGKN)",
    "the game's box on the top screen: CharSelect_Confirm w/ OK of OK and Cancel",
    "the game's box is gone",
    "our list: TEAM 2    FIGHTERS, 25 rows, the cursor on row 0 (Chara_NameGKN)",
    "the game's box on the top screen: CharSelect_Confirm w/ OK of OK and Cancel",
    "our list: STAGE, 16 rows, the cursor on row 0 (Stage_Name01)",
    "the game shows Fight",
    "the top screen alone",
    "the pause menu of mode 0x3, 4 rows, the cursor on row 3",
    "the game shows Fight { paused: true }",
    "the top screen w/ our list beside it",
    "the pause menu of mode 0x3, 4 rows, the cursor on row 0",
    "the game's box on the top screen: BTPM_EndBattleYesNoEx w/ Cancel",
    "the game's box is gone",
    "the game shows Fight { paused: false }",
    "the top screen alone",
    "our list: TEAM 1    FIGHTERS, ",
    "our list: MAIN MENU, 8 rows, the cursor on row 4 (FREE BATTLE)",
]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--keys", default=KEYS)
    ap.add_argument("--frames", type=int, default=FRAMES)
    ap.add_argument("--keep", action="store_true", help="leave work\\opfg-runtime\\dbz-test (the log, the save)")
    ap.add_argument("--shot-at", default="", help="frames of the game, with commas: the app's own picture of its window at each (they need no monitor)")
    ap.add_argument("--shot-dir", default=os.path.join(ROOT, "work", "opfg-runtime", "seen"), help="where those pictures go, as dbz-<frame>.png")
    ap.add_argument("--log", action="store_true", help="start nothing: read the log an earlier run with --keep left")
    a = ap.parse_args()
    if a.log:
        with open(os.path.join(WORK, "dist", "dbz-jp", "appdata", "zakuro", "zakuro.log"), encoding="utf-8", errors="replace") as f:
            return judge(a, f.read(), [])

    busy = subprocess.run(["tasklist", "/FI", "IMAGENAME eq zakuro.exe", "/NH"], capture_output=True, text=True).stdout
    if "zakuro.exe" in busy:
        sys.exit("a zakuro.exe is running: not started (its window would take this test's presses, or this one its)")
    shutil.rmtree(WORK, ignore_errors=True)
    dist = os.path.join(WORK, "dist")
    make = [sys.executable, "-I", os.path.join(ROOT, "tools", "build", "make_play.py"), "--game", "dbz-jp", "--dist", dist]
    english = os.path.join(ROOT, "build", "dbz-jp", "english")
    if os.path.isdir(english):
        make += ["--english", english]
    made = subprocess.run(make, capture_output=True, text=True)
    if made.returncode != 0:
        sys.exit(f"make_play.py failed:\n{made.stdout[-800:]}{made.stderr[-800:]}")
    print("the play build:", " | ".join(line for line in made.stdout.splitlines() if line.startswith(("wrote", "copied"))))

    appdata = os.path.join(dist, "dbz-jp", "appdata")
    build = os.path.join(ROOT, "build", "dbz-jp")
    exe = os.path.join(ROOT, "external", "zakuro", "target", "release", "zakuro.exe")
    env = {name: value for name, value in os.environ.items() if not name.startswith(("OPFG_", "OP_NET"))}
    env.update(APPDATA=appdata, LOCALAPPDATA=os.path.join(appdata, "local"), OPFG_TEST_INPUT=a.keys)
    shots = os.path.join(WORK, "shots")
    if a.shot_at:
        # the frame the app composed for its window, read back before it is presented (shots.rs in the app)
        shutil.rmtree(shots, ignore_errors=True)
        env.update(OPFG_SHOT_DIR=shots, OPFG_SHOT_AT=a.shot_at)
    log = os.path.join(appdata, "zakuro", "zakuro.log")
    process = subprocess.Popen([exe, os.path.join(build, "game", "dbz-jp-base.cxi"), "--recompiled", os.path.join(build, "recomp")],
                               env=env, cwd=WORK, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    def text():
        try:
            with open(log, encoding="utf-8", errors="replace") as f:
                return f.read()
        except OSError:
            return ""

    failed = []
    try:
        end = time.monotonic() + a.frames / 60 + 60
        while time.monotonic() < end and process.poll() is None and (a.keys != KEYS or missing(text())):
            time.sleep(1)
        time.sleep(2)
        said = text()
        if process.poll() is not None:
            failed.append(f"the game ended with {process.poll()}")
    finally:
        process.kill()
        process.wait()
    for made in sorted(os.listdir(shots)) if a.shot_at and os.path.isdir(shots) else []:
        if made.endswith(".png"):
            from PIL import Image
            with Image.open(os.path.join(shots, made)) as picture:
                (low, high), size = picture.convert("L").getextrema(), picture.size
            if high - low < 24 or size[0] < 400 or size[1] < 240:
                print(f"NO PICTURE at frame {made[:-4]}: {size[0]} x {size[1]}, its darkest and lightest {low} and {high}")
                continue
            os.makedirs(a.shot_dir, exist_ok=True)
            shutil.copyfile(os.path.join(shots, made), os.path.join(a.shot_dir, "dbz-" + made))
            print(f"picture {os.path.join(a.shot_dir, 'dbz-' + made)} ({size[0]} x {size[1]})")
    judge(a, said, failed)


def missing(said):
    """the first of SAYS that the log lacks after what came before it"""
    where = 0
    for needed in SAYS:
        found = said.find(needed, where)
        if found < 0:
            return needed
        where = found + len(needed)
    return None


def judge(a, said, failed):
    lines = [line.split("] ", 1)[-1].strip() for line in said.splitlines() if "opfg::scene" in line or "our list" in line]
    print("the scene's lines:")
    for line in lines:
        print("  " + line)
    for line in said.splitlines():
        if ("opfg::select" in line and "our list" not in line) or "running recompiled code" in line or "letters" in line:
            print("  (" + line.split("] ", 1)[-1].strip()[:150] + ")")
    if a.keys == KEYS:
        lacks = missing(said)
        if lacks:
            failed.append(f"after what came before it, the log lacks {lacks!r}")
    if "both screens side by side" in said:
        failed.append("both screens were shown")
    if "(no sentence for it in the game's table)" in said:
        failed.append("a box of the game's had no sentence")
    if not a.keep and not a.log:
        shutil.rmtree(WORK, ignore_errors=True)
    for line in failed:
        print("FAILED:", line)
    print("dbz test:", "FAILED" if failed else "PASSED")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()

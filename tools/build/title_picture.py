r"""One Piece's title screen as a picture, made on the player's own PC for the launcher's home (the box picture).

    python -I tools\build\title_picture.py --out <dist\title-op.png> [--build <build\op-jp>] [--save <folder with the save's `user`>]

Runs the built game without a window (drive.py, Zakuro's headless harness) from a copy of the player's own save, so
no first-boot dialog is on the screen, up to the title, and keeps the top screen alone: no bottom screen, no dialog, no
button prompt. 400 x 240, the 3DS top screen. The run is deterministic (a fixed clock): the title is up from about
frame 6000 and stays. The picture is made from the player's game on their PC and kept beside their build; nothing of
the game is in git or in the package. Exit 0: the picture is written. 2: the title was not on the screen (a dark or
flat frame, so no picture); 3: no save or no built game to run.
"""
import argparse
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
import drive  # noqa: E402  (its picture reading and writing; nothing of it is run)

FRAMES = (6400, 6800, 6000)  # the title is up from about 6000 on, and stays


def looks_like_title(w, h, rgb):
    """not dark and not flat: a grid of points over the picture"""
    vals = []
    for y in range(1, 12):
        for x in range(1, 20):
            i = ((h * y // 12) * w + w * x // 20) * 3
            vals.append((rgb[i] * 3 + rgb[i + 1] * 6 + rgb[i + 2]) // 10)
    mean = sum(vals) / len(vals)
    dev = (sum((v - mean) ** 2 for v in vals) / len(vals)) ** 0.5
    return mean > 30 and dev > 25


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", required=True)
    ap.add_argument("--build", help="the built game's folder (default build\\op-jp)")
    ap.add_argument("--save", default=os.path.join(ROOT, "dist", "op-jp", "appdata", "zakuro"),
                    help="the play build's save folder (its `user` is copied, never changed)")
    a = ap.parse_args()
    user = os.path.join(a.save, "user")
    build = os.path.abspath(a.build) if a.build else os.path.join(ROOT, "build", "op-jp")
    if not os.path.isdir(user) or not os.path.isdir(build):
        print(f"no save ({user}) or no built game ({build}) to make it from")
        return 3
    runs = os.path.join(ROOT, "work", "opfg-runtime")
    data = os.path.join(runs, "title-picture-data")
    shutil.rmtree(data, ignore_errors=True)
    os.makedirs(data)
    shutil.copytree(user, os.path.join(data, "user"))
    cmd = [sys.executable, "-I", "-B", os.path.join(HERE, "drive.py"), "title-picture", "--frames", str(max(FRAMES)),
           "--dump", ",".join(map(str, sorted(FRAMES))), "--keep-ppm", "--data", data, "--build", build]
    try:
        subprocess.run(cmd, cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=0x08000000)
        tmp = os.path.join(runs, "title-picture", "tmp")
        for n in FRAMES:
            top = os.path.join(tmp, f"zakuro-top-{n}.ppm")
            if not os.path.exists(top):
                continue
            w, h, rgb = drive.read_ppm(top)
            if not looks_like_title(w, h, rgb):
                continue
            os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
            part = a.out + ".part"
            drive.write_png(part, w, h, bytes(rgb))
            os.replace(part, a.out)
            print(f"title picture: {a.out} ({w}x{h}, frame {n})")
            return 0
        print("the title screen was not on the screen at any of the frames")
        return 2
    finally:
        shutil.rmtree(os.path.join(runs, "title-picture"), ignore_errors=True)
        shutil.rmtree(data, ignore_errors=True)
        for folder in (runs, os.path.dirname(runs)):  # the folders drive.py made, when nothing else is in them
            try:
                os.rmdir(folder)
            except OSError:
                pass


if __name__ == "__main__":
    sys.exit(main())

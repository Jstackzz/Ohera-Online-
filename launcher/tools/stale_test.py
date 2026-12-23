r"""Test of the "this update changed the game" state (round 31): a built game whose library was made from other
hand-written functions than the package's, or by another recompiler, is not ready; an untouched one is.

    python launcher\tools\stale_test.py --launcher <folder of Ohera Online.exe> --work <scratch folder> [--pictures <folder>]

A fake package is made in the work folder (a copy of the launcher, a package.json, overrides\op-jp, and a
build\op-jp\recomp with a dummy library and the .buildid build.py would have stamped). Nothing of a game is used, no
network. The launcher writes "games: op built B, library from an older package S, ready R" to its log at start.
Cases (round 32 adds the stage pictures: cross ready with 13, with 12, without their folder, and no Dragon Ball): ok (S=0, R=1) | an override line missing | another hash | a file the stamp does not know | another 3dsrecomp |
no stamp (left as it was, S=0). With --pictures: the home and SET UP GAMES in the stale state at 1120x720.
Exit code 0 when every case came out as it should. The work folder is deleted at the start of each run, never at the end.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time

OVERRIDES = {"opfg_a.c": b"int a;\r\n", "opfg_b.h": b"#define B 1\n", "opfg_c.c": b"int c;\n"}
RECOMP = "3dsrecomp aa5d3102ab4260409398ca8611b3b5c97ae53dfd"


def sha(data: bytes) -> str:
    return hashlib.sha256(data.replace(b"\r\n", b"\n")).hexdigest()  # build.py's lf()


def made_of(overrides=OVERRIDES, recomp=RECOMP):
    return ["opfg build id 2", "title 000400000018EA00", recomp, "compiler clang", "linker LLD",
            *[f"override {n} {sha(d)}" for n, d in sorted(overrides.items())]]


def make_package(pkg, launcher, stamp_lines, cross=None):
    if os.path.isdir(pkg):
        shutil.rmtree(pkg)
    shutil.copytree(launcher, pkg)
    with open(os.path.join(pkg, "package.json"), "w") as f:
        json.dump({"version": "0.0.0-test", "3dsrecomp": [RECOMP]}, f)
    ov = os.path.join(pkg, "overrides", "op-jp")
    os.makedirs(ov)
    for n, d in OVERRIDES.items():
        with open(os.path.join(ov, n), "wb") as f:
            f.write(d)
    rc = os.path.join(pkg, "build", "op-jp", "recomp")
    os.makedirs(rc)
    with open(os.path.join(rc, "000400000018EA00.dll"), "wb") as f:
        f.write(b"MZ")
    if stamp_lines is not None:
        with open(os.path.join(rc, "000400000018EA00.buildid"), "w") as f:
            json.dump({"id": "0123456789abcdef", "made_of": stamp_lines}, f)
    if cross is not None:  # Dragon Ball's files were given: its cards are laid; cross is how many stage pictures are (-1: no folder)
        card = os.path.join(rc, "..", "english", "000400000018EA00", "romfs", "data_n3ds", "Bottom", "char")
        os.makedirs(card)
        open(os.path.join(card, "card.bflim"), "wb").close()  # an empty file is enough for crossReady()
        pics = os.path.join(pkg, "dist", "op-jp", "appdata", "zakuro", "mods", "000400000018EA00", "cross-stage-pictures")
        if cross >= 0:
            os.makedirs(pics)
        for n in range(max(cross, 0)):
            open(os.path.join(pics, f"stage{n}.bflim"), "wb").close()
    with open(os.path.join(pkg, "play.exe"), "wb") as f:  # the game's "exe": it only has to be there
        f.write(b"MZ")


def run(pkg, work, tag, extra_env=None, args=()):
    os.makedirs(os.path.join(work, tag), exist_ok=True)  # the launcher's log lands beside its settings file
    ini = os.path.join(work, tag, "launcher.ini")
    with open(ini, "w") as f:
        f.write(f"[games/op]\nfolder={pkg.replace(os.sep, '/')}\nexe={pkg.replace(os.sep, '/')}/play.exe\n")
    log = os.path.join(work, tag, "opfg-launcher.log")
    env = dict(os.environ, QT_QPA_PLATFORM="offscreen", OPFG_CLIENT_FILE=os.path.join(work, f"{tag}.client"),
               OPFG_NO_TITLE_PICTURE="1", QT_QPA_FONTDIR="C:\\Windows\\Fonts", **(extra_env or {}))
    p = subprocess.Popen([os.path.join(pkg, "Ohera Online.exe"), "--config", ini, *args], env=env,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return p, log


def state(pkg, work, tag):
    p, log = run(pkg, work, tag)
    try:
        for _ in range(60):
            time.sleep(0.5)
            if os.path.exists(log):
                for line in open(log, encoding="utf-8", errors="replace"):
                    if "games: op built" in line:
                        return line.strip()
    finally:
        p.kill()
    return ""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--launcher", required=True)
    ap.add_argument("--work", required=True)
    ap.add_argument("--pictures")
    a = ap.parse_args()
    if os.path.isdir(a.work):
        shutil.rmtree(a.work)
    os.makedirs(a.work)
    base = made_of()
    other = dict(OVERRIDES, **{"opfg_c.c": b"int c2;\n"})
    R1, STALE, PICS = "stale 0, pictures 0, ready 1", "stale 1, pictures 0, ready 0", "stale 0, pictures 1, ready 0"
    cases = [  # name, the stamp's lines, Dragon Ball's cards laid with this many stage pictures (None: no Dragon Ball), wanted
        ("ok", base, None, R1),
        ("override line missing", [l for l in base if "opfg_c.c" not in l], None, STALE),
        ("another hash", made_of(other), None, STALE),
        ("a file the stamp does not know", made_of({k: v for k, v in OVERRIDES.items() if k != "opfg_b.h"}), None, STALE),
        ("another 3dsrecomp", made_of(recomp="3dsrecomp 0000"), None, STALE),
        ("no stamp", None, None, R1),
        ("cross ready, 13 pictures", base, 13, R1),
        ("cross ready, 12 pictures (Build game ran; the dump lacks one: its row keeps the plate)", base, 12, R1),
        ("cross ready, no folder of pictures", base, -1, PICS),
        ("cross ready, stale library too (its sentence wins)", made_of(other), -1, "stale 1, pictures 1, ready 0"),
        ("no Dragon Ball, no pictures: untouched", base, None, R1),
    ]
    bad = 0
    for i, (name, stamp, cross, want) in enumerate(cases):
        pkg = os.path.join(a.work, f"pkg{i}")
        make_package(pkg, a.launcher, stamp, cross)
        line = state(pkg, a.work, f"c{i}")
        got = ("stale " + ("1" if "older package 1" in line else "0") + ", pictures "
               + ("1" if "pictures missing 1" in line else "0") + ", ready ") + ("1" if "ready 1" in line else "0")
        ok = bool(line) and got == want and "built 1" in line
        print(f"{'ok  ' if ok else 'FAIL'} {name}: {got} (wanted {want})")
        bad += 0 if ok else 1
        if a.pictures and i in (0, 1, 8):
            os.makedirs(a.pictures, exist_ok=True)
            for page in ("home", "build"):
                out = os.path.join(a.work, f"snap-{i}-{page}")
                p, _ = run(pkg, a.work, f"s{i}{page}", {"OPFG_SNAP_SIZE": "1120x720"}, ("--page", page, "--snap-dir", out))
                time.sleep(8)
                p.kill()
                for f in sorted(os.listdir(out)) if os.path.isdir(out) else []:
                    if f.startswith("page-") or f.endswith(".png"):
                        shutil.copy(os.path.join(out, f), os.path.join(a.pictures, f"{ {0: 'ready', 1: 'stale', 8: 'pictures'}[i] }-{page}.png"))
                        break
    print("all cases as wanted" if not bad else f"{bad} case(s) wrong")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())

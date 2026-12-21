r"""The player package: one folder with everything a player needs but the game (docs\LAUNCHER.md section 9).

    python -I tools\build\make_package.py --out <folder> [--launcher <a build of launcher\build.cmd>]
    python -I tools\build\make_package.py --check <folder>      only look for anything of the games in it
    python -I tools\build\make_package.py --out <folder> --zip <file.zip>   also the one zip (a folder "Ohera Online" in
                                       it) and <file.zip>.sha256; the checkout must be clean (nothing uncommitted)

The folder must not be there. What goes in:

    Ohera Online.exe, OPFGOnline.exe   the launcher and the online client with Qt beside them (--launcher, else
                                       build\launcher)
    app\         zakuro.exe, boot.exe (the same program without a window, for a new player's save), 3dsrecomp.exe:
                 the ones the play build of this checkout uses, so that both sides of a match have the same app
    tools\, text\, overrides\   the build's scripts, our English, our hand-written functions
    toolchain\   clang and lld alone (toolchain.py)
    python\      this PC's Python without what the scripts do not use
    licenses\    every part's licence (tools\publish\licenses.py); NOTICE.txt, README.md, LICENSE, VERSION.txt beside them
    package.json the version and the recompiler's line of the build id

The player's own dumps become the game inside this folder (build\, dist\), with Build game in the launcher.

**Nothing of the games is in it.** The folder is filled from the lists below, never from a whole folder of the
checkout's output, and then checked (`leaks`): no file with a 3DS file's or a game archive's head, no library of
recompiled code, none of its C, and no file that is byte for byte one of the dumps' files or of the English files made
from them. The check fails the script, and the folder is deleted.
"""
import argparse
import datetime
import glob
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
import build  # noqa: E402
sys.path.insert(0, os.path.join(ROOT, "tools", "publish"))
import licenses  # noqa: E402
import make_two_pcs  # noqa: E402

SCRIPTS = ("build.py", "toolchain.py", "carve_ncch.py", "drive.py", "make_play.py", "title_picture.py")
# of Python's standard library: what no script here uses
NOT_PYTHON = ("test", "idlelib", "tkinter", "turtledemo", "ensurepip", "site-packages", "__pycache__", "lib2to3", "pydoc_data",
              "venv", "turtle.py", "msilib", "distutils", "unittest", "sqlite3", "dbm", "asyncio", "curses")
NOT_DLLS = ("tcl86t.dll", "tk86t.dll", "_tkinter.pyd", "sqlite3.dll", "_sqlite3.pyd", "py.ico", "pyc.ico", "pyd.ico", "_test*",
            "_ssl.pyd", "libssl*", "_ctypes_test.pyd", "*.cat", "_asyncio.pyd", "_overlapped.pyd")
HEADS = {
    (0, b"NCSD"): "a 3DS cart image", (0x100, b"NCSD"): "a 3DS cart image", (0x100, b"NCCH"): "a 3DS program image",
    (0, b"\x20\x20\x00\x00\x00\x00"): "a 3DS package (.cia)", (0, b"IVFC"): "a 3DS file system",
    (0, b"FPAC"): "a game archive", (0, b"HIP\x00"): "a game picture", (0, b"CWAV"): "a game sound", (0, b"CSAR"): "a game sound",
    (0, b"SARC"): "a game archive", (0, b"ZCMP"): "a game file", (0, b"CLYT"): "a game layout", (0, b"CFNT"): "a game font",
}


def digest(path):
    with open(path, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def files(folder):
    for base, _dirs, names in os.walk(folder):
        for name in names:
            yield os.path.join(base, name)


def of_the_games():
    """{hash: file} of every file of the dumps and of what was made from them on this PC, by size first"""
    sizes = {}
    places = [os.path.join(ROOT, "game")] + [os.path.join(ROOT, "build", game, part) for game in build.GAMES
                                             for part in ("english", "recomp", "code", "game")]
    for place in places:
        for path in files(place):
            if os.path.basename(os.path.dirname(path)) in ("hand", "overrides-in"):
                continue  # our own hand-written C, copied there for the compiler
            size = os.path.getsize(path)
            if size >= 64:  # shorter ones are the same by chance
                sizes.setdefault(size, []).append(path)
    return sizes


def leaks(folder):
    """what is in the folder and is the games', as sentences"""
    found, theirs, hashes = [], of_the_games(), {}
    if not theirs:
        sys.exit("the check needs the dumps unpacked in game\\ and a build in build\\ to compare with")
    for path in files(folder):
        name, size = os.path.relpath(path, folder), os.path.getsize(path)
        with open(path, "rb") as f:
            head = f.read(0x200)
            for (at, magic), what in HEADS.items():
                if head[at:at + len(magic)] == magic:
                    found.append(f"{name}: {what}")
            if head[:2] == b"MZ":
                f.seek(0)
                data = f.read()
                pe = int.from_bytes(data[0x3C:0x40], "little")
                # a library (the app knows the name too, but it is a program)
                if int.from_bytes(data[pe + 0x16:pe + 0x18], "little") & 0x2000 and b"\0opfg_build_id\0" in data:
                    found.append(f"{name}: the recompiled game's library")
            elif path.endswith((".c", ".h", ".o", ".obj", ".txt", ".py")):
                f.seek(0)
                text = f.read()
                if re.search(rb"^uint32_t f_[0-9A-Fa-f]{8}\(Context \*ctx\)", text, re.M):
                    found.append(f"{name}: recompiled code of a game")
        for other in theirs.get(size, ()):
            if other not in hashes:
                hashes[other] = digest(other)
            if digest(path) == hashes[other]:
                found.append(f"{name}: the same as {os.path.relpath(other, ROOT)}")
                break
    return found


def copy(source, target):
    if not os.path.exists(source):
        sys.exit(f"missing: {source}")
    os.makedirs(os.path.dirname(target), exist_ok=True)
    shutil.copy2(source, target)


def launcher_parts(source, out):
    if not os.path.exists(os.path.join(source, "Ohera Online.exe")):
        sys.exit(f"no launcher in {source}: run launcher\\build.cmd (OUT=<folder> for another place)")
    for name in ["Ohera Online.exe", "OPFGOnline.exe"] + [os.path.basename(p) for p in glob.glob(os.path.join(source, "Qt6*.dll"))]:
        copy(os.path.join(source, name), os.path.join(out, name))
    # windeployqt's plugin folders: each holds DLLs alone
    for folder in sorted(os.listdir(source)):
        plugins = glob.glob(os.path.join(source, folder, "q*.dll"))
        for path in plugins:
            copy(path, os.path.join(out, folder, os.path.basename(path)))


def python_parts(out):
    base = sys.base_prefix
    version = f"{sys.version_info.major}{sys.version_info.minor}"
    for name in ("python.exe", "python3.dll", f"python{version}.dll", "vcruntime140.dll", "vcruntime140_1.dll", "LICENSE.txt"):
        copy(os.path.join(base, name), os.path.join(out, name))
    shutil.copytree(os.path.join(base, "DLLs"), os.path.join(out, "DLLs"), ignore=shutil.ignore_patterns(*NOT_DLLS))
    shutil.copytree(os.path.join(base, "Lib"), os.path.join(out, "Lib"), ignore=shutil.ignore_patterns(*NOT_PYTHON))


def crates(repo):
    """[(name, version, licence, [licence files])] of what cargo links into a program of this tree"""
    said = subprocess.run(["cargo", "metadata", "--format-version", "1", "--locked", "--offline", "--filter-platform",
                           "x86_64-pc-windows-msvc"], cwd=repo, check=True, capture_output=True).stdout
    rows = []
    for package in json.loads(said)["packages"]:
        folder = os.path.dirname(package["manifest_path"])
        texts = [p for p in glob.glob(os.path.join(folder, "*")) + glob.glob(os.path.join(folder, "fonts", "*.txt"))
                 if re.match(r"(?i)(licen[cs]e|copying|notice|unlicense|ofl|ufl)", os.path.basename(p))
                 and os.path.isfile(p)]
        rows.append((package["name"], package["version"], package.get("license") or "see its licence file",
                     ", ".join(package.get("authors") or []), sorted(texts)))
    return sorted(rows)


def licences(out):
    """licenses\\ and NOTICE.txt, made by tools\\publish\\licenses.py (every text, or it stops and says where to get one)"""
    sdl, llvm = licenses.tools_dirs()
    licenses.make(out, os.path.join(os.path.dirname(out), "NOTICE.txt"), os.path.join(ROOT, "external"), sdl, llvm)


def make(out, launcher):
    launcher_parts(launcher, out)
    zakuro = os.path.join(ROOT, "external", "zakuro", "target", "release")
    copy(os.path.join(zakuro, "zakuro.exe"), os.path.join(out, "app", "zakuro.exe"))
    copy(os.path.join(zakuro, "examples", "boot.exe"), os.path.join(out, "app", "boot.exe"))
    copy(os.path.join(ROOT, "external", "3dsrecomp", "target", "release", "3dsrecomp.exe"), os.path.join(out, "app", "3dsrecomp.exe"))
    for path in make_two_pcs.runtime_dlls():
        copy(path, os.path.join(out, "app", os.path.basename(path)))
        copy(path, os.path.join(out, os.path.basename(path)))
    for name in SCRIPTS:
        copy(os.path.join(HERE, name), os.path.join(out, "tools", "build", name))
    copy(os.path.join(ROOT, "tools", "rom", "extract.py"), os.path.join(out, "tools", "rom", "extract.py"))
    # what git has of these folders, as it is in the checkout: never a file that only lies there
    for place in ("tools/formats", "text/en", "overrides"):
        for name in build.git(ROOT, "ls-files", place, capture=True).splitlines():
            if name.endswith((".py", ".txt", ".c", ".h")) and "test_" not in name:
                copy(os.path.join(ROOT, name), os.path.join(out, *name.split("/")))
    import toolchain
    toolchain.current(os.path.join(ROOT, "build", "toolchain"))
    shutil.copytree(os.path.join(ROOT, "build", "toolchain"), os.path.join(out, "toolchain"))
    python_parts(os.path.join(out, "python"))
    licences(os.path.join(out, "licenses"))
    for name in ("README.md", "LICENSE"):
        copy(os.path.join(ROOT, name), os.path.join(out, name))
    # the server a new player starts with (launcher\\src\\AppPaths.cpp reads it); Settings, then Server changes it
    copy(os.path.join(ROOT, "launcher", "data", "defaults.ini"), os.path.join(out, "defaults.ini"))
    with open(os.path.join(ROOT, "launcher", "CMakeLists.txt"), encoding="utf-8") as f:
        version = re.search(r"project\([^)]*VERSION ([\d.]+)", f.read())
    with open(os.path.join(out, "package.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump({"version": version.group(1) if version else "", "3dsrecomp": build.recompiler_version()}, f, indent=1)
        f.write("\n")
    # the updater (launcher\\src\\Updater.cpp) reads the first line of a release's VERSION.txt
    with open(os.path.join(out, "VERSION.txt"), "w", encoding="utf-8", newline="\r\n") as f:
        f.write(f"Ohera-Online {version.group(1) if version else ''}, packaged {datetime.date.today().isoformat()}\n")


def make_zip(folder, target):
    """one zip with the folder inside it as "Ohera Online", and its SHA-256 in <target>.sha256 (sha256sum's format)"""
    import zipfile
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for path in sorted(files(folder)):
            z.write(path, os.path.join("Ohera Online", os.path.relpath(path, folder)))
    with open(target + ".sha256", "w", encoding="ascii", newline="\n") as f:
        f.write(f"{digest(target)} *{os.path.basename(target)}\n")
    print(f"{target}: {os.path.getsize(target) / 1e6:.0f} MB, SHA-256 {digest(target)}")


def main():
    sys.stdout.reconfigure(errors="replace")  # a folder's name the console has no letters for
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--out", help="the folder to make; it must not be there")
    p.add_argument("--launcher", default=os.path.join(ROOT, "build", "launcher"), help="the launcher's build folder")
    p.add_argument("--zip", metavar="FILE", help="with --out: the package as one zip, and its SHA-256 beside it")
    p.add_argument("--check", metavar="FOLDER", help="make nothing: look for anything of the games in this folder")
    a = p.parse_args()
    if bool(a.out) == bool(a.check):
        sys.exit("give --out or --check")
    out = os.path.abspath(a.out or a.check)
    if a.zip and not a.out:
        sys.exit("--zip goes with --out")
    if a.zip and subprocess.run(["git", "status", "--porcelain"], cwd=ROOT, capture_output=True, text=True).stdout.strip():
        sys.exit("the checkout has changes that are not committed: a package is made from a clean one")
    if a.zip and os.path.exists(os.path.abspath(a.zip)):
        sys.exit(f"{a.zip} is there already")
    if a.out:
        if os.path.exists(out):
            sys.exit(f"{out} is there already")
        make(out, os.path.abspath(a.launcher))
    found = leaks(out)
    if found:
        print("\n".join(found[:40]))
        if a.out:
            shutil.rmtree(out)
        sys.exit(f"{len(found)} files of the games are in the package" + (": it is deleted" if a.out else ""))
    print("nothing of the games is in it")
    for part in sorted(os.listdir(out)):
        path = os.path.join(out, part)
        size = sum(os.path.getsize(f) for f in files(path)) if os.path.isdir(path) else os.path.getsize(path)
        if size > 1e6:
            print(f"  {part}: {size / 1e6:.1f} MB")
    print(f"{out}: {sum(os.path.getsize(f) for f in files(out)) / 1e6:.0f} MB, {sum(1 for _ in files(out))} files")
    if a.zip:
        make_zip(out, os.path.abspath(a.zip))


if __name__ == "__main__":
    main()

r"""Build everything the runtime needs, from a clean checkout to a game that runs on recompiled code.

    python -I tools\build\build.py                 everything, for One Piece (op-jp)
    python -I tools\build\build.py --step images   one step: tools | images | recomp | verify
    python -I tools\build\build.py --repin         put external\ back on the pinned commits + our patches first
    python -I tools\build\build.py --step tools --zakuro external\zakuro-rollback
                                                   build another Zakuro tree as it is
    python -I tools\build\build.py --build work\opfg-runtime\b2 --step recomp
                                                   another build folder in place of build\<game>

What it does, in order (each step is skipped when its output is already there; --force redoes it):

  tools    clones 3dsrecomp, Zakuro and ExtremeFighters into external\ at the commits pinned below,
           applies patches\<name>\*.patch on top, and builds 3dsrecomp (with verify), Zakuro's
           headless harness (example `boot`) and the Zakuro app.
  images   makes the images the tools accept from the owner's dumps (see carve_ncch.py for why):
             build\<game>\game\<game>-base.cxi     the game, what Zakuro runs
             build\<game>\game\<game>-update.cia   a copy of the update, found by Zakuro beside the game
             build\<game>\code\<game>-<ver>.cxi    the updated program, what 3dsrecomp reads
  recomp   3dsrecomp build: the updated program to C and to build\<game>\recomp\<title id>.dll (--out
           <folder> for another place), with the hand-written functions of overrides\<game>\*.c compiled
           in (--overrides <folder or file> for others, --no-overrides for none). The library gets a build
           id: a hash of the program, the recompiler, the compiler and the override files, exported from
           the library as the string `opfg_build_id` and written beside it as <title id>.buildid. The step
           is skipped when the library there has the id these inputs give, and redone when it has not.
  verify   3dsrecomp verify: recompiled functions against Zakuro's interpreter (a mismatch at an
           overridden function is expected and named; any other fails the step)

Needs: Rust (stable, MSVC toolchain), git, Python 3, and an LLVM release. The library is compiled and linked by
clang and lld alone (toolchain.py; docs\LAUNCHER.md, "The one compiler"), in a folder that has nothing of Visual
Studio: toolchain\ in the player package, else build\toolchain, which this makes from the LLVM in OPFG_LLVM, else
mk9-rollback\external\llvm\bin next to this repository, else PATH. --full-llvm uses that LLVM itself, with Visual
Studio's runtime library, as every build before round 27 did: another build id. --llvm <bin folder> names any other. The dumps are --base <file> and --update <file> under any names, else the owner's file names in
--dumps, else OPFG_DUMPS, else <your dumps folder>. A dump is known by the title id and the SHA-1 of
the program inside it, not by the hash of the file (a decrypting tool rebuilds the file). They are
only ever read. Zakuro is built in --zakuro <folder>, else OPFG_ZAKURO, else external\zakuro; a tree named
that way is somebody's working tree: it is only built, never cloned, reset or patched.

--build <folder> puts everything named build\<game>\... above (game\, code\, recomp\ and the empty
no-hints\) under that folder instead; drive.py, make_play.py and link_test.py take the same switch. The
folder holds game code: keep it inside an ignored place (build\, work\) or outside the repository.

In a player package (package.json beside the launcher, made by tools\build\make_package.py) the same script builds
the game: the tools are in app\ already, nothing needs git, Rust or Visual Studio, and after `recomp` come `english`
(the English files, from the player's own dumps) and `tidy` (the C, the objects and what was unpacked are deleted).
A build stopped at any moment goes on or starts that step again: every file gets its name only when it is whole.

Everything this writes is under external\ and build\ (or the --build folder), ignored: generated C and
images are game code.
"""
import argparse
import glob
import hashlib
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
EXTERNAL = os.path.join(ROOT, "external")


def package():
    """what package.json of a player package says, None in the repository"""
    try:
        with open(os.path.join(ROOT, "package.json"), encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return None


def recompiler():
    return os.path.join(ROOT, "app", "3dsrecomp.exe") if package() else \
        os.path.join(EXTERNAL, "3dsrecomp", "target", "release", "3dsrecomp.exe")


def recompiler_version():
    """the build id's lines for 3dsrecomp: its source tree, and what is changed in it"""
    packed = package()
    if packed:
        return packed["3dsrecomp"]
    recomp = os.path.join(EXTERNAL, "3dsrecomp")
    # the tree, not the commit: our patches become commits with this machine's date in them
    lines = [f"3dsrecomp {git(recomp, 'rev-parse', 'HEAD^{tree}', capture=True)}"]
    if git(recomp, "status", "--porcelain", "--untracked-files=no", capture=True):
        diff = subprocess.run(["git", "-C", recomp, "diff", "HEAD"], check=True, capture_output=True).stdout
        lines.append(f"3dsrecomp-uncommitted {hashlib.sha256(diff).hexdigest()}")
    return lines

# name: (url, commit, what it is). Zakuro's Cargo.lock at this commit names this 3dsrecomp commit for
# the interface crate (recomp-abi), so the code 3dsrecomp writes and the host that runs it agree.
PINS = {
    "zakuro": ("https://github.com/fearkov/zakuro", "14e5786904727f8438600741e6b74b65be5e9f42", "v0.2.33"),
    "3dsrecomp": ("https://github.com/fearkov/3dsrecomp", "730fbac3b104a904d1a3d2faab8b3c903fad7a09", "the commit Zakuro v0.2.33 locks"),
    "ExtremeFighters": ("https://github.com/kensaiken/ExtremeFighters", "0132bffdcdf919ef9e438c172ceb3e990bd6ad67", "v0.5.1, reference only"),
}

# game: the dumps (relative to the dumps folder), the SHA-1 of the cart dump (docs\TARGETS.md), the version label
GAMES = {
    "op-jp": {
        "base": r"One Piece - Dai Kaizoku Colosseum (Japan)\One Piece - Dai Kaizoku Colosseum (Japan) Decrypted.3ds",
        "title_id": 0x000400000018EA00,
        # SHA-1 of the decompressed program (code.bin) of the cart and of the update, from docs\TARGETS.md
        "base_program": "7a750ddb7a7aa8f1e4335033f71c0f7bc4ee8836",
        "update_program": "0c7830ba1b5580ed5f53391194de89ccbe344009",
        "update": "One Piece (Japan) update 1.1.0 - decrypted.cia",
        "version": "1.1.0",
    },
    # Phase 3: Dragon Ball Z: Extreme Butoden (Japan) at 1.6.0, built apart from One Piece (build\dbz-jp)
    "dbz-jp": {
        "base": "Dragon Ball Z Extreme Butoden (Japan) game - decrypted.cci",
        "title_id": 0x0004000000163C00,
        "base_program": "88963706be306c400fe11425694eee687168fd3f",
        "update_program": "eac45decb2cb4c7059c67223c3aa0058079e6542",
        "update": "Dragon Ball Z Extreme Butoden (Japan) update 1.6.0 - decrypted.cia",
        "version": "1.6.0",
    },
}


# the dumps by the SHA-1 of the program in them (docs\TARGETS.md): (title id, what to call it). `dbz`, `dbz_update` and
# `usa` are not needed: the cross battle's cards and the official English of the shared menus come from them
DUMPS = {
    "op-jp": {"base": "the game One Piece: Dai Kaizoku Colosseum (Japan)", "update": "One Piece's update 1.1.0"},
    "dbz-jp": {"base": "the game Dragon Ball Z: Extreme Butoden (Japan)", "update": "Dragon Ball's update 1.6.0 (Japan)"},
}
USA = (0x000400000016CD00, "957e0e8ae4888a68e7c1926c340349d4a88474b3", "the game Dragon Ball Z: Extreme Butoden (USA)")


def wanted(a, slot):
    """(title id, program, name) of the dump that belongs in this slot: base, update, dbz, dbz_update or usa"""
    if slot == "usa":
        return USA
    game, part = ("dbz-jp", "update" if slot.endswith("update") else "base") if slot.startswith("dbz") else (a.game, slot)
    g = GAMES[game]
    return g["title_id"], g[part + "_program"], DUMPS[game][part]


def check_dump(a, slot, path):
    """the player's file is the one this slot is for; else a sentence that says what it is (`refused: `: the launcher
    shows it as it stands)"""
    title, program, name = wanted(a, slot)
    file = os.path.basename(path)
    if not os.path.isfile(path):
        sys.exit(f"refused: {path} is not there. Choose the file of {name}.")
    from carve_ncch import locate
    with open(path, "rb") as f:
        try:
            at, size = locate(f, path)
            f.seek(at + 0x100)
            whole = f.read(4) == b"NCCH"
        except (SystemExit, struct.error, KeyError, IndexError):
            whole = False
    if not whole:
        sys.exit(f"refused: {file} is not a 3DS file this can read, or it is still encrypted. Choose the decrypted file of {name}.")
    if at + size > os.path.getsize(path):
        sys.exit(f"refused: {file} is cut short ({os.path.getsize(path) / 1e6:.0f} MB, {(at + size) / 1e6:.0f} MB expected). Copy it again.")
    try:
        have = program_of(path, at)
    except (struct.error, IndexError, ValueError):
        have = (None, None)
    if have[1] is None:
        sys.exit(f"refused: {file} is still encrypted. Choose the decrypted file of {name}.")
    if have[1] == program:
        print(f"{name}: {file} is the right file", flush=True)
        return
    for known, g in GAMES.items():
        for part in ("base", "update"):
            if have[1] == g[part + "_program"]:
                sys.exit(f"refused: {file} is {DUMPS[known][part]}, not {name}. Choose the other file here.")
    if have[1] == USA[1]:
        sys.exit(f"refused: {file} is {USA[2]}, not {name}.")
    if have[0] & 0xFFFFFFFF == title & 0xFFFFFFFF:
        sys.exit(f"refused: {file} belongs to the same game but is another version, not {name}.")
    sys.exit(f"refused: {file} is another game (title {have[0]:016X}), not {name}.")


PYTHON = [sys.executable, "-I", "-B"] + (["-X", "utf8"] if sys.flags.utf8_mode else [])  # the scripts this one runs
NEEDED = 2.5e9  # bytes free when a package's build starts; measured in docs\RUNTIME.md round 27


def run(cmd, **kw):
    print(">", " ".join(f'"{c}"' if " " in c else c for c in cmd), flush=True)
    subprocess.run(cmd, check=True, **kw)


def git(repo, *args, capture=False):
    cmd = ["git", "-C", repo, *args]
    if capture:
        return subprocess.run(cmd, check=True, capture_output=True, text=True).stdout.strip()
    run(cmd)


def full_llvm(arg=None):
    """the bin folder of a whole LLVM release"""
    for cand in (arg, os.environ.get("OPFG_LLVM"), os.path.join(ROOT, "..", "mk9-rollback", "external", "llvm", "bin")):
        if cand and os.path.exists(os.path.join(cand, "clang.exe")):
            return os.path.abspath(cand)
    found = shutil.which("clang")
    if found and shutil.which("llvm-ar"):
        return os.path.dirname(found)
    sys.exit("no clang + llvm-ar: pass --llvm <LLVM bin folder> or set OPFG_LLVM")


def llvm_bin(a):
    if a.llvm or a.full_llvm:
        return full_llvm(a.llvm)
    packed = os.path.join(ROOT, "toolchain", "bin")
    if os.path.exists(os.path.join(packed, "clang.exe")):
        return packed
    import toolchain
    return toolchain.current(os.path.join(ROOT, "build", "toolchain"))


def zakuro_dir(a):
    """(folder, whether it is the pinned tree in external that this script manages)."""
    own = os.path.join(EXTERNAL, "zakuro")
    given = a.zakuro or os.environ.get("OPFG_ZAKURO")
    if given and os.path.normcase(os.path.abspath(given)) != os.path.normcase(own):
        if not os.path.exists(os.path.join(given, "Cargo.toml")):
            sys.exit(f"no Zakuro tree in {given}")
        return os.path.abspath(given), False
    return own, True


def step_tools(a):
    if package():
        print("the tools are in the package")
        return
    os.makedirs(EXTERNAL, exist_ok=True)
    zakuro, managed = zakuro_dir(a)
    for name, (url, commit, _what) in PINS.items():
        if name == "zakuro" and not managed:
            print(f"Zakuro: building {zakuro} as it is")
            continue
        repo = os.path.join(EXTERNAL, name)
        patches = sorted(glob.glob(os.path.join(ROOT, "patches", name, "*.patch")))
        fresh = not os.path.isdir(repo)
        if fresh:
            run(["git", "clone", url, repo])
        if fresh or a.repin:
            # our patches are commits on top of the pin, on a local branch `opfg`
            git(repo, "checkout", "-f", "-B", "opfg", commit)
            if patches:
                git(repo, "-c", "user.name=opfg", "-c", "user.email=opfg@localhost", "am", "--3way", *patches)
        else:
            base = git(repo, "merge-base", "HEAD", commit, capture=True)
            ahead = int(git(repo, "rev-list", "--count", f"{commit}..HEAD", capture=True))
            if base != commit or ahead != len(patches):
                print(f"! external\\{name} is not at the pin {commit[:8]} + {len(patches)} patches "
                      f"(it is {ahead} commits past {base[:8]}); left as it is, --repin resets it")
    cargo = ["cargo", "build", "--release", "--locked"]
    run(cargo + ["--features", "verify"], cwd=os.path.join(EXTERNAL, "3dsrecomp"))
    run(cargo + ["-p", "zakuro-core", "--example", "boot"], cwd=zakuro)
    run(cargo + ["-p", "zakuro"], cwd=zakuro)


def build_dir(a):
    """build\\<game>, or the folder --build names in its place"""
    return os.path.abspath(a.build) if a.build else os.path.join(ROOT, "build", a.game)


def paths(a):
    g = GAMES[a.game]
    out = build_dir(a)
    return g, {
        "base": os.path.join(out, "game", f"{a.game}-base.cxi"),
        "update": os.path.join(out, "game", f"{a.game}-update.cia"),
        "code": os.path.join(out, "code", f"{a.game}-{g['version']}.cxi"),
        "recomp": os.path.abspath(a.out) if a.out else os.path.join(out, "recomp"),
    }


def program_of(cxi, at=0):
    """(title id, SHA-1 of the decompressed program) of a carved .cxi, or of the one at `at` in a dump: what tells a dump apart, whatever
    tool made the file around it (docs\\TARGETS.md lists both)."""
    sys.path.insert(0, os.path.join(ROOT, "tools", "rom"))
    from extract import blz  # the coordinator's ROM tools
    with open(cxi, "rb") as f:
        f.seek(at)
        header = f.read(0x200)
        title_id = struct.unpack_from("<Q", header, 0x118)[0]
        compressed = f.read(0x10)[0x0D] & 1
        exefs = at + struct.unpack_from("<I", header, 0x1A0)[0] * 0x200
        f.seek(exefs)
        table = f.read(0x200)
        for i in range(10):
            name, offset, size = struct.unpack_from("<8sII", table, i * 16)
            if name.rstrip(b"\0") == b".code":
                f.seek(exefs + 0x200 + offset)
                code = f.read(size)
                return title_id, hashlib.sha1(blz(code) if compressed else code).hexdigest()
    return title_id, None


def check_program(cxi, what, g, key):
    title_id, sha1 = program_of(cxi)
    if (title_id, sha1) == (g["title_id"], g[key]):
        print(f"{what}: title {title_id:016X}, program {sha1}: as docs\\TARGETS.md names it")
    else:
        sys.exit(f"{what} is not the title this build is for: title {title_id:016X}, program SHA-1 {sha1}; "
                 f"wanted {g['title_id']:016X}, {g[key]}")


def step_images(a):
    g, p = paths(a)
    dumps = a.dumps or os.environ.get("OPFG_DUMPS") or r"<your dumps folder>"
    # the player's files may have any names: --base and --update name them, the content says what they are
    base = a.base or os.path.join(dumps, g["base"])
    update = a.update or os.path.join(dumps, g["update"])
    for slot, f in (("base", base), ("update", update), ("dbz", a.dbz), ("dbz_update", a.dbz_update), ("usa", a.usa)):
        if f:
            check_dump(a, slot, f)
    if bool(a.dbz) != bool(a.dbz_update):
        sys.exit("refused: Dragon Ball's game and its update 1.6.0 belong together. Choose both, or neither.")
    # the images of the same two files are not made again
    record = os.path.join(build_dir(a), "game", "made-from.json")
    given = [[os.path.abspath(f), os.path.getsize(f), os.stat(f).st_mtime_ns] for f in (base, update)]
    try:
        with open(record, encoding="utf-8") as f:
            same = json.load(f) == given
    except (OSError, ValueError):
        # images of a build from before this record: whole, if the script that made them ended
        same = not package() and not (a.base or a.update)
    again = a.force or not same
    if again or not all(os.path.exists(p[k]) for k in ("base", "update", "code")):
        os.makedirs(build_dir(a), exist_ok=True)
        free = shutil.disk_usage(build_dir(a)).free
        if package() and free < NEEDED:
            sys.exit(f"refused: the drive of {ROOT} has {free / 1e9:.1f} GB free, and the build needs {NEEDED / 1e9:.1f} GB. Make room and build again.")
        for k in ("base", "code"):
            os.makedirs(os.path.dirname(p[k]), exist_ok=True)
        # each is checked under another name, and only a right and whole one takes its place
        for k, source, what, program in (("base", base, "the game", "base_program"), ("code", update, "the update", "update_program")):
            if again or not os.path.exists(p[k]):
                part = p[k] + ".part"
                try:
                    done = subprocess.run([*PYTHON, os.path.join(ROOT, "tools", "build", "carve_ncch.py"), source, part],
                                          capture_output=True, text=True, errors="replace")
                    if done.returncode:
                        said = (done.stderr.strip().splitlines() or ["no reason given"])[-1]
                        sys.exit(f"{what} cannot be read as a decrypted 3DS file: {said}")
                    check_program(part, what, g, program)
                    os.replace(part, p[k])
                finally:
                    if os.path.exists(part):
                        os.remove(part)
        if again or not os.path.exists(p["update"]):
            shutil.copyfile(update, p["update"] + ".part")
            os.replace(p["update"] + ".part", p["update"])
        with open(record, "w", encoding="utf-8", newline="\n") as f:
            json.dump(given, f)
    else:
        check_program(p["base"], "the game", g, "base_program")
        check_program(p["code"], "the update", g, "update_program")


def recomp_env(a):
    env = dict(os.environ)
    llvm = llvm_bin(a)
    env["CC"] = os.path.join(llvm, "clang.exe")
    env["AR"] = os.path.join(llvm, "llvm-ar.exe")
    # 3dsrecomp adds entry points from %APPDATA%\3dsrecomp\<title id>.hints, the places this player's Zakuro
    # once interpreted. That would make one player's library differ from another's, so it gets an empty folder.
    env["APPDATA"] = os.path.join(build_dir(a), "no-hints")
    os.makedirs(env["APPDATA"], exist_ok=True)
    return env


def library(p):
    found = glob.glob(os.path.join(p["recomp"], "*.dll"))
    return found[0] if found else None


def override_files(a):
    """The hand-written C that goes into this library: --overrides <folder or file>, else OPFG_OVERRIDES, else
    overrides\\<game> of this repository; --no-overrides for none. The .c files of the folder (not of its
    subfolders) are compiled, its .h files are there for them to include."""
    if a.no_overrides:
        return []
    given = a.overrides or os.environ.get("OPFG_OVERRIDES")
    if given and not os.path.exists(given):
        sys.exit(f"no overrides at {given}")
    path = os.path.abspath(given) if given else os.path.join(ROOT, "overrides", a.game)
    if os.path.isfile(path):
        return [path]
    return sorted(glob.glob(os.path.join(path, "*.c")) + glob.glob(os.path.join(path, "*.h")), key=os.path.basename)


def lf(path):
    with open(path, "rb") as f:
        return f.read().replace(b"\r\n", b"\n")  # one id whatever line ends the checkout has


def linker(cc):
    """(the linker clang runs and its version, what else comes into the library with it: the runtime library's and the
    Windows SDK's versions, or the files of tools\\build\\toolchain.py), as clang itself says what it would run"""
    with tempfile.TemporaryDirectory() as folder:
        with open(os.path.join(folder, "x.o"), "wb"):
            pass
        said = subprocess.run([cc, "-###", "-shared", "-o", "x.dll", "x.o"], cwd=folder, capture_output=True, text=True).stderr
    words = [word.replace("\\\\", "/") for word in re.findall(r'"((?:[^"\\]|\\.)*)"', said.strip().splitlines()[-1])]
    program = words[0] if words else ""
    if "lld" in os.path.basename(program):
        exe = program if program.lower().endswith(".exe") else program + ".exe"
        version = subprocess.run([exe, "--version"], check=True, capture_output=True, text=True).stdout.split("(")[0].strip()
    else:
        found = re.search(r"/MSVC/([\d.]+)/", program)
        if not found:
            sys.exit(f"cannot tell the linker's version: {program or said}")
        version = f"link.exe {found.group(1)}"
    config = os.path.join(os.path.dirname(cc), "clang.cfg")
    if os.path.exists(config):
        own = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(cc))), "opfg")
        made = [config] + sorted(glob.glob(os.path.join(own, "include", "*.h"))) + [os.path.join(own, "opfg_rt.c")]
        return version, "opfg " + hashlib.sha256(b"".join(lf(f) for f in made)).hexdigest()
    line = " ".join(words)
    parts = [(name, re.search(pattern, line)) for name, pattern in (("msvc", r"/MSVC/([\d.]+)/lib"), ("sdk", r"/Lib/([\d.]+)/ucrt"))]
    return version, " ".join(f"{name} {found.group(1) if found else '?'}" for name, found in parts)


def build_id(g, p, env, files):
    """(the id, the lines it is the hash of). Two libraries with one id were made from the same program by the
    same recompiler and compiler with the same hand-written functions: what two players compare before a match."""
    lines = [
        "opfg build id 2",
        f"title {g['title_id']:016X}",
        f"program {program_of(p['code'])[1]}",
        *recompiler_version(),
    ]
    version = subprocess.run([env["CC"], "--version"], check=True, capture_output=True, text=True).stdout
    lines.append(f"compiler {version.splitlines()[0].strip()}")
    program, runtime = linker(env["CC"])
    lines += [f"linker {program}", f"runtime {runtime}"]
    lines += [f"override {os.path.basename(f)} {hashlib.sha256(lf(f)).hexdigest()}" for f in files]
    return hashlib.sha256(("\n".join(lines) + "\n").encode()).hexdigest()[:16], lines


def stamp_of(p):
    lib = library(p)
    return os.path.splitext(lib)[0] + ".buildid" if lib else None


def read_stamp(p):
    try:
        with open(stamp_of(p), encoding="utf-8") as f:
            return json.load(f)["id"]
    except (OSError, TypeError, ValueError, KeyError):
        return None


def overridden(files):
    """The addresses the files replace, as 3dsrecomp reads the marks (Thumb bit dropped)."""
    found = set()
    for f in files:
        if f.endswith(".c"):
            for m in re.finditer(r"\bRECOMP_OVERRIDE\s*\(\s*(0[xX][0-9A-Fa-f]+|\d+)\s*\)", lf(f).decode("utf-8", "replace")):
                found.add(int(m.group(1), 0) & ~1)
    return found


def step_recomp(a):
    g, p = paths(a)
    env = recomp_env(a)
    files = override_files(a)
    bid, lines = build_id(g, p, env, files)
    if library(p) and not a.force:
        have = read_stamp(p)
        if have == bid:
            print(f"the library in {p['recomp']} is current: build id {bid}")
            return
        print(f"the library in {p['recomp']} was made from other inputs (build id {have or 'none'}, now {bid}): "
              f"building it again")
    # what 3dsrecomp is given: copies of the .c files, and one more that puts the build id into the library
    stage = os.path.join(p["recomp"], "overrides-in")
    shutil.rmtree(stage, ignore_errors=True)
    os.makedirs(stage)
    os.makedirs(os.path.join(p["recomp"], "hand"), exist_ok=True)
    for f in files:
        # 3dsrecomp copies the .c files into <out>\hand and compiles them there: headers have to be there too
        shutil.copyfile(f, os.path.join(stage if f.endswith(".c") else os.path.join(p["recomp"], "hand"), os.path.basename(f)))
    with open(os.path.join(stage, "opfg_build_id.c"), "w", encoding="ascii", newline="\n") as f:
        f.write("/* written by tools\\build\\build.py: which build this library is, see docs\\BUILD.md */\n"
                '#include "recomp.h"\n'
                f'RECOMP_EXPORT const char opfg_build_id[] = "{bid}";\n')
    if files:
        print("overrides:", ", ".join(os.path.basename(f) for f in files))
    exe = recompiler()
    # a library of other inputs goes first: a build stopped halfway leaves none, not an old one
    for old in (library(p), stamp_of(p)):
        if old and os.path.exists(old):
            os.remove(old)
    run([exe, "analyze", p["code"]], env=env)
    run([exe, "build", p["code"], p["recomp"], "--overrides", stage], env=env)
    lib = library(p)
    with open(lib, "rb") as f:
        digest = hashlib.sha256(f.read()).hexdigest()
    import ctypes
    inside = (ctypes.c_char * 17).in_dll(ctypes.CDLL(lib), "opfg_build_id").value.decode()
    if inside != bid:
        sys.exit(f"the library says build id {inside}, expected {bid}")
    with open(stamp_of(p), "w", encoding="utf-8", newline="\n") as f:
        json.dump({"id": bid, "made_of": lines, "library_sha256": digest}, f, indent=1)
        f.write("\n")
    print(f"build id {bid} (in the library as opfg_build_id, and in {stamp_of(p)})")


def step_verify(a):
    _g, p = paths(a)
    exe = recompiler()
    out = subprocess.run([exe, "verify", p["code"], library(p), str(a.verify_count)], check=True, capture_output=True,
                         text=True, env=recomp_env(a)).stdout
    head = [line for line in out.splitlines() if "mismatched" in line or "instructions" in line]
    print("\n".join(head))
    if any(" 0 mismatched" not in line for line in head if "mismatched" in line):
        # an override that does something else than the function it replaces is a mismatch by design
        # (3dsrecomp docs/overrides.md): those are named and let through, anything else fails the step
        replaced = overridden(override_files(a))
        named = {int(m.group(1), 16) & ~1 for m in re.finditer(r"^  \S+ ([0-9A-F]{8})\b", out, re.M)}
        if named and named <= replaced:
            print("mismatched only at overridden functions: " + ", ".join(f"0x{x:08X}" for x in sorted(named)))
            return
        print(out)
        sys.exit("verify: recompiled code and the interpreter disagree")


def english_made_of(a, dumps):
    """a hash of what the English files are made of: our text, the tools that make them, the dumps"""
    made = hashlib.sha256()
    for folder in (os.path.join(ROOT, "text", "en"), os.path.join(ROOT, "tools", "formats")):
        for f in sorted(glob.glob(os.path.join(folder, "*.txt")) + glob.glob(os.path.join(folder, "*.py"))):
            made.update(os.path.basename(f).encode() + b"\0" + lf(f))
    made.update(json.dumps([[os.path.abspath(f), os.path.getsize(f)] for f in dumps if f]).encode())
    return made.hexdigest()


def step_english(a):
    """the English files in build\\<game>\\english, from this player's own dumps (a package; in the repository
    tools\\formats is run by hand, docs\\BUILD.md)"""
    out, g = build_dir(a), GAMES[a.game]
    target, stamp = os.path.join(out, "english"), os.path.join(out, "english", "made-of.txt")
    with open(os.path.join(out, "game", "made-from.json"), encoding="utf-8") as f:
        base, update = (row[0] for row in json.load(f))
    other = [a.dbz, a.dbz_update] if a.game == "op-jp" and a.dbz and a.dbz_update else None  # the cross battle's cards
    given = [base, update] + (other or []) + [a.usa]
    for f in given:
        if f and not os.path.exists(f):
            sys.exit(f"refused: {f} is not there any more.")
    made = english_made_of(a, given)
    # (the folder of Dragon Ball's stage pictures is asked for by the launcher: without it the files are made again)
    pictures = not other or os.path.isdir(os.path.join(target, f"{g['title_id']:016X}", "cross-stage-pictures"))
    if os.path.exists(stamp) and pictures and not a.force:
        with open(stamp, encoding="ascii") as f:
            if f.read().strip() == made:
                print("the English files are current")
                return
    work, part = os.path.join(out, "unpacked"), target + ".part"
    for folder in (work, part):
        shutil.rmtree(folder, ignore_errors=True)
    tools = os.path.join(ROOT, "tools")

    def unpack(source, *where):
        folder = os.path.join(work, *where)
        run([*PYTHON, os.path.join(tools, "rom", "extract.py"), source, folder], stdout=subprocess.DEVNULL)

    unpack(base, a.game, "base")
    unpack(update, a.game, "update")
    flag = "--op" if a.game == "op-jp" else "--dbz-jp"
    words = [flag, os.path.join(work, a.game)]
    if other:
        unpack(other[0], "dbz-jp", "base")
        unpack(other[1], "dbz-jp", "update")
    if a.usa:
        unpack(a.usa, "dbz-usa", "base")
        words += ["--dbz-usa", os.path.join(work, "dbz-usa")]
    formats = os.path.join(tools, "formats")
    run([*PYTHON, os.path.join(formats, "build_english.py"), *words, "--out", part])
    if a.game == "dbz-jp" and a.usa:
        run([*PYTHON, os.path.join(formats, "dbz_english.py"), *words, "--out", part])
    if other:
        # (and Dragon Ball's other stages for a cross battle, with their names: the USA dump's English when it is here)
        usa = ["--dbz-usa", os.path.join(work, "dbz-usa")] if a.usa else []
        run([*PYTHON, os.path.join(formats, "cross_cards.py"), "--dbz-jp", os.path.join(work, "dbz-jp"), *usa, "--out", part])
        # the cross select prices Dragon Ball's assists by that game's own table (make_play.py)
        for place in ("update", "base"):
            costs = os.path.join(work, "dbz-jp", place, "c0", "romfs", "data_n3ds", "DBZ_AllCharRatioList_JP.dat")
            if os.path.isfile(costs):
                folder = os.path.join(part, f"{g['title_id']:016X}", "romfs", "data_n3ds")
                os.makedirs(folder, exist_ok=True)
                shutil.copy2(costs, folder)
                break
    with open(os.path.join(part, "made-of.txt"), "w", encoding="ascii", newline="\n") as f:
        f.write(made + "\n")
    shutil.rmtree(target, ignore_errors=True)
    os.replace(part, target)


def step_tidy(a):
    """what only the build needed: the C, the objects, the unpacked dumps"""
    _g, p = paths(a)
    out, before = build_dir(a), 0
    stay = {library(p), stamp_of(p)}
    gone = [os.path.join(out, name) for name in ("unpacked", "no-hints", "english.part")]
    gone += [f for f in glob.glob(os.path.join(p["recomp"], "*")) if f not in stay and not f.endswith(".hints")]
    for path in gone:
        if os.path.isdir(path):
            before += sum(os.path.getsize(os.path.join(b, n)) for b, _d, names in os.walk(path) for n in names)
            shutil.rmtree(path)
        elif os.path.exists(path):
            before += os.path.getsize(path)
            os.remove(path)
    print(f"deleted {before / 1e6:.0f} MB that only the build needed")


STEPS = {"tools": step_tools, "images": step_images, "recomp": step_recomp, "verify": step_verify,
         "english": step_english, "tidy": step_tidy}


def main():
    sys.stdout.reconfigure(errors="replace")  # a folder's name the console has no letters for
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--game", default="op-jp", choices=sorted(GAMES))
    ap.add_argument("--step", choices=sorted(STEPS))
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--repin", action="store_true")
    ap.add_argument("--dumps")
    ap.add_argument("--base", help="the game's dump, under any name (.3ds, .cci or .cia, decrypted)")
    ap.add_argument("--update", help="the update's .cia, under any name (decrypted)")
    ap.add_argument("--dbz", help="for op-jp: Dragon Ball Z: Extreme Butoden (Japan), for the cross battle's cards (step english)")
    ap.add_argument("--dbz_update", "--dbz-update", help="and its update 1.6.0")
    ap.add_argument("--usa", help="Dragon Ball Z: Extreme Butoden (USA), for the official English (step english)")
    ap.add_argument("--llvm", help="another compiler's bin folder")
    ap.add_argument("--full-llvm", action="store_true", help="the whole LLVM with Visual Studio's runtime, as before round 27")
    ap.add_argument("--zakuro")
    ap.add_argument("--overrides", help="a folder of hand-written C (or one file) for 3dsrecomp's --overrides")
    ap.add_argument("--no-overrides", action="store_true", help="build without the repository's overrides")
    ap.add_argument("--build", help="another build folder in place of build\\<game> (images, generated C, library)")
    ap.add_argument("--out", help="the folder the recompiled library is written to (else build\\<game>\\recomp)")
    ap.add_argument("--verify-count", type=int, default=5000)
    a = ap.parse_args()
    everything = ["images", "recomp", "verify", "english", "tidy"] if package() else ["tools", "images", "recomp", "verify"]
    for name in ([a.step] if a.step else everything):
        print(f"== {name}", flush=True)
        STEPS[name](a)
    _g, p = paths(a)
    print(f"done. library: {library(p)}, build id {read_stamp(p)}")


if __name__ == "__main__":
    main()

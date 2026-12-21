r"""The player package tried as on a stranger's PC, on this one.

    python -I tools\build\package_test.py --work <an empty folder> --pictures <folder> [--dumps <folder>]
        [--only make,refuse,stop,build,again,fight,match] [--keep]

Every program of the package runs with Windows' own folders alone in PATH and no variable of a Python, Rust, LLVM or
Visual Studio, with settings, APPDATA, LOCALAPPDATA and TEMP of its own, from a folder with a space and letters that
are not English. The dumps are the owner's, only read.

    make     the package (make_package.py), with its check that nothing of the games is in it
    refuse   Build game in the launcher with a wrong file in each place: the sentence it shows
    stop     a build, the launcher killed in the middle of the recompiling: nothing it started is left running
    build    the build from what that left, to the end: the time, the disk at its peak and after, the build id of dist\
    again    the same once more with nothing changed: how long, and that no file of the game is made again
    fight    dist\Play One Piece.cmd of the package, by key presses to a fight against the computer
    match    online_test.py: a Casual match, the package's game and client against this checkout's
"""
import argparse
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
import build  # noqa: E402

ODD = "Zoé's PC ワンピ"
PARTS = ("make", "refuse", "stop", "build", "again", "fight", "match")
FIGHT_KEYS = ("1560:START,1800:START,2040:DOWN,2060:DOWN,2100:A,2280:A,2500:DOWN,2540:R,2600:A,2660:Y,2720:DOWN,2780:B,"
              "2850:A,2910:START,3030:A,3270:DOWN,3310:A,3370:START,3460:A,3860:DOWN,3920:A")


def size(folder):
    total = 0
    for base, _dirs, names in os.walk(folder):
        for name in names:
            try:
                total += os.path.getsize(os.path.join(base, name))
            except OSError:
                pass  # gone meanwhile
    return total


class Test:
    def __init__(self, a):
        self.a, self.failed = a, []
        self.work = os.path.abspath(a.work)
        self.home = os.path.join(self.work, ODD)
        self.package = os.path.join(self.home, "Ohera Online")
        self.pictures = os.path.abspath(a.pictures)
        dumps = lambda game: {part: os.path.join(a.dumps, build.GAMES[game][part]) for part in ("base", "update")}
        usa = glob.glob(os.path.join(a.dumps, "Dragon Ball Z - Extreme Butoden (USA)", "*.cci"))
        self.one, self.two, self.usa = dumps("op-jp"), dumps("dbz-jp"), usa[0] if usa else ""

    def fail(self, text):
        self.failed.append(text)
        print("  FAILED:", text, flush=True)

    def env(self, **more):
        system = os.environ["SystemRoot"]
        keep = ("SystemRoot", "SystemDrive", "windir", "ComSpec", "PATHEXT", "NUMBER_OF_PROCESSORS", "PROCESSOR_ARCHITECTURE", "OS")
        env = {name: os.environ[name] for name in keep if name in os.environ}
        own = os.path.join(self.home, "profile")
        for name in ("APPDATA", "LOCALAPPDATA", "TEMP"):
            os.makedirs(os.path.join(own, name), exist_ok=True)
            env[name] = os.path.join(own, name)
        env.update(PATH=f"{system}\\System32;{system}", TMP=env["TEMP"], USERPROFILE=own, USERNAME="player",
                   OPFG_CLIENT_FILE=os.path.join(own, "client.txt"), OPFG_TEST_BUILD_QUIT="1", **more)
        return env

    def launcher(self, name, base, update, **slots):
        """the package's launcher with its Build game page at work; pictures as <name>-build-<step>.png"""
        self.config = os.path.join(self.home, "profile", "opfg-launcher.ini")
        shots = os.path.join(self.home, "shots", name)
        os.makedirs(os.path.dirname(self.config), exist_ok=True)
        with open(self.config, "w", encoding="utf-8") as f:
            f.write("[server]\nauto_connect=false\n[games]\n" + "".join(
                f"op\\dump_{key}={path.replace(chr(92), '/')}\n" for key, path in slots.items()))
        return subprocess.Popen([os.path.join(self.package, "Ohera Online.exe"), "--config", self.config, "--game", "op", "--page", "build",
                                 "--snap-dir", shots, "--build-base", base, "--build-update", update], env=self.env(), cwd=self.home,
                                stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL), shots

    def take(self, shots, name):
        os.makedirs(self.pictures, exist_ok=True)
        for path in sorted(glob.glob(os.path.join(shots, "*.png")), key=os.path.getmtime):
            shutil.copy2(path, os.path.join(self.pictures, f"{name}-{os.path.basename(path)}"))

    def log(self):
        try:
            with open(os.path.join(os.path.dirname(self.config), "opfg-launcher.log"), encoding="utf-8", errors="replace") as f:
                return f.read()
        except OSError:
            return ""

    def running(self):
        """programs that run out of the package"""
        said = subprocess.run(["powershell", "-NoProfile", "-Command", "[Console]::OutputEncoding=[Text.Encoding]::UTF8; "
                               "Get-Process | Where-Object { $_.Path } | ForEach-Object { $_.Path }"], capture_output=True).stdout.decode("utf-8", "replace")
        return [line for line in said.splitlines() if line.lower().startswith(self.package.lower())]

    def make(self):
        done = subprocess.run([sys.executable, "-I", os.path.join(HERE, "make_package.py"), "--out", self.package], capture_output=True,
                              text=True, errors="replace")
        print("  " + "\n  ".join((done.stdout + done.stderr).strip().splitlines()[-12:]))
        if done.returncode:
            self.fail("the package was not made")
            return
        # what a stranger finds first: the name, the licences, the version
        for name in ("Ohera Online.exe", "NOTICE.txt", "README.md", "LICENSE", "VERSION.txt", "package.json",
                     os.path.join("licenses", "Rust crates.txt"), os.path.join("licenses", "LLVM.txt")):
            if not os.path.exists(os.path.join(self.package, name)):
                self.fail(f"{name} is not in the package")
        with open(os.path.join(ROOT, "launcher", "CMakeLists.txt"), encoding="utf-8") as f:
            version = re.search(r"project\([^)]*VERSION ([\d.]+)", f.read()).group(1)  # the launcher's, as make_package's
        with open(os.path.join(self.package, "package.json"), encoding="utf-8") as f:
            if json.load(f).get("version") != version:
                self.fail(f"the package's version is not {version}")

    def refuse(self):
        short = os.path.join(self.home, "kaputt é.3ds")
        with open(self.one["base"], "rb") as source, open(short, "wb") as f:
            f.write(source.read(40_000_000))
        for name, base, update, more, says in (
                ("wrong-no-update", self.one["base"], self.one["base"], {}, "not One Piece's update 1.1.0"),
                ("wrong-other-game", self.two["base"], self.one["update"], {}, "not the game One Piece"),
                ("wrong-cut-short", short, self.one["update"], {}, "is cut short"),
                ("wrong-half-dragon-ball", self.one["base"], self.one["update"], {"dbz": self.two["base"]}, "belong together")):
            process, shots = self.launcher(name, base, update, **more)
            try:
                code = process.wait(120)
            except subprocess.TimeoutExpired:
                process.kill()
                code = None
            self.take(shots, name)
            found = re.findall(r"refused: (.*)", self.log())
            print(f"  {name}: {found[-1] if found else 'nothing said'}")
            if code != 3 or not found or says not in found[-1]:
                self.fail(f"{name}: exit {code}, wanted a sentence with `{says}`")
            if glob.glob(os.path.join(self.package, "build", "*", "recomp", "*.dll")):
                self.fail(f"{name}: a library was made")
        os.remove(short)

    def right(self, name):
        return self.launcher(name, self.one["base"], self.one["update"], usa=self.usa, dbz=self.two["base"], dbz_update=self.two["update"])

    def stop(self):
        process, shots = self.right("stopped")
        recomp = os.path.join(self.package, "build", "op-jp", "recomp")
        end = time.monotonic() + 400
        while len(glob.glob(os.path.join(recomp, "*.o"))) < 40:
            if time.monotonic() > end or process.poll() is not None:
                process.kill()
                return self.fail("the build did not come to the compiling")
            time.sleep(0.2)
        process.kill()
        process.wait()
        time.sleep(2)
        left = self.running()
        self.take(shots, "stopped")
        print(f"  the launcher was killed with {len(glob.glob(os.path.join(recomp, '*.o')))} of 181 objects there; running of it: {left or 'nothing'}")
        if left:
            self.fail("programs of the build still run")
        if glob.glob(os.path.join(recomp, "*.dll")):
            self.fail("a library is there after a stopped build")

    def build(self):
        empty, peak, stop = size(self.package), [0], threading.Event()

        def watch():
            while not stop.wait(1.0):
                peak[0] = max(peak[0], size(self.package))

        threading.Thread(target=watch, daemon=True).start()
        begin = time.monotonic()
        process, shots = self.right("build")
        try:
            code = process.wait(1500)
        except subprocess.TimeoutExpired:
            process.kill()
            code = None
        took = time.monotonic() - begin
        stop.set()
        self.take(shots, "build")
        after = size(self.package)
        print(f"  exit {code} after {took:.0f} s; the package {empty / 1e6:.0f} MB before, {peak[0] / 1e6:.0f} at its peak, {after / 1e6:.0f} after")
        if code != 0:
            print(self.log()[-1500:])
            return self.fail("the build did not end well")
        ids = []
        for root in (self.package, ROOT):
            with open(glob.glob(os.path.join(root, "build", "op-jp", "recomp", "*.buildid"))[0], encoding="utf-8") as f:
                ids.append(json.load(f))
        print(f"  build id {ids[0]['id']}, this checkout's {ids[1]['id']}; the libraries are "
              + ("the same byte for byte" if ids[0]["library_sha256"] == ids[1]["library_sha256"] else "not the same bytes"))
        if ids[0]["id"] != ids[1]["id"]:
            self.fail("another build id: " + " | ".join(sorted(set(ids[0]["made_of"]) ^ set(ids[1]["made_of"]))))

    def again(self):
        of = lambda: {f: os.stat(f).st_mtime_ns for part in ("game", "code", "recomp", "english")
                      for f in glob.glob(os.path.join(self.package, "build", "op-jp", part, "**"), recursive=True) if os.path.isfile(f)}
        before, begin = of(), time.monotonic()
        process, shots = self.right("again")
        code = process.wait(600)
        took, after = time.monotonic() - begin, of()
        self.take(shots, "again")
        # a running game writes its .hints (the launcher's title picture is a run of the game), the build never reads it
        changed = [os.path.relpath(f, self.package) for f in set(before) | set(after)
                   if before.get(f) != after.get(f) and not f.endswith(".hints")]
        print(f"  exit {code} after {took:.0f} s; files made again: {changed or 'none'}")
        if code != 0 or changed:
            self.fail("a second run with nothing changed did something")

    def fight(self):
        data = os.path.join(self.package, "dist", "op-jp", "appdata", "zakuro")
        shots = os.path.join(self.home, "shots", "fight")
        os.makedirs(shots)
        process = subprocess.Popen([os.environ["ComSpec"], "/c", os.path.join(self.package, "dist", "Play One Piece.cmd")], cwd=self.home,
                                   env=self.env(OPFG_TEST_INPUT=FIGHT_KEYS, OPFG_SHOT_DIR=shots, OPFG_SHOT_AT="1700,2250,2560,6600,7200",
                                                OPFG_PLAY_ARGS="--mute"),
                                   stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        process.wait(60)
        log, end = "", time.monotonic() + 200
        while time.monotonic() < end and not (re.search(r"the game shows Fight", log) and len(glob.glob(os.path.join(shots, "*"))) >= 5):
            time.sleep(1)
            try:
                with open(os.path.join(data, "zakuro.log"), encoding="utf-8", errors="replace") as f:
                    log = f.read()
            except OSError:
                pass
        subprocess.run(["powershell", "-NoProfile", "-Command", "Get-Process zakuro -ErrorAction SilentlyContinue | Where-Object "
                        f"{{ $_.Path -like '*Ohera Online\\app\\zakuro.exe' }} | Stop-Process -Force"], stdin=subprocess.DEVNULL)
        self.take(shots, "fight")
        for path in glob.glob(os.path.join(shots, "*")):
            if not path.endswith(".png"):
                shutil.copy2(path, os.path.join(self.pictures, "fight-" + os.path.basename(path)))
        shows = re.findall(r"the game shows (\w+)", log)
        print("  the game showed:", " > ".join(shows))
        if "Fight" not in shows:
            self.fail("the game did not come to a fight")
        if "recompiled" not in log:
            self.fail("nothing in the log says that it ran on the recompiled code")

    def match(self):
        done = subprocess.run([sys.executable, "-I", os.path.join(HERE, "online_test.py"), "--client", os.path.join(ROOT, "build", "try-online", "client"),
                               "--kinds", "casual", "--package", self.package, "--shots", "--shot-dir", os.path.join(self.pictures, "match")],
                              capture_output=True, text=True, errors="replace")
        lines = done.stdout.strip().splitlines()
        print("  " + "\n  ".join(line[:200] for line in lines if re.search(r"result|RESULT|build=|mods=|FAILED|PASSED|same", line))[-3000:])
        if done.returncode:
            self.fail("online_test.py: " + (done.stderr.strip().splitlines() or lines or ["?"])[-1][:300])


def main():
    sys.stdout.reconfigure(errors="replace", line_buffering=True)
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--work", required=True)
    p.add_argument("--pictures", required=True)
    p.add_argument("--dumps", default=os.environ.get("OPFG_DUMPS") or r"<your dumps folder>")
    p.add_argument("--only", default=",".join(PARTS))
    p.add_argument("--keep", action="store_true", help="leave the package and its game (they hold the game: delete them after use)")
    a = p.parse_args()
    busy = subprocess.run(["tasklist", "/FI", "IMAGENAME eq zakuro.exe", "/NH"], capture_output=True, text=True).stdout
    if "zakuro.exe" in busy:
        sys.exit("a zakuro.exe is running: not started")
    test = Test(a)
    os.makedirs(test.home, exist_ok=True)
    try:
        for part in a.only.split(","):
            print(part)
            getattr(test, part)()
    finally:
        if not a.keep:
            shutil.rmtree(test.home, ignore_errors=True)
    print("package test:", "FAILED: " + "; ".join(test.failed) if test.failed else "PASSED")
    return 1 if test.failed else 0


if __name__ == "__main__":
    sys.exit(main())

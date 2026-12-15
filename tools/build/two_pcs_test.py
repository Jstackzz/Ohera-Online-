r"""The folder for two PCs (make_two_pcs.py), played on this PC alone: Host.cmd and Join.cmd from two folders, the second
one a copy of "OPFG for the other PC" as it would be copied to the other PC, on 127.0.0.1.

    python -I tools\build\two_pcs_test.py --work <folder that is not there>

Twice: one match to its end, where both windows have to say SAME FIGHT with one check code; then with a bit of the
Join game's memory flipped at frame 300 (OPFG_TEST_DESYNC), where both have to say NOT THE SAME FIGHT and the same
frame. The games are muted and play by themselves. Both folders are deleted at the end unless --keep.
"""
import argparse
import ctypes
import glob
import os
import re
import shutil
import subprocess
import sys
import time
import types

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pad  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
OTHER = "OPFG for the other PC"


class Side:
    def __init__(self, name, command, data, extra):
        self.name, self.who, self.data = name, name, data
        env = {key: value for key, value in os.environ.items() if not key.startswith(("OPFG_", "OP_NET"))}
        # the PC the folder is for has neither Visual Studio's nor Git's or Rust's programs in its path
        env.update(PATH=r"C:\Windows\System32;C:\Windows;C:\Windows\System32\WindowsPowerShell\v1.0", OPFG_KIT_TEST="1",
                   OPFG_TEST_KEYS="1", OPFG_PLAY_ARGS="--mute", **extra)
        for old in glob.glob(os.path.join(data, "sessions", "*")):
            shutil.rmtree(old, ignore_errors=True)
        self.log = os.path.join(data, "..", f"{name}.txt")
        os.makedirs(os.path.dirname(os.path.abspath(self.log)), exist_ok=True)
        self.out = open(self.log, "wb")
        self.process = subprocess.Popen(["cmd.exe", "/c", command, "-Address", "127.0.0.1"], env=env, stdin=subprocess.DEVNULL,
                                        stdout=self.out, stderr=subprocess.STDOUT, creationflags=subprocess.CREATE_NO_WINDOW)

    def session(self):
        found = sorted(glob.glob(os.path.join(self.data, "**", "status.txt"), recursive=True), key=os.path.getmtime)
        return os.path.dirname(found[-1]) if found else None

    def read(self, name):
        try:
            with open(os.path.join(self.session() or "", name), encoding="utf-8", errors="replace") as f:
                return f.read()
        except OSError:
            return ""

    def status(self):
        # (without what a status says for the launcher's pairing)
        return re.sub(r" (state|mods|app|cross)=\S+", "", self.read("status.txt").strip())

    def game_log(self):
        return self.read("game.log")

    def keys(self, presses):
        path = os.path.join(self.session(), "keys.txt")
        with open(path + ".new", "w", encoding="ascii") as f:
            f.write(f"keys seq={presses}\n")
        os.replace(path + ".new", path)

    def text(self):
        with open(self.log, encoding="utf-8", errors="replace") as f:
            return f.read()


def wait(what, seconds, done):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        if done():
            print("  " + what, flush=True)
            return
        time.sleep(0.2)
    raise AssertionError(f"not within {seconds} s: {what}")


def close_windows(pids):
    """WM_CLOSE to the games' windows, as their player closes them"""
    user32 = ctypes.windll.user32

    @ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
    def each(window, _):
        pid = ctypes.c_ulong()
        user32.GetWindowThreadProcessId(ctypes.c_void_p(window), ctypes.byref(pid))
        if pid.value in pids and user32.IsWindowVisible(ctypes.c_void_p(window)):
            user32.PostMessageW(ctypes.c_void_p(window), 0x0010, 0, 0)
        return True
    user32.EnumWindows(each, 0)


def games(folders):
    """the zakuro.exe and OPFGOnline.exe that run out of these folders: {pid: path}"""
    said = subprocess.run(["powershell", "-NoProfile", "-Command", "Get-Process zakuro,OPFGOnline -ErrorAction SilentlyContinue | "
                           "ForEach-Object { \"$($_.Id) $($_.Path)\" }"], capture_output=True, text=True).stdout
    found = dict(line.split(" ", 1) for line in said.splitlines() if " " in line)
    return {int(pid): path for pid, path in found.items() if any(path.lower().startswith(f.lower()) for f in folders)}


def play(host_folder, join_folder, fault):
    print("a bit flipped in the Join game at frame 300" if fault else "one match", flush=True)
    both = [Side("host", os.path.join(host_folder, "Host.cmd"), os.path.join(host_folder, "host", "data"), {"OPFG_TEST_LOCAL": "mash:11"})]
    try:
        wait("the host shows its address", 60, lambda: "this address:  127.0.0.1" in both[0].text())
        both.append(Side("join", os.path.join(join_folder, "Join.cmd"), os.path.join(join_folder, "data"),
                         {"OPFG_TEST_LOCAL": "mash:22", **({"OPFG_TEST_DESYNC": "300"} if fault else {})}))
        a, b = both
        wait("both games at the main menu", 240, lambda: all(p.status() == "away" for p in both))
        for p in both:
            wait(f"{p.name} is signed in", 60, lambda: '"signed_in"' in p.read("ui.json"))
            p.keys("10:DOWN,40:A")
        wait("both on the online menu", 60, lambda: all(p.status() == "ready" for p in both))
        time.sleep(2.5)
        for p in both:
            p.keys("10:A")
        wait("both on the select for training", 60, lambda: all(p.status().startswith("ready at=select") for p in both))
        hands = [types.SimpleNamespace(who=p.name, log=p.game_log, keys=p.keys, status=p.status) for p in both]
        for hand, fighter in zip(hands, (0, 1)):
            pad.run(hand, pad.Picker(hand, [fighter], 0))
        wait("they found each other in training", 60, lambda: all(re.search(r'"state":\s*"found"', p.read("ui.json")) for p in both))
        time.sleep(1)
        for hand in hands:
            pad.run(hand, pad.Answer(hand, "accept"))
        wait("the select with the clock", 60, lambda: all("picking=1" in p.status() for p in both))
        for hand in hands:
            pad.run(hand, pad.Picker(hand, None, 1))
        wait("the fight", 150, lambda: all(p.status().startswith("in_match") for p in both))
        wait("the desync on both" if fault else "a result on both", 260,
             lambda: all(("status: desync" if fault else "status: result") in p.read("game.log") for p in both))
        time.sleep(4)
        close_windows(games([host_folder, join_folder]))
        wait("both windows end", 60, lambda: all(p.process.poll() is not None for p in both))
    finally:
        for pid in games([host_folder, join_folder]):
            subprocess.run(["taskkill", "/F", "/PID", str(pid)], capture_output=True)
        for p in both:
            try:
                p.process.wait(20)
            except subprocess.TimeoutExpired:
                subprocess.run(["taskkill", "/F", "/T", "/PID", str(p.process.pid)], capture_output=True)
            p.out.close()
            print("\n".join(f"    {p.name}: {line}" for line in p.text().splitlines() if line.strip()), flush=True)
    want = r"NOT THE SAME FIGHT: match 1 differs from frame (\d+) on" if fault else r"SAME FIGHT on both PCs: match 1, \d+ frames, check code (\w+)\."
    said = [re.findall(want, p.text()) for p in both]
    assert said[0] and said[0] == said[1], f"the two windows do not say the same: {said}"
    assert [p.process.returncode for p in both] == ([1, 1] if fault else [0, 0]), "the exit codes"
    print(f"  both windows say it, {'frame' if fault else 'code'} {said[0][0]}\n", flush=True)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--work", required=True, help="where the two folders go; it must not be there")
    p.add_argument("--keep", action="store_true")
    a = p.parse_args()
    work = os.path.abspath(a.work)
    if os.path.exists(work):
        sys.exit(f"{work} is there already")
    host, join = os.path.join(work, "this PC"), os.path.join(work, "the other PC", OTHER)
    passed = False
    try:
        subprocess.run([sys.executable, "-I", os.path.join(HERE, "make_two_pcs.py"), "--out", host], check=True)
        shutil.copytree(os.path.join(host, OTHER), join)
        play(host, join, False)
        play(host, join, True)
        passed = True
    except AssertionError as error:
        print(f"  FAILED: {error}")
    finally:
        if not a.keep:
            time.sleep(1)
            shutil.rmtree(work, ignore_errors=True)  # (copies only: no link is in it)
            print("deleted" if not os.path.exists(work) else f"still there: {work}")
    print(f"two PCs test: {'PASSED' if passed else 'FAILED'}")
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())

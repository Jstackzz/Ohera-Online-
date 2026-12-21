#!/usr/bin/env python3
"""The game goes to Grand Online while the launcher is open (docs\\LAUNCHER.md 4.8, "With the launcher open").

The launcher's home PLAY starts the game as single player (OPFG_TEST_PLAY_HOME=1 --play op). The game then takes
Grand Online by itself and starts the online client with --attach; the client finds the launcher's lock and hands
the game to the launcher (AttachLink), which serves it: online.txt says `ready`, ui.json is the launcher's and signed in.

    python -I launcher\\tools\\attach_test.py --launcher build\\launcher
    python -I launcher\\tools\\attach_test.py --launcher build\\launcher --real "...\\dist\\Play One Piece.cmd"

Without --real the game is a stand-in whose child process plays the game (the real game is a child of its play
file's cmd.exe, so the launcher's check of the process tree is the same). With --real it is the play build's game
on a new data folder, its presses by the game's frame (OPFG_TEST_INPUT, as tools\\build\\online_test.py --alone),
which then shows its online menu: status.txt `ready`.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import e2e  # noqa: E402  the settings file and the test server

PORT = 7951  # not the other tests' 7877 and up, nor try_online's 7948

STANDIN = r'''
import os, subprocess, sys, time, json
if not os.environ.get("ATTACH_CHILD"):  # the play file: the game is its child
    sys.exit(subprocess.call([sys.executable, "-I", __file__], env=dict(os.environ, ATTACH_CHILD="1")))
named = dict(line.split("=", 1) for line in open(os.environ["OPFG_CLIENT_FILE"], encoding="utf-8").read().splitlines() if "=" in line)
time.sleep(2)  # single player first, then Grand Online
session = os.path.join(named["sessions"], time.strftime("op-%Y%m%d-%H%M%S-alone"))
os.makedirs(session)
subprocess.Popen([named["online"], "--attach", session, "--pid", str(os.getpid()), "--play", "op", "--config", named["config"]],
                 stdout=open(os.path.join(session, "client-out.txt"), "w"), stderr=subprocess.STDOUT)
end = time.time() + 40
while time.time() < end:
    try:
        line = open(os.path.join(session, "online.txt"), encoding="utf-8").read().strip()
    except OSError:
        line = ""
    if line.startswith(("ready", "error")):
        break
    time.sleep(0.2)
if line == "ready":
    with open(os.path.join(session, "status.txt"), "w") as f:
        f.write("ready\n")
time.sleep(20)
'''


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--launcher", required=True, help="the built launcher's folder (Ohera Online.exe, OPFGOnline.exe)")
    p.add_argument("--real", help="the play build's dist\\Play One Piece.cmd: the real game in place of the stand-in")
    p.add_argument("--work", help="the run's folder (default: a new temporary one, deleted after)")
    p.add_argument("--visible", action="store_true", help="the launcher's window on screen")
    a = p.parse_args()
    launcher = os.path.abspath(a.launcher)
    work = os.path.abspath(a.work) if a.work else tempfile.mkdtemp(prefix="attach-test-")
    keep = bool(a.work)
    os.makedirs(os.path.join(work, "server"), exist_ok=True)
    procs: list[subprocess.Popen] = []
    ok = False
    try:
        subprocess.run([sys.executable, "-m", "server.makecert", "--out-dir", os.path.join(work, "server")],
                       cwd=e2e.REPO, check=True, capture_output=True)
        fp = subprocess.run([sys.executable, "-c", "import sys; from server.makecert import fingerprint_of_pem as f; "
                             "print(f(sys.argv[1]))", os.path.join(work, "server", "server-cert.pem")],
                            cwd=e2e.REPO, check=True, capture_output=True, text=True).stdout.strip()
        server = subprocess.Popen([sys.executable, "-m", "server", "--host", "127.0.0.1", "--port", str(PORT),
                                   "--udp-port", str(PORT + 1), "--db", os.path.join(work, "server", "t.sqlite"),
                                   "--allow-same-ip", "--log-file", os.path.join(work, "server", "server.log")],
                                  cwd=e2e.REPO, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                  creationflags=subprocess.CREATE_NO_WINDOW)
        procs.append(server)
        time.sleep(2)

        player = os.path.join(work, "player")
        cfg = os.path.join(player, "opfg-launcher.ini")
        sessions = os.path.join(player, "sessions")
        e2e.PORT = PORT
        e2e.REAL = a.real
        e2e.ini(cfg, fp, PORT + 10, pages=False)
        if a.real:  # the build the play file plays (its checkout's build\op-jp), not this checkout's
            with open(cfg, encoding="ascii") as f:
                text = f.read()
            folder = os.path.dirname(os.path.dirname(os.path.abspath(a.real))).replace("\\", "/")
            with open(cfg, "w", encoding="ascii") as f:
                f.write(text.replace("[games]\n", f"[games]\nop\\folder={folder}\n"))
        else:
            standin = os.path.join(work, "standin.py")
            with open(standin, "w", encoding="utf-8") as f:
                f.write(STANDIN)
            with open(cfg, encoding="ascii") as f:
                text = f.read()
            text = text.replace(e2e.FAKE.replace("\\", "/"), standin.replace("\\", "/"))
            with open(cfg, "w", encoding="ascii") as f:
                f.write(text)
        # the client file names this run's client, settings and sessions (a launcher with --config writes none)
        named = os.path.join(player, "client.txt")
        with open(named, "w", encoding="utf-8", newline="\n") as f:
            f.write(f"online={os.path.join(launcher, 'OPFGOnline.exe')}\nconfig={cfg}\nsessions={sessions}\n")
        env = dict(os.environ, OPFG_CLIENT_FILE=named, OPFG_DEV_PASSWORD="attach-password-123", OPFG_TEST_PLAY_HOME="1",
                   OPFG_NO_ART_GRAB="1")
        if not a.visible:
            env["QT_QPA_PLATFORM"] = "offscreen"
            env["QT_QPA_FONTDIR"] = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts")
        if a.real:
            data = os.path.join(player, "gamedata")
            os.makedirs(data)
            env["OPFG_PLAY_ARGS"] = f'--mute --data "{data}"'
            # a new save: the first boot's dialogs, then Down and A on the main menu (Grand Online), once
            env["OPFG_TEST_INPUT"] = "400:A,520:A,640:UP,700:A,1560:START,1800:START,2040:DOWN,2100:A"
            env["OPFG_TEST_INPUT_ONCE"] = "1"
        procs.append(subprocess.Popen([os.path.join(launcher, "Ohera Online.exe"), "--config", cfg, "--user",
                                       time.strftime("attach%H%M%S"), "--register", "--play", "op"], env=env))

        def session() -> str:
            found = sorted(d for d in os.listdir(sessions) if d.endswith("-alone")) if os.path.isdir(sessions) else []
            return os.path.join(sessions, found[-1]) if found else ""

        def read(name: str) -> str:
            try:
                with open(os.path.join(session(), name), encoding="utf-8") as f:
                    return f.read().strip()
            except OSError:
                return ""

        def until(test, seconds: float) -> bool:
            end = time.time() + seconds
            while time.time() < end:
                if test():
                    return True
                time.sleep(0.5)
            return False

        log = os.path.join(player, "opfg-launcher.log")
        print("the launcher's PLAY: single player, then Grand Online by the game")
        if not until(lambda: session() and read("online.txt").startswith(("ready", "error")), 300 if a.real else 60):
            print(f"FAIL: no online.txt ready or error (session {session() or 'none'})")
            return 1
        print(f"  {os.path.basename(session())}: online.txt {read('online.txt')!r}")
        if read("online.txt") != "ready":
            print("FAIL: the launcher did not take the game")
            return 1
        with open(log, encoding="utf-8", errors="replace") as f:
            lines = [line.rstrip() for line in f if "attach:" in line or "Grand Online" in line or "play: op" in line]
        print("\n".join("  " + line for line in lines))
        if not any("started from the home" in line for line in lines) or not any(": served" in line for line in lines):
            print("FAIL: the launcher's log has no home PLAY or no game it served")
            return 1
        ui = json.loads(read("ui.json") or "{}")
        account = ui.get("account", {})
        if not until(lambda: json.loads(read("ui.json") or "{}").get("account", {}).get("state") == "signed_in", 30):
            print(f"FAIL: ui.json's account is not signed in: {account}")
            return 1
        print("  ui.json: the launcher's, signed in")
        if a.real:
            # the game becomes the client's game (its netplay save and states are made on a new build: boots)
            if not until(lambda: read("status.txt").startswith("ready"), 400):
                print(f"FAIL: the game's online menu did not come up: status.txt {read('status.txt')!r}")
                return 1
            print(f"  status.txt {read('status.txt')!r}: the game's online menu is up")
        ok = True
        print("PASS")
        return 0
    finally:
        for p in reversed(procs):
            if p.poll() is None:
                p.terminate()  # the launcher's job takes the game with it
            try:
                p.wait(15)
            except subprocess.TimeoutExpired:
                p.kill()
        if not keep and ok:
            time.sleep(2)
            shutil.rmtree(work, ignore_errors=True)
        elif not keep:
            print(f"the run's files: {work}")


if __name__ == "__main__":
    sys.exit(main())

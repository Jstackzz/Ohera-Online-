r"""The game's online menu to play by hand, against a stand-in opponent on this PC: dist\Try Online Menu.cmd runs this.

    python -I tools\build\try_online.py                  the owner plays (one double-click on the .cmd)
    python -I tools\build\try_online.py --test main      the same code with player A pressed by script (keys.txt)
    python -I tools\build\try_online.py --test decline   A lets a match pass and declines the next: the search goes on
    python -I tools\build\try_online.py --test idle      nobody presses for A: nothing may move by itself
    python -I tools\build\try_online.py --test series    a Casual series: match, REMATCH, CHARACTER SELECT, LEAVE
    python -I tools\build\try_online.py --test set       a Ranked set to its end (first to 3)
    python -I tools\build\try_online.py --test left --stand-in-leaves 1    the stand-in takes LEAVE first
    python -I tools\build\try_online.py --test lobby     the stand-in's lobby joined (a wrong password first), a
                                                         match, BACK TO ROOM; then a lobby of A's own that the
                                                         stand-in joins, a match, REMATCH, BACK TO ROOM, leave
    python -I tools\build\try_online.py --alone          the owner's game opened alone, as dist\Play One Piece.cmd
                                                         opens it (docs\LAUNCHER.md 4.8): no client until Grand
                                                         Online is taken; then the game starts the client itself
    python -I tools\build\try_online.py --alone --test alone   that by script: a match, LEAVE, B: the own game back
    python -I tools\build\try_online.py --watch          two stand-ins sit in a lobby with Watchers on and play match
                                                         after match while somebody watches: the owner takes
                                                         LOBBIES, the row of two (JOIN TO WATCH) and watches
    python -I tools\build\try_online.py --watch --test watch   that by script
    python -I tools\build\try_online.py --cross          the same, told for a cross battle: left and right on CASUAL
                                                         choose CROSS BATTLE, the stand-in follows the choice (in
                                                         every run) and picks a Dragon Ball fighter. dist\Try Cross Battle.cmd
    python -I tools\build\try_online.py --cross --test cross   that by script: CROSS BATTLE, A picks Luffy and Goku
    python -I tools\build\try_online.py --test rosters   three real games, the roster taken in the menu by presses
                                                         (no OPFG_CROSS): a cross battle pair meets and plays while a
                                                         One Piece search waits beside it and is never met; then a
                                                         lobby for a cross battle, a match, the third one watching
    Every --test also checks all the clients and the games wrote to each other against contract\link.json.
    --silent: the player's game without sound too (a check at night); without --test nothing else differs

What it starts, all on this PC and nothing reachable from outside it:
    the project's server on 127.0.0.1 (a fresh database and a throw-away certificate in the run's folder);
    two of the launcher's online clients without a window (OPFGOnline.exe, docs\LAUNCHER.md 4.7), signed in as
    `You` and `Stand-In`; each starts its game as the launcher's PLAY does (OPFG_NET=1, OPFG_MENUS=1).

Player A is whoever sits at the PC: the play build's settings as they are (one screen, wide, the controller and
the stick as set there, the sound on), the window in front at the play build's size, and no scripted press at
all. The game plays on the netplay save, as every game the launcher starts.

Player B is the stand-in: muted, its window minimised (and at the smallest size when brought up), deaf to the
controller unless its window is in front. This script presses its buttons: it opens the online menu, and when A
has been searching in training for JOIN_AFTER seconds it takes the same row, trains and searches too, Casual or
Ranked, accepts the match, takes its training's team again, and fights as a made-up player (the core's OPFG_TEST_LOCAL=mash).
When A cancels, it cancels. A match declined is offered again after 10 seconds here (the real server keeps the
two apart for 90).

After a match each game shows its own result screen for six seconds and then the after-match menu (REMATCH,
CHARACTER SELECT, LEAVE). The stand-in answers it as a second player would who goes along: it takes REMATCH once
A has taken REMATCH or CHARACTER SELECT (and picks again when the launcher sends it to the select). In a Ranked
set only the loser of the match chooses: when that is the stand-in it takes REMATCH by itself after three
seconds, when it is A the stand-in waits. When A takes LEAVE the launcher brings both back to the online menu and
the stand-in follows the next search. `--stand-in-leaves N` makes the stand-in take LEAVE itself after the Nth
match of a series (for the tests; through the .cmd: set OPFG_TRY_ARGS=--stand-in-leaves 1).

Lobbies (step 7 of docs\ONLINE-IN-GAME.md). When A looks at the list of lobbies for five seconds and has made
none, the stand-in opens one: a private one with the password 1 2 3 4 (`--stand-in-lobby public` for one without,
`none` for no lobby of its own), so that A can take its row and pick the digits. When A makes a lobby, the
stand-in leaves its own and joins A's from its list; a private one it joins with the digits it reads from A's
room in the launcher's file (it sits at the same PC). In a room of two it takes READY a few seconds after both are
there, so A's READY starts the match; alone and ready it goes back to its room. After a lobby match it answers
the after-match menu as in a series; when A takes BACK TO ROOM both are in the room again. When A searches while
the stand-in sits in a lobby of its own, it leaves that and joins the search.

CASUAL and RANKED lead to training first (a team, Yes to "Go with these members?", a stage); the search starts in
training, and so does MATCH FOUND come up there. After ACCEPT there is one character select with that team on it:
START, Yes, then the stage. The line at the top right has the pick's clock (60 seconds from the launcher); when it
runs out, the team is what stands in the slots (the first fighter alone only with none) and the stage the one under the cursor.

It ends when A's game is closed (or this console): B's game, the two clients and the server stop, and the run's
folder, dist\try-online-menu\, is deleted. dist\op-jp\appdata (the owner's save and settings) is read, never
written: the games play on copies of the settings and the mods in the run's folder.

What each game prepares for netplay (its save and four states, about 37 MB a game) is kept from start to start
in build\try-online\netplay\a and \b (the game's OPFG_NETPLAY_DIR), so only the first start after a new build
of the game takes its quarter of a minute; the game shows a cover with one line meanwhile, nothing of the
scripted menus. States of older builds are deleted by the game when it makes new ones.

The online client is built when it is not there, or when the launcher's sources are newer: launcher\build.cmd
into build\try-online\client-build (CMake fetches SDL 3's source from its own repository for the launcher: that
needs the Internet), then the few files the client needs are copied to build\try-online\client (kept, about
13 MB) and the build folder is deleted.

A second start while one runs says so and stops (a named mutex); the ports are not the tests' (7937, 7938, 7947,
7948: online_test.py and the launcher's rigs use 7877 and up).
"""
import argparse
import ctypes
import ctypes.wintypes
import hashlib
import os
import re
import secrets
import shutil
import socket
import stat
import subprocess
import sys
import threading
import time

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "launcher", "tools"))
import e2e  # noqa: E402  the launcher session's: the client's settings file
import check as contract  # noqa: E402  contract\link.json, the one description of the link (e2e put its folder in the path)
from link_test import wrong_screens  # noqa: E402
from online_test import Player, Test, checkout  # noqa: E402
import pad  # noqa: E402

LAUNCHER = checkout()  # --launcher <checkout>: another checkout's server\ (with --client, a client built from it)

PORT = 7937
WORK = os.path.join(ROOT, "dist", "try-online-menu")
KEPT = os.path.join(ROOT, "build", "try-online")
CLIENT = os.path.join(KEPT, "client")
NETPLAY = os.path.join(KEPT, "netplay")  # each game's prepared save and states, kept from start to start
PLAY = os.path.join(ROOT, "dist", "op-jp", "appdata", "zakuro")
SAVE = os.path.join(PLAY, "user", "savedata", "000400000018EA00", "OP_SAVEDATA.DAT")
MUTEX = "Local\\OPFG-Try-Online-Menu"
PASSWORD = "1234"   # of the private lobby the stand-in opens
JOIN_AFTER = 5      # seconds of A's search before the stand-in goes the same way (its own training first)
ROSTERS = ("op", "cross")  # as the CASUAL row steps through them (contract\\link.json)
APART = 10          # seconds before a declined match is offered to the same two again
NAMES = {"a": "You", "b": "Stand-In", "c": "Stand-In-2"}
# what OPFGOnline.exe needs beside it: Qt's core and network, the TLS backends, the network state plugin
RUNTIME = ("OPFGOnline.exe", "Qt6Core.dll", "Qt6Network.dll", "tls", "networkinformation")

kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
user32 = ctypes.windll.user32
user32.GetForegroundWindow.restype = ctypes.c_void_p


def say(text=""):
    print(text, flush=True)


def only_one():
    """the mutex of a running start, or None when another one holds it"""
    kernel32.CreateMutexW.restype = ctypes.c_void_p
    handle = kernel32.CreateMutexW(None, False, MUTEX)
    if not handle or ctypes.get_last_error() == 183:  # ERROR_ALREADY_EXISTS
        return None
    return handle


def one_job():
    """this process and everything it starts in one job that ends with it: nothing is left when it is killed"""
    class Basic(ctypes.Structure):
        _fields_ = [("PerProcessUserTimeLimit", ctypes.c_int64), ("PerJobUserTimeLimit", ctypes.c_int64),
                    ("LimitFlags", ctypes.c_uint32), ("MinimumWorkingSetSize", ctypes.c_size_t),
                    ("MaximumWorkingSetSize", ctypes.c_size_t), ("ActiveProcessLimit", ctypes.c_uint32),
                    ("Affinity", ctypes.c_size_t), ("PriorityClass", ctypes.c_uint32), ("SchedulingClass", ctypes.c_uint32)]

    class Extended(ctypes.Structure):
        _fields_ = [("Basic", Basic), ("IoInfo", ctypes.c_uint64 * 6), ("ProcessMemoryLimit", ctypes.c_size_t),
                    ("JobMemoryLimit", ctypes.c_size_t), ("PeakProcessMemoryUsed", ctypes.c_size_t),
                    ("PeakJobMemoryUsed", ctypes.c_size_t)]

    kernel32.CreateJobObjectW.restype = ctypes.c_void_p
    kernel32.GetCurrentProcess.restype = ctypes.c_void_p
    job = kernel32.CreateJobObjectW(None, None)
    if not job:
        return None
    info = Extended()
    info.Basic.LimitFlags = 0x2000  # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
    if not kernel32.SetInformationJobObject(ctypes.c_void_p(job), 9, ctypes.byref(info), ctypes.sizeof(info)):
        return None
    if not kernel32.AssignProcessToJobObject(ctypes.c_void_p(job), ctypes.c_void_p(kernel32.GetCurrentProcess())):
        return None
    return job


def port_taken(port):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        try:
            s.bind(("127.0.0.1", port))
        except OSError:
            return True
    return False


def answers(port):
    try:
        socket.create_connection(("127.0.0.1", port), 0.3).close()
        return True
    except OSError:
        return False


def sha1(path):
    try:
        with open(path, "rb") as f:
            return hashlib.sha1(f.read()).hexdigest()
    except OSError:
        return "not there"


def remove(folder):
    """a folder of this script's own, with what a process just ended may still hold for a moment"""
    def writable(function, path, _error):
        # a fetched source tree has read-only files (git's packs)
        try:
            os.chmod(path, stat.S_IWRITE)
            function(path)
        except OSError:
            pass

    for _ in range(40):
        if sys.version_info >= (3, 12):
            shutil.rmtree(folder, onexc=writable)
        else:
            shutil.rmtree(folder, onerror=writable)
        if not os.path.exists(folder):
            return True
        time.sleep(0.25)
    return False


def newest_source():
    newest = os.path.getmtime(os.path.join(ROOT, "launcher", "CMakeLists.txt"))
    for folder in ("src", "data"):
        for base, _, files in os.walk(os.path.join(ROOT, "launcher", folder)):
            for name in files:
                newest = max(newest, os.path.getmtime(os.path.join(base, name)))
    return newest


def client():
    """the folder of OPFGOnline.exe: the kept one, built first when it is not there or older than its sources"""
    exe = os.path.join(CLIENT, "OPFGOnline.exe")
    have = os.path.exists(exe)
    if have and os.path.getmtime(exe) >= newest_source():
        say(f"  the online client is there: {CLIENT}")
        return CLIENT
    say("  the online client is older than the launcher's sources: building it again" if have else
        "  the online client is not built yet: building it (once; a minute or two, and it fetches SDL 3's source)")
    build = os.path.join(KEPT, "client-build")
    remove(build)
    os.makedirs(KEPT, exist_ok=True)
    done = subprocess.run([os.environ.get("ComSpec", "cmd.exe"), "/c", os.path.join(ROOT, "launcher", "build.cmd")],
                          env=dict(os.environ, OUT=build), stdin=subprocess.DEVNULL, capture_output=True, text=True, errors="replace")
    made = os.path.join(build, "OPFGOnline.exe")
    if done.returncode != 0 or not os.path.exists(made):
        say("  the build failed:\n    " + "\n    ".join((done.stdout + done.stderr).strip().splitlines()[-12:]))
        remove(build)
        if have:
            say("  going on with the older client")
            return CLIENT
        return None
    fresh = CLIENT + ".new"
    remove(fresh)
    os.makedirs(fresh)
    for name in RUNTIME:
        source = os.path.join(build, name)
        if os.path.isdir(source):
            shutil.copytree(source, os.path.join(fresh, name))
        else:
            shutil.copy2(source, os.path.join(fresh, name))
    remove(CLIENT)
    os.replace(fresh, CLIENT)
    remove(build)
    say(f"  built: {CLIENT}")
    return CLIENT


class Server:
    """the project's server on 127.0.0.1 alone, with its own database and certificate in the run's folder"""

    def __init__(self, work):
        folder = os.path.join(work, "server")
        os.makedirs(folder)
        subprocess.run([sys.executable, "-m", "server.makecert", "--out-dir", folder], cwd=LAUNCHER, check=True, capture_output=True)
        self.fp = subprocess.run([sys.executable, "-c", "import sys; from server.makecert import fingerprint_of_pem as f; "
                                  "print(f(sys.argv[1]))", os.path.join(folder, "server-cert.pem")],
                                 cwd=LAUNCHER, check=True, capture_output=True, text=True).stdout.strip()
        self.log_file = os.path.join(folder, "server.log")
        self.process = subprocess.Popen(
            [sys.executable, "-m", "server", "--host", "127.0.0.1", "--port", str(PORT), "--udp-port", str(PORT + 1),
             "--db", os.path.join(folder, "try.sqlite"), "--allow-same-ip", "--apart-after-decline", str(APART),
             "--log-file", self.log_file],
            cwd=LAUNCHER, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            creationflags=subprocess.CREATE_NO_WINDOW)
        end = time.monotonic() + 15
        while not answers(PORT):
            if time.monotonic() > end or self.process.poll() is not None:
                raise RuntimeError("the server did not start")
            time.sleep(0.2)

    def lines(self, pattern):
        try:
            with open(self.log_file, encoding="utf-8", errors="replace") as f:
                return [line for line in f.read().splitlines() if re.search(pattern, line)]
        except OSError:
            return []

    def stop(self):
        if self.process.poll() is None:
            self.process.terminate()
            try:
                self.process.wait(10)
            except subprocess.TimeoutExpired:
                self.process.kill()


class StandIn:
    """player B's buttons: it follows what player A does on the online menu"""

    def team(self):
        """its team: a fighter of One Piece's, in a cross battle the one at that place of Dragon Ball's list"""
        return ["DB:" + pad.DRAGON_BALL[self.pick]] if self.cross else [self.pick]

    def __init__(self, me, other, pick, stage, leaves=0, lobby="private"):
        self.me, self.other = me, other
        self.lobby = lobby      # the lobby it opens when A looks at the list: private, public or none
        # its own online menu, kept by what it pressed: the page (top, lobbies, room), the top's row, the list's
        self.page, self.row, self.list_row = "top", 0, 0
        self.listed_since = 0.0  # when it went to the list
        self.looked = 0          # A's asks for the list that are dealt with
        self.look_since = None   # since when A looks at the list with no lobby there to join
        self.look_checked = 0.0
        self.two_since = None    # since when its room has two players
        self.pick, self.stage = pick, stage
        self.roster = "op"      # what its CASUAL row stands on
        self.cross = False      # the roster of its search or its room has both games: it picks from Dragon Ball's fighters
        self.leaves = leaves    # LEAVE on the after-match menu after that many matches of a series (0: never)
        self.series = False     # a match was played and the game is not back on the online menu yet
        self.played = 0         # matches of this series
        self.answered = None    # the after-match menu (its id) that is dealt with
        self.quiet = 0.0        # no press before this time: the last one has to show first
        self.opened = False
        self.pick_sent = None
        self.idle_since = None  # since when A has no search
        self.matches = 0
        self.last = ""
        self.since = 0.0        # when the status became what it is
        self.trains = False     # it went into its own training for this search

    def theirs(self):
        """the roster of A's last Casual search"""
        asked = re.findall(r"menu: ask n=\d+ queue kind=casual mode=\S+ roster=(\w+)", self.other.log())
        return asked[-1] if asked else "op"

    def press(self, seq, quiet, why):
        say(f"  stand-in: {why}")
        self.me.keys(seq)
        # nothing before the last press of this script is out and has shown (a password is many presses)
        last = max(int(part.split(":")[0]) for part in seq.split(","))
        self.quiet = time.monotonic() + max(quiet, last / 60 + 3)

    def accept(self):
        say("  stand-in: accepts the match")
        self.me.answer("accept")
        self.quiet = time.monotonic() + 5

    def step(self):
        now = time.monotonic()
        status = self.me.status()
        if status != self.last:
            if status.startswith("in_match") and not self.last.startswith("in_match"):
                self.matches += 1
                self.played += 1
                say(f"  the match runs (number {self.matches} of this start)")
            if status.startswith("result"):
                say(f"  the match is over: {status}")
                self.series = True
            if status == "ready" and self.last and self.last != "away":
                say("  the stand-in is back on its online menu")
            if status == "ready":
                self.series, self.played = False, 0
                # the menu comes up at its top, the cursor on the first row
                self.page, self.row, self.list_row = "top", 0, 0
            self.last = status
            self.since = now
        # in a room the menu is the room; out of it again, the list
        room = self.me.lobby()
        if room:
            self.page = "room"
        elif self.page == "room":
            self.page, self.list_row, self.listed_since = "lobbies", 0, now
        self.two_since = (self.two_since or now) if len(room.get("members", [])) == 2 else None
        theirs = self.other.ui().get("queue", {})
        self.idle_since = (self.idle_since or now) if theirs.get("state", "idle") == "idle" else None
        if status.startswith(("in_match", "result")):
            self.pick_sent = None
        if now < self.quiet or not status or status.startswith("booting"):
            return
        mine = self.me.ui().get("queue", {}).get("state", "idle")
        if status == "away":
            # the first time from the main menu's top; after that the game's cursor is on Grand Online already
            self.press("10:A" if self.opened else "10:DOWN,40:A", 8, "opens its online menu")
            self.opened = True
        elif status.split(" choice=")[0] == "ready":
            self.pick_sent, self.trains = None, False
            if now - self.since < 2.5:
                pass  # the menu takes the pad once it is drawn
            elif mine == "found":
                self.accept()
            elif room:
                self.in_room(room, theirs, now)
            elif self.other.lobby().get("state") == "waiting":
                self.join(self.other.lobby(), now)
            elif mine == "idle" and theirs.get("state") == "searching" and theirs.get("secs", 0) >= JOIN_AFTER \
                    and theirs.get("kind") in ("casual", "ranked"):
                kind = theirs["kind"]
                roster = self.theirs() if kind == "casual" else "op"
                if self.page == "lobbies":
                    self.page = "top"
                    self.press("10:B", 2.5, "goes back to its menu's top")
                else:
                    downs = ((0 if kind == "casual" else 1) - self.row) % 5
                    self.row = (self.row + downs) % 5
                    steps = ["DOWN"] * downs
                    if kind == "casual":
                        steps += ["RIGHT"] * ((ROSTERS.index(roster) - ROSTERS.index(self.roster)) % len(ROSTERS))
                        self.roster = roster
                    self.cross = roster != "op"
                    self.press(",".join(f"{10 + 30 * step}:{button}" for step, button in enumerate(steps + ["A"])), 2.5,
                               f"joins the {kind} search" + (f" ({roster})" if self.cross else ""))
            elif self.lobby != "none" and theirs.get("state", "idle") == "idle" and self.looks(now):
                self.create()
        elif self.series and status.startswith(("ready at=select", "starting")):
            self.after_match(status, now)
        elif status.startswith(("ready at=select", "starting")):
            # `starting` without `picking=1`: the pick is made, the game waits for the other player's
            picked = "picked=1" in status or (status.startswith("starting") and "picking=1" not in status)
            if room and status.startswith("ready at=select") and len(room.get("members", [])) == 1 and now - self.since > 3:
                # ready on the select of a room nobody else is in (A left it): not ready, the room again
                self.press("10:B", 4, "goes back to its room: it is alone in it")
            elif mine == "found":
                self.accept()
            elif mine == "searching" and self.idle_since and now - self.idle_since > 2:
                # A gave the search up: out of the training, the game writes `cancel`
                say("  stand-in: leaves the search and its training")
                self.me.leave_training()
                self.quiet = now + 10
            elif "picking=1" in status and not self.pick_sent:
                # after a search the training's team is on the slots: START, yes, a stage
                say("  stand-in: " + ("takes its training's team and a stage" if self.trains else "picks its fighter and a stage"))
                self.me.pick(None if self.trains else self.team(), self.stage)
                self.pick_sent, self.trains = now, False
            elif mine == "idle" and not room and not self.trains and status.startswith("ready at=select"):
                say("  stand-in: picks its fighter and a stage for its training")
                self.me.pick(self.team(), self.stage + 1)
                self.trains = True

    def to_lobbies(self, why):
        """from the menu's top to its LOBBIES row and in: the game asks for the list"""
        downs = (2 - self.row) % 5
        self.row, self.page, self.list_row, self.listed_since = 2, "lobbies", 0, time.monotonic()
        self.press(",".join([f"{10 + 30 * step}:DOWN" for step in range(downs)] + [f"{10 + 30 * downs}:A"]), 3, why)

    def in_room(self, room, theirs, now):
        """in a room, on its page (the cursor on its first row, READY)"""
        other = self.other.lobby()
        self.cross = room.get("roster", "op") != "op"
        if len(room.get("members", [])) == 2:
            # ready a few seconds after both are there, so that A's READY starts the match
            if room.get("state") == "open" and not self.me.me().get("ready") and self.two_since and now - self.two_since > 4:
                self.press("10:A", 4, "takes READY in the room")
        elif other and other.get("code") != room.get("code"):
            self.press("10:B,40:A", 4, "leaves its lobby: you made one of your own")
        elif theirs.get("state") == "searching" and theirs.get("secs", 0) >= JOIN_AFTER:
            self.press("10:B,40:A", 4, "leaves its lobby: you search")

    def join(self, room, now):
        """A's lobby, where A is alone: from the list, by its row; a private one with the digits A's room shows"""
        if self.page == "top":
            return self.to_lobbies("opens LOBBIES: you made a lobby")
        codes = [lobby.get("code") for lobby in self.me.ui().get("lobbies", {}).get("list", [])]
        if room.get("code") not in codes:
            # the launcher lists anew every few seconds for a minute after the game asked: out and in again after that
            if now - self.listed_since > 30:
                self.page = "top"
                self.press("10:B", 2.5, "looks at the list of lobbies again")
            return
        row = 1 + codes.index(room.get("code"))
        move, count = ("DOWN", row - self.list_row) if row >= self.list_row else ("UP", self.list_row - row)
        seq = [f"{10 + 16 * step}:{move}" for step in range(count)]
        at = 10 + 16 * count + 14
        seq.append(f"{at}:A")
        if room.get("locked"):
            seq.append(Test.digits("0000", room.get("password", "0000"), at + 50))
        self.list_row = row
        self.press(",".join(seq), 6, "joins your lobby" + (" (it reads the password from your room)" if room.get("locked") else ""))

    def looks(self, now):
        """A has been looking at the list of lobbies for five seconds, on the online menu and in no room"""
        if now - self.look_checked >= 1:
            self.look_checked = now
            count = len(re.findall(r"menu: ask n=\d+ lobbies", self.other.log()))
            if count > self.looked:
                self.looked = count
                self.look_since = now
        if self.other.status() != "ready" or self.other.lobby():
            return False
        return self.look_since is not None and now - self.look_since > 5

    def create(self):
        """a lobby of its own for A to join: CREATE LOBBY, the first row of the list"""
        if self.page == "top":
            return self.to_lobbies("opens LOBBIES: you look at the list")
        seq = [f"{10 + 16 * step}:UP" for step in range(self.list_row)]
        at = 10 + 16 * self.list_row + 14
        if self.lobby == "private":
            # Private a step to the right, CREATE (Up from the first row, however many there are), the digits
            seq += [f"{at}:A", f"{at + 40}:RIGHT", f"{at + 70}:UP", f"{at + 100}:A", Test.digits("0000", PASSWORD, at + 160)]
            why = f"opens a private lobby for you to join: its password is {' '.join(PASSWORD)}"
        else:
            seq += [f"{at}:A", f"{at + 40}:UP", f"{at + 70}:A"]
            why = "opens a lobby for you to join"
        self.list_row, self.look_since = 0, None
        self.press(",".join(seq), 8, why)

    def after_match(self, status, now):
        """between the matches of a series: the after-match menu, or the select the launcher sent this game to"""
        if "picking=1" in status:
            # both pick again (CHARACTER SELECT in Casual): the game went to its select by itself
            if not self.pick_sent and now - self.since > 2:
                say("  stand-in: picks its fighter and a stage again")
                self.me.pick(self.team(), self.stage)
                self.pick_sent = now
            return
        up = menus(self.me)
        # the menu takes a press a second after it came up; one that is answered waits for the launcher
        if not status.startswith("ready at=select") or "choice=" in status or not up or up[-1] == self.answered or now - self.since < 1.5:
            return
        asked, theirs = self.me.asked(), self.other.asked()
        alone = asked.get("choose") == "0"
        if self.leaves and self.played >= self.leaves:
            self.answered = up[-1]
            # the cursor of a player without a say is on LEAVE already
            self.press("10:A" if alone else "10:DOWN,40:DOWN,70:A", 3, f"takes LEAVE after match {self.played} (--stand-in-leaves)")
        elif alone:
            self.answered = up[-1]
            say("  stand-in: it won this match of the set and has no say: it waits for your choice")
        elif re.search(r"choice=(rematch|select)", self.other.status()):
            self.answered = up[-1]
            self.press("10:A", 3, "takes REMATCH after your choice")
        elif theirs.get("id") == asked.get("id") and theirs.get("choose") == "0" and now - self.since > 3:
            self.answered = up[-1]
            self.press("10:A", 3, "takes REMATCH: it lost this match of the set, the choice is its own")


def menus(player):
    """the after-match menus this game has put up: the ids of their asks"""
    return re.findall(r"the after-match menu is up: (\S+)", player.log())


def after(seconds):
    end = time.monotonic() + seconds
    return lambda: time.monotonic() >= end


class Try(Test):
    contract = None

    def __init__(self, a):
        super().__init__(a)
        self.work = WORK
        self.server = None
        self.clients = []
        self.placed = set()
        self.stop_asked = threading.Event()
        self.stopped = threading.Event()
        self.notes = []

    def start(self):
        a = self.a
        game = os.path.abspath(a.build) if a.build else os.path.join(ROOT, "build", "op-jp")
        exe = os.path.abspath(a.exe) if a.exe else os.path.join(ROOT, "external", "zakuro", "target", "release", "zakuro.exe")
        for need in (exe, os.path.join(game, "game", "op-jp-base.cxi"), os.path.join(PLAY, "settings.toml")):
            if not os.path.exists(need):
                raise RuntimeError(f"{need} is missing: the play build is not made (tools\\build\\build.py, make_play.py)")
        if not remove(self.work):
            raise RuntimeError(f"{self.work} of an earlier start cannot be deleted: something still holds it")
        os.makedirs(self.work)
        # the play build's command, but for the data folder: nothing of dist\op-jp is written
        command = os.path.join(self.work, "Play.cmd")
        with open(command, "w", encoding="ascii", newline="\r\n") as f:
            f.write("@echo off\nrem made by tools\\build\\try_online.py for its run\n"
                    f'"{exe}" "{os.path.join(game, "game", "op-jp-base.cxi")}" --recompiled "{os.path.join(game, "recomp")}" '
                    "%OPFG_PLAY_ARGS% %*\nexit /b %ERRORLEVEL%\n")
        say("  a server on this PC only: 127.0.0.1:%d" % PORT)
        self.server = Server(self.work)
        e2e.REAL, e2e.PORT = command, PORT
        password = secrets.token_urlsafe(12)
        with open(os.path.join(PLAY, "settings.toml"), encoding="utf-8") as f:
            settings = f.read()
        self.contract = contract.Watch(os.path.join(self.work, "rig")) if a.test else None
        for index, who in enumerate("abc" if a.watch or a.test == "rosters" else "ab"):
            folder = os.path.join(self.work, "rig", who)
            cfg = os.path.join(folder, "opfg-launcher.ini")
            e2e.ini(cfg, self.server.fp, PORT + 10 + index, pages=False)
            with open(cfg, encoding="ascii") as f:
                text = f.read()
            # the game's own clock for a match played by hand; a test's made-up players get a short one
            clock = f"match_time={a.time}" if a.test else "match_time=0"
            with open(cfg, "w", encoding="ascii") as f:
                f.write(re.sub(r"match_time=\d+", clock, text))
            data = os.path.join(folder, "appdata", "zakuro")
            os.makedirs(data, exist_ok=True)
            mine = who == "a" and not a.test
            with open(os.path.join(data, "settings.toml"), "w", encoding="utf-8", newline="\n") as f:
                f.write(settings if mine else settings.replace("mute = false", "mute = true"))
            if os.path.isdir(os.path.join(PLAY, "mods")):
                shutil.copytree(os.path.join(PLAY, "mods"), os.path.join(data, "mods"), dirs_exist_ok=True)
            if a.without_stages == ("a" if who == "a" else "stand-in"):
                # that player built the game before round 30, or lost a file: none of Dragon Ball's other
                # stages (tools\formats\cross_cards.py) in its mods folder
                stages = os.path.join(data, "mods", "000400000018EA00", "romfs", "data_n3ds", "BG")
                shutil.rmtree(stages, ignore_errors=True)
            if a.without_pictures == ("a" if who == "a" else "stand-in") or a.without_stages == ("a" if who == "a" else "stand-in"):
                # that player built the game before round 31: none of the pictures of those stages for the stage
                # select's list (they lie beside romfs: outside what the two games compare)
                shutil.rmtree(os.path.join(data, "mods", "000400000018EA00", "cross-stage-pictures"), ignore_errors=True)
            env = {name: value for name, value in os.environ.items() if not name.startswith(("OPFG_", "OP_NET"))}
            env.update(OPFG_DEV_PASSWORD=password, OPFG_NO_ART_GRAB="1", APPDATA=os.path.join(folder, "appdata"),
                       LOCALAPPDATA=os.path.join(folder, "appdata", "local"))
            if not a.fresh:
                os.makedirs(os.path.join(NETPLAY, who), exist_ok=True)
                env["OPFG_NETPLAY_DIR"] = os.path.join(NETPLAY, who)
            if who == "a":
                # the owner's game: the play build's settings as they are, nothing scripted, the sound on
                env["OPFG_PLAY_ARGS"] = f'--data "{data}"' if not a.silent else f'--mute --data "{data}"'
                if a.test:
                    env.update(OPFG_TEST_KEYS="1", OPFG_TEST_LOCAL="mash:11", OPFG_PLAY_ARGS=f'--mute --data "{data}"')
            else:
                env.update(OPFG_TEST_KEYS="1", OPFG_TEST_LOCAL="mash:22" if who == "b" else "mash:33",
                           OPFG_PLAY_ARGS=f'--mute --focus-pad --scale 1 --at 40,40 --data "{data}"')
            if a.shots:
                env["OPFG_SHOT_DIR"] = os.path.join(folder, "shots")  # (Test.shot)
            elif a.shot_dir and who == "a":
                # the player's game writes a picture of its window when take.txt in that folder names one (the app's
                # own picture of what it presents: it is there with no monitor on)
                os.makedirs(a.shot_dir, exist_ok=True)
                env["OPFG_SHOT_DIR"] = a.shot_dir
            log = open(os.path.join(folder, "client.log"), "w", encoding="utf-8")
            if a.alone and who == "a":
                # the game opened alone, as dist\Play One Piece.cmd opens it: no client and no session folder until
                # Grand Online is taken. the client file (the launcher writes the player's in Local AppData; this is
                # the run's own, named by OPFG_CLIENT_FILE) says which client, which settings and where the
                # sessions go; the client the game starts signs in as `You` (OPFG_CLIENT_ARGS: this server's
                # account is made here, there is no saved sign-in). the game opens on a copy of the owner's save
                named = os.path.join(folder, "client.txt")
                with open(named, "w", encoding="utf-8", newline="\n") as f:
                    f.write(f"online={os.path.join(a.client, 'OPFGOnline.exe')}\nconfig={cfg}\nsessions={os.path.join(folder, 'sessions')}\n")
                env.update(OPFG_CLIENT_FILE=named, OPFG_CLIENT_ARGS=f"--user {NAMES[who]} --register")
                command_line = [exe, os.path.join(game, "game", "op-jp-base.cxi"), "--recompiled", os.path.join(game, "recomp"),
                                "--data", data]
                if a.test:
                    # a new save: the first boot's dialogs, then Down and A on the main menu, by the game's frame, once
                    env.update(OPFG_TEST_INPUT="400:A,520:A,640:UP,700:A,1560:START,1800:START,2040:DOWN,2100:A",
                               OPFG_TEST_INPUT_ONCE="1")
                elif os.path.exists(SAVE):
                    shutil.copytree(os.path.join(PLAY, "user"), os.path.join(data, "user"), dirs_exist_ok=True)
                if a.test or a.silent:
                    command_line.append("--mute")
                process = subprocess.Popen(command_line, env=env, stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT)
                self.clients.append(process)
                self.players.append(Player(who, folder, process))
                continue
            process = subprocess.Popen([os.path.join(a.client, "OPFGOnline.exe"), "--config", cfg, "--user", NAMES[who],
                                        "--register", "--play", "op"],
                                       env=env, stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT,
                                       creationflags=subprocess.CREATE_NO_WINDOW)
            self.clients.append(process)
            self.players.append(Player(who, folder, process))
        # Player.keys says who presses; here the stand-in's own lines say it
        self.players[1].who = "stand-in"
        # --watch: the second stand-in is not one of the two the rest of this script talks to
        self.others = [self.players.pop()] if a.watch else []
        for other in self.others:
            other.who = "stand-in 2"
        self.everyone = self.players + self.others

    # the windows

    def place(self):
        """A's window in front, B's minimised, each once, as soon as it is there"""
        if len(self.placed) == len(self.everyone):
            return
        self.pids()
        for player in self.everyone:
            if player in self.placed or not player.pid:
                continue
            found = self.windows(player)
            if not found:
                continue
            self.placed.add(player)
            if player is not self.players[0]:
                user32.ShowWindowAsync(ctypes.c_void_p(found[0]), 7)  # SW_SHOWMINNOACTIVE
                time.sleep(0.3)
            # A's in front, also after B's window came up over it and went
            self.to_front()

    def to_front(self):
        a = self.players[0]
        for hwnd in self.windows(a)[:1] if a.pid else []:
            if user32.GetForegroundWindow() != hwnd:
                self.front(ctypes.c_void_p(hwnd))

    @staticmethod
    def front(hwnd):
        for order in (-1, -2):  # topmost and back: above the other windows
            user32.SetWindowPos(hwnd, ctypes.c_void_p(order), 0, 0, 0, 0, 0x0001 | 0x0002 | 0x0010)
        def is_front():
            time.sleep(0.1)  # the window answers in its own time
            return user32.GetForegroundWindow() == hwnd.value

        user32.SetForegroundWindow(hwnd)
        if not is_front():
            # Windows keeps the keyboard with the window the player used last: ask together with that window's thread
            ours = kernel32.GetCurrentThreadId()
            theirs = user32.GetWindowThreadProcessId(ctypes.c_void_p(user32.GetForegroundWindow()), None)
            if theirs and theirs != ours and user32.AttachThreadInput(ours, theirs, True):
                user32.SetForegroundWindow(hwnd)
                user32.BringWindowToTop(hwnd)
                user32.AttachThreadInput(ours, theirs, False)
        if not is_front():
            # the last way: after a key of ours (Alt, down and up) Windows lets this program choose the window
            user32.keybd_event(0x12, 0, 0, 0)
            user32.keybd_event(0x12, 0, 2, 0)
            user32.SetForegroundWindow(hwnd)

    def settle(self, seconds=5):
        """the games are up: B's window minimised and A's in front, looked at again for a few seconds (a window
        that was caught while it was still being made comes back, and Windows may refuse the front at first)"""
        self.pids()
        a, b = self.players
        end = time.monotonic() + seconds
        while True:
            done = True
            for hwnd in [hwnd for other in [b] + self.others if other.pid for hwnd in self.windows(other)]:
                user32.ShowWindowAsync(ctypes.c_void_p(hwnd), 7)
                done = False
            for hwnd in self.windows(a)[:1] if a.pid else []:
                if user32.GetForegroundWindow() != hwnd:
                    self.front(ctypes.c_void_p(hwnd))
                    done = False
            if done or time.monotonic() > end:
                return done
            time.sleep(0.4)

    def window_facts(self):
        """for the report: A's window (size, in front) and B's (minimised)"""
        self.pids()
        facts = []
        for player in self.players:
            for hwnd in self.windows(player)[:1] if player.pid else []:
                rect = ctypes.wintypes.RECT()
                user32.GetClientRect(ctypes.c_void_p(hwnd), ctypes.byref(rect))
                facts.append(f"{player.who}: picture {rect.right}x{rect.bottom}, "
                             f"{'minimised' if user32.IsIconic(ctypes.c_void_p(hwnd)) else 'shown'}, "
                             f"{'in front' if user32.GetForegroundWindow() == hwnd else 'not in front'}")
            if player.pid and not self.windows(player):
                # a minimised window has no picture size: by_size leaves it out
                facts.append(f"{player.who}: no window with a picture (minimised)")
        return "; ".join(facts)

    # the run

    def alive(self):
        return self.clients[0].poll() is None and not self.stop_asked.is_set()

    def boot(self):
        say("  two games start: yours, and the stand-in opponent's (silent, minimised). Your game's window comes")
        say("  to the front. The first start after a new build prepares online play for a quarter of a minute")
        say("  (GETTING ONLINE PLAY READY in the window); after that the main menu is there at once.")
        a, b = self.players
        end = time.monotonic() + 400
        while self.alive():
            self.place()
            lines = [p.status() for p in self.players]
            for player, line in zip(self.players, lines):
                if line and (not player.seen or player.seen[-1] != line):
                    player.seen.append(line)
            if self.a.alone:
                # A's game has no status before it takes Grand Online: its window is enough
                self.pids()
                if lines[1] == "away" and a.pid and self.windows(a):
                    break
                lines = lines[1:]
            elif all(line == "away" or line.startswith("ready") for line in lines):
                break
            if b.process.poll() is not None:
                return self.fail("the stand-in's client ended while its game booted")
            if any(line.startswith("error") for line in lines) or time.monotonic() > end:
                return self.fail(f"the games did not come to the main menu: {lines}")
            time.sleep(0.2)
        if not self.alive():
            return False
        for player in self.players:
            wrong = wrong_screens(player.log())
            if wrong:
                return self.fail(f"{player.who}: the screens are not the play build's: {wrong}")
        self.place()
        signing = self.players[1:] if self.a.alone else self.players
        if not self.until(lambda: not self.alive() or all(p.ui().get("account", {}).get("state") == "signed_in" for p in signing),
                          60, "not both clients are signed in (ui.json)"):
            return False
        return self.alive()

    def play(self):
        if not self.boot():
            return
        a, b = self.players
        stand_in = None if self.a.watch else StandIn(b, a, self.a.pick, self.a.stage, self.a.stand_in_leaves, self.a.stand_in_lobby)
        script = self.a.script(self) if self.a.script else None
        waiting = None
        say()
        if self.a.watch:
            import threading
            threading.Thread(target=self.stand_ins_play, daemon=True).start()
            say("TWO STAND-INS ARE GETTING A LOBBY READY (the first time after a new build that takes half a minute).")
            say("  In your game: Down to Grand Online, A; LOBBIES; the row STAND-IN'S LOBBY says 2/2:")
            say("  A on it is JOIN TO WATCH. You are in their room as a watcher (YOU ARE WATCHING); a few seconds")
            say("  later they take READY and pick, the room stays on your screen meanwhile, then their fight")
            say("  plays in your game. Your buttons do nothing in the fight. After its result you are back in")
            say("  the room and they play again. LEAVE in the room ends the watching; close your game to end.")
            say()
        else:
            self.say_how()
        if not self.settle():
            say("  (If your game's window is not in front, click it once.)")
        if script:
            say("test: " + self.window_facts())
        self.loop(a, b, stand_in, script, waiting)

    def stand_ins_play(self):
        """--watch: the two stand-ins make a lobby with Watchers on, and play a match whenever somebody watches"""
        b, c = self.players[1], self.others[0]

        def wait(test, seconds, what):
            end = time.monotonic() + seconds
            while self.alive():
                if test():
                    return True
                if time.monotonic() > end:
                    self.fail(f"the stand-ins: {what} ({b.status()} / {c.status()})")
                    self.stop_asked.set()
                    return False
                time.sleep(0.1)
            return False

        signed = lambda p: p.ui().get("account", {}).get("state") == "signed_in"
        if not wait(lambda: c.status() == "away" and signed(c) and b.status() == "away", 400, "the second stand-in's boot"):
            return
        for p in (b, c):
            p.keys("10:DOWN,40:A")
        if not wait(lambda: b.status() == "ready" and c.status() == "ready", 400, "their online menus"):
            return
        time.sleep(2.5)
        b.keys("10:DOWN,40:DOWN,70:A")
        if not wait(lambda: "lobbies" in asks(b), 20, "the first one's list of lobbies"):
            return
        time.sleep(1)
        # CREATE LOBBY: the second row, Watchers, a step to the right
        b.keys("10:A,50:DOWN,80:RIGHT,110:UP,140:UP,170:A")
        if not wait(lambda: b.lobby().get("state") == "waiting", 20, "the first one's lobby"):
            return
        code = b.lobby()["code"]
        c.keys("10:DOWN,40:DOWN,70:A")
        listed = lambda: [lobby.get("code") for lobby in c.ui().get("lobbies", {}).get("list", [])]
        if not wait(lambda: code in listed(), 20, "the lobby in the second one's list"):
            return
        time.sleep(1)
        row = 1 + listed().index(code)
        c.keys(",".join(f"{10 + 16 * step}:DOWN" for step in range(row)) + f",{10 + 16 * row + 14}:A")
        if not wait(lambda: len(b.lobby().get("members", [])) == 2 and c.lobby().get("code") == code, 20, "the room of two"):
            return
        self.room = code
        say(f"  the stand-ins sit in their lobby {code} (Watchers on): it is in your list of lobbies as 2/2")
        while self.alive():
            if not b.lobby().get("watchers"):
                time.sleep(0.3)
                continue
            say("  somebody watches: the stand-ins take READY in a few seconds")
            time.sleep(5)
            for p in (b, c):
                p.keys("10:A")
            if not wait(lambda: all("picking=1" in p.status() for p in (b, c)), 60, "READY and the match's start"):
                return
            b.pick([self.a.pick], self.a.stage)
            c.pick([1], 1)
            if not wait(lambda: all(p.status().startswith("in_match") for p in (b, c)), 150, "their fight"):
                return
            say("  the stand-ins fight")
            if not wait(lambda: all(p.status().startswith("result") for p in (b, c)), 400, "their result"):
                return
            if not wait(lambda: all(p.status().startswith("ready at=select") for p in (b, c)), 40, "their after-match menus"):
                return
            time.sleep(3)
            # BACK TO ROOM, the menu's third row
            for p in (b, c):
                p.choose("leave")
            if not wait(lambda: all(p.status() == "ready" for p in (b, c)), 60, "back in their room"):
                return
            say("  the stand-ins are back in their room")
            time.sleep(4)

    def say_how(self):
        if self.a.alone:
            say("YOUR GAME WAS OPENED ALONE, as Play One Piece opens it: on your own save, with no online client running.")
            say("  Taking Grand Online makes the game start its online client itself (a cover with one line, and")
            say("  the first time after a new build a quarter of a minute of GETTING ONLINE PLAY READY); then the")
            say("  online menu is there as ever. B on the online menu brings your own game back where it was.")
        if self.a.cross:
            say("A CROSS BATTLE: on the CASUAL row press Right once for CASUAL: CROSS BATTLE, then A. A team may hold")
            say("  members of both games.")
            say("  On the character select L and R go through four tabs: FIGHTERS, ASSISTS, DB FIGHTERS, DB ASSISTS")
            say("  (Dragon Ball's); the stage select has a cross battle's six stages. The stand-in makes the same choice,")
            say("  picks a Dragon Ball fighter and presses buttons at random in the fight. It is another copy of the game,")
            say("  not the CPU; its window is minimised in the taskbar (the second Zakuro there: leave it alone, yours is")
            say("  the big one in front).")
        say("READY. In your game: Down to Grand Online, then A (the bottom button).")
        say("  CASUAL or RANKED leads to training: pick your team, Start, Yes, then the stage. Nothing is searched yet.")
        say("  In training the search runs (the line at the top says so), and Start has the training's options.")
        say(f"  The stand-in goes the same way {JOIN_AFTER} seconds after that, so MATCH FOUND comes up about half a minute")
        say("  into your training: let go of all buttons, then A accepts and B declines (you train on).")
        say("  After A one select comes with your training's team on it: Start, Yes and a stage, within 60 seconds.")
        say("  To give the search up: B on the selects, or Main Menu in training's pause menu.")
        say("  After a match: the game's result screen for six seconds, then the after-match menu.")
        say("    REMATCH: the same teams again, straight to the fight (the stand-in takes it after you).")
        say("    CHARACTER SELECT: you pick again (in Casual the stand-in picks again too).")
        say("    LEAVE: both are back on the online menu and you can search again.")
        say("    In a Ranked set (first to 3) only the loser of a match chooses; the winner waits.")
        say("  LOBBIES: the list, CREATE LOBBY, the room.")
        if self.a.stand_in_lobby == "none":
            say("    CREATE LOBBY makes yours (Private On asks for four digits: up and down per digit, left and")
            say("    right between them); the stand-in joins it.")
        else:
            say("    Stay on the list for five seconds: the stand-in opens a lobby and it shows in the list.")
            if self.a.stand_in_lobby == "private":
                say(f"    It is private, its password is {' '.join(PASSWORD)}: take its row and pick the digits (up and down per")
                say("    digit, left and right between them, then A). Try a wrong one first.")
            else:
                say("    Take its row to join it.")
            say("    Or CREATE LOBBY yourself (Private On asks you for four digits): the stand-in leaves its own")
            say("    and joins yours.")
        say("    In the room READY takes you to the character select; the stand-in takes READY a few seconds")
        say("    after you are both there, and the match starts. B on the select: not ready, the room again.")
        say("    After a lobby match the after-match menu's third row is BACK TO ROOM.")
        say("  To end: close your game's window (or this one). Everything else stops by itself.")
        say()

    def loop(self, a, b, stand_in, script, waiting):
        last = ""
        while self.alive():
            if b.process.poll() is not None:
                self.fail("the stand-in's client ended")
                break
            line = a.status()
            if line != last:
                last = line
                a.seen.append(line)
                if script:
                    say(f"  a: {line}")
            line = b.status()
            if line and (not b.seen or b.seen[-1] != line):
                b.seen.append(line)
            if stand_in:
                stand_in.step()
            if script:
                if waiting is None:
                    try:
                        what, test, seconds = next(script)
                        waiting = (what, test, time.monotonic() + seconds)
                    except StopIteration:
                        script = None
                        continue
                what, test, until = waiting
                if test():
                    waiting = None
                    continue
                if time.monotonic() > until:
                    self.fail(f"{what}: not within its time (a: {a.status()} / {a.ui().get('queue')}; "
                              f"stand-in: {b.status()} / {b.ui().get('queue')})")
                    break
            time.sleep(0.1)

    def stop(self):
        """everything this start made: the clients (each takes its game with it), the games, the server"""
        for process in self.clients:
            if process.poll() is None:
                process.terminate()
        for process in self.clients:
            try:
                process.wait(10)
            except subprocess.TimeoutExpired:
                process.kill()
        try:
            self.pids()
        except OSError:
            pass
        for player in self.players:
            if player.pid:
                subprocess.run(["taskkill", "/PID", str(player.pid), "/T", "/F"], capture_output=True, check=False)
        if self.server:
            self.server.stop()


class Rosters(Try):
    """--test rosters: three players, each a client of the launcher and a real game, and no switch of the app: the
    roster is what the player takes in the menu"""

    def wait_for(self, what, test, seconds):
        end = time.monotonic() + seconds
        while True:
            for player in self.players:
                line = player.status()
                if line and (not player.seen or player.seen[-1] != line):
                    player.seen.append(line)
                    say(f"  {player.who}: {line}")
            if test():
                return
            ended = [p.who for p in self.players if p.process.poll() is not None]
            if ended or time.monotonic() > end:
                raise RuntimeError(f"{what}: " + (f"the client of {ended} ended" if ended else f"not within {seconds} s") + "; " + "; ".join(
                    f"{p.who}: {p.status()} / {p.ui().get('queue', {}).get('state')} / room {p.lobby().get('state')}" for p in self.players))
            time.sleep(0.1)

    def look(self, name, seconds=1.5):
        time.sleep(seconds)
        self.shot(f"rosters-{name}")

    def same_result(self, what, players):
        self.wait_for(f"{what}: the result", lambda: all(p.status().startswith("result") for p in players), 400)
        lines = {p.status() for p in players}
        if len(lines) != 1:
            self.fail(f"{what}: not the same result: {[p.status() for p in players]}")
        say(f"test: {what}: the same result on {len(players)} games: {sorted(lines)[0]}")

    def play(self):
        self.players[1].who = "b"
        a, b, c = self.players
        self.wait_for("the main menus", lambda: all(p.status() == "away" for p in self.players), 400)
        for player in self.players:
            wrong = wrong_screens(player.log())
            if wrong:
                self.fail(f"{player.who}: the screens are not the play build's: {wrong}")
            if "OPFG_CROSS" in player.log():
                self.fail(f"{player.who}: its game runs with the switch OPFG_CROSS")
        self.wait_for("signed in", lambda: all(p.ui().get("account", {}).get("state") == "signed_in" for p in self.players), 60)
        for p in self.players:
            p.keys("10:DOWN,40:A")
        self.wait_for("the online menus", lambda: all(p.status() == "ready" for p in self.players), 40)
        self.wait_for("the rosters in ui.json, none grey", lambda: all(
            [(r["key"], r["grey"]) for r in p.ui().get("roster", {}).get("values", [])] == [("op", False), ("cross", False)]
            for p in self.players), 15)
        time.sleep(2.5)

        say("test: A takes CROSS BATTLE, C searches One Piece's Casual: they wait side by side")
        a.keys("10:RIGHT")
        self.look("1-menu")
        a.keys("10:A")
        c.keys("10:A")
        searching = lambda p: queue(p) == "searching" and p.status().startswith("ready at=select")
        self.wait_for("both on training's select", lambda: all(p.status().startswith("ready at=select") for p in (a, c)), 30)
        if any(p.asks() for p in (a, c)):
            self.fail(f"a search on the select already: A {a.asks()}, C {c.asks()}")
        # A trains with a mixed team, two fighters and two assists, one of each game
        a.pick(["zoro", "A:wrgo", "DB:gkn", "DB:A:kar"], 3)
        c.pick(["nami"], 2)
        self.wait_for("both search", lambda: searching(a) and searching(c), 120)
        if "queue kind=casual mode=battle roster=cross" not in a.asks() or "queue kind=casual mode=battle roster=op" not in c.asks():
            self.fail(f"the asks name other rosters: A {a.asks()}, C {c.asks()}")
        self.look("2-training-searching")
        end = time.monotonic() + 30
        while time.monotonic() < end:
            if not (searching(a) and searching(c)):
                self.fail(f"the cross and the One Piece search did not stay apart: {a.ui().get('queue')} / {c.ui().get('queue')}")
                break
            time.sleep(0.1)
        say(f"test: A and C searched for {a.ui()['queue']['secs']} and {c.ui()['queue']['secs']} s and did not meet")

        say("test: B takes CROSS BATTLE too: it meets A, not C")
        b.keys("10:RIGHT,60:A")
        self.wait_for("B on training's select", lambda: b.status().startswith("ready at=select"), 30)
        b.pick(["DB:gkn"], 1)
        self.wait_for("A and B found each other", lambda: queue(a) == "found" and queue(b) == "found", 120)
        self.look("3-match-found")
        a.answer("accept")
        b.answer("accept")
        self.wait_for("the start", lambda: all("picking=1" in p.status() for p in (a, b)), 60)
        # (Zoro: the result screen's poster has to be him, not the save's captain Luffy)
        self.look("4-the-team-of-the-training")
        a.pick(None, 1)
        b.pick(None, 1)
        self.wait_for("the cross battle", lambda: all(p.status().startswith("in_match") for p in (a, b)), 150)
        self.look("5-cross-fight", 8)
        teams = [p.teams()[-1] for p in (a, b)]
        say(f"test: the teams: {teams}")
        if "[501, 200, 65535], assists [523, 25, 65535" not in teams[0] or "[200, 65535" not in teams[1]:
            self.fail(f"the cross battle's teams are not those of the trainings: {teams}")
        self.same_result("the cross battle", (a, b))
        self.look("6-cross-result", 4)
        if not searching(c) or any(line.startswith(("starting", "in_match")) for line in c.seen):
            self.fail(f"C's One Piece search did not go on alone: {c.seen}")
        say(f"test: C still searches alone, {c.ui()['queue']['secs']} s")
        c.leave_training()
        self.wait_for("the after-match menus", lambda: all(p.status().startswith("ready at=select") for p in (a, b)), 40)
        time.sleep(2.5)
        a.choose("leave")
        self.wait_for("all on the online menu", lambda: all(p.status() == "ready" for p in self.players), 60)
        time.sleep(3)

        say("test: A makes a lobby for a cross battle with watchers; B joins, C watches")
        a.keys("10:DOWN,40:DOWN,70:A")
        time.sleep(3)
        a.keys("10:A,50:DOWN,80:RIGHT,110:DOWN,140:LEFT")
        self.look("7-create-lobby", 4)
        a.keys("10:DOWN,40:A")
        self.wait_for("A's room", lambda: a.lobby().get("state") == "waiting", 20)
        code = a.lobby()["code"]
        if a.lobby().get("roster") != "cross":
            self.fail(f"A's room is for {a.lobby().get('roster')}")
        for p, state in ((b, "open"), (c, "full")):
            p.keys("10:DOWN,40:DOWN,70:A")
            row = lambda: [(l["state"], l["roster"], l["text"]) for l in p.ui().get("lobbies", {}).get("list", []) if l["code"] == code]
            self.wait_for(f"the room in {p.who}'s list, {state}", lambda: row() and row()[0][:2] == (state, "cross"), 20)
            self.look(f"8-list-{p.who}", 2)
            p.keys("10:DOWN,40:A")
            self.wait_for(f"{p.who} in the room", lambda: p.lobby().get("code") == code, 20)
        self.wait_for("C watches", lambda: c.lobby().get("watching") is True and len(a.lobby().get("watchers", [])) == 1, 20)
        self.look("9-room", 2.5)
        a.keys("10:A")
        b.keys("10:A")
        self.wait_for("the room's start", lambda: all("picking=1" in p.status() for p in (a, b)), 60)
        a.pick(["lufy", "DB:gkn"], 5)
        b.pick(["DB:gkn"], 1)
        self.look("10-mixed-pick", 4)
        self.wait_for("the mixed fight, C's too", lambda: all(p.status().startswith("in_match") for p in self.players), 180)
        self.look("11-mixed-fight", 8)
        team = a.teams()[-1]
        if "[500, 200," not in team:
            self.fail(f"A's team in the room is not Luffy and Goku: {team}")
        self.same_result("the mixed match and its watcher", self.players)
        self.look("12-mixed-result", 4)
        self.wait_for("C back in the room", lambda: c.status() == "ready" and c.lobby().get("watching") is True, 60)
        results = self.server.lines(r"RESULT match=")
        if len(results) != 2:
            self.fail(f"the server has {len(results)} results, not 2: {results}")


# the tests: player A by script. Each yields (what is waited for, a test, seconds)

def asks(player):
    return re.findall(r"menu: ask n=\d+ (\S+(?: kind=\S+)?)", player.log())


def queue(player):
    return player.ui().get("queue", {}).get("state")


def train(t, kind, team=(1,), stage=3):
    """from the row taken to the search: training's select, where nothing is searched yet, its stage, its fight"""
    a = t.players[0]
    before = len(asks(a))
    yield f"{kind}: A on training's select", lambda: a.status().startswith("ready at=select"), 30
    yield "a look at the select", after(1.5), 4
    if len(asks(a)) != before or queue(a) != "idle":
        t.fail(f"{kind}: A searches on the select already: {asks(a)[before:]}, {queue(a)}")
    a.pick(list(team), stage)
    yield f"{kind}: A in training, searching", lambda: queue(a) == "searching" and pad.shows(a.log()).startswith("Fight"), 90


def one_match(t, kind, number, team=(1,)):
    a, b = t.players
    yield from train(t, kind, team)
    before = len(asks(b))
    yield f"{kind}: the stand-in's queue ask", lambda: f"queue kind={kind}" in asks(b)[before:], 90
    yield f"{kind}: match found on both", lambda: queue(a) == "found", 30
    yield f"{kind}: the stand-in accepted by itself", lambda: "accept" in asks(b)[before:], 15
    yield "a look at the box", after(2), 5
    a.answer("accept")
    yield f"{kind}: A's accept taken", lambda: queue(a) not in ("found", "searching"), 15
    yield f"{kind}: the one select", lambda: "picking=1" in a.status(), 30
    a.pick(None, t.a.a_stage)
    yield f"{kind}: the match", lambda: a.status().startswith("in_match") and b.status().startswith("in_match"), 150
    yield f"{kind}: the result", lambda: a.status().startswith("result") and b.status().startswith("result"), 400
    winners = [re.search(r"winner=(\d)", p.status()) for p in t.players]
    if not all(winners) or winners[0].group(1) != winners[1].group(1):
        t.fail(f"{kind}: not the same winner on both: {a.status()} / {b.status()}")
    yield f"{kind}: the server's RESULT", lambda: len(t.server.lines(r"RESULT match=")) >= number, 15


def menu_up(t, what, players=None):
    """the after-match menu is up on those games (both): a new one, and it takes presses"""
    players = players or t.players
    before = getattr(t, "menus_seen", 0)
    yield f"{what}: the after-match menu", lambda: all(len(menus(p)) > before and p.status().startswith("ready at=select") for p in players), 40
    t.menus_seen = before + 1
    yield "a look at the menu", after(2.5), 5


def leave(t, what):
    """A takes LEAVE on the after-match menu: both are back on the online menu"""
    a, b = t.players
    yield from menu_up(t, what)
    a.choose("leave")
    yield f"{what}: A's LEAVE", lambda: "the after-match menu: leave" in a.log(), 10
    yield f"{what}: both back on the online menu", lambda: a.status() == "ready" and b.status() == "ready", 60


def result(t, what, number):
    a, b = t.players
    yield f"{what}: the result", lambda: a.status().startswith("result") and b.status().startswith("result"), 400
    winners = [re.search(r"winner=(\d)", p.status()) for p in t.players]
    if not all(winners) or winners[0].group(1) != winners[1].group(1):
        t.fail(f"{what}: not the same winner on both: {a.status()} / {b.status()}")
    yield f"{what}: the server's RESULT", lambda: len(t.server.lines(r"RESULT match=")) >= number, 15
    return winners[0].group(1) if all(winners) else "0"


def close_a(t):
    """what a click on the window's X does"""
    t.pids()
    found = t.windows(t.players[0])
    if not found:
        t.fail("no window of A's game to close")
        return
    say("test: closing A's window")
    user32.PostMessageW(ctypes.c_void_p(found[0]), 0x0010, 0, 0)  # WM_CLOSE


def script_main(t):
    a, b = t.players
    a.keys("10:DOWN,40:A")
    yield "both online menus up", lambda: a.status() == "ready" and b.status() == "ready", 40
    yield "the menu drawn", after(2.5), 5
    # around the menu: SETTINGS, one row changed, back, up to CASUAL
    a.keys("10:DOWN,30:DOWN,50:DOWN,70:A,130:RIGHT,190:B")
    yield "A's set ask from SETTINGS", lambda: any(ask.startswith("set") for ask in asks(a)), 15
    yield "a moment", after(4), 6
    # a search started and cancelled before the stand-in joins
    a.keys("10:UP,30:UP,50:UP,70:A")
    yield "A on training's select", lambda: a.status().startswith("ready at=select"), 30
    yield "the select drawn", after(1.5), 4
    a.leave_training()
    yield "B on the select: back on the menu, nothing was searched", lambda: a.status() == "ready", 20
    if any(ask.startswith(("queue", "cancel")) for ask in asks(a)):
        t.fail(f"A searched without having trained: {asks(a)}")
    yield "the menu drawn", after(2.5), 5
    a.keys("10:A")
    yield from train(t, "casual, given up")
    a.leave_training()
    yield "A's cancel, back on the menu", lambda: a.status() == "ready" and "cancel" in asks(a) and queue(a) == "idle", 30
    yield "the stand-in stays where it is", after(4), 6
    if asks(b) or b.status() != "ready":
        t.fail(f"the stand-in moved though A cancelled in time: {asks(b)}, {b.status()}")
    a.keys("10:A")
    yield from one_match(t, "casual", 1)
    yield from leave(t, "casual")
    yield "a look at the menu", after(3), 5
    a.keys("10:DOWN,40:A")
    yield from one_match(t, "ranked", 2)
    yield from leave(t, "ranked")
    kinds = [re.search(r"\((\w+)\)", line) for line in t.server.lines(r"RESULT match=")]
    if [k.group(1) if k else "" for k in kinds] != ["casual", "ranked"]:
        t.fail(f"the server's results are not a Casual and a Ranked one: {t.server.lines(r'RESULT match=')}")
    yield "a look at the menu", after(3), 5
    close_a(t)
    yield "the end (A's game closed)", lambda: False, 30


def script_cross(t):
    """--cross: CASUAL: CROSS BATTLE, a match in which A picks a mixed team (Luffy and Goku) and the stand-in, which took
    the same roster, a Dragon Ball fighter; both games' logs name those teams"""
    a, b = t.players
    a.keys("10:DOWN,40:A")
    yield "both online menus up", lambda: a.status() == "ready" and b.status() == "ready", 40
    yield "the menu drawn", after(2.5), 5
    a.keys("10:RIGHT,50:A")
    yield from one_match(t, "casual", 1, ("lufy", "DB:gkn"))
    for player in t.players:
        if "queue kind=casual mode=battle roster=cross" not in player.log():
            t.fail(f"cross: {player.who}'s search was not one for a cross battle")
    teams = [re.findall(r"the local team: fighters \[([^\]]*)\]", p.log()) for p in t.players]
    print("  the teams:", teams, flush=True)
    if not teams[0] or not teams[0][-1].replace(" ", "").startswith("500,200"):
        t.fail(f"cross: A's team is not Luffy and Goku (500, 200): {teams[0]}")
    first = teams[1][-1].split(",")[0].strip() if teams[1] else ""
    if not first.isdigit() or not 200 <= int(first) < 225:
        t.fail(f"cross: the stand-in's first fighter is not one of Dragon Ball's (200 to 224): {teams[1]}")
    yield from leave(t, "casual")
    yield "a look at the menu", after(3), 5
    close_a(t)
    yield "the end (A's game closed)", lambda: False, 30


def script_decline(t):
    a, b = t.players
    a.keys("10:DOWN,40:A")
    yield "both online menus up", lambda: a.status() == "ready" and b.status() == "ready", 40
    yield "the menu drawn", after(2.5), 5
    a.keys("10:A")
    yield from train(t, "casual")
    yield "match found", lambda: queue(a) == "found", JOIN_AFTER + 90
    yield "the stand-in accepts", lambda: asks(b).count("accept") >= 1, 10
    yield "a look at the box", after(1.5), 4
    a.answer("decline")
    yield "A's decline", lambda: "decline" in asks(a), 10
    if not pad.shows(a.log()).startswith("Fight"):
        t.fail(f"A's training did not go on after the decline: {pad.shows(a.log())}")
    yield "both search on", lambda: queue(a) == "searching" and queue(b) == "searching", 15
    yield f"found again after the {APART} seconds apart", lambda: queue(a) == "found" and queue(b) in ("found", "accepted"), APART + 30
    yield "the stand-in accepts again", lambda: asks(b).count("accept") >= 2, 10
    a.answer("accept")
    yield "A's accept taken", lambda: queue(a) not in ("found", "searching"), 15
    yield "the one select", lambda: "picking=1" in a.status(), 30
    a.pick(None, 2)
    yield "the match", lambda: a.status().startswith("in_match") and b.status().startswith("in_match"), 150
    yield "the result", lambda: a.status().startswith("result") and b.status().startswith("result"), 400
    yield from leave(t, "after the match")
    yield "the menu drawn", after(3), 5
    # a search given up with the stand-in in it (both search on after a decline): the stand-in leaves too
    a.keys("10:A")
    yield from train(t, "casual again")
    yield "match found again", lambda: queue(a) == "found", JOIN_AFTER + 90
    a.answer("decline")
    yield "both search on after the second decline", lambda: queue(a) == "searching" and queue(b) == "searching", 15
    a.leave_training()
    yield "A back on the menu", lambda: a.status() == "ready" and queue(a) == "idle", 20
    yield "the stand-in on its menu, no search", lambda: b.status() == "ready" and queue(b) == "idle", 30
    close_a(t)
    yield "the end (A's game closed)", lambda: False, 30


def script_idle(t):
    a, b = t.players
    yield "the stand-in's online menu up", lambda: b.status() == "ready", 40
    yield "ninety seconds with no press for A", after(90), 100
    if a.status() != "away" or asks(a) or asks(b) or b.status() != "ready" or queue(a) != "idle" or "keys:" in a.log():
        t.fail(f"something moved by itself: a {a.status()} {asks(a)}, stand-in {b.status()} {asks(b)}")
    say("test: ninety seconds, A still on the main menu (away), no ask from either game, no key for A; " + t.window_facts())
    close_a(t)
    yield "the end (A's game closed)", lambda: False, 30


def script_series(t):
    """a Casual series: match, REMATCH (the same teams, no select), CHARACTER SELECT (another fighter), LEAVE"""
    a, b = t.players
    a.keys("10:DOWN,40:A")
    yield "both online menus up", lambda: a.status() == "ready" and b.status() == "ready", 40
    yield "the menu drawn", after(2.5), 5
    a.keys("10:A")
    yield from one_match(t, "casual", 1)
    yield from menu_up(t, "after match 1")
    teams, kept = len(a.teams()), a.log().count("the last team again")
    a.choose("rematch")
    yield "the rematch: the fight", lambda: a.status().startswith("in_match") and b.status().startswith("in_match"), 90
    for player in t.players:
        if len(player.teams()) < 2 or player.teams()[-1] != player.teams()[-2]:
            t.fail(f"the rematch: {player.who} does not play its last team again: {player.teams()[-2:]}")
    if len(a.teams()) != teams + 1 or a.log().count("the last team again") != kept + 1:
        t.fail("the rematch: A's game did not go straight to the fight with its last team")
    if any("picked=1" in line or "picking=1" in line for line in a.seen[-4:]):
        t.fail(f"the rematch: A passed the select: {a.seen[-4:]}")
    yield from result(t, "match 2", 2)
    yield from menu_up(t, "after match 2")
    a.choose("select")
    yield "A on the select after CHARACTER SELECT", lambda: "choice=select" in a.status(), 15
    yield "the select drawn", after(2.5), 5
    a.pick([2], 2)
    yield "the match after CHARACTER SELECT", lambda: a.status().startswith("in_match") and b.status().startswith("in_match"), 150
    if a.teams()[-1] == a.teams()[-2]:
        t.fail(f"after CHARACTER SELECT and another pick A plays the same team: {a.teams()[-1]}")
    say(f"test: the stand-in {'picked again' if any('picking=1' in line for line in b.seen[-4:]) else 'kept its team'} after A's CHARACTER SELECT")
    yield from result(t, "match 3", 3)
    yield from leave(t, "after match 3")
    yield "the server ends the series as left", lambda: t.server.lines(r"series \S+ over: left"), 10
    close_a(t)
    yield "the end (A's game closed)", lambda: False, 30


def script_set(t):
    """a Ranked set to its end: after each match the loser takes REMATCH (A by script, the stand-in by itself)"""
    a, b = t.players
    a.keys("10:DOWN,40:A")
    yield "both online menus up", lambda: a.status() == "ready" and b.status() == "ready", 40
    yield "the menu drawn", after(2.5), 5
    a.keys("10:DOWN,40:A")
    yield from one_match(t, "ranked", 1)
    wins = {"1": 0, "2": 0}
    for number in range(1, 6):
        if number > 1:
            winner = yield from result(t, f"match {number}", number)
        else:
            # the first match's result line may have gone by now
            winner = re.search(r"winner=(\d)", [line for line in a.seen if line.startswith("result")][-1]).group(1)
        wins[winner] = wins.get(winner, 0) + 1
        say(f"test: match {number} to side {winner}; the set stands {wins['1']}-{wins['2']}")
        if max(wins["1"], wins["2"]) == 3:
            break
        yield from menu_up(t, f"after match {number}")
        asked = a.asked()
        if asked.get("ranked") != "1" or asked.get("need") != "3":
            t.fail(f"after match {number}: A's ask is not a ranked set's, first to 3: {asked}")
        if asked.get("choose") != "0":
            a.choose("rematch")
        yield f"match {number + 1}: the fight", lambda: a.status().startswith("in_match") and b.status().startswith("in_match"), 90
    else:
        t.fail(f"the set was not decided in five matches: {wins}")
    yield "the set is over: both back on the online menu, no menu", lambda: a.status() == "ready" and b.status() == "ready", 60
    if len(menus(a)) != sum(wins.values()) - 1:
        t.fail(f"A had {len(menus(a))} after-match menus in a set of {sum(wins.values())} matches")
    yield "a look at the menu", after(3), 5
    close_a(t)
    yield "the end (A's game closed)", lambda: False, 30


def script_left(t):
    """the stand-in takes LEAVE first (--stand-in-leaves 1): A's menu closes, A is back on the online menu"""
    a, b = t.players
    if not t.a.stand_in_leaves:
        t.fail("--test left needs --stand-in-leaves 1")
    a.keys("10:DOWN,40:A")
    yield "both online menus up", lambda: a.status() == "ready" and b.status() == "ready", 40
    yield "the menu drawn", after(2.5), 5
    a.keys("10:A")
    yield from one_match(t, "casual", 1)
    yield "A's after-match menu", lambda: menus(a) and a.status().startswith("ready at=select"), 40
    yield "the stand-in's LEAVE", lambda: "the after-match menu: leave" in b.log(), 20
    yield "both back on the online menu with no press of A's", lambda: a.status() == "ready" and b.status() == "ready", 30
    if "the after-match menu: " in a.log():
        t.fail("A's game took a choice though nobody pressed")
    close_a(t)
    yield "the end (A's game closed)", lambda: False, 30


def lobby_match(t, what, rematch=False):
    """from A's READY in a room of two to the after-match menu of that match"""
    a, b = t.players
    a.keys("10:A")
    yield f"{what}: A on the select, ready", lambda: a.status().startswith(("ready at=select", "starting")) and "lobby_act what=ready" in a.asks()[-1:], 20
    yield f"{what}: the stand-in's READY by itself", lambda: b.me().get("ready") is True or b.status().startswith("starting"), 30
    yield f"{what}: the start with the pick's clock", lambda: "picking=1" in a.status(), 30
    start = re.findall(r"command: start .*", a.log())[-1]
    if " pick=" not in start:
        t.fail(f"{what}: A's start has no pick's clock: {start}")
    a.pick([1], 2)
    yield f"{what}: the match", lambda: a.status().startswith("in_match") and b.status().startswith("in_match"), 150
    yield f"{what}: the result", lambda: a.status().startswith("result") and b.status().startswith("result"), 400
    yield from menu_up(t, what)
    if a.asked().get("lobby") != "1":
        t.fail(f"{what}: A's after-match menu is not a lobby's: {a.asked()}")
    if rematch:
        teams = len(a.teams())
        a.choose("rematch")
        yield f"{what}: the rematch's fight", lambda: a.status().startswith("in_match") and b.status().startswith("in_match"), 90
        if len(a.teams()) != teams + 1 or a.teams()[-1] != a.teams()[-2]:
            t.fail(f"{what}: A does not play its last team again in the rematch: {a.teams()[-2:]}")
        yield f"{what}: the rematch's result", lambda: a.status().startswith("result") and b.status().startswith("result"), 400
        yield from menu_up(t, what + ", after the rematch")
    a.choose("leave")
    yield f"{what}: A's BACK TO ROOM", lambda: "the after-match menu: leave" in a.log(), 10
    yield f"{what}: both back in the room", lambda: a.status() == "ready" and b.status() == "ready" and a.lobby().get("state") == "open", 60
    # the screen comes up in the frame after the status line
    yield f"{what}: A's menu is the room after BACK TO ROOM", lambda: "the online menu is the lobby's room" in a.log().split("status: result ")[-1], 5
    yield "a look at the room", after(3), 5


def script_lobby(t):
    """the stand-in's lobby joined from the list (a wrong password first when it is private), a match, BACK TO ROOM;
    then A leaves, makes a private lobby of its own, the stand-in joins it with the digits of A's room: a match,
    REMATCH, BACK TO ROOM, leave"""
    a, b = t.players
    private = t.a.stand_in_lobby == "private"
    if t.a.stand_in_lobby == "none":
        t.fail("--test lobby needs the stand-in's lobby (--stand-in-lobby private or public)")
    a.keys("10:DOWN,40:A")
    yield "both online menus up", lambda: a.status() == "ready" and b.status() == "ready", 40
    yield "the menu drawn", after(2.5), 5
    a.keys("10:DOWN,40:DOWN,70:A")
    yield "A's ask for the list", lambda: "lobbies" in a.asks(), 15
    listed = lambda: [lobby for lobby in a.ui().get("lobbies", {}).get("list", []) if lobby.get("host") == NAMES["b"]]
    yield "the stand-in's lobby in A's list", listed, 60
    entry = listed()[0]
    code = entry["code"]
    say(f"test: A's list has {entry.get('name')}, {entry.get('text')}, locked {entry.get('locked')}")
    if entry.get("state") != "open" or bool(entry.get("locked")) != private:
        t.fail(f"the stand-in's lobby is listed as {entry}")
    yield "a look at the list", after(2), 4
    join = lambda: (a.ui().get("lobbies", {}).get("join", {}).get("state"), a.ui().get("lobbies", {}).get("join", {}).get("why"))
    if private:
        a.keys("10:DOWN,40:A," + Test.digits("0000", "1111", 90))
        yield "the wrong password refused", lambda: join() == ("refused", "password"), 25
        yield "A's menu asks for the digits again", lambda: f"the join of the lobby {code} was refused: password" in a.log(), 5
        if a.lobby():
            t.fail("A is in the room with a wrong password")
        yield "a look at the digits", after(2), 4
        a.keys(Test.digits("1111", PASSWORD))
    else:
        a.keys("10:DOWN,40:A")
    yield "A in the stand-in's room", lambda: a.lobby().get("code") == code and len(a.lobby().get("members", [])) == 2, 25
    yield "A's menu is the room", lambda: f"the online menu is the lobby's room {code}" in a.log(), 5
    yield "a look at the room", after(2), 4
    yield from lobby_match(t, "the stand-in's lobby")
    # A leaves (the cursor a row down, on LEAVE) and makes a private lobby of its own: CREATE LOBBY, Private a step
    # to the right, CREATE, four digits
    a.keys("10:DOWN,40:A")
    yield "A out of the stand-in's room", lambda: not a.lobby() and "lobby_act what=leave" in a.asks(), 15
    yield "a look at the list", after(3), 5
    a.keys("10:A,50:RIGHT,80:UP,110:A," + Test.digits("0000", "2580", 170))
    yield "A's own room", lambda: a.lobby().get("host") == NAMES["a"] and any(
        ask.startswith("lobby_create private=On ") and ask.endswith(" password=2580") for ask in a.asks()), 20
    mine = a.lobby().get("code")
    if a.lobby().get("password") != "2580" or not a.lobby().get("locked"):
        t.fail(f"A's room is not locked with its digits: {a.lobby().get('password')!r}, locked {a.lobby().get('locked')}")
    yield "the stand-in leaves its lobby and joins A's", lambda: len(a.lobby().get("members", [])) == 2 and b.lobby().get("code") == mine, 90
    yield "a look at the room", after(2), 4
    yield from lobby_match(t, "A's own lobby", rematch=True)
    a.keys("10:DOWN,40:A")
    yield "A out of its room", lambda: not a.lobby(), 15
    yield "a look at the list", after(3), 5
    close_a(t)
    yield "the end (A's game closed)", lambda: False, 30


def script_alone(t):
    """the game opened alone (--alone): it takes Grand Online by its own presses, starts the client, plays a Casual
    match against the stand-in, LEAVE, and B on the online menu brings the player's own game back"""
    a, b = t.players
    yield "A's game made its session folder and started the client", lambda: bool(a.session()), 300

    def online():
        try:
            with open(os.path.join(a.session(), "online.txt"), encoding="utf-8") as f:
                return f.read().strip()
        except OSError:
            return ""
    yield "the client the game started says ready", lambda: online() == "ready", 60
    if not os.path.basename(a.session()).endswith("-alone"):
        t.fail(f"A's session folder is not one the game made alone: {a.session()}")
    yield "both online menus up", lambda: a.status() == "ready" and b.status() == "ready", 400
    yield "A signed in", lambda: a.ui().get("account", {}).get("state") == "signed_in", 30
    yield "the menu drawn", after(2.5), 5
    a.keys("10:A")
    yield from one_match(t, "casual", 1)
    yield from leave(t, "casual")
    yield "a look at the menu", after(3), 5
    a.keys("10:B")
    yield "A's own game back: away", lambda: a.status() == "away", 20
    yield "the own game runs on", after(4), 6
    if a.process.poll() is not None:
        t.fail(f"A's game ended with {a.process.poll()} after the online menu was closed")
    close_a(t)


def script_watch(t):
    """--watch: the owner's place: LOBBIES, the stand-ins' room of two, JOIN TO WATCH, their fight, the room again"""
    a, b = t.players
    yield "the stand-ins' room of two", lambda: getattr(t, "room", None), 900
    a.keys("10:DOWN,40:A")
    yield "A's online menu", lambda: a.status() == "ready", 400
    yield "the menu drawn", after(2.5), 5
    a.keys("10:DOWN,40:DOWN,70:A")
    yield "the room in A's list, as full", lambda: [(l.get("code"), l.get("state")) for l in a.ui().get("lobbies", {}).get("list", [])] == [(t.room, "full")], 20
    yield "a look at the list", after(1.5), 3
    a.keys("10:DOWN,40:A")
    yield "A's join to watch", lambda: "lobby_join" in asks(a) and a.lobby().get("watching") is True, 20
    yield "A's game plays the stand-ins' fight", lambda: a.status().startswith("in_match"), 240
    yield "its result", lambda: a.status().startswith("result"), 400
    winners = [re.search(r"winner=(\d)", p.status()) for p in (a, b)]
    if not all(winners) or winners[0].group(1) != winners[1].group(1):
        t.fail(f"watch: not the same winner: {a.status()} / {b.status()}")
    yield "A back in the room", lambda: a.status() == "ready" and a.lobby().get("watching") is True, 60
    if "both screens side by side" in a.log().split("status: starting match=")[-1]:
        t.fail("watch: A's window showed both screens from the watched match on")
    yield "a look at the room", after(3), 5
    close_a(t)


SCRIPTS = {"cross": script_cross, "watch": script_watch, "alone": script_alone, "main": script_main, "decline": script_decline, "idle": script_idle, "series": script_series, "set": script_set,
           "left": script_left, "lobby": script_lobby, "rosters": None}


def zakuros():
    out = subprocess.run(["powershell", "-NoProfile", "-Command",
                          "(Get-CimInstance Win32_Process -Filter \"Name='zakuro.exe' OR Name='OPFGOnline.exe'\" | "
                          "Where-Object { $_.CommandLine -like '*try-online-menu*' } | Measure-Object).Count"],
                         capture_output=True, text=True, check=False).stdout.strip()
    return out or "?"


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--test", choices=sorted(SCRIPTS), help="player A by script (keys.txt), then A's window closed")
    p.add_argument("--exe", help="another zakuro.exe in place of the play build's (one that is not the play build's prepares as with --fresh)")
    p.add_argument("--build", help="another build folder in place of build\\op-jp")
    p.add_argument("--pick", type=int, default=3, help="how far down the fighter list the stand-in picks")
    p.add_argument("--stage", type=int, default=1, help="how often the stand-in moves the cursor on the stage select")
    p.add_argument("--a-stage", type=int, default=2, help="--test: how far down the stage list player A goes for its first match "
                   "(a cross battle's list: 0 to 5 the game's six, 6 to 17 One Piece's others, 18 to 30 Dragon Ball's others)")
    p.add_argument("--without-stages", choices=("a", "stand-in"), help="that player's game has none of Dragon Ball's other "
                   "stages in its mods folder: its list is shorter, and a cross battle the other one hosts on one of them is "
                   "played on a stage both have")
    p.add_argument("--without-pictures", choices=("a", "stand-in"), help="that player's game has none of the pictures of Dragon "
                   "Ball's other stages (a game built before round 31): its stage list shows a plate on their rows")
    p.add_argument("--time", type=int, default=40, help="--test: the clock of each match, a count of 120 frames")
    p.add_argument("--silent", action="store_true", help="the player's game without sound too")
    p.add_argument("--stand-in-leaves", type=int, default=0, metavar="N",
                   help="the stand-in takes LEAVE on the after-match menu after the Nth match of a series (0: never)")
    p.add_argument("--stand-in-lobby", choices=("private", "public", "none"), default="private",
                   help=f"the lobby the stand-in opens when the player looks at the list (private: password {PASSWORD})")
    p.add_argument("--client", help="a folder with OPFGOnline.exe in place of the one built from this checkout")
    p.add_argument("--launcher", help="another checkout for server\\ and launcher\\tools\\e2e.py (with --client)")
    p.add_argument("--fresh", action="store_true", help="the games prepare their netplay save and states in the run's "
                   "folder, as on a first start (nothing of build\try-online\netplay is read or written)")
    p.add_argument("--keep", action="store_true", help="leave the run's folder (the logs)")
    p.add_argument("--shots", action="store_true", help="--test rosters: pictures of the three games' windows at each step, into --shot-dir")
    p.add_argument("--shot-dir", help="the player's game takes a picture of its window when a file take.txt in that folder "
                   "names one (for a look at a run with no monitor on)")
    p.add_argument("--cross", action="store_true", help="told for a cross battle: CASUAL's roster CROSS BATTLE "
                   "(dist\\Try Cross Battle.cmd). The stand-in follows the player's choice in every run")
    p.add_argument("--watch", action="store_true", help="two stand-ins play in a lobby with Watchers on; the player joins to watch")
    p.add_argument("--alone", action="store_true", help="the player's game opened alone, as dist\\Play One Piece.cmd opens it: "
                   "the game starts the online client itself when Grand Online is taken (docs\\LAUNCHER.md 4.8)")
    a = p.parse_args()
    a.script = SCRIPTS.get(a.test)
    if (a.test == "alone") != bool(a.alone and a.test) or (a.test == "watch") != bool(a.watch and a.test) or (a.alone and a.watch):
        say("  --test alone goes with --alone and --test watch with --watch, each with no other test; not both.")
        return 2
    # another program than the play build's would make its own states and delete the kept ones of the play build
    play = os.path.join(ROOT, "external", "zakuro", "target", "release", "zakuro.exe")
    a.fresh = a.fresh or bool(a.exe and os.path.normcase(os.path.abspath(a.exe)) != os.path.normcase(play))

    say("OPFG: try the online menu")
    mutex = only_one()
    if not mutex:
        say("  It is running already: look for the game's window (Zakuro) on the taskbar, or close that game first.")
        return 3
    if any(port_taken(port) for port in (PORT, PORT + 10, PORT + 11)):
        say(f"  Something on this PC uses port {PORT}, {PORT + 10} or {PORT + 11}: not started.")
        return 3
    one_job()
    before = (sha1(SAVE), sha1(os.path.join(PLAY, "settings.toml")))
    a.client = os.path.abspath(a.client) if a.client else client()
    if not a.client:
        return 1
    t = Rosters(a) if a.test == "rosters" else Try(a)

    @ctypes.WINFUNCTYPE(ctypes.c_int, ctypes.c_uint)
    def closing(_event):
        # Ctrl+C, or the console's window closed: Windows gives five seconds, the main loop does the rest
        t.stop_asked.set()
        t.stopped.wait(4.5)
        return 1

    kernel32.SetConsoleCtrlHandler(closing, True)
    try:
        t.start()
        t.play()
    except (RuntimeError, OSError, subprocess.CalledProcessError) as error:
        t.fail(str(error))
    except KeyboardInterrupt:
        pass
    finally:
        say()
        say("Ending: your game closed." if t.clients and t.clients[0].poll() is not None else "Ending.")
        t.stop()
        if t.contract:
            t.failed += t.contract.end()
        left = ""
        if a.keep or t.failed:
            left = f"its folder is left for the logs (deleted by the next start): {WORK}"
        elif not remove(WORK):
            left = f"its folder could not be deleted: {WORK}"
        t.stopped.set()
    remove(os.path.join(KEPT, "client-build"))  # what a compiler's helper still held right after the build
    after_run = (sha1(SAVE), sha1(os.path.join(PLAY, "settings.toml")))
    if after_run != before:
        t.fail(f"the play build's save or settings changed: {before} -> {after_run}")
    say(f"  the stand-in played {sum(1 for line in t.players[1].seen if line.startswith('result'))} match(es)" if len(t.players) > 1 else "")
    say(f"  the play build's save and settings are as they were: {after_run[0][:8]}, {after_run[1][:8]}")
    if a.test:
        for player in t.players:
            say(f"  {player.who}: " + " | ".join(player.seen))
        say(f"  processes of this run still there: {zakuros()}; port {PORT} {'still taken' if port_taken(PORT) else 'free'}; "
            f"folder {'there' if os.path.exists(WORK) else 'deleted'}")
    if left:
        say("  " + left)
    if t.failed:
        say("try online menu: FAILED\n  " + "\n  ".join(t.failed))
        return 1
    say("try online menu: done" if not a.test else f"try online menu, test {a.test}: PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())

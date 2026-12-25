r"""The game side of the launcher's link (docs\LAUNCHER.md section 4), tried with two real games on this PC.

    python -I tools\build\link_test.py [--only match,clock,cards,desync,gone,practice,crash,online,menu,alone,plain,select,menus,result,client,open] [--shots] [--cmd] [--keep]
    python -I tools\build\link_test.py --watch      the match part for somebody to look at (below)

It starts our Zakuro twice the way the launcher does (OPFG_NET=1, a session folder each with cmd.txt, status.txt
and game.log), hands both the launcher's commands by writing their cmd.txt, and reads their status.txt.

    match (default)   booting -> ready; the netplay save is the fixed one (the SHA-256 of tools\save\mksave.py)
                      hold -> ready at=select on both
                      game 1 picks a fighter on its character select and a stage on its stage select (scripted
                      presses; A on the stage select ends the pick) -> ready at=select picked=1
                      start to both: game 1 -> starting; game 2 -> starting picking=1, then it picks too
                      the stage in the core's log is the host's (game 1's), not the first one, the same on both
                      -> in_match -> result winner=1|2, the same on both. Two made up players fight (the core's
                      OPFG_TEST_LOCAL=mash) over a line with lag added (OPFG_TEST_LAG=30:10:20)
                      the teams in the core's log are the two picked, neither one a first boot's save offers
                      rematch -> starting -> in_match -> result on both; hold -> ready at=select; park -> ready
                      quit: both end with exit code 0
    clock             the pick's time runs out on game 2 (`start ... pick=<seconds>`): three fighters in the slots and
                      no Yes are the team; a team confirmed just before the end stays, with the stage under the
                      cursor; nothing picked is the first fighter alone
    cards             a session of two games with two fighters a side: each presses the second card's button four
                      times, 13 seconds apart (the two sides half a period apart: a press that falls into the
                      other side's switch is not taken by the game): the second fighter comes in, the first comes back, and again (the
                      app's log names what each press came to and who was in play); the same result on both sides
    desync (default)  a match in which game 2 flips a bit of its random state (OPFG_TEST_DESYNC):
                      desync frame=N on both
    gone (default)    a match in which game 2's process is killed: game 1 says disconnected
    refuse            a start with a team outside the game's rule (three fighters and two assists): both games say
                      error player 1's team is not one the game allows ...
    versions          two games that are not the same program refuse the match in words: another library (with --recomp2 a
                      real one, else OPFG_TEST_BUILD), then another app (OPFG_TEST_NAMES)
    cross             a cross battle has six stages: a start with a Dragon Ball fighter and the seventh stage is refused
                      by both games in the same words; with the switch OPFG_CROSS=1 the stage select's cursor stays on
                      the first six (nine times Down is the sixth, Up from the first stays), the app's list says so,
                      and the session's stage is the host's sixth
    practice          start mode=practice on one game -> in_match match=practice, park -> ready
    crash             one game told to crash: an exception's exit code and a `crash:` line last in game.log
    online            Grand Online in the main menu opens our online screen (OPFG_MENUS=1): away, ready, B, away
    menu              the online menu against a made-up launcher (docs\LAUNCHER.md 4.5): this script writes ui.json
                      and takes ask.txt, the game's buttons are pressed through keys.txt. No ui.json: the screen
                      says the launcher is not answering and only goes back. Then SETTINGS (a `set` ask), LOBBIES
                      (`lobbies`), CASUAL (ready at=select, no ask yet), B back from the select (ready), CASUAL again, a team and
                      a stage for training (`queue kind=casual ... roster=op` once it runs), a match found and A (`accept`), the search ended
                      by the launcher (asked for anew from training), out of training (`cancel`, ready), the launcher silent again, B (away), and a
                      hold while away (not taken). With --shots a picture of the window at each state, into
                      work\opfg-runtime\online\r14\
    alone             a game without the menu contract (no OPFG_MENUS): Grand Online opens the screen that says
                      online needs the launcher, nothing is written, B goes back
    plain             the game as the owner starts it alone (no OPFG_NET, no session folder: what
                      dist\Play One Piece.cmd does), on a new data folder: the first boot, Grand Online, the screen
                      that says online needs the launcher, B, the main menu again, and the game still runs. Its
                      buttons come by the game's frame (OPFG_TEST_INPUT), its log is the data folder's zakuro.log
    select            the game alone again, into VS Battle: the character select and the stage select show the top
                      screen with our own list beside it and never the bottom screen (the app's log says which
                      arrangement the window has and what our list shows): the cursor moves, R with nobody picked
                      brings the game's box (pick a fighter first) and A closes it, Y opens the crews and B closes
                      them, a pick, Start and the question, the second team, the stage select, and the fight on the
                      top screen alone
    client            the game alone starts the online client itself (docs\LAUNCHER.md 4.8; needs --client <folder
                      of OPFGOnline.exe>): a client file of the test's own (OPFG_CLIENT_FILE) names the client, a
                      settings file with no server and a sessions folder. Grand Online: the client is started on a
                      session folder the game made, online.txt says ready, the game becomes the client's game
                      (status ready, a fresh ui.json), B brings the player's own game back (status away), a second
                      Grand Online is served by the same client, B again, and the client ends with the game
    screens           the game alone through the item shop, Extras, the gallery, Options and Build a Pirate Crew's
                      first screens (round 20): each on the top screen alone, the shop's box drawn by the app
    open              a game started to open the online menu by itself (OPFG_MENUS=1 OPFG_ONLINE_OPEN=1): booting,
                      (away for a moment,) ready with the screen up, without a button

--cmd starts the games through dist\Play One Piece.cmd with `cmd /c`, as the launcher does: the command file then
stays until its game ends and hands the exit code on (no pictures that way: the window is not the process's).

The games play on their own data folder under work\opfg-runtime\link-test\ (the play build's settings with the
sound off, and its mods), so dist\ is not touched. Every part fails when a game it started did not run with the
play build's screens (`layout` and `wide` of dist\op-jp\appdata\zakuro\settings.toml; the game logs which settings
file it read and what it took from it): a window with the bottom screen under the top one means the game did not
find the settings. --shots saves pictures of the games' windows (the windows
alone, never the screen; needs ffmpeg 8 with gfxcapture) into work\opfg-runtime\seen\. The two windows do open
on the screen of whoever sits at the PC for the minutes this takes. Everything else is deleted at the end unless
--keep or a failure.

--watch is the match part made to be looked at (dist\Watch Netplay Test.cmd runs it): the two windows open side by
side at a size that fits the screen, game 1 with its sound and game 2 silent, the made-up players fight one match
and a rematch over the line with lag, our HUD on, and both games end by themselves. It plays in its own folder,
dist\watch-netplay-test\ (its own settings, the netplay save the game makes there), never in the play build's
appdata, and that folder is deleted at the end, passed or failed (kept with --keep, to read the logs). The picks
are made by script: keep the hands off the keyboard and the stick while it runs.
"""
import argparse
import ctypes
import ctypes.wintypes
import glob
import hashlib
import importlib.util
import os
import re
import shutil
import subprocess
import sys
import time
import types

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "contract"))
import pad  # noqa: E402
import check as contract  # noqa: E402  contract\link.json, the one description of the link

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
BAD = ("error", "desync", "disconnected")
# the fighters of a first boot's character select, by id (docs\engine\SAVE.md: a new save has bits 0, 1, 10 and 15)
FIRST_BOOT = {500, 501, 510, 515}


def pick_keys(downs, moves=0, move="DOWN"):
    """presses from the fresh character select of VS Battle: that many down, the fighter, done, yes. That is the
    whole pick of the team (the game's second select, the CPU's team, never comes up for a launcher's game): the
    game goes on to its stage select. There the cursor is moved that many times and A says the stage is chosen."""
    at = 10
    seq = []
    for _ in range(downs):
        seq.append(f"{at}:DOWN")
        at += 14
    at += 10
    for step, button in ((0, "A"), (60, "START"), (120, "A")):
        at += step
        seq.append(f"{at}:{button}")
    at += 330  # the stage select is up about 190 frames after the yes
    for _ in range(moves):
        seq.append(f"{at}:{move}")
        at += 30
    seq.append(f"{at + 30}:A")
    return "keys seq=" + ",".join(seq)


def write_cmd(session, line):
    path = os.path.join(session, "cmd.txt")
    with open(path + ".tmp", "w", encoding="ascii", newline="\n") as f:
        f.write(line + "\n")
    for _ in range(200):
        try:
            os.replace(path + ".tmp", path)
            return
        except PermissionError:
            time.sleep(0.005)
    raise SystemExit(f"could not write {path}")


def write_keys(session, seq):
    """a test's presses for the player, without the launcher's cmd.txt: keys.txt, taken once the last are done"""
    path = os.path.join(session, "keys.txt")
    end = time.monotonic() + 20
    while os.path.exists(path) and time.monotonic() < end:
        time.sleep(0.02)
    with open(path + ".tmp", "w", encoding="ascii", newline="\n") as f:
        f.write(f"keys seq={seq}\n")
    os.replace(path + ".tmp", path)


def game_log(session):
    try:
        with open(os.path.join(session, "game.log"), encoding="utf-8", errors="replace") as f:
            return f.read()
    except OSError:
        return ""


class MadeUpLauncher:
    """the launcher's side of the menu contract for one game, made up: ui.json written whole twice a second with
    a new t (and at once after a change), ask.txt claimed by renaming it"""

    SETTINGS = [("region", "Region", "Europe", ["North America", "South America", "Europe", "Middle East", "Africa", "Asia", "Oceania"]),
                ("max_ping", "Max ping", "150 ms", ["60 ms", "100 ms", "150 ms", "200 ms", "Any"]),
                ("strict", "Strict ranked search", "Off", ["On", "Off"]),
                ("search_again", "Search again", "Off", ["On", "Off"]),
                ("delay", "Input delay", "2 frames", ["0 frames", "1 frames", "2 frames", "3 frames", "4 frames"]),
                ("auto_delay", "Auto delay for ping", "On", ["On", "Off"]),
                ("match_sound", "Match found sound", "On", ["On", "Off"])]

    def __init__(self, session):
        import threading
        self.session = session
        # contract\link.json has the form; what is written is held against it
        self.ui = contract.state("op")
        self.ui["server"] = {"online": 12, "in_matches": 2, "notice": ""}
        self.ui["settings"] = [{"key": k, "name": n, "value": v, "values": vs} for k, n, v, vs in self.SETTINGS]
        self.lock = threading.Lock()
        self.writing = False
        self.stopped = False
        self.thread = threading.Thread(target=self.run, daemon=True)
        self.thread.start()

    def write(self):
        import json
        with self.lock:
            self.ui["t"] = int(time.time() * 1000)
            unfit = contract.fit(self.ui, contract.LINK["ui"])
            assert not unfit, f"the made-up launcher writes what contract\\link.json has not: {unfit}"
            path = os.path.join(self.session, "ui.json")
            with open(path + ".tmp", "w", encoding="utf-8", newline="\n") as f:
                json.dump(self.ui, f)
            for _ in range(200):
                try:
                    os.replace(path + ".tmp", path)
                    return
                except PermissionError:
                    time.sleep(0.005)

    def run(self):
        while not self.stopped:
            if self.writing:
                self.write()
            time.sleep(0.5)

    def set(self, **parts):
        """changes parts of ui.json (queue={...} is laid over the queue's fields) and writes it at once"""
        with self.lock:
            for name, value in parts.items():
                if isinstance(value, dict) and isinstance(self.ui.get(name), dict):
                    self.ui[name].update(value)
                else:
                    self.ui[name] = value
        self.writing = True
        self.write()

    def queue(self, state, **more):
        fields = {"state": state, "kind": "casual", "mode": "battle", "secs": 7, "accept_left": 0, "opponent": "",
                  "opponent_rank": "", "ping": 0, "text": ""}
        if state == "idle":
            fields.update(kind="", mode="", secs=0)
        if state in ("found", "accepted", "connecting", "starting"):
            fields.update(opponent="Zoro", ping=23)
        fields.update(more)
        self.set(queue=fields)

    def take_ask(self, seconds=10):
        """the game's next ask, claimed as the launcher claims it; None when none comes"""
        path = os.path.join(self.session, "ask.txt")
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            try:
                os.replace(path, path + ".taken")
                with open(path + ".taken", encoding="ascii") as f:
                    return f.readline().strip()
            except OSError:
                time.sleep(0.05)
        return None


def play_screens():
    """the play build's `layout` and `wide`, as its settings.toml has them (a file without the line: the app's
    own defaults, follow and false)"""
    have = {"layout": "follow", "wide": "false"}
    with open(os.path.join(ROOT, "dist", "op-jp", "appdata", "zakuro", "settings.toml"), encoding="utf-8") as f:
        for line in f:
            found = re.match(r'(layout|wide)\s*=\s*"?(\w+)"?\s*$', line)
            # the general settings come first; a game's own are in tables further down
            if line.startswith("["):
                break
            if found:
                have[found.group(1)] = found.group(2)
    return have["layout"], have["wide"]


def wrong_screens(log):
    """None when the game whose log this is ran with the play build's screens, else what is wrong. The game says
    `settings: <file> layout=<x> wide=<y> scale=<n>` when it starts"""
    said = re.findall(r"settings: (.*) layout=(\w+) wide=(\w+)", log)
    if not said:
        return "the game did not log which settings it read"
    file, layout, wide = said[-1]
    if (layout, wide) != play_screens():
        want = play_screens()
        return f"layout={layout} wide={wide} from {file}, the play build has layout={want[0]} wide={want[1]}"
    return None


def by_size(windows):
    """the windows with a picture in them, the largest first: the game has a small one of no size beside its own"""
    def area(hwnd):
        rect = ctypes.wintypes.RECT()
        ctypes.windll.user32.GetClientRect(ctypes.c_void_p(hwnd), ctypes.byref(rect))
        return rect.right * rect.bottom
    return sorted((hwnd for hwnd in windows if area(hwnd) > 0), key=area, reverse=True)


# what each game said the launcher pairs on (docs\LAUNCHER.md 4.4), by session folder: {"state": hex, "mods": hex or "none"}
PAIRING = {}


def status(session):
    """the first line of the game's status, without the two keys every hold line ends with (` state=<hex>
    mods=<hex>`, round 18): those are kept in PAIRING"""
    for _ in range(50):
        try:
            with open(os.path.join(session, "status.txt"), encoding="ascii", errors="replace") as f:
                line = f.readline().strip()
            said = dict(re.findall(r" (state|mods|app|cross)=(\w+)", line))
            if said:
                PAIRING[session] = said
            return re.sub(r" (state|mods|app|cross)=\w+", "", line)
        except (FileNotFoundError, PermissionError):
            time.sleep(0.01)
    return ""


class Test:
    def __init__(self, a):
        self.a = a
        self.work = os.path.join(ROOT, "dist", "watch-netplay-test") if a.watch else os.path.join(ROOT, "work", "opfg-runtime", "link-test")
        self.games = []
        self.failed = []
        self.seen = {}

    def start_game(self, instance, extra=None, plain=False):
        """`plain`: without the launcher's link, on a data folder of its own that starts empty but for the settings
        and the mods; the session folder is then only where it runs"""
        session = os.path.join(self.work, f"s{instance}")
        for _ in range(100):
            # a game just ended may still hold its log
            shutil.rmtree(session, ignore_errors=True)
            if not os.path.exists(session):
                break
            time.sleep(0.1)
        os.makedirs(session, exist_ok=True)
        env = dict(os.environ)
        appdata = os.path.join(self.work, "appdata")
        own = instance == 2 and self.a.recomp2
        if own:
            # another build makes its own start states: a data folder of its own, as on a second PC
            first, appdata = appdata, os.path.join(self.work, "appdata2")
            if not os.path.exists(appdata):
                shutil.copytree(first, appdata, ignore=shutil.ignore_patterns("netplay", "local"))
        env.update(APPDATA=appdata, LOCALAPPDATA=os.path.join(appdata, "local"), OPFG_NET="1", OPFG_GAME="op",
                   OPFG_SESSION_DIR=session, OPFG_CMD=os.path.join(session, "cmd.txt"),
                   OPFG_STATUS=os.path.join(session, "status.txt"), OPFG_LOG=os.path.join(session, "game.log"),
                   OPFG_INSTANCE="1" if own else str(instance), OP_NET_LOG=os.path.join(session, "net-{match}.log"))
        if plain:
            shutil.rmtree(os.path.join(self.work, "plain"), ignore_errors=True)
            shutil.copytree(os.path.join(appdata, "zakuro"), os.path.join(self.work, "plain", "zakuro"),
                            ignore=lambda folder, names: [n for n in names if n not in ("settings.toml", "mods") and folder.endswith("zakuro")])
            env = {name: value for name, value in os.environ.items() if not name.startswith(("OPFG_", "OP_NET"))}
            env.update(APPDATA=os.path.join(self.work, "plain"), LOCALAPPDATA=os.path.join(self.work, "plain", "local"))
        if self.a.shots or self.a.shot_at:
            # the app's own pictures of its window (shots.rs): asked for by `shot`, or at the frames --shot-at names
            env["OPFG_SHOT_DIR"] = os.path.join(session, "shots")
            if self.a.shot_at:
                env["OPFG_SHOT_AT"] = self.a.shot_at
        env.update(extra or {})
        zakuro = os.path.abspath(self.a.exe) if self.a.exe else os.path.join(os.path.abspath(self.a.zakuro), "target", "release", "zakuro.exe")
        game = os.path.abspath(self.a.build) if self.a.build else os.path.join(ROOT, "build", "op-jp")
        command = [zakuro, os.path.join(game, "game", "op-jp-base.cxi"), "--recompiled",
                   os.path.abspath((self.a.recomp2 if instance == 2 else None) or self.a.recomp or os.path.join(game, "recomp"))]
        if self.a.watch:
            # two windows side by side, as large as fits twice across the screen (3 at most, the play build's size:
            # the window is the top screen's shape, 400 x 240 times the scale, in the desktop's scaled pixels);
            # only the first one sounds, and a controller reaches the window in front only
            user32 = ctypes.windll.user32
            user32.SetProcessDPIAware()
            half = user32.GetSystemMetrics(0) // 2
            desktop = user32.GetDpiForSystem() / 96
            # (16:9 where the play build's settings have the wide view on, which the test's settings copy)
            with open(os.path.join(ROOT, "dist", "op-jp", "appdata", "zakuro", "settings.toml"), encoding="utf-8") as f:
                wide = any(line.strip() == "wide = true" for line in f)
            # the wide window is 16:9, and two of them at a whole size are exactly as wide as a 16:9 screen:
            # there the room kept for the windows' edges is given up, and `fit` takes the edges off the picture
            scale = int((half / desktop + 1) // (240 * 16 / 9)) if wide else int((half / desktop - 16) // 400)
            scale = max(1, min(3, scale))
            command += ["--scale", str(scale), "--at", f"{(instance - 1) * half},{int(60 * desktop)}", "--focus-pad"]
            if instance != 1 or self.a.silent:
                command.append("--mute")
        if self.a.cmd:
            # the way the launcher starts it: the play build's command file, which sets APPDATA itself (the play
            # build's settings), so the test's data folder and the silence go in as arguments
            command = [os.environ.get("ComSpec", "cmd.exe"), "/c", os.path.join(ROOT, "dist", "Play One Piece.cmd"),
                       "--mute", "--data", os.path.join(appdata, "zakuro")]
        process = subprocess.Popen(command, env=env, cwd=session, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.games.append((instance, session, process))
        self.seen[session] = []
        return session, process

    def wait(self, sessions, want, seconds, what, bad=BAD):
        """every session's status matches the regular expression `want` (from its start) within that time; every
        change is noted. Returns the lines, or None"""
        end = time.monotonic() + seconds
        while True:
            lines = []
            for session in sessions:
                line = status(session)
                if line and (not self.seen[session] or self.seen[session][-1] != line):
                    self.seen[session].append(line)
                    print(f"  {os.path.basename(session)}: {line}")
                lines.append(line)
            if all(re.match(want, line) for line in lines):
                return lines
            dead = [i for i, s, p in self.games if s in sessions and p.poll() is not None]
            if time.monotonic() > end or dead or any(line.startswith(bad) for line in lines):
                self.failed.append(f"{what}: wanted `{want}`, have {lines}" + (f", game {dead} ended" if dead else ""))
                print("  FAILED:", self.failed[-1])
                return None
            time.sleep(0.05)

    def shot(self, name, folder=None, width=600):
        """a picture of each game's window as the app itself composed it (its OPFG_SHOT_DIR: the frame read back before
        it is presented, so it is there with no monitor on, and it is the window alone). `folder`: where, in place of
        the folder seen in the scratch. `width` is not used any more: the picture has the window's own size"""
        if not self.a.shots or self.a.cmd:
            return
        for instance, session, process in self.games:
            shots = os.path.join(session, "shots")
            os.makedirs(shots, exist_ok=True)
            with open(os.path.join(shots, "take.tmp"), "w", encoding="ascii") as f:
                f.write(name)
            os.replace(os.path.join(shots, "take.tmp"), os.path.join(shots, "take.txt"))
            made = os.path.join(shots, re.sub(r"[^A-Za-z0-9_-]", "", name) + ".png")
            end = time.monotonic() + 6
            while time.monotonic() < end and not os.path.exists(made) and process.poll() is None:
                time.sleep(0.05)
            out = os.path.join(folder or self.a.shot_dir or os.path.join(ROOT, "work", "opfg-runtime", "seen"),
                               f"{name}-game{instance}.png" if folder or self.a.shot_dir else f"link-{name}-game{instance}.png")
            self.keep_picture(made, out, f"{name}, game {instance}")

    def keep_picture(self, made, out, what):
        """the app's picture to where it is kept, if it is one: there, the window's size, and not one flat colour"""
        if not os.path.exists(made):
            self.blank = getattr(self, "blank", 0) + 1
            print(f"  NO PICTURE of {what}: the app wrote none")
            return False
        try:
            from PIL import Image
            with Image.open(made) as picture:
                low, high = picture.convert("L").getextrema()
                size = picture.size
        except Exception as error:  # a picture that cannot be read is no picture
            low = high = 0
            size = (0, 0)
            print("  the picture cannot be read:", error)
        if high - low < 24 or size[0] < 400 or size[1] < 240:
            self.blank = getattr(self, "blank", 0) + 1
            print(f"  NO PICTURE of {what}: {size[0]} x {size[1]}, its darkest and lightest {low} and {high}")
            return False
        os.makedirs(os.path.dirname(out), exist_ok=True)
        shutil.copyfile(made, out)
        print(f"  picture {out} ({size[0]} x {size[1]})")
        return True

    def front(self):
        """the games' windows above the others, once (not kept there): started from a console they open behind"""
        user32 = ctypes.windll.user32
        for instance, _, process in self.games:
            found = []

            @ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
            def each(hwnd, _):
                pid = ctypes.c_ulong()
                user32.GetWindowThreadProcessId(ctypes.c_void_p(hwnd), ctypes.byref(pid))
                if pid.value == process.pid and user32.IsWindowVisible(ctypes.c_void_p(hwnd)):
                    found.append(hwnd)
                return True

            user32.EnumWindows(each, None)
            for hwnd in found:
                # topmost and back: above the rest without taking the keyboard; no move, no size, no activation
                for after in (-1, -2):
                    user32.SetWindowPos(ctypes.c_void_p(hwnd), ctypes.c_void_p(after), 0, 0, 0, 0, 0x0001 | 0x0002 | 0x0010)
                if self.a.watch:
                    self.fit(hwnd, instance)

    @staticmethod
    def fit(hwnd, instance):
        """a watch window that is wider than its half of the screen is made to fill that half exactly, in its
        own shape: at a whole scale two 16:9 windows are as wide as a 16:9 screen before their edges are
        counted, so they lay over each other by a few pixels and the right one hung off the screen"""
        user32, hwnd = ctypes.windll.user32, ctypes.c_void_p(hwnd)
        outer, edge, inner = ctypes.wintypes.RECT(), ctypes.wintypes.RECT(), ctypes.wintypes.RECT()
        user32.GetWindowRect(hwnd, ctypes.byref(outer))
        user32.GetClientRect(hwnd, ctypes.byref(inner))
        # the edge that is seen: the window's rectangle has an unseen border around it for the mouse
        if ctypes.windll.dwmapi.DwmGetWindowAttribute(hwnd, 9, ctypes.byref(edge), ctypes.sizeof(edge)):
            edge = outer
        half = user32.GetSystemMetrics(0) // 2
        if inner.right < 100 or inner.bottom < 100 or edge.right - edge.left <= half:
            return
        left, right = edge.left - outer.left, outer.right - edge.right
        width = half - ((edge.right - edge.left) - inner.right)
        height = round(width * inner.bottom / inner.right) + (outer.bottom - outer.top) - inner.bottom
        user32.SetWindowPos(hwnd, None, (instance - 1) * half - left, outer.top, half + left + right, height, 0x0004 | 0x0010)

    def prepare(self):
        shutil.rmtree(os.path.join(self.work, "s1"), ignore_errors=True)
        shutil.rmtree(os.path.join(self.work, "s2"), ignore_errors=True)
        data = os.path.join(self.work, "appdata", "zakuro")
        play = os.path.join(ROOT, "dist", "op-jp", "appdata", "zakuro")
        os.makedirs(data, exist_ok=True)
        with open(os.path.join(play, "settings.toml"), encoding="utf-8") as f:
            settings = f.read()
        if not self.a.watch:
            settings = settings.replace("mute = false", "mute = true")
        with open(os.path.join(data, "settings.toml"), "w", encoding="utf-8", newline="\n") as f:
            f.write(settings)
        if os.path.isdir(os.path.join(play, "mods")) and not os.path.isdir(os.path.join(data, "mods")):
            shutil.copytree(os.path.join(play, "mods"), os.path.join(data, "mods"))

    def paired(self, what):
        """what every game of a session test said for the launcher's pairing (docs/LAUNCHER.md 4.4): `state=` and
        `mods=` on its hold lines, the same on both games, and the same two numbers as the record line of its
        session log (`f 1 ... start=<hex> ... mods=<hex>`: what the session's greeting compared)"""
        said = [PAIRING.get(session) for _, session, _ in self.games]
        if len(said) < 2:
            return
        if not all(said) or any(set(keys) - {"cross"} != {"state", "mods", "app"} for keys in said) or said[0] != said[1]:
            self.failed.append(f"{what}: the games' state=, mods= and app= are not there or not the same: {said}")
            print("  FAILED:", self.failed[-1])
            return
        mods = "0" * 16 if said[0]["mods"] == "none" else said[0]["mods"]
        for _, session, _ in self.games:
            records = [re.search(r" start=(\w+).* mods=(\w+)", line) for log in sorted(glob.glob(os.path.join(session, "net-*.log")))
                       for line in open(log, encoding="utf-8", errors="replace") if line.startswith("f ")]
            # (a game that only watched has no session log)
            if not glob.glob(os.path.join(session, "net-*.log")):
                continue
            if not records or any(not record or record.groups() != (said[0]["state"], mods) for record in records):
                self.failed.append(f"{what}: {os.path.basename(session)} said {said[0]}, its session's record lines have "
                                   f"{[record and record.groups() for record in records]}")
                print("  FAILED:", self.failed[-1])
                return
        print(f"  for the launcher's pairing both games said state={said[0]['state']} mods={said[0]['mods']}: the record lines' start and mods")

    def stop(self):
        """quit to every game still running; each has to end with 0"""
        self.paired("pairing")
        for _, session, process in self.games:
            if process.poll() is None:
                write_cmd(session, "quit")
        for instance, _, process in self.games:
            try:
                code = process.wait(15)
            except subprocess.TimeoutExpired:
                code = "no end"
            if code != 0:
                self.failed.append(f"game {instance} ended with {code} after quit")
            print(f"  game {instance}: exit {code}")
        self.kill()

    def kill(self, only=None):
        """whatever still runs, with the game a command file started"""
        for instance, _, process in self.games:
            if process.poll() is None and only in (None, instance):
                subprocess.run(["taskkill", "/PID", str(process.pid), "/T", "/F"], capture_output=True, check=False)
                try:
                    process.wait(10)
                except subprocess.TimeoutExpired:
                    pass
        if only is None:
            self.games = []

    def pair(self, extra1=None, extra2=None, through=True):
        """two games at the hold point"""
        test = {"OPFG_TEST_KEYS": "1", "OPFG_TEST_LAG": self.a.lag}
        if self.a.recomp2 and through:
            test["OPFG_TEST_BUILD"] = "two-builds-test"
        s1, _ = self.start_game(1, {**test, "OPFG_TEST_LOCAL": "mash:11", **(extra1 or {})})
        s2, _ = self.start_game(2, {**test, "OPFG_TEST_LOCAL": "mash:22", **(extra2 or {})})
        return (s1, s2) if self.wait([s1, s2], "ready$", 300, "boot") else None

    def starts(self, match, more=""):
        a = self.a
        common = f"delay=2 seed=123456 rounds=3 ranked=0 match={match} p1_name=One%20A p2_name=Two {more}".strip()
        return (f"start game=op mode=battle side=1 local_port={a.port} remote=127.0.0.1:{a.port + 1} {common}",
                f"start game=op mode=battle side=2 local_port={a.port + 1} remote=127.0.0.1:{a.port} {common}")

    def same_winner(self, lines, what):
        winners = [re.search(r"winner=(\d)", line).group(1) for line in lines]
        if winners[0] != winners[1] or winners[0] not in "12":
            self.failed.append(f"{what}: winners {winners}, wanted the same side on both and not a draw")
            print("  FAILED:", self.failed[-1])

    def match(self):
        print("match: boot (the first run of a build makes the netplay save and the states: two boots, 4,900 frames)")
        both = self.pair()
        if not both:
            return
        s1, s2 = both
        if self.a.watch:
            self.front()
        self.check_save()
        print("hold")
        for session in both:
            write_cmd(session, "hold")
        if not self.wait(both, "ready at=select$", 20, "hold"):
            return
        print(f"game 1 picks (the fighter {self.a.picks[0]} down the list, the stage {self.a.stages[0]} down its list)")
        write_cmd(s1, pick_keys(self.a.picks[0], self.a.stages[0], self.a.stage_key))
        if not self.wait([s1], "ready at=select picked=1$", 60, "the pick of game 1"):
            return
        self.shot("picked")
        print("start; game 2 has not picked yet")
        one, two = self.starts("t1", f"time={self.a.time}")
        write_cmd(s1, one)
        write_cmd(s2, two)
        if not (self.wait([s1], "starting match=t1$", 20, "start taken by game 1")
                and self.wait([s2], "starting match=t1 picking=1$", 20, "game 2 waits for its pick")):
            return
        print(f"game 2 picks (the fighter {self.a.picks[1]} down the list, the stage {self.a.stages[1]} down its list)")
        write_cmd(s2, pick_keys(self.a.picks[1], self.a.stages[1], self.a.stage_key))
        if not self.wait(both, "in_match match=t1$", 90, "match 1 on"):
            return
        time.sleep(5)
        self.shot("match")
        lines = self.wait(both, "result winner=", 150, "match 1 result")
        if not lines:
            return
        self.same_winner(lines, "match 1")
        self.check_teams(both)
        self.shot("result")
        print("rematch")
        for session in both:
            write_cmd(session, "rematch seed=654321 match=t2")
        if not (self.wait(both, "starting match=t2$", 20, "rematch taken") and self.wait(both, "in_match match=t2$", 60, "match 2 on")):
            return
        lines = self.wait(both, "result winner=", 150, "match 2 result")
        if not lines:
            return
        self.same_winner(lines, "match 2")
        if self.a.watch:
            time.sleep(4)
        print("hold, then park")
        for session in both:
            write_cmd(session, "hold")
        if not self.wait(both, "ready at=select$", 20, "hold after a result"):
            return
        for session in both:
            write_cmd(session, "park")
        self.wait(both, "ready$", 20, "park")

    def check_save(self):
        """the save the games play on is the fixed netplay save: mksave.py's own expected SHA-256"""
        spec = importlib.util.spec_from_file_location("mksave", os.path.join(ROOT, "tools", "save", "mksave.py"))
        mksave = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mksave)
        saves = glob.glob(os.path.join(self.work, "appdata", "zakuro", "netplay", "*", "save-*", "**", mksave.NAME), recursive=True)
        digests = {hashlib.sha256(open(save, "rb").read()).hexdigest() for save in saves}
        ok = len(saves) == 1 and digests <= set(mksave.EXPECTED.values())
        print(f"  the kept netplay save: {digests}, {'the fixed netplay save of mksave.py' if ok else 'NOT the expected bytes'}")
        if not ok:
            self.failed.append(f"the netplay save: {len(saves)} files, sha256 {digests}")

    def check_teams(self, both):
        """what the core agreed on: each side's own pick, the same on both, and no fighter of a first boot"""
        teams = []
        for session in both:
            with open(os.path.join(session, "net-t1.log"), encoding="utf-8", errors="replace") as f:
                agreed = next((line for line in f if line.startswith("# agreed")), "")
            teams.append([int(n) for n in re.findall(r"fighters: \[(\d+),", agreed)])
        print(f"  teams the two sides agreed on (first fighter of side 1, of side 2): {teams}")
        first = FIRST_BOOT
        if teams[0] != teams[1] or len(teams[0]) != 2 or set(teams[0]) & first or teams[0][0] == teams[0][1]:
            self.failed.append(f"teams: {teams}; wanted two picks beyond a first boot's fighters {sorted(first)}, the same on both")
            print("  FAILED:", self.failed[-1])
        # the stage: the one the host's player (game 1) chose on its own stage select, on both games
        stages, chose = [], []
        for session in both:
            with open(os.path.join(session, "net-t1.log"), encoding="utf-8", errors="replace") as f:
                agreed = next((line for line in f if line.startswith("# agreed")), "")
            stages += re.findall(r"stage: (\d+)", agreed)
            with open(os.path.join(session, "game.log"), encoding="utf-8", errors="replace") as f:
                chose += re.findall(r"the player chose stage (\d+)", f.read())[-1:]
        print(f"  the stage the two sides agreed on: {stages}; chosen on the stage selects of game 1 and 2: {chose}")
        if len(stages) != 2 or len(chose) != 2 or stages != [chose[0]] * 2 or (self.a.stages[0] and stages[0] == "0"):
            self.failed.append(f"stage: agreed {stages}, chosen {chose}; wanted the host's choice on both, and not the first stage")
            print("  FAILED:", self.failed[-1])

    def clock(self):
        """the pick's time runs out on game 2 (`start ... pick=<seconds>`), three times: with three fighters in the
        slots and no Yes (they are the team), right after the Yes (the confirmed team stays, the stage is the one
        under the cursor), and with nothing picked (the first fighter alone)"""
        print("clock: the pick's time runs out on game 2")
        both = self.pair()
        if not both:
            return
        s1, s2 = both

        def round_(match, keys, seconds, want, lines, never=()):
            for session in both:
                write_cmd(session, "hold")
            if not self.wait(both, "ready at=select$", 20, f"{match}: hold"):
                return False
            write_cmd(s1, pick_keys(self.a.picks[0], 1, self.a.stage_key))
            if not self.wait([s1], "ready at=select picked=1$", 60, f"{match}: the pick of game 1"):
                return False
            before = len(game_log(s2))
            if keys:
                write_keys(s2, keys)
            one, two = self.starts(match, f"time={self.a.time} pick={seconds}")
            write_cmd(s1, one)
            write_cmd(s2, two)
            began = time.monotonic()
            if not self.wait([s2], f"starting match={match} picking=1$", 10, f"{match}: game 2 waits for its pick"):
                return False
            if not self.wait([s2], f"(starting|in_match) match={match}$", seconds + 12, f"{match}: game 2 starts when the time is up"):
                return False
            took = time.monotonic() - began
            if not self.wait(both, f"in_match match={match}$", 90, f"{match}: the match is on"):
                return False
            with open(os.path.join(s2, f"net-{match}.log"), encoding="utf-8", errors="replace") as f:
                agreed = next((line for line in f if line.startswith("# agreed")), "")
            teams = [[int(n) for n in found.split(",") if n.strip() and int(n) != 65535] for found in re.findall(r"fighters: \[([^\]]*)\]", agreed)]
            log = game_log(s2)[before:]
            print(f"  {match}: started {took:.1f} s after the start (the pick's time: {seconds} s); the teams agreed on: {teams}")
            ok = len(teams) == 2 and teams[1] == want and seconds - 1 <= took <= seconds + 9
            ok = ok and all(line in log for line in lines) and not any(line in log for line in never)
            if not ok:
                self.failed.append(f"{match}: teams {teams} after {took:.1f} s, wanted side 2 = {want} after about {seconds} s, "
                                   f"with {lines} and without {list(never)} in game 2's log")
                print("  FAILED:", self.failed[-1])
            for session in both:
                write_cmd(session, "park")
            # (the game parked second sees the other side go first: that is no fault here)
            return self.wait(both, "ready$", 30, f"{match}: park", bad=("error", "desync"))

        down = self.a.picks[1]
        # three fighters put into the slots, no Start: fighter 500 + n is n rows down the list
        slots = ",".join([f"{10 + 14 * i}:DOWN" for i in range(down)]
                         + [f"{20 + 14 * down}:A", f"{60 + 14 * down}:DOWN", f"{90 + 14 * down}:A", f"{130 + 14 * down}:DOWN", f"{160 + 14 * down}:A"])
        print("  three fighters in the slots, no Yes")
        if not round_("c1", slots, 8, [500 + down, 501 + down, 502 + down], ["the pick's time is up: the team in the slots"]):
            return
        print("  the Yes just before the time is up")
        yes = ",".join([f"{10 + 14 * i}:DOWN" for i in range(3)] + ["62:A", "122:START", "182:A"])
        if not round_("c2", yes, 5, [503], ["the team is confirmed: the stage select is next, no second select", "the pick's time is up on the stage select"],
                      never=["the team in the slots", "the first fighter alone"]):
            return
        print("  nothing picked")
        round_("c3", "", 5, [500], ["nobody picked a team in time: the first fighter alone"])

    def desync(self):
        print("desync: game 2 flips a bit of its random state before frame 300")
        both = self.pair(extra2={"OPFG_TEST_DESYNC": "300"})
        if not both:
            return
        for session, line in zip(both, self.starts("d1", "p1=500 p2=501")):
            write_cmd(session, line)
        if self.wait(both, "in_match match=d1$", 90, "the match of the desync"):
            self.wait(both, r"desync frame=\d+ match=d1$", 60, "desync", bad=("error", "disconnected", "result"))

    def refuse(self):
        print("refuse: player 1's team is three fighters and two assists, which is no team of the game")
        both = self.pair()
        if not both:
            return
        for session, line in zip(both, self.starts("r1", "p1=500+501+502/523+524 p2=503/530+531+532")):
            write_cmd(session, line)
        lines = self.wait(both, "error player 1's team is not one the game allows", 40, "the refusal", bad=("desync", "disconnected", "result", "in_match"))
        if lines and lines[0] != lines[1]:
            self.failed.append(f"refuse: the two games say different things: {lines}")

    def versions(self):
        """two players with different programs do not play, and the sentence says what to do: another library (the
        recompiled game, its compiler or its linker: the build id), then another app"""
        ways = [("another library", None if self.a.recomp2 else {"OPFG_TEST_BUILD": "another-linker"},
                 r"error the other player's game is another build \(.+, this one is .+\): both need the same version of Ohera Online"),
                ("another app", {"OPFG_TEST_NAMES": "app:1234"},
                 "error the other player has another version of Ohera Online: both need the same one")]
        for what, extra, says in ways:
            print(f"versions: game 2 is {what}: both games refuse the match in words")
            if what == "another app" and self.a.recomp2:
                continue
            both = self.pair(extra2=extra, through=False)
            if not both:
                return
            for session, line in zip(both, self.starts("v1", "p1=500 p2=501")):
                write_cmd(session, line)
            for line in self.wait(both, says, 40, "the refusal", bad=("desync", "disconnected", "result", "in_match")) or ():
                print("   ", line)
            self.kill()

    def cross(self):
        print("cross: a cross battle (a Dragon Ball fighter in player 1's team) on a thirty-second stage: both games refuse it in words")
        both = self.pair()
        if not both:
            return
        for session, line in zip(both, self.starts("x1", "p1=200 p2=501 stage=31")):
            write_cmd(session, line)
        lines = self.wait(both, "error a cross battle is played on the first 31 stages only, and the host chose stage 32", 40, "the refusal",
                          bad=("desync", "disconnected", "result", "in_match"))
        if lines and lines[0] != lines[1]:
            self.failed.append(f"cross: the two games say different things: {lines}")
        self.kill()
        print("cross: with the switch on (OPFG_CROSS=1) the stage select offers every stage of the two games (round 30): nine times Down is the "
              "tenth, one of One Piece's that a cross battle did not have, and the match is played there")
        # (--calm: no random presses in the fight, so its pictures show where the two sides start; the clock ends it)
        cross = {"OPFG_CROSS": "1", **({"OPFG_TEST_LOCAL": "hid"} if self.a.calm else {})}
        both = self.pair(cross, dict(cross))
        if not both:
            return
        s1, s2 = both
        for session in both:
            write_cmd(session, "hold")
        if not self.wait(both, "ready at=select$", 20, "hold"):
            return
        # game 1: a mixed team, which the original cross battle did not have: Luffy on the first tab, then R to One
        # Piece's assists and R to Dragon Ball's fighters and Goku, its first row; done, yes; nine times Down on the
        # stage select
        stage = ",".join(f"{900 + 30 * at}:DOWN" for at in range(9))
        write_cmd(s1, f"keys seq=60:A,150:R,330:R,390:A,510:START,570:A,{stage},1230:A")
        time.sleep(1.8)
        self.shot("cross-tab-fighters")
        time.sleep(2.0)
        self.shot("cross-tab-assists")
        time.sleep(3.7)
        self.shot("cross-select-mixed")
        # (between the select and the stage select the game's picture is black for two seconds: no list, no frame)
        time.sleep(2.7)
        self.shot("cross-between-selects")
        # (the stage select is up about 13 s after the command, the ninth Down 4 s later, A a second after that)
        time.sleep(9.0)
        self.shot("cross-stage-select")
        if not self.wait([s1], "ready at=select picked=1$", 60, "the pick of game 1"):
            return
        self.shot("cross-picked")
        one, two = self.starts("x2")
        write_cmd(s1, one)
        write_cmd(s2, two)
        if not self.wait([s2], "starting match=x2 picking=1$", 20, "game 2 waits for its pick"):
            return
        # game 2: a whole team of Dragon Ball's, its first three fighters, which the select of a cross session lists
        # after One Piece's 23 (rows 23 to 25; the first is Goku, whose own id 0 the game's plates take for empty);
        # then three times Up from the first stage, which goes round to the list's twenty-ninth, one of Dragon Ball's others
        # (through the tabs: R w/ nobody picked goes to Dragon Ball's fighters, since the game opens no assists' tab
        # then; its first two; R to Dragon Ball's assists and the first two of them. w/ the three columns full the
        # game asks at once whether to go w/ these members: A is yes)
        write_cmd(s2, "keys seq=30:R,120:A,150:DOWN,180:A,270:R,390:A,420:DOWN,540:A,720:A,1050:UP,1080:UP,1110:UP,1170:A")
        time.sleep(3.8)
        self.shot("cross-tab-db-fighters")
        time.sleep(2.0)
        self.shot("cross-tab-db-assists")
        time.sleep(2.0)
        self.shot("cross-tab-db-assists-picked")
        time.sleep(2.4)
        self.shot("cross-select-dragon-ball")
        if not self.wait(both, "in_match match=x2$", 120, "the match on"):
            return
        # (the fight's HUD comes on about 3.1 s after the match is on: the first picture is the fight's start)
        time.sleep(3.2)
        self.shot("cross-fight-start")
        time.sleep(1.5)
        self.shot("cross-fight")
        for session, stage in ((s1, 9), (s2, 28)):
            log = game_log(session)
            for needed in ("our list: stages of a cross battle, 31 rows", f"the player chose stage {stage}"):
                if needed not in log:
                    self.failed.append(f"cross: {os.path.basename(session)}'s log lacks {needed!r}")
                    print("  FAILED:", self.failed[-1])
        try:
            with open(os.path.join(s1, "net-x2.log"), encoding="utf-8", errors="replace") as f:
                agreed = re.search(r"# agreed: .*", f.read())
        except OSError:
            agreed = None
        print("  the core:", agreed.group(0)[:160] if agreed else "no session log")
        if not agreed or "stage: 9" not in agreed.group(0):
            self.failed.append("cross: the session's stage is not the host's tenth (stage 9)")
            print("  FAILED:", self.failed[-1])
        teams = re.findall(r"fighters: \[([^\]]*)\]", agreed.group(0)) if agreed else []
        print("  the teams agreed on:", teams)
        if len(teams) != 2 or not teams[0].replace(" ", "").startswith("500,200,"):
            self.failed.append(f"cross: player 1's team is not the mixed one, Luffy and Goku as a guest (500, 200): {teams}")
            print("  FAILED:", self.failed[-1])
        if len(teams) != 2 or not teams[1].replace(" ", "").startswith("200,201,65535"):
            self.failed.append(f"cross: player 2's team is not Dragon Ball's first two fighters as guests (200, 201): {teams}")
            print("  FAILED:", self.failed[-1])
        assists = re.findall(r"assists: \[([^\]]*)\]", agreed.group(0)) if agreed else []
        print("  the assists agreed on:", assists)
        if len(assists) != 2 or not assists[1].replace(" ", "").startswith("25,"):
            self.failed.append(f"cross: player 2's team has not Dragon Ball's first assist (25): {assists}")
            print("  FAILED:", self.failed[-1])
        if "a cross session's select: Dragon Ball's rows" not in game_log(s2):
            self.failed.append("cross: game 2's log does not say the select lists Dragon Ball's fighters")
            print("  FAILED:", self.failed[-1])
        # the fight to its end: both say the same result, no desync
        lines = self.wait(both, "result winner=", 240, "the cross match's result", bad=("desync", "error", "disconnected"))
        if lines and lines[0] != lines[1]:
            self.failed.append(f"cross: the two games' results differ: {lines}")
        if lines:
            # the result screen of a team picked on the select: game 1's begins w/ Luffy, game 2's w/ Goku
            time.sleep(4)
            self.shot("cross-result")

    def mixed(self):
        """teams by name in a cross session (the switch on): which shapes load and play to a result. The original
        cross battle is a whole team of one game against a whole team of the other; a mixed team is new"""
        shapes = [
            # whole team against whole team (the original cross battle): 1, 2, 3 fighters, 0, 2, 4 assists
            ("whole-1v1", "p1=200 p2=500"),
            ("whole-1v1-four-assists", "p1=200/25+26+27+28 p2=500/523+524+525+526"),
            ("whole-db-v-whole-op", "p1=200+201/25+26 p2=500+501/523+524"),
            ("whole-3v3", "p1=200+201+202 p2=500+501+502"),
            # a mixed team against a whole one
            ("mixed-v-whole", "p1=500+200/25+523 p2=503+504/524+525"),
            ("mixed-3-v-whole-3", "p1=500+200+501 p2=201+202+203"),
            # mixed against mixed
            ("op-and-db-fighters", "p1=500+200 p2=201+501"),
            ("mixed-with-both-assists", "p1=500+200/523+25 p2=201+501/26+524"),
            ("mixed-3v3", "p1=500+200+501 p2=201+502+202"),
            ("same-fighter-both-sides", "p1=200+500 p2=200+501"),
            # one fighter with the other game's assists
            ("op-fighter-db-assist", "p1=500/25+26 p2=501"),
            ("op-fighter-db-four-assists", "p1=500/25+26+27+28 p2=501"),
            ("db-fighter-op-assist", "p1=200/523+524 p2=501"),
            # (what the desync of that one hangs on)
            ("db-fighter-db-assist", "p1=200/25+26 p2=501"),
            ("db-fighter-op-assist-v-db", "p1=200/523+524 p2=201"),
            ("db-fighter-op-assist-side-2", "p1=501 p2=200/523+524"),
            ("two-db-fighters-op-assist", "p1=200+201/523+524 p2=501"),
        ]
        only = [name for name in self.a.shapes.split(",") if name]
        cross = {"OPFG_CROSS": "1"}
        table = []
        for at, (name, teams) in enumerate(shapes):
            if only and name not in only:
                continue
            print(f"mixed: {name}: {teams}")
            before = len(self.failed)
            both = self.pair(cross, dict(cross))
            if not both:
                table.append((name, teams, "the games did not pair"))
                continue
            for session, line in zip(both, self.starts(f"m{at}", f"{teams} stage=0 time=25")):
                write_cmd(session, line)
            said = "no fight"
            if self.wait(both, rf"in_match match=m{at}$", 90, f"mixed {name}: the fight"):
                time.sleep(5.0)
                self.shot(f"mixed-{name}")
                lines = self.wait(both, "result winner=", 240, f"mixed {name}: the result", bad=("desync", "error", "disconnected"))
                said = "played to a result" if lines and lines[0] == lines[1] else f"no common result: {lines or [status(s) for s in both]}"
                if lines:
                    # (the winner's pose, then the result screen)
                    time.sleep(2.5)
                    self.shot(f"mixed-{name}-pose")
                    time.sleep(6.0)
                    self.shot(f"mixed-{name}-result")
            else:
                said = f"no fight: {[status(s) for s in both]}"
            odd = [line for s in both for line in game_log(s).splitlines() if " ERROR " in line or "unmapped" in line][:3]
            table.append((name, teams, said + (f"; log: {odd}" if odd else "")))
            del self.failed[before:]
            if "played to a result" not in said:
                self.failed.append(f"mixed {name} ({teams}): {said}")
            self.kill()
        print("mixed: what each shape did")
        for name, teams, said in table:
            print(f"  {name}: {teams}: {said}")

    def calls(self):
        """a calm fight of a cross session (nobody attacks: the clock ends it) in which each side presses its cards'
        buttons by a script. A card of assists: a quarter circle forward and the button calls the upper one, a
        quarter circle back the lower one (cards.rs); a card with a fighter: the button alone is the switch. A
        picture 0.7 s after each press of game 1's side; the log says what each press did; the same result on both
        games, no desync"""
        shapes = [
            # one fighter, the second card two Dragon Ball assists, the third two of One Piece's: an assist of
            # either game called by a One Piece fighter (side 1) and by a Dragon Ball fighter (side 2)
            ("each-fighter-both-assists", "p1=500/25+26+523+524 p2=200/27+28+525+526",
             [(840, "CARD2", "f"), (1380, "CARD3", "f"), (1920, "CARD2", "b"), (2460, "CARD3", "b")]),
            # two fighters and an assist of each game on the third card: the One Piece fighter calls the Dragon Ball
            # assist, the tag-in to the other game's fighter, who then calls both
            ("tag-in-then-call", "p1=500+200/25+523 p2=201+501/26+524",
             [(840, "CARD3", "f"), (1380, "CARD2", ""), (1920, "CARD3", "f"), (2460, "CARD3", "b")]),
        ]
        only = [name for name in self.a.shapes.split(",") if name]
        calm = {"OPFG_CROSS": "1", "OPFG_TEST_LOCAL": "hid"}
        table = []
        for at, (name, teams, presses) in enumerate(shapes):
            if only and name not in only:
                continue
            print(f"calls: {name}: {teams}")
            before = len(self.failed)
            both = self.pair(calm, dict(calm))
            if not both:
                continue
            for session, line in zip(both, self.starts(f"c{at}", f"{teams} stage=0 time=50")):
                write_cmd(session, line)
            said = "no fight"
            if self.wait(both, rf"in_match match=c{at}$", 90, f"calls {name}: the fight"):
                for side, session in enumerate(both):
                    # (forward is where the side's fighter faces at the fight's start; nobody walks past the other)
                    ahead, behind = ("RIGHT", "LEFT") if side == 0 else ("LEFT", "RIGHT")
                    keys = []
                    for frame, card, motion in presses:
                        frame += 270 * side
                        way = {"f": ahead, "b": behind}.get(motion)
                        if way:
                            keys += [f"{frame - 18}:DOWN", f"{frame - 12}:DOWN+{way}", f"{frame - 6}:{way}"]
                        keys.append(f"{frame}:{card}")
                    write_cmd(session, "keys seq=" + ",".join(keys))
                start = time.monotonic()
                for number, (frame, card, motion) in enumerate(presses, 1):
                    time.sleep(max(0.0, start + frame / 60 + 0.7 - time.monotonic()))
                    self.shot(f"calls-{name}-{number}-{card.lower()}{motion}")
                lines = self.wait(both, "result winner=", 260, f"calls {name}: the result", bad=("desync", "error", "disconnected"))
                results = [line.split(" match=")[0] for line in lines] if lines else []
                said = f"to the clock's end, {results[0]}" if results and results[0] == results[1] else f"no common result: {lines or [status(s) for s in both]}"
            else:
                said = f"no fight: {[status(s) for s in both]}"
            for session in both:
                write_cmd(session, "keys seq=")
            did = []
            for number, session in enumerate(both, 1):
                pressed = re.findall(r"the button of card (\d): (.*)", game_log(session))
                did.append(f"game {number}: " + " | ".join(f"card {card}: {what[:90]}" for card, what in pressed))
            table.append((name, teams, said, did))
            del self.failed[before:]
            calls = sum(line.count("assist") - line.count("card of assists") for line in did)
            wanted = 2 * sum(1 for _, _, motion in presses if motion)
            if calls != wanted:
                self.failed.append(f"calls {name}: {calls} of the {wanted} presses after a quarter circle called an assist")
            if "the clock's end" not in said:
                self.failed.append(f"calls {name} ({teams}): {said}")
            self.kill()
        print("calls: what each shape did")
        for name, teams, said, did in table:
            print(f"  {name}: {teams}: {said}")
            for line in did:
                print(f"    {line}")

    def roster(self):
        """the launcher's roster (docs\\RUNTIME.md round 25), w/o the switch OPFG_CROSS: a game that has Dragon Ball's
        cost table and cards says `cross=1` in its ready line; `hold roster=cross` opens the select of four tabs
        and the status says `ready at=select roster=cross`; there a mixed team (Luffy and Goku) is taken as
        any other (decision 125), and `hold roster=mixed`, a word of before, is refused in words. `hold roster=op` opens the game's own select: R brings no
        Dragon Ball row. A picture of each"""
        print("roster: hold roster=cross on game 1, hold roster=op on game 2, no switch; then B on the plain select")
        both = self.pair()
        if not both:
            return
        s1, s2 = both
        status(s1), status(s2)
        can = [PAIRING.get(s, {}).get("cross") for s in both]
        print("  the ready lines' cross key:", can)
        if can != ["1", "1"]:
            self.failed.append(f"roster: the ready line does not say cross=1 on both games: {can}")
        write_cmd(s1, "hold roster=mixed")
        self.wait([s1], "error unknown roster mixed$", 20, "roster: an unknown word is refused")
        write_cmd(s1, "hold roster=cross")
        write_cmd(s2, "hold roster=op")
        if not self.wait([s1], "ready at=select roster=cross$", 20, "roster: game 1 on the cross select", bad="(the refusal before it)") or not self.wait(
                [s2], "ready at=select roster=op$", 20, "roster: game 2 on the plain select"):
            return self.kill()
        # game 1: Luffy, R (One Piece's assists), R (Dragon Ball's fighters), Goku, START and Yes: taken. game 2: R w/
        # nobody picked does nothing in the plain select, A is Luffy
        write_cmd(s1, "keys seq=60:A,150:R,330:R,390:A,510:START,600:A")
        write_cmd(s2, "keys seq=60:R,180:A")
        start = time.monotonic()
        for at, name in ((510 / 60 + 0.9, "roster-cross-mixed-team-asked"),):
            time.sleep(max(0.0, start + at - time.monotonic()))
            self.shot(name)
        time.sleep(max(0.0, start + 600 / 60 + 6 - time.monotonic()))
        self.shot("roster-after-the-yes")
        # B takes Luffy back, B again leaves for the menu before it, and so to the main menu: the status says so
        on_select = status(s2)
        write_cmd(s2, "keys seq=10:B,130:B,250:B,370:B")
        self.wait([s2], r"ready$|away$", 15, "roster: B on the select, back to the main menu")
        log1, log2 = game_log(s1), game_log(s2)
        confirmed = "the team is confirmed" in log1 or "the team is picked" in log1
        print(f"  game 1: the mixed team {'taken' if confirmed else 'NOT taken'}; its status {status(s1)}")
        if not confirmed:
            self.failed.append("roster: w/ roster=cross a mixed team was not taken")
        lists = re.findall(r"our list: (.*)", log2)
        print("  game 2's lists:", " | ".join(line[:50] for line in lists[-3:]), "; its status", status(s2))
        if "a cross session's select" in log2 or any("Dragon Ball" in line for line in lists):
            self.failed.append("roster: w/ roster=op the select showed Dragon Ball's rows")
        if not on_select.startswith("ready at=select") or "roster=op" not in on_select:
            self.failed.append(f"roster: game 2's status was {on_select} on the select")
        self.kill()

    def rows(self):
        """the cross select's Dragon Ball rows under X (the member's page) and Y (the crews), which the game has not
        for the other game's members (X opened an empty page there, and B after it left the select): the app keeps
        the two buttons from the game on those tabs. On a fighter's row and, w/ a fighter picked, on an assist's
        row; a picture after each press; afterwards the list is still Dragon Ball's assists"""
        print("rows: X and Y on Dragon Ball's rows of the cross select")
        cross = {"OPFG_CROSS": "1"}
        both = self.pair(cross, dict(cross))
        if not both:
            return
        s1 = both[0]
        for session in both:
            write_cmd(session, "hold")
        if not self.wait(both, "ready at=select$", 20, "hold"):
            return
        presses = [(30, "R", ""), (120, "X", "x-on-db-fighter"), (300, "Y", "y-on-db-fighter"), (480, "A", ""), (570, "R", ""),
                   (690, "X", "x-on-db-assist"), (870, "Y", "y-on-db-assist")]
        write_cmd(s1, "keys seq=" + ",".join(f"{frame}:{button}" for frame, button, _ in presses))
        start = time.monotonic()
        for frame, _, name in presses:
            if name:
                time.sleep(max(0.0, start + frame / 60 + 1.6 - time.monotonic()))
                self.shot(f"rows-{name}")
        dead = [i for i, s, p in self.games if p.poll() is not None]
        log = game_log(s1)
        lists = re.findall(r"our list: (.*)", log)
        print("  the lists the app saw:", " | ".join(line[:70] for line in lists[-12:]))
        odd = [line for line in log.splitlines() if " ERROR " in line or "unmapped" in line or "panicked" in line]
        print("  the log's warnings:", odd[:6])
        if dead or status(s1) != "ready at=select" or not lists or not lists[-1].startswith("Dragon Ball's assists"):
            self.failed.append(f"rows: after X and Y on Dragon Ball's rows the game is {'gone' if dead else status(s1)}, "
                               f"its list {lists[-1][:60] if lists else 'none'} (wanted: Dragon Ball's assists, the buttons kept from the game)")
            print("  FAILED:", self.failed[-1])
        self.kill()

    def ko(self):
        """two mixed teams fight w/ the test's random presses on a long clock; a picture every four seconds. The log
        says when a side's fighter in play changes (a tag or a knocked-out member's replacement); the pictures
        around those times are for somebody to look at, and the last ones are the fight's end and the result"""
        print("ko: mixed teams on a long clock, a picture every four seconds")
        cross = {"OPFG_CROSS": "1"}
        both = self.pair(cross, dict(cross))
        if not both:
            return
        for session, line in zip(both, self.starts("ko", "p1=200+500 p2=501+201 stage=0 time=99")):
            write_cmd(session, line)
        if not self.wait(both, "in_match match=ko$", 90, "ko: the fight"):
            return
        start, number = time.monotonic(), 0
        while time.monotonic() - start < 260:
            line = status(both[0]) or ""
            if line.startswith(("result", "desync", "error", "disconnected")):
                break
            number += 1
            self.shot(f"ko-{number:02d}-{int(time.monotonic() - start):03d}s")
            time.sleep(4.0)
        lines = self.wait(both, "result winner=", 60, "ko: the result", bad=("desync", "error", "disconnected"))
        if lines:
            for at, wait in enumerate((0.3, 1.0, 1.2, 2.5, 5.0)):
                time.sleep(wait)
                self.shot(f"ko-end-{at}")
            if lines[0] != lines[1]:
                self.failed.append(f"ko: the two games' results differ: {lines}")
        log = game_log(both[0])
        began = re.search(r"\[ *([\d.]+) INFO +opfg::hud\] the fight begins", log)
        print("  the fight began at", began.group(1) if began else "?", "of the log's clock; in play:")
        for when, what in re.findall(r"\[ *([\d.]+) INFO +opfg::\w+\] (side \d: the fighter of slot \d is in play.*)", log):
            print(f"    {when}: {what[:100]}")
        self.kill()

    def gone(self):
        print("gone: game 2's process is killed in the match")
        both = self.pair()
        if not both:
            return
        for session, line in zip(both, self.starts("g1", "p1=500 p2=501")):
            write_cmd(session, line)
        if self.wait(both, "in_match match=g1$", 90, "the match of the kill"):
            time.sleep(3)
            self.kill(only=2)
            self.wait([both[0]], "disconnected match=g1$", 30, "disconnected", bad=("error", "desync", "result"))

    def practice(self):
        print("practice")
        session, _ = self.start_game(1)
        if self.wait([session], "ready$", 300, "boot for practice"):
            write_cmd(session, "start game=op mode=practice side=1")
            if self.wait([session], "in_match match=practice$", 120, "practice"):
                time.sleep(2)
                self.shot("practice")
                write_cmd(session, "park")
                self.wait([session], "ready$", 20, "park after practice")

    def crash(self):
        print("crash")
        session, process = self.start_game(1, {"OPFG_TEST_CRASH": "1"})
        if self.wait([session], "ready$", 300, "boot for the crash"):
            write_cmd(session, "crash")
            try:
                code = process.wait(20) & 0xFFFFFFFF
            except subprocess.TimeoutExpired:
                code = None
            with open(os.path.join(session, "game.log"), encoding="utf-8", errors="replace") as f:
                last = ([line for line in f.read().splitlines() if line.strip()] or [""])[-1]
            print(f"  exit code {code:08X}" if code is not None else "  still running", "| last line of game.log:", last)
            # an exception code (C000041D when the fault was inside a window callback), and the line names the fault
            if code is None or code >> 28 not in (0xC, 0x8) or "crash: C0000005 at " not in last:
                self.failed.append(f"crash: exit {code}, last line {last!r}")
        self.kill()

    def online(self):
        print("online: Grand Online in the main menu opens our online screen (OPFG_MENUS=1), B closes it")
        session, _ = self.start_game(1, {"OPFG_MENUS": "1", "OPFG_TEST_KEYS": "1"})
        if not self.wait([session], "away$", 300, "boot to the main menu, away"):
            return
        # the launcher's menu contract: a start is not taken from a player who is elsewhere in the game
        write_cmd(session, self.starts("o1", "p1=500 p2=501")[0])
        time.sleep(2)
        if status(session) != "away":
            self.failed.append(f"online: a start at the main menu gave {status(session)!r}, not away")
        write_cmd(session, "keys seq=10:DOWN,40:A")
        bad = ("error", "starting", "in_match", "desync", "disconnected")
        if self.wait([session], "ready$", 30, "ready with our online screen up", bad=bad):
            time.sleep(3)
            write_cmd(session, "keys seq=10:B")
            if self.wait([session], "away$", 30, "away after B", bad=bad):
                # the B that closed it must not reach the main menu, which would leave for the title
                time.sleep(3)
                with open(os.path.join(session, "game.log"), encoding="utf-8", errors="replace") as f:
                    log = f.read()
                shows = re.findall(r"the game shows (.*)", log)
                for needed in ("Grand Online was chosen: our online screen is up", "our online screen is closed: B"):
                    if needed not in log:
                        self.failed.append(f"online: the log lacks {needed!r}")
                if not shows or shows[-1].strip() != "Listed":
                    self.failed.append(f"online: the game is not at its main menu at the end: {shows[-3:]}")
                if "session" in log.split("Grand Online was chosen")[-1].lower():
                    self.failed.append("online: something about a session is in the log after the choice")
        self.kill()


    PICTURES = os.path.join(ROOT, "work", "opfg-runtime", "online", "r14")

    def expect(self, what, have, want):
        """`want` is a regular expression for the whole of `have`"""
        if have is None or not re.fullmatch(want, have):
            self.failed.append(f"{what}: wanted `{want}`, have {have!r}")
            print("  FAILED:", self.failed[-1])
            return False
        print(f"  {what}: {have}")
        return True

    def logged(self, session, needed, seconds=10):
        end = time.monotonic() + seconds
        while needed not in game_log(session):
            if time.monotonic() > end:
                self.failed.append(f"the log lacks {needed!r}")
                print("  FAILED:", self.failed[-1])
                return False
            time.sleep(0.1)
        return True

    def menu(self):
        print("menu: the online menu against a made-up launcher (ui.json, ask.txt), the buttons through keys.txt")
        session, _ = self.start_game(1, {"OPFG_MENUS": "1", "OPFG_TEST_KEYS": "1"})
        bad = ("error", "starting", "in_match", "desync", "disconnected")
        ask = os.path.join(session, "ask.txt")
        if not self.wait([session], "away$", 300, "boot to the main menu, away"):
            return
        self.front()
        launcher = MadeUpLauncher(session)
        try:
            print("no ui.json: the screen says the launcher is not answering, and A only goes back")
            write_keys(session, "10:DOWN,40:A")
            if not self.wait([session], "ready$", 30, "ready with the online screen up", bad=bad):
                return
            time.sleep(2.5)
            self.shot("1-launcher-not-answering", self.PICTURES, 1200)
            write_keys(session, "10:A")
            if not self.wait([session], "away$", 20, "away after A on the silent screen", bad=bad):
                return
            if os.path.exists(ask):
                self.failed.append("an ask was written with no launcher answering")
            time.sleep(1)
            print("the launcher writes ui.json: the menu")
            launcher.set(message={"id": 1, "kind": "info", "text": "Welcome back, Luffy."})
            write_keys(session, "10:A")
            if not self.wait([session], "ready$", 30, "ready again", bad=bad) or not self.logged(session, "the launcher's ui.json is there"):
                return
            time.sleep(2.5)
            self.shot("2-menu", self.PICTURES, 1200)
            print("SETTINGS: Right on the first row")
            write_keys(session, "10:DOWN,24:DOWN,38:DOWN,60:A,100:RIGHT")
            line = launcher.take_ask()
            if not self.expect("the ask", line, r"ask n=1 set key=region value=Middle%20East"):
                return
            launcher.ui["settings"][0]["value"] = "Middle East"
            launcher.write()
            time.sleep(1)
            self.shot("3-settings", self.PICTURES, 1200)
            print("B to the top list, LOBBIES: the list is asked for; B to the top list again")
            write_keys(session, "10:B,40:UP,70:A")
            line = launcher.take_ask()
            if not self.expect("the ask", line, r"ask n=2 lobbies"):
                return
            time.sleep(1)
            self.shot("4-lobbies", self.PICTURES, 1200)
            write_keys(session, "10:B")
            time.sleep(1)
            # (the list asks anew while it is looked at)
            launcher.take_ask(0.2)
            print("CASUAL: the game goes to its character select for training, and asks for nothing yet")
            write_keys(session, "10:UP,24:UP,50:A")
            if not self.wait([session], "ready at=select roster=op$", 20, "on the select for training", bad=bad):
                return
            time.sleep(2.5)
            self.shot("5-select-for-training", self.PICTURES, 1200)
            print("B on the character select: the game is back on the online menu, nothing was asked")
            hands = types.SimpleNamespace(who="a", log=lambda: game_log(session), status=lambda: status(session),
                                          keys=lambda seq: write_keys(session, seq))
            pad.run(hands, pad.Leaver(hands))
            if not self.wait([session], "ready$", 20, "back on the online menu", bad=bad):
                return
            line = launcher.take_ask(1)
            if line:
                self.failed.append(f"a search was asked for on the select: {line}")
                return
            launcher.set(message={"id": 2, "kind": "info", "text": "The search was cancelled."})
            time.sleep(2.5)
            self.shot("6-back-on-the-menu", self.PICTURES, 1200)
            print("CASUAL again, a match is found, A accepts")
            write_keys(session, "10:A")
            if not self.wait([session], "ready at=select roster=op$", 20, "on the select again", bad=bad):
                return
            print("a team and a stage: the ask with its roster comes in training")
            pad.run(hands, pad.Picker(hands, ["zoro"], 1))
            line = launcher.take_ask(60)
            if not self.expect("the ask", line, r"ask n=\d+ queue kind=casual mode=battle roster=op"):
                return
            launcher.queue("searching", text="Searching for a Casual match.")
            time.sleep(1.5)
            launcher.queue("found", accept_left=12, text="Match found: Zoro.")
            time.sleep(1.5)
            self.shot("7-training-match-found", self.PICTURES, 1200)
            pad.run(hands, pad.Answer(hands, "accept"))
            line = launcher.take_ask()
            if not self.expect("the ask", line, r"ask n=\d+ accept"):
                return
            launcher.queue("accepted", text="Waiting for Zoro.")
            time.sleep(1.5)
            self.shot("8-accepted", self.PICTURES, 1200)
            launcher.queue("connecting", text="Connecting to Zoro.")
            time.sleep(1.5)
            self.shot("9-training-connecting", self.PICTURES, 1200)
            print("the launcher ends the search: training goes on and the search is asked for anew")
            launcher.queue("idle")
            launcher.set(message={"id": 3, "kind": "error", "text": "Zoro did not answer. The search is over."})
            line = launcher.take_ask(20)
            if not self.expect("the ask", line, r"ask n=\d+ queue kind=casual mode=battle roster=op"):
                return
            launcher.queue("searching", text="Searching for a Casual match.")
            time.sleep(1)
            print("out of training by its pause menu: the search is cancelled, the online menu is back")
            pad.run(hands, pad.Leaver(hands))
            line = launcher.take_ask(30)
            if not self.expect("the ask", line, r"ask n=\d+ cancel"):
                return
            launcher.queue("idle")
            if not self.wait([session], "ready$", 20, "back on the online menu", bad=bad):
                return
            time.sleep(2)
            self.shot("10-menu-after-the-search-ended", self.PICTURES, 1200)
            print("the launcher goes silent for 6 s with the menu up")
            launcher.writing = False
            if not self.logged(session, "the launcher is not answering", 12):
                return
            time.sleep(1)
            self.shot("11-launcher-silent", self.PICTURES, 1200)
            write_keys(session, "10:B")
            if not self.wait([session], "away$", 20, "away after B on the silent screen", bad=bad):
                return
            time.sleep(1)
            if os.path.exists(ask):
                self.failed.append(f"an ask was written to a silent launcher: {launcher.take_ask(1)}")
            print("a hold while away is not taken")
            write_cmd(session, "hold")
            time.sleep(2)
            self.expect("the status after that hold", status(session), "away")
            shows = re.findall(r"the game shows (.*)", game_log(session))
            if not shows or shows[-1].strip() != "Listed":
                self.failed.append(f"menu: the game is not at its main menu at the end: {shows[-3:]}")
        finally:
            launcher.stopped = True
            self.kill()

    def alone(self):
        print("alone: no menu contract (no OPFG_MENUS): Grand Online says online needs the launcher, B goes back")
        session, _ = self.start_game(1, {"OPFG_TEST_KEYS": "1"})
        if not self.wait([session], "ready$", 300, "boot to the main menu"):
            return
        self.front()
        write_keys(session, "10:DOWN,40:A")
        if self.logged(session, "Grand Online was chosen: our online screen is up", 20):
            time.sleep(3)
            self.shot("0-alone-online-needs-the-launcher", self.PICTURES, 1200)
            write_keys(session, "10:DOWN,30:A")
            if self.logged(session, "our online screen is closed: B", 20):
                time.sleep(2)
                shows = re.findall(r"the game shows (.*)", game_log(session))
                if not shows or shows[-1].strip() != "Listed":
                    self.failed.append(f"alone: the game is not at its main menu at the end: {shows[-3:]}")
                if os.path.exists(os.path.join(session, "ask.txt")) or status(session) != "ready":
                    self.failed.append(f"alone: an ask was written, or the status is {status(session)!r}")
        self.kill()


    # a first boot's dialogs by the game's frame (the harness's script, docs\BUILD.md), then Grand Online, and B
    # once our screen has stood for some seconds
    FIRST_BOOT_KEYS = "400:A,520:A,640:UP,700:A,1560:START,1800:START"
    PLAIN_KEYS = FIRST_BOOT_KEYS + ",2040:DOWN,2100:A,2700:B"

    def plain(self):
        print("plain: the game alone, as the play build starts it: Grand Online says online needs the launcher, B goes back")
        # no installed client is named, whatever the PC has: a client file that is not there
        session, process = self.start_game(1, {"OPFG_TEST_INPUT": self.PLAIN_KEYS, "OPFG_CLIENT_FILE": os.path.join(self.work, "no-client.txt")}, plain=True)
        log = os.path.join(self.work, "plain", "zakuro", "zakuro.log")

        def logged(needed, seconds):
            end = time.monotonic() + seconds
            while time.monotonic() < end and process.poll() is None:
                try:
                    with open(log, encoding="utf-8", errors="replace") as f:
                        if needed in f.read():
                            return True
                except OSError:
                    pass
                time.sleep(0.1)
            self.failed.append(f"plain: the log lacks {needed!r}" + (f", the game ended with {process.poll()}" if process.poll() is not None else ""))
            print("  FAILED:", self.failed[-1])
            return False

        if logged("Grand Online was chosen: our online screen is up", 300):
            self.front()
            time.sleep(4)
            self.shot("0-plain-online-needs-the-launcher", self.PICTURES, 1200)
            if logged("our online screen is closed: B", 30):
                time.sleep(4)
                with open(log, encoding="utf-8", errors="replace") as f:
                    text = f.read()
                shows = re.findall(r"the game shows (.*)", text)
                if not shows or shows[-1].strip() != "Listed":
                    self.failed.append(f"plain: the game is not at its main menu at the end: {shows[-3:]}")
                if process.poll() is not None:
                    self.failed.append(f"plain: the game ended with {process.poll()}")
                written = [name for name in os.listdir(session) if not (self.a.shot_at and name == "shots")]
                if written or "session" in text.split("Grand Online was chosen")[-1].lower():
                    self.failed.append(f"plain: something of a session: files {written}, or a line about one in the log")
                letters = [line.split("opfg::online")[-1].strip() for line in text.splitlines() if "letters" in line]
                print("  the main menu again, the game runs;", "; ".join(letters) or "no line about the letters")
        self.kill()

    # the first boot, VS Battle (the main menu's third row) and its VS CPU: the character select is up at 2450.
    # there: Down, R (the assists' tab: w/ nobody picked the game's box says to pick a fighter first), A (its OK),
    # Y (our key for Crew), Down, B, then the first team (A, Start, A on Yes), the second (Down, A, Start, A), and
    # on the stage select Down and A
    SELECT_KEYS = (FIRST_BOOT_KEYS + ",2040:DOWN,2060:DOWN,2100:A,2280:A,2500:DOWN,2540:R,2600:A,2660:Y,2720:DOWN,2780:B,"
                   "2850:A,2910:START,3030:A,3270:DOWN,3310:A,3370:START,3460:A,3860:DOWN,3920:A")
    # what the app's log has to say, in this order (a new save: four fighters, no assist, no crew)
    SELECT_SAYS = ["the game shows Select", "the top screen w/ our list beside it", "our list: fighters, 4 rows from 0, the cursor on lufy",
                   "our list: fighters, 4 rows from 0, the cursor on zoro", "the box CHARSELECT_RESULT_NOPLAYER w/ OK",
                   "our list: fighters, 4 rows from 0, the cursor on zoro", "our list: crews, 3 rows from 0, the cursor on row 0 (empty)",
                   "our list: crews, 3 rows from 0, the cursor on row 1 (empty)", "our list: fighters, 4 rows from 0, the cursor on",
                   "(picked)", "the question w/ Yes", "(picked)", "the question w/ Yes", "the game shows Stage",
                   "our list: stages, 15 rows from 0, the cursor on stage 0", "our list: stages, 15 rows from 0, the cursor on stage 1",
                   "the game shows Fight", "the top screen alone"]

    def watching(self):
        """a third game watches the first two's fight (docs/LAUNCHER.md 4.5, Watching): what a watcher's launcher does
        is done here, the players' feed lines appended to a file in pieces as they come, and the watcher's game gets
        `start ... watch=1 feed=<that file>` eight seconds into the fight"""
        import threading
        import urllib.parse
        print("watching: two games and a third that watches; boot")
        both = self.pair()
        if not both:
            return
        s1, s2 = both
        s3, _ = self.start_game(3, {"OPFG_TEST_KEYS": "1"})
        if not self.wait([s3], "ready$", 300, "the watcher's boot"):
            return
        source, feed = os.path.join(s1, "net-w1.log"), os.path.join(s3, "watch-w1.feed")
        stop, sent = threading.Event(), [0, 0]

        def relay():
            # every half second what is new and whole of the players' lines, cut at any byte (a piece may end in a line)
            at, rest = 0, b""
            with open(feed, "wb") as out:
                while True:
                    last = stop.is_set()
                    try:
                        with open(source, "rb") as f:
                            f.seek(at)
                            new = f.read()
                    except OSError:
                        new = b""
                    at += len(new)
                    lines = (rest + new).split(b"\n")
                    rest = lines.pop()
                    piece = b"".join(line + b"\n" for line in lines if line[:2] in (b"f ", b"m ", b"w ", b"h ", b"e "))
                    for part in (piece[:len(piece) // 3], piece[len(piece) // 3:]):
                        out.write(part)
                        out.flush()
                        time.sleep(0.05)
                    sent[0] += len(piece)
                    sent[1] += 1
                    if last:
                        return
                    time.sleep(0.4)
        print("the players' match starts (teams by name: no pick)")
        one, two = self.starts("w1", f"p1=500 p2=503 time={self.a.time}")
        write_cmd(s1, one)
        write_cmd(s2, two)
        thread = threading.Thread(target=relay, daemon=True)
        thread.start()
        try:
            if not self.wait(both, "in_match match=w1$", 90, "the match on"):
                return
            time.sleep(8)
            print("the watcher joins eight seconds in: start watch=1 feed=<file>")
            write_cmd(s3, f"start game=op mode=battle watch=1 feed={urllib.parse.quote(feed, safe='')} seed=123456 rounds=1 ranked=0 "
                          "match=w1 p1_name=One%20A p2_name=Two")
            if not self.wait([s3], "(starting|in_match) match=w1$", 20, "the watcher took the start"):
                return
            if not self.wait([s3], "in_match match=w1$", 60, "the watcher's fight on"):
                return
            lines = self.wait(both, "result winner=", 200, "the players' result")
            if not lines:
                return
            self.same_winner(lines, "the match")
            seen = self.wait([s3], "result winner=", 60, "the watcher's result")
            if not seen:
                return
            if re.search(r"winner=(\d)", seen[0]).group(1) != re.search(r"winner=(\d)", lines[0]).group(1):
                self.failed.append(f"the watcher saw another winner: {seen[0]} / {lines[0]}")
                print("  FAILED:", self.failed[-1])
            print("park to all three")
            for session in (s1, s2, s3):
                write_cmd(session, "park")
            if not self.wait([s1, s2, s3], "ready$", 40, "park"):
                return
        finally:
            stop.set()
            thread.join(5)
        log = game_log(s3)
        frames = sum(1 for line in open(feed, encoding="ascii", errors="replace") if line.startswith("w "))
        hashes = sum(1 for line in open(feed, encoding="ascii", errors="replace") if line.startswith("h "))
        print(f"  the feed the watcher got: {sent[0]} bytes in {sent[1]} pieces, {frames} frames, {hashes} state hashes (the core checks each)")
        for want in ("watching One A vs Two from",):
            if want not in log:
                self.failed.append(f"the watcher's log lacks {want!r}")
                print("  FAILED:", self.failed[-1])
        if "desync" in " ".join(self.seen.get(s3, [])) or frames < 600:
            self.failed.append(f"the watcher: {self.seen.get(s3)}, {frames} frames in its feed")
            print("  FAILED:", self.failed[-1])
        self.stop()

    def select(self):
        print("select: the game alone into VS Battle: the character select and the stage select with our list, no bottom screen")
        _, process = self.start_game(1, {"OPFG_TEST_INPUT": self.SELECT_KEYS, "OPFG_CLIENT_FILE": os.path.join(self.work, "no-client.txt")}, plain=True)
        log = os.path.join(self.work, "plain", "zakuro", "zakuro.log")

        def text():
            try:
                with open(log, encoding="utf-8", errors="replace") as f:
                    return f.read()
            except OSError:
                return ""

        end = time.monotonic() + 400
        shots = [("select", "our list: fighters, 4 rows from 0, the cursor on"), ("stage", "our list: stages")]
        while time.monotonic() < end and process.poll() is None and "our fight HUD is on" not in text().split("the game shows Stage")[-1]:
            if shots and shots[0][1] in text():
                # --shots: a picture of each of the two screens, a second after its list is up
                time.sleep(1)
                self.shot(shots.pop(0)[0], width=1200)
            time.sleep(0.5)
        time.sleep(2)
        said = text()
        if process.poll() is not None:
            self.failed.append(f"select: the game ended with {process.poll()}")
        at = said.find("the game shows Select")
        part = said[max(at, 0):]
        where = 0
        for needed in self.SELECT_SAYS:
            found = part.find(needed, where)
            if found < 0:
                self.failed.append(f"select: after what came before it, the log lacks {needed!r}")
                print("  FAILED:", self.failed[-1])
                break
            where = found + len(needed)
        # from the select on the window never has both screens
        if "both screens side by side" in part:
            self.failed.append("select: both screens were shown after the character select came up")
        lines = [line.split("opfg::select")[-1].strip() for line in part.splitlines() if "opfg::select" in line]
        names = [line.split("opfg::select")[-1].strip() for line in said.splitlines() if "the names of our lists" in line or "our lists show" in line]
        print(f"  {len(lines)} lines about our list, the last: {lines[-1] if lines else None}; {'; '.join(names) or 'no line about the names'}")
        self.shot("0-select-fight", self.PICTURES, 1200)
        self.kill()

    # (the main menu of a game alone has ten rows since round 33: the game's eight, ARCADE and CONTROLS)
    # the offline menus on the top screen alone (the game draws their bottom layouts there for the app): the VS menu
    # and back, Extras and its Options and back, VS Battle against the CPU, the fight paused, "to the main menu" w/
    # the game's box answered Yes
    MENUS_KEYS = (FIRST_BOOT_KEYS + ",2040:DOWN,2060:DOWN,2100:A,2300:B,2480:DOWN,2500:DOWN,2520:DOWN,2540:DOWN,2600:A,2760:DOWN,2800:DOWN,"
                  "2860:A,3060:B,3200:B,3400:UP,3420:UP,3440:UP,3460:UP,3520:A,3700:A,3920:A,3980:START,4100:A,4340:DOWN,4380:A,"
                  "4440:START,4530:A,4930:A,7500:START,7620:DOWN,7660:DOWN,7700:DOWN,7760:A,7880:UP,7940:A")
    MENUS_SAYS = ["the game shows Menu", "the game draws 1 of its bottom layouts on the top screen", "our list: MAIN MENU, 10 rows", "the game shows Menu",
                  "the game draws 5 of its bottom layouts on the top screen", "our list: MAIN MENU, 10 rows", "the game shows Menu", "the game shows Select",
                  "the game shows Fight { paused: false }", "our list: the pause menu of mode 0x3, 4 rows, the cursor on row 3",
                  "the game shows Fight { paused: true }", "the top screen w/ our list beside it", "the cursor on row 0", "the cursor on row 1",
                  "the cursor on row 2", "BTPM_ReturnToMainMenuYesNoEx w/ Cancel", "BTPM_ReturnToMainMenuYesNoEx w/ OK of OK and Cancel",
                  "our list: MAIN MENU, 10 rows"]
    MENUS_END = 8600
    # VS Battle against the CPU w/ nothing pressed in the fight: the CPU wins, the result (the top screen alone, its
    # "next" button is A), and the character select again
    RESULT_KEYS = (FIRST_BOOT_KEYS + ",2040:DOWN,2060:DOWN,2100:A,2280:A,2500:A,2560:START,2680:A,2920:DOWN,2960:A,3020:START,3110:A,3510:A,"
                   "10200:A,10600:A,11000:A")
    RESULT_SAYS = ["the game shows Fight { paused: false }", "the game shows Result", "the game shows Select"]
    RESULT_END = 11400

    # the screens nobody had walked (round 20): the item shop and its question, Extras, the gallery and its list of
    # characters, Options and its first page, Build a Pirate Crew's first screens; back to the main menu each time
    SCREENS_KEYS = (FIRST_BOOT_KEYS + ",2040:DOWN,2070:DOWN,2100:DOWN,2130:DOWN,2160:DOWN,2220:A,2560:A,2760:A,2960:B,"
                    "3260:DOWN,3320:A,3660:DOWN,3720:A,4020:A,4320:DOWN,4620:B,4820:B,"
                    "5060:DOWN,5120:A,5420:A,5720:B,5920:B,6120:B,"
                    "6360:UP,6390:UP,6420:UP,6450:UP,6480:UP,6510:UP,6580:A,6960:B")
    # (on the test's new save the shop's A meets "not enough points", a box of the game's that the app draws)
    SCREENS_SAYS = ["our list: MAIN MENU, 10 rows, the cursor on row 5 (ITEM SHOP)", "our list is off", "our list: ITEM SHOP    0 P, 50 rows, the cursor on row 0 (EV_ITEM_001)",
                    "the game's box on the top screen: ITEMSHOP_NOMONEY w/ Yes", "the game's box is gone", "our list: MAIN MENU, 10 rows",
                    "the menu's scene is of class 0x00501C00", "the game draws 3 of its bottom layouts on the top screen",
                    "the game shows Listed", "our list: GALLERY, 4 rows, the cursor on row 0 (Chara_NameLUFY)",
                    "our list: GALLERY, 4 rows, the cursor on row 1 (Chara_NameZORO)", "the game shows Menu",
                    "the game draws 5 of its bottom layouts on the top screen", "our list: MAIN MENU, 10 rows",
                    "the menu's scene is of class 0x00500E34", "the game draws 4 of its bottom layouts on the top screen", "our list: MAIN MENU, 10 rows"]
    SCREENS_END = 7400

    def screens(self):
        print("screens: the game alone through the item shop and the gallery (lists of ours beside the top screen), Options and the crew's first screens")
        self.alone("screens", self.SCREENS_KEYS, self.SCREENS_SAYS, self.SCREENS_END)

    def menus(self):
        print("menus: the game alone through its offline menus and a paused fight: the top screen alone, the bottom layouts drawn on it")
        self.alone("menus", self.MENUS_KEYS, self.MENUS_SAYS, self.MENUS_END)

    def result(self):
        print("result: the game alone through a fight it loses to the CPU: the result on the top screen alone, then the select")
        self.alone("result", self.RESULT_KEYS, self.RESULT_SAYS, self.RESULT_END)

    def alone(self, name, keys, says, frames):
        """the game alone w/ a script of presses: its log has to say `says` in that order after the main menu came up,
        and never that both screens are shown"""
        _, process = self.start_game(1, {"OPFG_TEST_INPUT": keys, "OPFG_CLIENT_FILE": os.path.join(self.work, "no-client.txt")}, plain=True)
        log = os.path.join(self.work, "plain", "zakuro", "zakuro.log")

        def text():
            try:
                with open(log, encoding="utf-8", errors="replace") as f:
                    return f.read()
            except OSError:
                return ""

        def done():
            said = text()
            at = said.find(says[-2])
            return at >= 0 and says[-1] in said[at:]

        end = time.monotonic() + frames / 60 + 60
        while time.monotonic() < end and process.poll() is None and not done():
            time.sleep(0.5)
        time.sleep(2)
        said = text()
        if process.poll() is not None:
            self.failed.append(f"{name}: the game ended with {process.poll()}")
        part = said[max(said.find("our list: MAIN MENU, 10 rows"), 0):]
        where = 0
        for needed in says:
            found = part.find(needed, where)
            if found < 0:
                self.failed.append(f"{name}: after what came before it, the log lacks {needed!r}")
                print("  FAILED:", self.failed[-1])
                break
            where = found + len(needed)
        if "both screens side by side" in part:
            self.failed.append(f"{name}: both screens were shown after the main menu came up")
        lines = [line.split("] ", 1)[-1].strip() for line in part.splitlines() if "opfg::scene" in line]
        print("  the scene's lines: " + " | ".join(lines))
        # --shot-at: the pictures the app took at those frames
        shots = os.path.join(self.work, "s1", "shots")
        for made in sorted(os.listdir(shots)) if self.a.shot_at and os.path.isdir(shots) else []:
            if made.endswith(".png"):
                self.keep_picture(os.path.join(shots, made), os.path.join(self.a.shot_dir or os.path.join(ROOT, "work", "opfg-runtime", "seen"), f"{name}-{made}"), f"{name} at frame {made[:-4]}")
        self.kill()

    # the same boot, Grand Online, and B a minute after each start of the game (the app counts its frames anew when
    # the game becomes the online client's game and when the player's own game comes back, so the script plays
    # again each time: on the online menu its A's fall on grey rows, on the player's own main menu the first A
    # takes Grand Online again)
    CLIENT_KEYS = FIRST_BOOT_KEYS + ",2040:DOWN,2100:A,3600:B"

    def client(self):
        """the game opened alone starts the online client itself (docs\\LAUNCHER.md 4.8): needs --client"""
        print("client: the game alone starts OPFGOnline.exe on Grand Online, becomes its game, B brings the player's own game back")
        if not self.a.client:
            self.failed.append("client: needs --client <folder of OPFGOnline.exe>")
            return
        sessions = os.path.join(self.work, "alone-sessions")
        shutil.rmtree(sessions, ignore_errors=True)
        ini = os.path.join(self.work, "alone.ini")
        with open(ini, "w", encoding="ascii", newline="\n") as f:
            # no server at the other end: the client serves the menu signed out, which is all this test asks
            f.write("[server]\naddress=127.0.0.1:9\nauto_connect=false\n")
        named = os.path.join(self.work, "client.txt")
        with open(named, "w", encoding="utf-8", newline="\n") as f:
            f.write(f"online={os.path.join(os.path.abspath(self.a.client), 'OPFGOnline.exe')}\nconfig={ini}\nsessions={sessions}\nversion=test\n")
        _, process = self.start_game(1, {"OPFG_TEST_INPUT": self.CLIENT_KEYS, "OPFG_CLIENT_FILE": named}, plain=True)
        log = os.path.join(self.work, "plain", "zakuro", "zakuro.log")

        def text():
            try:
                with open(log, encoding="utf-8", errors="replace") as f:
                    return f.read()
            except OSError:
                return ""

        def logged(needed, seconds, times=1):
            end = time.monotonic() + seconds
            while time.monotonic() < end and process.poll() is None:
                if text().count(needed) >= times:
                    return True
                time.sleep(0.2)
            self.failed.append(f"client: the log lacks {needed!r} ({times} times)" + (f", the game ended with {process.poll()}" if process.poll() is not None else ""))
            print("  FAILED:", self.failed[-1])
            return False

        def session():
            found = sorted(os.listdir(sessions)) if os.path.isdir(sessions) else []
            return os.path.join(sessions, found[-1]) if found else ""

        def read(name):
            try:
                with open(os.path.join(session(), name), encoding="utf-8", errors="replace") as f:
                    # (the status without what it says for the launcher's pairing)
                    return re.sub(r" (state|mods|app|cross)=\w+", "", f.read().strip())
            except OSError:
                return ""

        if not logged("the online client is started", 300):
            return self.kill()
        print("  the client is started on", session())
        if not logged("the online client is ready: the game is its game now", 30):
            print("  online.txt:", read("online.txt"))
            return self.kill()
        # the first start of a build makes the states of online play behind the cover
        if logged("the game is back at its online menu: our online screen is up", 400):
            end = time.monotonic() + 10
            while time.monotonic() < end and not read("status.txt").startswith("ready"):
                time.sleep(0.1)
            fresh = time.time() - os.path.getmtime(os.path.join(session(), "ui.json")) if os.path.exists(os.path.join(session(), "ui.json")) else None
            print(f"  served: online.txt {read('online.txt')!r}, status {read('status.txt')!r}, ui.json {fresh if fresh is None else round(fresh, 1)} s old")
            if read("online.txt") != "ready" or not read("status.txt").startswith("ready") or fresh is None or fresh > 5:
                self.failed.append("client: the game is not served: " + repr((read("online.txt"), read("status.txt"), fresh)))
            if re.search(r"session folder|names no online client|needs the launcher", text().split("the online client is started")[-1]):
                self.failed.append("client: the log speaks of a game without a client after the client's start")
            if logged("the online menu is left: the player's own game is back as it stood", 120):
                time.sleep(1)
                print(f"  B: the player's own game is back; status {read('status.txt')!r}")
                if read("status.txt") != "away":
                    self.failed.append(f"client: the status after B is {read('status.txt')!r}, not away")
                # the script's first A on the player's own main menu takes Grand Online again: the same client serves
                if logged("the online client is ready: the game is its game now", 60, times=2) and logged("the game is back at its online menu: our online screen is up", 60, times=2):
                    one, folders = text().count("the online client is started"), len(os.listdir(sessions))
                    print(f"  a second visit: served again; clients started {one}, session folders {folders}")
                    if one != 1 or folders != 1:
                        self.failed.append(f"client: a second visit started another client ({one} starts, {folders} folders)")
                    if logged("the online menu is left: the player's own game is back as it stood", 120, times=2):
                        time.sleep(2)
                        shows = re.findall(r"the game shows (.*)", text())
                        if process.poll() is not None or not shows or shows[-1].strip() != "Listed":
                            self.failed.append(f"client: after the second B the game is not at its main menu: {shows[-3:]}, ended {process.poll()}")
        self.kill()
        # the client ends by itself when its game is gone
        end = time.monotonic() + 15
        gone = lambda: "alone-sessions" not in subprocess.run(
            ["powershell", "-NoProfile", "-Command", "Get-CimInstance Win32_Process -Filter \"Name='OPFGOnline.exe'\" | ForEach-Object { $_.CommandLine }"],
            capture_output=True, text=True, check=False).stdout
        while time.monotonic() < end and not gone():
            time.sleep(0.5)
        if not gone():
            self.failed.append("client: the OPFGOnline.exe of this test still runs 15 s after its game ended")
        else:
            print("  the client ended with its game")

    def cards(self):
        """the second card's button on a team of two fighters is "the other fighter" (cards.rs): two real games in a
        session, each presses CARD2 every 13 seconds: the second fighter comes in, the first comes back (the game's
        600 frames between two switches are over by then), and so on; the same result on both sides, no desync"""
        print("cards: two fighters a side, CARD2 four times each: the switch there and back, in a session of two games")
        both = self.pair({"OPFG_TEST_LOCAL": "hid"}, {"OPFG_TEST_LOCAL": "hid"})
        if not both:
            return
        for session, line in zip(both, self.starts("k1", f"time={max(self.a.time, 80)} p1=500+501/523+524 p2=503+504/530+531")):
            write_cmd(session, line)
        if not self.wait(both, "in_match match=k1$", 120, "the match on"):
            return
        for side, session in enumerate(both):
            write_cmd(session, "keys seq=" + ",".join(f"{700 + 390 * side + 780 * n}:CARD2" for n in range(4)))
        lines = self.wait(both, "result winner=", max(self.a.time, 80) * 2 + 150, "the result")
        for session in both:
            write_cmd(session, "keys seq=")
        if not lines:
            return
        # nobody attacks: the clock ends it, a draw counts as long as both say the same
        results = [line.split(" match=")[0] for line in lines]
        if results[0] != results[1]:
            self.failed.append(f"cards: the two games' results differ: {results}")
        for number, session in enumerate(both, 1):
            presses = re.findall(r"the button of card 2: (.*?) \(2 fighters, fighter (\d) in play", game_log(session))
            print(f"  game {number}: " + " | ".join(f"fighter {who} in play: {what}" for what, who in presses))
            want = [("the switch to its fighter", "1"), ("its fighter is in play, the switch to the first fighter", "2")] * 2
            if presses != want:
                self.failed.append(f"cards: game {number}'s four presses of CARD2 were not there, back, there, back: {presses}")

    def open(self):
        print("open: a game started to open the online menu (OPFG_MENUS=1 OPFG_ONLINE_OPEN=1) is ready by itself")
        session, _ = self.start_game(1, {"OPFG_MENUS": "1", "OPFG_ONLINE_OPEN": "1", "OPFG_TEST_KEYS": "1"})
        bad = ("error", "starting", "in_match", "desync", "disconnected")
        if self.wait([session], "ready$", 300, "ready with the online screen up, no button pressed", bad=bad):
            self.logged(session, "the game is back at its online menu: our online screen is up")
            # `away` stands for a frame or two at the main menu before the screen is up: seen or not
            self.expect("the way there", " | ".join(self.seen[session]), r"booting( \| away)? \| ready")
            time.sleep(2)
            write_keys(session, "10:B")
            self.wait([session], "away$", 30, "away after B", bad=bad)
        self.kill()


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--zakuro", default=os.environ.get("OPFG_ZAKURO") or os.path.join(ROOT, "external", "zakuro"))
    p.add_argument("--stages", default="2,1", help="how often each game moves the cursor on its stage select (game 1 is the host)")
    p.add_argument("--stage-key", default="DOWN", help="the button that moves that cursor")
    p.add_argument("--build", help="another build folder in place of build\\op-jp (build.py --build); with --cmd the "
                   "play build decides, as make_play.py --build wrote it")
    p.add_argument("--recomp", help="the folder of the recompiled library (else build\\op-jp\\recomp)")
    p.add_argument("--recomp2", help="game 2 alone gets this folder's library: two builds against each other. They refuse each "
                                     "other (the part `versions`); the part `match` lets them through, to see that they stay the same fight")
    p.add_argument("--exe", help="another zakuro.exe in place of the one in --zakuro's target\\release (a build kept apart)")
    p.add_argument("--only", default="match,desync,gone")
    p.add_argument("--client", help="the folder of OPFGOnline.exe, for --only client (the game alone starts it)")
    p.add_argument("--port", type=int, default=7461)
    p.add_argument("--lag", default="30:10:20", help="delay:jitter in ms and loss in a thousand, added by the core")
    p.add_argument("--time", type=int, default=40, help="the clock of the played match, a count of 120 frames")
    p.add_argument("--picks", default="5,9", help="how far down the fighter list each game picks")
    p.add_argument("--shots", action="store_true", help="pictures of the games' windows at the states a part names, made by the app itself (they need no monitor)")
    p.add_argument("--calm", action="store_true", help="the cross part's fight without the random presses: its pictures show the fight's start, and the clock ends it")
    p.add_argument("--shot-at", default="", help="frames of the game, with commas: a picture of the window at each (the parts that run one game alone by a script of presses)")
    p.add_argument("--shot-dir", default="", help="where the pictures go (default: seen, in the scratch folder work\\opfg-runtime)")
    p.add_argument("--cmd", action="store_true", help="start the games through dist\\Play One Piece.cmd, as the launcher does")
    p.add_argument("--shapes", default="", help="the mixed part: only these shapes, by name with commas")
    p.add_argument("--keep", action="store_true")
    p.add_argument("--watch", action="store_true", help="the match part in two windows side by side with sound, for somebody to look at")
    p.add_argument("--silent", action="store_true", help="with --watch: game 1 without its sound too")
    a = p.parse_args()
    if a.watch:
        a.only, a.cmd = "match", False
        print("Two games of One Piece play a netplay match and a rematch against each other on this PC, over a line\n"
              f"with lag added ({a.lag}: delay and jitter in ms, loss in a thousand). The players are made up (random\n"
              "buttons). First each game boots by itself and makes its netplay save (under a minute), then they\n"
              "pick, fight, fight again and end: about three minutes in all. Please leave keyboard and stick alone\n"
              "meanwhile. Everything it writes is in dist\\watch-netplay-test, deleted at the end.\n", flush=True)
    a.picks = [int(n) for n in a.picks.split(",")]
    a.stages = [int(n) for n in a.stages.split(",")]
    t = Test(a)
    t.prepare()
    lines = []
    try:
        for part in a.only.split(","):
            getattr(t, part.strip())()
            if part.strip() in ("match", "practice", "clock", "cards"):
                t.stop()
            else:
                t.kill()
            for session, seen in t.seen.items():
                lines.append(f"{part.strip()} {os.path.basename(session)}: " + " | ".join(seen))
                # every window of a test shows what the play build shows
                log = game_log(session)
                if part.strip() in ("plain", "client", "select", "menus", "result", "screens"):
                    try:
                        with open(os.path.join(t.work, "plain", "zakuro", "zakuro.log"), encoding="utf-8", errors="replace") as f:
                            log = f.read()
                    except OSError:
                        log = ""
                wrong = None if a.cmd and not log else wrong_screens(log)
                if wrong:
                    t.failed.append(f"{part.strip()} {os.path.basename(session)}: the screens are not the play build's: {wrong}")
                    print("  FAILED:", t.failed[-1])
            t.seen = {}
    finally:
        t.kill()
        if not a.keep and (a.watch or not t.failed):
            for _ in range(40):
                # a game just ended may still hold its log
                time.sleep(0.5)
                shutil.rmtree(t.work, ignore_errors=True)
                if not os.path.exists(t.work):
                    break
    print("\n".join(lines))
    left = f"(left in {t.work})" if os.path.exists(t.work) else "(its folder is deleted)"
    print("link test: FAILED\n  " + "\n  ".join(t.failed) + f"\n  {left}" if t.failed else "link test: PASSED")
    return 1 if t.failed else 0


if __name__ == "__main__":
    sys.exit(main())

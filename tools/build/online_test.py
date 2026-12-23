r"""Casual, Ranked and lobbies from the game's own online menu, with the after-match menu (steps 5 to 7 of
docs\ONLINE-IN-GAME.md), two real games on this PC.

    python -I tools\build\online_test.py --client <folder of OPFGOnline.exe> [--kinds casual-series,ranked-set]
                                         [--exe <zakuro.exe>] [--recomp <folder>] [--launcher <checkout>]
                                         [--shots] [--keep]

The launcher's online client runs in the background, without a window (OPFGOnline.exe, docs\LAUNCHER.md 4.7), one
per player, against the project's server on 127.0.0.1 (a fresh one with its own database and a throw-away
certificate: launcher\tools\e2e.py's, nothing leaves the PC). Each client starts its player's game as the
launcher's PLAY does (OPFG_NET=1, OPFG_MENUS=1, a session folder) and from then on only serves the game's menu:
it writes ui.json and takes ask.txt (docs\LAUNCHER.md 4.5). This script is the two players: it presses their
buttons through each session's keys.txt (OPFG_TEST_KEYS=1) and reads status.txt, ui.json and game.log.

Every kind starts the same way:
    both games: Down and A on the main menu -> Grand Online, our online menu, `ready`
    both: A on CASUAL (Down, A for RANKED) -> training's character select, `ready at=select`, no search yet; each
    picks a fighter and a stage, and once its training runs the game writes the ask `queue kind=...`
    the server pairs them -> queue.state `found` in both ui.json; both press A on the box -> the ask `accept`
    the launcher sends the start: one select with the training's team on it, START, yes, a stage -> in_match
    two made-up players fight (the core's OPFG_TEST_LOCAL=mash) -> result winner=1|2, the same on both
    the game keeps its result screen up (about 6 s), then the after-match menu is up: `ready at=select`
and then, by kind (--kinds, in order; the default is the two long ones):
    casual, ranked   one match: player A takes LEAVE on the menu -> park -> both back on the online menu, `ready`
    casual-series    REMATCH from both -> the fight again with the same teams, no select; then A takes CHARACTER
                     SELECT and picks another fighter while B takes REMATCH -> the third match; then A takes LEAVE
                     -> both back on the online menu, the server's series over
    ranked-set       a set to its end (the server's first to 3): after each match the loser chooses (REMATCH; after
                     the second match CHARACTER SELECT and another fighter), the winner has no say and presses
                     nothing; when the set is won both are parked on the online menu and the server has the set
    lobby            A takes LOBBIES, CREATE LOBBY, CREATE; B takes LOBBIES and the lobby's row: both menus are the
                     room. A takes READY (the game goes to its select), goes back with B (not ready, the room
                     again) and takes READY again; B takes READY: the room counts down, the match starts with the
                     pick's clock, both pick. After the result the after-match menu of a lobby (BACK TO ROOM as its
                     third row): REMATCH from both, the fight again with the same teams; then A takes BACK TO ROOM:
                     both menus are the room again. B leaves (B puts the cursor on LEAVE, A takes it), then A
    lobby-private    the same with Private On and four digits picked on the pad by A; B takes the locked row, picks
                     a wrong password (refused: the digits again), then the right one. One match, BACK TO ROOM, leave
    lobby-cases      what the two lobby kinds do not reach. Both READY, A picks at once and B only 30 s into the
                     pick's clock: A's launcher says `waiting`, A's game logs that the other still picks and does
                     not give up. After match 1 both take CHARACTER SELECT and another fighter. After match 2
                     nobody presses anything: the menu's 60 s run out and both are back in the room. READY again,
                     match 3, and while the menus are up B's game and client are ended: A comes back to the room,
                     alone in it. It ends B's game: the last kind of a run
--game dbz-jp plays Dragon Ball in One Piece's place (build\dbz-jp, dist\dbz-jp, the client's `--play dbz`): the row
that is ours in its main menu is the sixth (five times Down, A), and its pick is A on a fighter, START, A on OK.
The picks wait for what each press changes on the screen, as the game's log has it (tools\build\pad.py).

At the end B closes the menu on both (`away`). --launcher names another checkout whose launcher\tools\e2e.py and
server\ are used (the launcher session's worktree before its round is merged; --client is then a client built
from that checkout).

The games play on their own data folders under work\opfg-runtime\online-test\ (the play build's settings with the
sound off, and its mods) through a command file made there, so dist\ is not touched. Zakuro reads its settings
from %APPDATA%\zakuro\settings.toml and from nowhere else (--data moves the saves, the mods and the log, not the
settings), so each player's copy of the settings is written there and that folder is the data folder too. The
test fails at once when a game did not run with the play build's screens (the game logs the settings file it
read, its layout and wide): the bottom screen under the top one is what a game without its settings showed; --exe names another
zakuro.exe than the play build's, --recomp another library than build\op-jp\recomp. --shots saves pictures of the
two windows (the windows alone, never the screen; needs ffmpeg 8 with gfxcapture) into
work\opfg-runtime\online\r15\. The windows do open on the screen of whoever sits at the PC for the minutes this
takes: keep the hands off the keyboard and the stick meanwhile. Everything else is deleted at the end unless --keep
or a failure.
"""
import argparse
import ctypes
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import time

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def checkout():
    """--launcher <checkout>: read before the launcher session's module is taken from there"""
    for index, arg in enumerate(sys.argv):
        if arg.startswith("--launcher="):
            return os.path.abspath(arg.split("=", 1)[1])
        if arg == "--launcher" and index + 1 < len(sys.argv):
            return os.path.abspath(sys.argv[index + 1])
    return ROOT


sys.path.insert(0, os.path.join(checkout(), "launcher", "tools"))
import e2e  # noqa: E402  the launcher session's: the server on 127.0.0.1 and the client's settings file
from link_test import by_size, write_keys, game_log, status, wrong_screens  # noqa: E402
import pad  # noqa: E402

PICTURES = os.path.join(ROOT, "work", "opfg-runtime", "online", "r15")
BAD = ("error", "desync", "disconnected")


class Player:
    def __init__(self, who, folder, process):
        self.who = who
        self.folder = folder
        self.process = process
        self.seen = []
        self.seen_at = []
        self.pid = None
        self.hands = None   # what presses for this player in the background (pad.run)

    def pick(self, team, stage=0):
        """a team and a stage on the selects, by what the game shows (pad.Picker); `None`: the team on the slots"""
        pad.run(self, pad.Picker(self, team, stage))

    def answer(self, word):
        """`accept` or `decline` in the box of a match found"""
        pad.run(self, pad.Answer(self, word))

    def leave_training(self):
        """the search given up: out of its training, or of the selects before it"""
        pad.run(self, pad.Leaver(self))

    def session(self):
        d = os.path.join(self.folder, "sessions")
        names = sorted(os.listdir(d)) if os.path.isdir(d) else []
        return os.path.join(d, names[-1]) if names else None

    def status(self):
        """the status, without the roster a select line names last (roster() has it)"""
        session = self.session()
        return re.sub(r" roster=\w+$", "", status(session)) if session else ""

    def roster(self):
        found = re.search(r" roster=(\w+)$", status(self.session() or ""))
        return found.group(1) if found else None

    def ui(self):
        for _ in range(20):  # (the client may be putting a new one in its place right now)
            try:
                with open(os.path.join(self.session(), "ui.json"), encoding="utf-8") as f:
                    return json.load(f)
            except FileNotFoundError:
                return {}
            except (OSError, ValueError):
                time.sleep(0.01)
            except TypeError:  # no session yet
                return {}
        return {}

    def log(self):
        session = self.session()
        text = game_log(session) if session else ""
        if not text:
            # a game opened alone logs into its data folder
            try:
                with open(os.path.join(self.folder, "appdata", "zakuro", "zakuro.log"), encoding="utf-8", errors="replace") as f:
                    text = f.read()
            except OSError:
                pass
        return text

    def keys(self, seq):
        print(f"  {self.who} presses {seq}")
        write_keys(self.session(), seq)

    def asked(self):
        """the after-match menu the launcher asked this game for last: the keys of its `ask` line"""
        lines = re.findall(r"command: ask (id=.*)", self.log())
        return dict(token.split("=", 1) for token in lines[-1].split() if "=" in token) if lines else {}

    def teams(self):
        """the team of each session this game began, as its log has it"""
        return re.findall(r"the local team: (fighters .*)", self.log())

    def asks(self):
        """what this game asked of the launcher from its menus, in order"""
        return re.findall(r"menu: ask n=\d+ (.*)", self.log())

    def lobby(self):
        """the room this player is in, as the launcher has it"""
        return self.ui().get("lobby") or {}

    def me(self):
        return next((member for member in self.lobby().get("members", []) if member.get("me")), {})

    def choose(self, choice):
        """a row of the after-match menu: REMATCH, CHARACTER SELECT, LEAVE from the top, the cursor on the first; a
        player without a say (a ranked set's winner) has it on LEAVE"""
        if self.asked().get("choose") == "0":
            assert choice == "leave", "a player without a say can only leave"
            return self.keys("10:A")
        self.keys({"rematch": "10:A", "select": "10:DOWN,40:A", "leave": "10:DOWN,40:DOWN,70:A"}[choice])


class Test:
    PORT = 7957

    def __init__(self, a):
        self.a = a
        self.work = os.path.join(ROOT, "work", "opfg-runtime", "online-test")
        self.failed = []
        self.players = []
        self.run = None
        self.results = 0

    def fail(self, text):
        self.failed.append(text)
        print("  FAILED:", text)
        return False

    def start(self):
        a = self.a
        shutil.rmtree(self.work, ignore_errors=True)
        os.makedirs(self.work)
        game = os.path.join(ROOT, "build", a.game)
        cxi = os.path.join(game, "game", f"{a.game}-base.cxi")
        exe = os.path.abspath(a.exe) if a.exe else os.path.join(ROOT, "external", "zakuro", "target", "release", "zakuro.exe")
        # the play build's command file, but for the program and with nothing of dist\ in it: the data folder comes
        # in OPFG_PLAY_ARGS, the caches' folder in LOCALAPPDATA, both from the client's environment
        command = os.path.join(self.work, "Play.cmd")
        recomp = os.path.abspath(a.recomp) if getattr(a, "recomp", None) else os.path.join(game, "recomp")
        with open(command, "w", encoding="ascii", newline="\r\n") as f:
            f.write("@echo off\nrem made by tools\\build\\online_test.py for its run\n"
                    f'"{exe}" "{cxi}" --recompiled "{recomp}" '
                    "%OPFG_PLAY_ARGS% %*\nexit /b %ERRORLEVEL%\n")
        e2e.REAL = command
        # a port of this test's own: the launcher's rigs use e2e's 7877 and may run at the same time
        e2e.PORT = self.PORT
        a.work = self.work
        self.run = e2e.Run(a, "rig")
        play = os.path.join(ROOT, "dist", a.game, "appdata", "zakuro")
        name = a.game.split("-")[0]
        for index, who in enumerate("abc" if "watch" in a.kinds else "ab"):
            folder = os.path.join(self.run.work, who)
            cfg = os.path.join(folder, "opfg-launcher.ini")
            e2e.ini(cfg, self.run.fp, e2e.PORT + 10 + index, pages=False)
            with open(cfg, encoding="ascii") as f:
                text = f.read()
            # a clock long enough for the made-up players to settle it
            with open(cfg, "w", encoding="ascii") as f:
                f.write(re.sub(r"match_time=\d+", f"match_time={a.time}", text).replace("op\\exe=", name + "\\exe="))
            # the settings are read from APPDATA\zakuro, wherever --data points: one folder for both
            data = os.path.join(folder, "appdata", "zakuro")
            os.makedirs(data, exist_ok=True)
            with open(os.path.join(play, "settings.toml"), encoding="utf-8") as f:
                settings = f.read().replace("mute = false", "mute = true")
            with open(os.path.join(data, "settings.toml"), "w", encoding="utf-8", newline="\n") as f:
                f.write(settings)
            mods = os.path.join(play, "mods")
            if a.package and index == 0:  # the English files its own build made
                mods = os.path.join(a.package, "dist", a.game, "appdata", "zakuro", "mods")
            if os.path.isdir(mods):
                shutil.copytree(mods, os.path.join(data, "mods"), dirs_exist_ok=True)
            if a.b_without_cross and index == 1:
                # player B has no Dragon Ball: One Piece's mods folder without the files a cross battle reads
                own = os.path.join(data, "mods", "000400000018EA00")
                files = os.path.join(own, "romfs", "data_n3ds")
                shutil.rmtree(os.path.join(files, "Bottom", "char"))
                os.remove(os.path.join(files, "DBZ_AllCharRatioList_JP.dat"))
                # (nor Dragon Ball's other stages and their names, round 30)
                shutil.rmtree(os.path.join(files, "BG"), ignore_errors=True)
                if os.path.isfile(os.path.join(own, "cross-stages.txt")):
                    os.remove(os.path.join(own, "cross-stages.txt"))
                # (nor those stages' pictures for the stage select, round 31)
                shutil.rmtree(os.path.join(own, "cross-stage-pictures"), ignore_errors=True)
                if a.b_english:     # and its English is of another build: what build_english.py made without those dumps
                    shutil.rmtree(own)
                    shutil.copytree(os.path.join(a.b_english, "000400000018EA00"), own)
                    print(f"  B's One Piece files: {sum(len(names) for _, _, names in os.walk(own))}, from {a.b_english}")
            env = dict(os.environ, OPFG_DEV_PASSWORD="e2e-password-123", OPFG_TEST_KEYS="1", OPFG_NO_ART_GRAB="1",
                       # (--fight-keys: no mashing, which would stand in for the buttons of both players: B's buttons are
                       # the script's and A stands still, so the fight ends when its time is up)
                       OPFG_TEST_LOCAL="" if a.fight_keys else f"mash:{11 * (index + 1)}", OPFG_TEST_LAG=a.lag,
                       OPFG_PLAY_ARGS=f'--mute --data "{data}"', APPDATA=os.path.join(folder, "appdata"),
                       OP_NET_LOG=os.path.join(folder, "net-{match}.log"),
                       **({"OPFG_SHOT_DIR": os.path.join(folder, "shots")} if a.shots else {}),
                       LOCALAPPDATA=os.path.join(folder, "appdata", "local"))
            online = os.path.join(os.path.abspath(a.client), "OPFGOnline.exe")
            if a.package and index == 0:
                # player A plays the game a player package built (package_test.py), with its client and its English
                online = os.path.join(a.package, "OPFGOnline.exe")
                with open(cfg, encoding="utf-8") as f:
                    text = f.read()
                theirs = os.path.join(a.package, "dist", "Play One Piece.cmd").replace("\\", "/")
                with open(cfg, "w", encoding="utf-8") as f:
                    f.write(re.sub(r"\\exe=.*", lambda _: "\\exe=" + theirs, text))
                env["PATH"] = os.path.expandvars(r"%SystemRoot%\System32;%SystemRoot%")
            log = open(os.path.join(folder, "client.log"), "w", encoding="utf-8")
            if getattr(a, "alone", False) and index == 0:
                # player A opens the game alone, as dist\Play One Piece.cmd does (docs\LAUNCHER.md 4.8): no client
                # of the test's, no session folder. a client file of the test's own names the client, these settings
                # and the sessions folder; the game starts the client itself when Grand Online is taken. its
                # presses up to there come by the game's frame (a new save: the first boot's dialogs, then Down and
                # A), once; the client gets the test's account by OPFG_CLIENT_ARGS (the game gives it no user)
                named = os.path.join(folder, "client.txt")
                with open(named, "w", encoding="utf-8", newline="\n") as f:
                    f.write(f"online={os.path.join(os.path.abspath(a.client), 'OPFGOnline.exe')}\nconfig={cfg}\n"
                            f"sessions={os.path.join(folder, 'sessions')}\n")
                env.update(OPFG_CLIENT_FILE=named, OPFG_CLIENT_ARGS=f"--user e2e{who.upper()}{self.run.stamp} --register",
                           OPFG_TEST_INPUT="400:A,520:A,640:UP,700:A,1560:START,1800:START,2040:DOWN,2100:A", OPFG_TEST_INPUT_ONCE="1")
                process = subprocess.Popen([exe, cxi, "--recompiled", recomp, "--mute", "--data", data],
                                           env=env, stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT)
                self.run.procs.append(process)
                self.players.append(Player(who, folder, process))
                continue
            process = subprocess.Popen([online, "--config", cfg, "--user",
                                        f"e2e{who.upper()}{self.run.stamp}", "--register", "--play", name],
                                       env=env, stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT)
            self.run.procs.append(process)
            self.players.append(Player(who, folder, process))
        # the one who watches (the kind `watch`) is not one of the two players the other steps talk to
        self.watcher = self.players.pop() if len(self.players) == 3 else None
        self.everyone = self.players + ([self.watcher] if self.watcher else [])

    def wait(self, want, seconds, what, bad=BAD):
        """every game's status matches the regular expression `want` (from its start) within that time"""
        end = time.monotonic() + seconds
        while True:
            lines = []
            for player in self.players:
                line = player.status()
                if line and (not player.seen or player.seen[-1] != line):
                    player.seen.append(line)
                    player.seen_at.append(time.monotonic())
                    print(f"  {player.who}: {line}")
                lines.append(line)
            if all(re.match(want, line) for line in lines):
                return lines
            dead = [p.who for p in self.players if p.process.poll() is not None]
            if time.monotonic() > end or dead or any(line.startswith(bad) for line in lines):
                self.fail(f"{what}: wanted `{want}`, have {lines}" + (f", the client of {dead} ended" if dead else ""))
                return None
            time.sleep(0.05)

    def until(self, test, seconds, what):
        end = time.monotonic() + seconds
        while not test():
            if time.monotonic() > end:
                return self.fail(what)
            time.sleep(0.1)
        return True

    def pids(self):
        """each player's game: the zakuro.exe whose command line names that player's data folder"""
        everyone = getattr(self, "everyone", self.players)
        if all(p.pid for p in everyone):
            return
        out = subprocess.run(["powershell", "-NoProfile", "-Command",
                              "Get-CimInstance Win32_Process -Filter \"Name='zakuro.exe'\" | "
                              "Select-Object ProcessId, CommandLine | ConvertTo-Json -Compress"],
                             capture_output=True, text=True, check=False).stdout.strip()
        try:
            found = json.loads(out) if out else []
        except ValueError:
            found = []
        for entry in found if isinstance(found, list) else [found]:
            for player in everyone:
                if os.path.join(player.folder, "appdata", "zakuro").lower() in (entry.get("CommandLine") or "").lower():
                    player.pid = entry["ProcessId"]

    def windows(self, player):
        user32 = ctypes.windll.user32
        found = []

        @ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
        def each(hwnd, _):
            pid = ctypes.c_ulong()
            user32.GetWindowThreadProcessId(ctypes.c_void_p(hwnd), ctypes.byref(pid))
            if pid.value == player.pid and user32.IsWindowVisible(ctypes.c_void_p(hwnd)):
                found.append(hwnd)
            return True

        user32.EnumWindows(each, None)
        return by_size(found)

    def front(self):
        """the two windows above the others, once, and side by side: started from a console they open behind"""
        self.pids()
        user32 = ctypes.windll.user32
        for index, player in enumerate(self.players):
            for hwnd in self.windows(player)[:1]:
                for after in (-1, -2):
                    user32.SetWindowPos(ctypes.c_void_p(hwnd), ctypes.c_void_p(after), 0, 0, 0, 0, 0x0001 | 0x0002 | 0x0010)
                user32.SetWindowPos(ctypes.c_void_p(hwnd), None, 40 + index * 1300, 40, 0, 0, 0x0001 | 0x0004 | 0x0010)

    def shot(self, name):
        """a picture of each game's window as the app itself composed it (its OPFG_SHOT_DIR: the frame read back before
        it is presented, so it is there with no monitor on, and it is the window alone)"""
        if not self.a.shots:
            return
        for player in self.players:
            shots = os.path.join(player.folder, "shots")
            os.makedirs(shots, exist_ok=True)
            with open(os.path.join(shots, "take.tmp"), "w", encoding="ascii") as f:
                f.write(name)
            os.replace(os.path.join(shots, "take.tmp"), os.path.join(shots, "take.txt"))
        for player in self.players:
            made = os.path.join(player.folder, "shots", re.sub(r"[^A-Za-z0-9_-]", "", name) + ".png")
            end = time.monotonic() + 6
            while time.monotonic() < end and not os.path.exists(made):
                time.sleep(0.05)
            if not os.path.exists(made):
                print(f"  NO PICTURE of {name}, game {player.who}: the app wrote none")
                continue
            from PIL import Image
            with Image.open(made) as picture:
                (low, high), size = picture.convert("L").getextrema(), picture.size
            if high - low < 24 or size[0] < 400 or size[1] < 240:
                print(f"  NO PICTURE of {name}, game {player.who}: {size[0]} x {size[1]}, its darkest and lightest {low} and {high}")
                continue
            out = os.path.join(self.a.shot_dir or PICTURES, f"{name}-game-{player.who}.png")
            os.makedirs(os.path.dirname(out), exist_ok=True)
            shutil.copyfile(made, out)
            print(f"  picture {out} ({size[0]} x {size[1]})")

    def queue_state(self, state):
        return all(p.ui().get("queue", {}).get("state") == state for p in self.players)

    def search(self, kind):
        """a search of that kind from the two online menus, to the fight of its first match"""
        print(f"{kind}: both choose {kind.upper()} on the online menu")
        asks = [len(re.findall(r"menu: ask n=", p.log())) for p in self.players]
        for player in self.players:
            player.keys("10:A" if kind == "casual" else "10:DOWN,40:A")
        if not self.wait("ready at=select$", 30, f"{kind}: on the character select for online"):
            return False
        for player, before in zip(self.players, asks):
            # One Piece's game has three rosters, and nobody touched the choice; Dragon Ball's has none
            if player.roster() != ("op" if self.a.game == "op-jp" else None):
                return self.fail(f"{kind}: game {player.who} is on the select with the roster {player.roster()}")
            if len(re.findall(r"menu: ask n=", player.log())) != before or player.ui().get("queue", {}).get("state") != "idle":
                return self.fail(f"{kind}: game {player.who} searches already on the select")
        print("  on training's character select; each picks a fighter and a stage, and the search starts in training")
        for index, player in enumerate(self.players):
            player.pick([self.a.picks[index]], self.a.stages[index])
        asked = lambda: all(f"menu: ask n={before + 1} queue kind={kind} mode=battle" in p.log() for p, before in zip(self.players, asks))
        if not self.until(asked, 120, f"{kind}: not both games wrote their queue ask in training: {[pad.shows(p.log()) for p in self.players]}"):
            return False
        for player in self.players:
            if not pad.shows(player.log()).startswith("Fight"):
                return self.fail(f"{kind}: game {player.who} searches and is not in training: {pad.shows(player.log())}")
        if not self.until(lambda: self.queue_state("found"), 60, f"{kind}: no match found in both ui.json within 60 s"):
            return False
        print("  the server paired them: queue.state found on both")
        time.sleep(1.5)
        self.shot(f"{kind}-2-match-found")
        for player in self.players:
            player.answer("accept")
        if not self.until(lambda: all(f"menu: ask n={before + 2} accept" in p.log() for p, before in zip(self.players, asks)), 15,
                          f"{kind}: not both games wrote their accept"):
            return False
        if not self.until(lambda: not any(p.ui().get("queue", {}).get("state") == "found" for p in self.players), 15,
                          f"{kind}: the launcher did not take the accepts"):
            return False
        if not self.until(lambda: all("picking=1" in p.status() for p in self.players), 30, f"{kind}: not both are on the select for the match"):
            return False
        print("  both accepted; the training's team is on the slots: START, yes, a stage")
        time.sleep(1)
        self.shot(f"{kind}-3-picking")
        for index, player in enumerate(self.players):
            if index == 1 and self.a.half_pick:
                # (--half-pick: player B picks w/ these buttons and never says OK: the pick's time ends it)
                player.keys(self.a.half_pick)
            else:
                player.pick(None, self.a.stages[index])
        if not self.wait("in_match ", 150, f"{kind}: the match"):
            return False
        if self.a.fight_keys:
            # (--fight-keys: player B's buttons in the fight, counted from the match's start)
            self.players[1].keys(self.a.fight_keys)
        return not self.a.half_pick or self.half_team(kind)

    def half_team(self, kind):
        """--half-pick: the team the pick's time left player B with, as the session agreed on it"""
        logs = sorted(glob.glob(os.path.join(self.players[1].folder, "net-*.log")), key=os.path.getmtime)
        agreed = ""
        if logs:
            with open(logs[-1], encoding="utf-8", errors="replace") as f:
                agreed = next((line for line in f if line.startswith("# agreed")), "")
        teams = [[int(n) for n in found.split(",") if n.strip() and int(n) != 65535] for found in re.findall(r"fighters: \[([^\]]*)\]", agreed)]
        print(f"  the pick's time ran out on B: the teams agreed on: {teams}")
        if self.a.half_team not in teams:
            return self.fail(f"{kind}: the teams are {teams}, wanted {self.a.half_team} for the half-built one")
        return True

    def fight(self, what, shot=None):
        """the match that is on, to its result: the winner's side, the same on both"""
        if shot:
            time.sleep(6)
            self.shot(f"{shot}-fight")
        lines = self.wait("result ", 400, f"{what}: the result")
        if not lines:
            return None
        winners = [re.search(r"winner=(\d)", line).group(1) for line in lines]
        # (--fight-keys: nobody attacks, so the time runs out on a draw)
        if winners[0] != winners[1] or (winners[0] not in "12" and not self.a.fight_keys):
            self.fail(f"{what}: winners {winners}, wanted the same side on both and not a draw")
            return None
        self.results += 1
        print(f"  {what}: side {winners[0]} won on both")
        # (Dragon Ball has no result screen in a network fight: its fight's last phase shows the winner)
        if shot and self.a.game != "dbz-jp":
            time.sleep(2)
            self.shot(f"{shot}-result-screen")
        return int(winners[0])

    def after(self, what, shot=None):
        """after a result: the game's own result screen stays for its time, then either the after-match menu is up
        on both (`ready at=select`: "menu") or the launcher parked both on the online menu (`ready`: "over")"""
        lines = self.wait(r"ready( at=select)?$", 40, f"{what}: the after-match menu, or back on the online menu")
        if not lines:
            return None
        for player in self.players:
            at = max(index for index, line in enumerate(player.seen) if line.startswith("result "))
            shown = player.seen_at[at + 1] - player.seen_at[at]
            print(f"  {player.who}: its result screen stayed {shown:.1f} s")
            low, high = (0.0, 4.0) if self.a.game == "dbz-jp" else (5.0, 12.0)
            if not low <= shown <= high:
                self.fail(f"{what}: game {player.who}'s result screen stayed {shown:.1f} s, wanted {low:.0f} to {high:.0f}")
        if all(line == "ready" for line in lines):
            return "over"
        if not all(line == "ready at=select" for line in lines):
            self.fail(f"{what}: one game has the menu and the other is parked: {lines}")
            return None
        for player in self.players:
            asked = player.asked()
            if not asked or f"the after-match menu is up: {asked.get('id')}" not in player.log():
                self.fail(f"{what}: game {player.who} has no after-match menu up ({asked.get('id')})")
                return None
            print(f"  {player.who}'s menu: " + " ".join(f"{key}={value}" for key, value in asked.items() if key not in ("id", "me", "opponent")))
        # the menu takes presses a second after it came up
        time.sleep(1.6)
        if shot:
            self.shot(f"{shot}-after-match-menu")
        return "menu"

    def chosen(self, player, choice, what):
        return self.until(lambda: re.search(rf"ready at=select( picked=1)? choice={choice}$", player.status()) or
                          f"the after-match menu: {choice}" in player.log().split("the after-match menu is up")[-1], 10,
                          f"{what}: game {player.who} did not take {choice.upper()}")

    def next_match(self, what, picks=(), already=(), before=None, slow=None):
        """the series' next match starts. a game the launcher sends to the select picks (`picks`: who may, and how
        far down the list); the others go straight to the fight with their last team. `already`: who is on the
        select by their own CHARACTER SELECT with the pick's presses sent (the start may come while they pick);
        `before`: the sessions each game had begun before the choices (in a set the start comes with the loser's
        choice, before the pick is done)"""
        before = before or [len(p.teams()) for p in self.players]
        picked = set()
        # `slow`: who presses its pick only that many seconds into the pick's clock, and what the others' launchers
        # and games said of the wait meanwhile (kept in self.waited)
        slow, late, self.waited = dict(slow or {}), {}, {}
        end = time.monotonic() + 200
        while True:
            lines = [p.status() for p in self.players]
            for player, line in zip(self.players, lines):
                if line and (not player.seen or player.seen[-1] != line):
                    player.seen.append(line)
                    player.seen_at.append(time.monotonic())
                    print(f"  {player.who}: {line}")
                if "picking=1" in line and player.who not in picked:
                    picked.add(player.who)
                    if player.who in already:
                        continue
                    if player.who not in dict(picks):
                        return self.fail(f"{what}: game {player.who} was sent to the select, wanted its last team again")
                    if player.who in slow:
                        late[player.who] = time.monotonic() + slow[player.who]
                        continue
                    player.pick([dict(picks)[player.who]], 1)
            for who, at in list(late.items()):
                if time.monotonic() >= at - 3 and not self.waited:
                    # three seconds before the slow one presses: what the ones that wait have
                    self.waited = {p.who: (p.status(), p.ui().get("pick") or {}) for p in self.players if p.who not in slow}
                if time.monotonic() >= at:
                    del late[who]
                    player = next(p for p in self.players if p.who == who)
                    print(f"  {who} picks now, {slow[who]} s into the pick's clock")
                    player.pick([dict(picks)[who]], 1)
            if all(line.startswith("in_match ") for line in lines):
                break
            if time.monotonic() > end or any(line.startswith(BAD) for line in lines):
                return self.fail(f"{what}: the next match did not start: {lines}")
            time.sleep(0.05)
        for player, count in zip(self.players, before):
            teams = player.teams()
            if len(teams) != count + 1:
                return self.fail(f"{what}: game {player.who} began {len(teams) - count} sessions, wanted one")
            again = len(teams) > 1 and teams[-1] == teams[-2]
            kept = player.log().count("the last team again")
            print(f"  {player.who}: {'the same team' if again else 'another team'}: {teams[-1]}")
            player.again = again
            player.kept = kept
        return True

    def back(self, what, number):
        """both games are parked on the online menu, and the server has that many results"""
        if not self.wait("ready$", 60, f"{what}: back on the online menu"):
            return False
        # the screen comes up in the frame after the status line
        for player in self.players:
            if not self.until(lambda: "the game is back at its online menu" in player.log().split("status: result ")[-1], 5,
                              f"{what}: game {player.who}'s log lacks the online menu coming back"):
                return False
        if not self.until(lambda: len(self.run.lines(r"RESULT match=")) >= number, 15, f"{what}: the server has {len(self.run.lines(r'RESULT match='))} RESULT lines, wanted {number}"):
            return False
        time.sleep(2.5)
        return True

    def one(self, kind):
        """one match of that kind, then LEAVE on the after-match menu"""
        if not self.search(kind) or not self.fight(kind, kind + "-4"):
            return False
        if self.after(kind, kind + "-5") != "menu":
            return self.fail(f"{kind}: no after-match menu after the first match")
        a = self.players[0]
        a.choose("leave")
        if not self.chosen(a, "leave", kind) or not self.back(kind, self.results):
            return False
        self.shot(f"{kind}-6-back-on-the-online-menu")
        return True

    def casual_series(self):
        """match, rematch, change characters, leave"""
        what = "casual series"
        a, b = self.players
        if not self.search("casual") or not self.fight(f"{what}, match 1", "series-1"):
            return False
        if self.after(f"{what}, after match 1", "series-1") != "menu":
            return self.fail(f"{what}: no after-match menu after match 1")
        print(f"{what}: both take REMATCH")
        a.choose("rematch")
        if not self.chosen(a, "rematch", what):
            return False
        time.sleep(1.5)
        self.shot("series-2-a-chose-rematch-and-waits")
        b.choose("rematch")
        if not self.next_match(f"{what}, the rematch"):
            return False
        for player in self.players:
            if not player.again or player.kept < 1:
                return self.fail(f"{what}: game {player.who} did not play its last team again in the rematch")
            if any("at=select" in line for line in player.seen[-3:] if "choice=" not in line and line != "ready at=select"):
                return self.fail(f"{what}: game {player.who} passed the select on the way to the rematch: {player.seen[-4:]}")
        if not self.fight(f"{what}, match 2", "series-2"):
            return False
        if self.after(f"{what}, after match 2", "series-3") != "menu":
            return self.fail(f"{what}: no after-match menu after match 2")
        print(f"{what}: A takes CHARACTER SELECT and picks another fighter, B takes REMATCH")
        a.choose("select")
        if not self.chosen(a, "select", what):
            return False
        time.sleep(2)
        self.shot("series-3-a-on-the-select")
        a.pick([self.a.picks[0] + 1], 1)
        if not self.until(lambda: "picked=1" in a.status(), 60, f"{what}: A's new pick did not show as picked=1"):
            return False
        print(f"  a: {a.status()}")
        b.choose("rematch")
        # by the server's rule both pick after a CHARACTER SELECT in Casual: B is sent to the select by a launcher
        # that says `again=1`, and keeps its team with one from before that
        if not self.next_match(f"{what}, the match after CHARACTER SELECT", picks=(("b", self.a.picks[1]),)):
            return False
        if a.again:
            return self.fail(f"{what}: A plays the same team after CHARACTER SELECT and another pick")
        if not self.fight(f"{what}, match 3"):
            return False
        if self.after(f"{what}, after match 3") != "menu":
            return self.fail(f"{what}: no after-match menu after match 3")
        print(f"{what}: A takes LEAVE")
        a.choose("leave")
        if not self.chosen(a, "leave", what) or not self.back(what, self.results):
            return False
        if not self.until(lambda: self.run.lines(r"series \S+ over: left"), 10, f"{what}: the server did not end the series as left"):
            return False
        self.shot("series-4-back-on-the-online-menu")
        return True

    def ranked_set(self):
        """a set to its end: the loser chooses after each match, the winner has no say"""
        what = "ranked set"
        if not self.search("ranked"):
            return False
        wins = {"a": 0, "b": 0}
        for number in range(1, 8):
            if not self.fight(f"{what}, match {number}", f"set-{number}" if number == 1 else None):
                return False
            state = self.after(f"{what}, after match {number}", f"set-{number}" if number <= 2 else None)
            if state is None:
                return False
            if state == "over":
                break
            picks = []
            begun = [len(p.teams()) for p in self.players]
            for player in self.players:
                asked = player.asked()
                if asked.get("ranked") != "1" or not asked.get("wins") or not asked.get("need"):
                    return self.fail(f"{what}: game {player.who}'s menu does not carry the set: {asked}")
                wins[player.who] = int(asked["wins"].split("-")[0])
                if asked.get("choose") == "0":
                    print(f"  {player.who} won the match and has no say: nothing is pressed")
                    continue
                # the loser: REMATCH, and once CHARACTER SELECT with another fighter
                if number == 2 and asked.get("select") == "1":
                    player.choose("select")
                    if not self.chosen(player, "select", what):
                        return False
                    time.sleep(2)
                    player.pick([self.a.picks["ab".index(player.who)] + 2], 1)
                    picks.append(player)
                else:
                    player.choose("rematch")
            if not self.next_match(f"{what}, match {number + 1}", already=[player.who for player in picks], before=begun):
                return False
            for player in self.players:
                if (player in picks) == player.again:
                    return self.fail(f"{what}: game {player.who} {'kept its team after CHARACTER SELECT' if player.again else 'did not play its last team again'}")
                # the one who kept its team waited for the other's pick: with a launcher that says so (`pick` in
                # ui.json) the game shows whose pick it is and its wait for the connection does not count
                if picks and player not in picks and isinstance(player.ui().get("pick"), dict):
                    if "the other player still picks" not in player.log().split("status: result ")[-1]:
                        return self.fail(f"{what}: game {player.who} did not see that the other still picks (ui.json pick)")
                    print(f"  {player.who} waited for the other's pick by the launcher's clock")
        else:
            return self.fail(f"{what}: no end after seven matches")
        print(f"  the set is over after {number} matches (the menus said {wins} before the last)")
        if not self.back(what, self.results):
            return False
        series = [p.ui().get("series", {}) for p in self.players]
        print("  ui.json series: " + " | ".join(json.dumps({key: s.get(key) for key in ("state", "mine", "theirs", "to", "outcome", "text") if key in s}) for s in series))
        if not all(s.get("state") == "over" for s in series):
            self.fail(f"{what}: series.state is not `over` on both after the set")
        if not self.until(lambda: self.run.lines(r"SET \S+ over: \w+, .* wins it"), 10, f"{what}: the server did not end the set as won"):
            return False
        self.shot("set-3-back-on-the-online-menu")
        return True

    def press(self, player, seq, ask, what):
        """presses on that player's menu, and the ask the game writes for them"""
        before = len(player.asks())
        player.keys(seq)
        end = time.monotonic() + 20
        while ask not in player.asks()[before:]:
            if time.monotonic() > end:
                return self.fail(f"{what}: game {player.who} did not ask `{ask}`; it asked {player.asks()[before:]}")
            time.sleep(0.1)
        print(f"  {player.who} asked: {ask}")
        return True

    @staticmethod
    def digits(have, want, at=10):
        """the pad on a password's four digits, the cursor on the first: up on each till it is right, a step to the
        right between them, then A"""
        seq = []
        for index, (old, new) in enumerate(zip(have, want)):
            for _ in range((int(new) - int(old)) % 10):
                seq.append(f"{at}:UP")
                at += 16
            if index < 3:
                seq.append(f"{at}:RIGHT")
                at += 16
        seq.append(f"{at + 14}:A")
        return ",".join(seq)

    def lobby_open(self, what, password=None, watchers=False):
        """A makes a lobby from the menu (a private one with those digits), B finds it in the list and joins: the
        room's code, both menus the room"""
        a, b = self.players
        print(f"{what}: A takes LOBBIES, CREATE LOBBY" + (", Private a step to the right, CREATE and the digits" if password else ", CREATE"))
        if not self.press(a, "10:DOWN,40:DOWN,70:A", "lobbies", what):
            return None
        time.sleep(1)
        # (Up from the first row is CREATE, however many rows the launcher offers; One Piece's game has the roster's)
        roster = " roster=One%20Piece" if self.a.game == "op-jp" else ""
        if password:
            made = self.press(a, "10:A,50:RIGHT,80:UP,110:A," + self.digits("0000", password, 170),
                              f"lobby_create private=On watchers=Off{roster} password={password}", what)
        elif watchers:
            # the second row, Watchers, a step to the right: On
            made = self.press(a, "10:A,50:DOWN,80:RIGHT,110:UP,140:UP,170:A", f"lobby_create private=Off watchers=On{roster}", what)
        else:
            made = self.press(a, "10:A,50:UP,80:A", f"lobby_create private=Off watchers=Off{roster}", what)
        if not made or not self.until(lambda: a.lobby().get("state") == "waiting", 15, f"{what}: A's launcher has no room"):
            return None
        room = a.lobby()
        code = room["code"]
        print(f"  A's room: {room.get('name')}, code {code}, locked {room.get('locked')}, {room.get('text')}")
        if bool(room.get("locked")) != bool(password) or room.get("password", "") != (password or ""):
            return self.fail(f"{what}: the room's password is {room.get('password')!r}, locked {room.get('locked')}") or None
        if not self.until(lambda: f"the online menu is the lobby's room {code}" in a.log(), 5, f"{what}: A's menu is not the room"):
            return None
        print(f"{what}: B takes LOBBIES and finds it in the list")
        if not self.press(b, "10:DOWN,40:DOWN,70:A", "lobbies", what):
            return None
        listed = lambda: [lobby.get("code") for lobby in b.ui().get("lobbies", {}).get("list", [])]
        if not self.until(lambda: code in listed(), 15, f"{what}: B's list lacks A's lobby"):
            return None
        entry = b.ui()["lobbies"]["list"][listed().index(code)]
        print(f"  B's list: {entry.get('name')}, {entry.get('text')}, {entry.get('state')}, locked {entry.get('locked')}")
        if entry.get("state") != "open" or bool(entry.get("locked")) != bool(password):
            return self.fail(f"{what}: the list has the lobby as {entry}") or None
        time.sleep(1)
        # the list's first row is CREATE LOBBY
        row = 1 + listed().index(code)
        downs = ",".join(f"{10 + 16 * step}:DOWN" for step in range(row))
        at = 10 + 16 * row + 14
        if password:
            wrong = "1111"
            print(f"{what}: B takes the locked row and picks the wrong digits {wrong}")
            if not self.press(b, f"{downs},{at}:A," + self.digits("0000", wrong, at + 50), f"lobby_join code={code} password={wrong}", what):
                return None
            join = lambda: b.ui().get("lobbies", {}).get("join", {})
            if not self.until(lambda: (join().get("state"), join().get("why")) == ("refused", "password"), 15,
                              f"{what}: the launcher did not refuse the wrong password"):
                return None
            if not self.until(lambda: f"the join of the lobby {code} was refused: password" in b.log(), 5,
                              f"{what}: B's game did not take the refusal"):
                return None
            if b.lobby():
                return self.fail(f"{what}: B is in the room with a wrong password") or None
            print("  refused; B's menu asks for the digits again: the right ones")
            time.sleep(1.5)
            if not self.press(b, self.digits(wrong, password), f"lobby_join code={code} password={password}", what):
                return None
        else:
            print(f"{what}: B takes its row")
            if not self.press(b, f"{downs},{at}:A", f"lobby_join code={code}", what):
                return None
        if not self.until(lambda: all(p.lobby().get("state") == "open" and len(p.lobby().get("members", [])) == 2 for p in self.players), 15,
                          f"{what}: not both launchers have the room of two"):
            return None
        if not self.until(lambda: f"the online menu is the lobby's room {code}" in b.log(), 5, f"{what}: B's menu is not the room"):
            return None
        if [p.status() for p in self.players] != ["ready", "ready"]:
            return self.fail(f"{what}: in the room the games say {[p.status() for p in self.players]}") or None
        print(f"  both menus are the room {code}: " + "; ".join(f"{m.get('name')} ({m.get('text')})" for m in a.lobby()["members"]))
        return code

    def lobby_ready(self, what, picks, unready=False, slow=None):
        """both take READY in the room: each game goes to its select; the room counts down, the match starts with
        the pick's clock and both pick"""
        a, b = self.players
        before = [len(p.teams()) for p in self.players]

        def ready(player):
            if not self.press(player, "10:A", "lobby_act what=ready", what):
                return False
            return (self.until(lambda: player.status() == "ready at=select", 20, f"{what}: game {player.who} is not on its select after READY") and
                    self.until(lambda: player.me().get("ready") is True, 10, f"{what}: {player.who} is not ready in the launcher's room"))

        print(f"{what}: A takes READY")
        if not ready(a):
            return False
        if unready:
            print(f"{what}: A goes back from the select with B: not ready, the room again")
            time.sleep(2.5)
            if not self.press(a, "10:B", "lobby_act what=unready", what):
                return False
            if not self.until(lambda: a.status() == "ready" and a.me().get("ready") is False, 20,
                              f"{what}: A is not back in the room, not ready ({a.status()}, {a.me()})"):
                return False
            time.sleep(2.5)
            print(f"{what}: A takes READY again")
            if not ready(a):
                return False
        print(f"{what}: B takes READY")
        if not ready(b):
            return False
        return self.next_match(what, picks=picks, before=before, slow=slow)

    def room_again(self, what, code):
        """both games are parked on the online menu, and that menu is the room; nobody is ready"""
        if not self.wait("ready$", 60, f"{what}: back in the room"):
            return False
        for player in self.players:
            tail = lambda: player.log().split("status: result ")[-1]
            if not self.until(lambda: "the game is back at its online menu" in tail() and f"the online menu is the lobby's room {code}" in tail(), 5,
                              f"{what}: game {player.who}'s log lacks the room coming back"):
                return False
        if not self.until(lambda: all(p.lobby().get("state") == "open" and not any(m.get("ready") for m in p.lobby().get("members", [])) for p in self.players), 15,
                          f"{what}: the launchers' room is not open with nobody ready: {[p.lobby().get('state') for p in self.players]}"):
            return False
        room = self.players[0].lobby()
        print(f"  both menus are the room again: {room.get('text')} | " + " | ".join(room.get("lines", [])[-2:]) + " | " +
              "; ".join(f"{m.get('name')} {m.get('wins')} wins" for m in room.get("members", [])))
        time.sleep(2.5)
        return True

    def lobby(self, private=False):
        """a lobby from the menu to a match and back: see the docstring"""
        what = "private lobby" if private else "lobby"
        a, b = self.players
        code = self.lobby_open(what, "4321" if private else None)
        if not code:
            return False
        if not self.lobby_ready(f"{what}, match 1", (("a", self.a.picks[0]), ("b", self.a.picks[1])), unready=not private):
            return False
        for player in self.players:
            pick = re.findall(r"command: start .*", player.log())[-1]
            if " pick=" not in pick or "again=1" in pick:
                return self.fail(f"{what}: game {player.who}'s start has no pick's clock: {pick}")
        if not self.fight(f"{what}, match 1"):
            return False
        if self.after(f"{what}, after match 1") != "menu":
            return self.fail(f"{what}: no after-match menu after match 1")
        for player in self.players:
            asked = player.asked()
            if asked.get("lobby") != "1" or not asked.get("id", "").startswith(f"lobby-{code}/"):
                return self.fail(f"{what}: game {player.who}'s after-match menu is not the lobby's: {asked}")
        if not self.until(lambda: all(p.lobby().get("state") == "after" for p in self.players), 10, f"{what}: the room is not `after` while the menus are up"):
            return False
        if not private:
            print(f"{what}: both take REMATCH")
            a.choose("rematch")
            if not self.chosen(a, "rematch", what):
                return False
            time.sleep(1.5)
            b.choose("rematch")
            if not self.next_match(f"{what}, the rematch"):
                return False
            for player in self.players:
                if not player.again or player.kept < 1:
                    return self.fail(f"{what}: game {player.who} did not play its last team again in the rematch")
            if not self.fight(f"{what}, match 2"):
                return False
            if self.after(f"{what}, after match 2") != "menu":
                return self.fail(f"{what}: no after-match menu after match 2")
        print(f"{what}: A takes BACK TO ROOM (the menu's third row)")
        a.choose("leave")
        if not self.chosen(a, "leave", what) or not self.room_again(what, code):
            return False
        print(f"{what}: B leaves the room (B puts the cursor on LEAVE, A takes it)")
        if not self.press(b, "10:B,40:A", "lobby_act what=leave", what):
            return False
        if not self.until(lambda: not b.lobby() and a.lobby().get("state") == "waiting" and len(a.lobby().get("members", [])) == 1, 15,
                          f"{what}: B is not out of the room, or A not alone in it"):
            return False
        if not self.until(lambda: "the online menu is out of the lobby's room" in b.log().split("the online menu is the lobby's room")[-1], 5,
                          f"{what}: B's menu is still the room"):
            return False
        print(f"  A's room: {a.lobby().get('text')} | " + " | ".join(a.lobby().get("lines", [])[-1:]))
        print(f"{what}: A leaves")
        time.sleep(1)
        if not self.press(a, "10:DOWN,40:A", "lobby_act what=leave", what):
            return False
        if not self.until(lambda: not a.lobby(), 15, f"{what}: A is not out of the room"):
            return False
        # each is on the list of lobbies: B is the menu's top again, the cursor on its first row since the park
        time.sleep(1.5)
        for player in self.players:
            player.keys("10:B")
        time.sleep(2.5)
        if [p.status() for p in self.players] != ["ready", "ready"]:
            return self.fail(f"{what}: out of the room the games say {[p.status() for p in self.players]}")
        return True

    def lobby_watch(self):
        """a lobby with Watchers on: A and B play its match, C joins the room to watch (docs/LAUNCHER.md 4.5, Watching)
        and its game plays the fight from the feed the server hands its launcher"""
        what = "watched lobby"
        a, b = self.players
        c = self.watcher
        code = self.lobby_open(what, watchers=True)
        if not code:
            return False
        print(f"{what}: C takes LOBBIES; the room of two is a row to watch")
        if not self.press(c, "10:DOWN,40:DOWN,70:A", "lobbies", what):
            return False
        listed = lambda: [lobby.get("code") for lobby in c.ui().get("lobbies", {}).get("list", [])]
        if not self.until(lambda: code in listed() and c.ui()["lobbies"]["list"][listed().index(code)].get("state") == "full", 15,
                          f"{what}: C's list lacks the full lobby"):
            return False
        time.sleep(1)
        row = 1 + listed().index(code)
        downs = ",".join(f"{10 + 16 * step}:DOWN" for step in range(row))
        if not self.press(c, f"{downs},{10 + 16 * row + 14}:A", f"lobby_join code={code} watch=1", what):
            return False
        if not self.until(lambda: c.lobby().get("watching") is True and [w.get("name") for w in a.lobby().get("watchers", [])] == [c.ui().get("account", {}).get("name")], 15,
                          f"{what}: C is not the room's watcher (C: {c.lobby().get('watching')}, A's room: {a.lobby().get('watchers')})"):
            return False
        if not self.until(lambda: f"the online menu is the lobby's room {code}" in c.log(), 5, f"{what}: C's menu is not the room"):
            return False
        room = c.lobby()
        print(f"  C is in the room to watch: actions {[x.get('key') for x in room.get('actions', [])]}, watchers {[w.get('name') for w in room.get('watchers', [])]}, "
              f"players {[m.get('name') for m in room.get('members', [])]}")
        if [x.get("key") for x in room.get("actions", [])] != ["leave"] or len(room.get("members", [])) != 2:
            return self.fail(f"{what}: a watcher's room is {room}")
        if not self.lobby_ready(f"{what}, the match", (("a", self.a.picks[0]), ("b", self.a.picks[1]))):
            return False
        said = lambda word: f"status: {word}" in c.log()
        if not self.until(lambda: said("in_match match="), 90, f"{what}: C's game does not play the fight (its status: {c.status()})"):
            return False
        watch = c.ui().get("watch", {})
        print(f"  C's game plays the fight: {c.status()}; the launcher says {watch.get('state')}: {watch.get('text')}")
        if watch.get("state") != "watching":
            return self.fail(f"{what}: C's ui.json watch is {watch}")
        if not self.fight(f"{what}, the match"):
            return False
        if not self.until(lambda: said("result winner="), 60, f"{what}: C's game came to no result (its status: {c.status()})"):
            return False
        winner = lambda text: re.findall(r"status: result winner=(\d)", text)[-1]
        if winner(c.log()) != winner(a.log()):
            return self.fail(f"{what}: C saw winner {winner(c.log())}, A's game had {winner(a.log())}")
        feeds = glob.glob(os.path.join(c.session(), "watch-*.feed"))
        frames = sum(1 for feed in feeds for line in open(feed, encoding="ascii", errors="replace") if line.startswith("w "))
        print(f"  C saw the same winner ({winner(c.log())}); its feed: {len(feeds)} file, {frames} frames")
        if not self.until(lambda: c.status() == "ready" and "the game is back at its online menu" in c.log().split("status: result ")[-1], 60,
                          f"{what}: C's game is not back on its online menu ({c.status()})"):
            return False
        log = c.log()
        for bad in ("desync", "both screens side by side", "status: error", "status: disconnected"):
            if bad in log.split("status: starting match=")[-1]:
                return self.fail(f"{what}: C's log has {bad!r} from the watched match on")
        print("  C's game is back in the room; nothing of the bottom screen was shown from the start of the watched match on")
        # the players' games: the result screen after the fight is the top screen alone too (round 18)
        for player in self.players:
            if "both screens side by side" in player.log().split("status: starting match=")[-1].split("command: park")[0]:
                return self.fail(f"{what}: game {player.who} showed both screens between the match's start and the park after its after-match menu")
        if self.after(f"{what}, after the match") != "menu":
            return self.fail(f"{what}: no after-match menu for the players")
        print(f"{what}: A takes BACK TO ROOM; then all leave")
        a.choose("leave")
        if not self.chosen(a, "leave", what) or not self.room_again(what, code):
            return False
        if not self.press(c, "10:A", "lobby_act what=leave", what):
            return False
        if not self.until(lambda: not c.lobby() and not a.lobby().get("watchers"), 15, f"{what}: C is not out of the room"):
            return False
        if not self.press(b, "10:B,40:A", "lobby_act what=leave", what):
            return False
        time.sleep(1)
        if not self.press(a, "10:DOWN,40:A", "lobby_act what=leave", what):
            return False
        if not self.until(lambda: not a.lobby() and not b.lobby(), 15, f"{what}: the players are not out of the room"):
            return False
        time.sleep(1.5)
        for player in self.everyone:
            player.keys("10:B")
        time.sleep(2.5)
        return True

    def lobby_cases(self):
        """the cases around a lobby's match that the lobby kinds do not reach: a slow pick in a room, CHARACTER
        SELECT by both after a match, the after-match menu's 60 s running out, and the other player gone (its client
        and game ended) while the menu is up. B's game is ended by it: the last kind of a run"""
        what = "lobby cases"
        a, b = self.players
        code = self.lobby_open(what)
        if not code:
            return False
        print(f"{what}: both take READY; A picks at once, B only 30 s into the pick's clock: A waits and does not give up")
        if not self.lobby_ready(f"{what}, match 1", (("a", self.a.picks[0]), ("b", self.a.picks[1])), slow={"b": 30}):
            return False
        status, pick = self.waited.get("a", ("", {}))
        print(f"  while B picked, A said {status!r}, its launcher's pick: " + json.dumps({k: pick.get(k) for k in ("state", "secs", "opponent", "me_picked", "them_picked")}))
        if pick.get("state") != "waiting" or pick.get("them_picked") or not pick.get("me_picked") or status.startswith(BAD):
            return self.fail(f"{what}: A did not wait on B's pick: {status!r}, {pick}")
        if "the other player still picks" not in a.log().split("lobby_act what=ready")[-1]:
            return self.fail(f"{what}: A's log lacks the wait on the other's pick")
        if not self.fight(f"{what}, match 1"):
            return False
        if self.after(f"{what}, after match 1") != "menu":
            return self.fail(f"{what}: no after-match menu after match 1")
        print(f"{what}: both take CHARACTER SELECT and pick another fighter")
        before = [len(p.teams()) for p in self.players]
        for index, player in enumerate(self.players):
            player.choose("select")
            if not self.chosen(player, "select", what):
                return False
            time.sleep(2)
            player.pick([self.a.picks[index] + 1], 1)
        if not self.next_match(f"{what}, the match after CHARACTER SELECT", already=("a", "b"), before=before):
            return False
        for player in self.players:
            start = re.findall(r"command: start .*", player.log())[-1]
            if player.again or "again=1" in start:
                return self.fail(f"{what}: game {player.who} plays its last team after CHARACTER SELECT ({start})")
        if not self.fight(f"{what}, match 2"):
            return False
        if self.after(f"{what}, after match 2") != "menu":
            return self.fail(f"{what}: no after-match menu after match 2")
        up = time.monotonic()
        print(f"{what}: nobody presses anything on the after-match menu: its 60 s run out")
        if not self.wait("ready$", 100, f"{what}: back in the room when the menu's time is over") or not self.room_again(what, code):
            return False
        took = time.monotonic() - up
        print(f"  both are back in the room {took:.0f} s after the menu came up, no button pressed")
        if took < 45:
            return self.fail(f"{what}: the room came back after {took:.0f} s, before the menu's time was over")
        for player in self.players:
            if "choice=" in " ".join(player.seen[-3:]):
                return self.fail(f"{what}: game {player.who} said a choice without a press: {player.seen[-3:]}")
        time.sleep(2)
        if not self.lobby_ready(f"{what}, match 3", (("a", self.a.picks[0]), ("b", self.a.picks[1]))):
            return False
        if not self.fight(f"{what}, match 3"):
            return False
        if self.after(f"{what}, after match 3") != "menu":
            return self.fail(f"{what}: no after-match menu after match 3")
        print(f"{what}: B is gone while the menus are up (its game and its client are ended)")
        time.sleep(3)
        self.pids()
        if b.pid:
            subprocess.run(["taskkill", "/F", "/PID", str(b.pid)], capture_output=True, check=False)
        b.process.kill()
        gone = time.monotonic()
        tail = lambda: a.log().split("status: result ")[-1]
        if not self.until(lambda: a.status() == "ready" and "the game is back at its online menu" in tail(), 100,
                          f"{what}: A is not back on its online menu after B was gone: {a.status()!r}"):
            return False
        print(f"  A is back on its online menu {time.monotonic() - gone:.0f} s after B was gone: {a.status()!r}")
        if not self.until(lambda: len(a.lobby().get("members", [])) == 1 and a.lobby().get("state") == "waiting", 20,
                          f"{what}: A's room is not A alone, waiting: {a.lobby().get('state')}, {len(a.lobby().get('members', []))} members"):
            return False
        if f"the online menu is the lobby's room {code}" not in tail():
            return self.fail(f"{what}: A's menu is not the room after B was gone")
        print(f"  A's room: {a.lobby().get('text')} | " + " | ".join(a.lobby().get("lines", [])[-2:]))
        self.b_gone = True
        return True

    def kind(self, kind):
        kinds = {"casual-series": self.casual_series, "ranked-set": self.ranked_set, "lobby": self.lobby,
                 "lobby-private": lambda: self.lobby(private=True), "lobby-cases": self.lobby_cases, "watch": self.lobby_watch}
        return kinds.get(kind, lambda: self.one(kind))()

    def play(self):
        print("boot: each client signs in and starts its game (the first run of a build makes the netplay save and the "
              "states: two boots, 4,900 frames)")
        alone = getattr(self.a, "alone", False)
        if alone:
            return self.play_alone()
        # the one who watches boots and opens its online menu with the two who play
        two, self.players = self.players, self.everyone
        if not self.until(lambda: all(p.session() for p in self.players), 60, "the clients did not start their games"):
            return
        if not self.wait("away$", 400, "boot to the main menu, away"):
            return
        for player in self.players:
            wrong = wrong_screens(player.log())
            if wrong:
                return self.fail(f"{player.who}: the screens are not the play build's: {wrong}")
        print("  both games read their settings: the play build's screens")
        self.front()
        if not self.until(lambda: all(p.ui().get("account", {}).get("state") == "signed_in" for p in self.players), 60,
                          "not both clients are signed in (ui.json)"):
            return
        dbz = self.a.game == "dbz-jp"
        print("both: five times Down and A on the main menu: the row that is ours" if dbz else "both: Down and A on the main menu: Grand Online")
        for player in self.players:
            player.keys("10:DOWN,40:DOWN,70:DOWN,100:DOWN,130:DOWN,180:A" if dbz else "10:DOWN,40:A")
        if not self.wait("ready$", 30, "the online menu up, ready"):
            return
        time.sleep(2.5)
        self.shot("casual-1-online-menu")
        if self.a.b_without_cross and not self.without_cross():
            return
        self.players = two
        for kind in self.a.kinds:
            if not self.kind(kind):
                return
        if getattr(self, "b_gone", False):
            return
        print("both: B closes the online menu")
        for player in self.players:
            player.keys("10:B")
        self.wait("away$", 20, "away after B")
        self.state_hashes()

    def without_cross(self):
        """--b-without-cross: B's CROSS BATTLE is grey with a reason, A's is not; what pairs them is the same"""
        a, b = self.players
        values = [{value["key"]: value for value in p.ui().get("roster", {}).get("values", [])} for p in (a, b)]
        print(f"  CROSS BATTLE in ui.json: A {values[0].get('cross')}, B {values[1].get('cross')}")
        if values[0].get("cross", {}).get("grey") is not False or values[1].get("cross", {}).get("grey") is not True or not values[1]["cross"].get("why"):
            return self.fail("CROSS BATTLE is not open for A and grey with a reason for B")
        pairing = [re.findall(r"for the launcher's pairing: (.*)", p.log())[-1].strip() for p in (a, b)]
        print(f"  pairing: A {pairing[0]}\n           B {pairing[1]}")
        if pairing[0] != pairing[1] + " cross=1":
            return self.fail("the two games differ in more than cross=1")
        b.keys("10:RIGHT,60:A")
        time.sleep(2.5)
        self.shot("without-cross-b-takes-cross-battle")
        if b.status() != "ready" or b.asks():
            return self.fail(f"B's grey CROSS BATTLE was taken: {b.status()}, {b.asks()}")
        b.keys("10:LEFT")
        time.sleep(1)
        return True

    def state_hashes(self):
        """every match's state hashes, as each game's session wrote them (the core's log, OP_NET_LOG: a line `h
        <frame> <hash>` for each frame it compared with the other side): the same on both, frame by frame"""
        a, b = self.players[:2]
        logs = sorted(glob.glob(os.path.join(a.folder, "net-*.log")))
        if not logs:
            print("  (no session logs: the client did not hand OP_NET_LOG on to its game)")
            return
        for log in logs:
            sides = []
            for file in (log, os.path.join(b.folder, os.path.basename(log))):
                hashes = {}
                if os.path.isfile(file):
                    with open(file, encoding="utf-8", errors="replace") as f:
                        for line in f:
                            part = line.split()
                            if len(part) == 3 and part[0] == "h":
                                hashes[int(part[1])] = part[2]
                sides.append(hashes)
            both = sorted(set(sides[0]) & set(sides[1]))
            wrong = [frame for frame in both if sides[0][frame] != sides[1][frame]]
            name = os.path.basename(log)[4:-4]
            if wrong or not both:
                self.fail(f"match {name}: {len(wrong)} of {len(both)} state hashes differ between the two games" if both else
                          f"match {name}: no state hashes on both sides ({len(sides[0])} and {len(sides[1])})")
            else:
                print(f"  match {name}: {len(both)} state hashes, the same on both games ({len(sides[0])} and {len(sides[1])} written)")

    def play_alone(self):
        """player A's game was opened alone and takes Grand Online by itself; player B is the launcher's client and
        its game, as in every other run. then the kinds, as ever"""
        a, b = self.players
        print("  A: the game alone (no client of the test's): a first boot, then Grand Online by the game's frame")
        if not self.until(lambda: b.session(), 60, "B's client did not start its game"):
            return
        if not self.until(lambda: a.session() or a.process.poll() is not None, 300, "A's game made no session folder (Grand Online, the client started)"):
            return
        if a.process.poll() is not None:
            return self.fail(f"A's game ended with {a.process.poll()}")
        session = a.session()
        print(f"  A: the game made {os.path.basename(session)} and started the client")
        if not os.path.basename(session).endswith("-alone"):
            return self.fail(f"A's session folder is {session}, not one the game made alone")

        def online():
            try:
                with open(os.path.join(session, "online.txt"), encoding="utf-8") as f:
                    return f.read().strip()
            except OSError:
                return ""
        if not self.until(lambda: online().startswith(("ready", "error")), 30, "A's client wrote no online.txt"):
            return
        if online() != "ready":
            return self.fail(f"A's client says {online()!r}")
        # B's game is at its main menu meanwhile; A's becomes the client's game (its netplay save and states are
        # made at the first start of a build: two boots)
        if not self.until(lambda: b.status() == "away", 400, "B: boot to the main menu, away"):
            return
        print("B: Down and A on the main menu: Grand Online")
        b.keys("10:DOWN,40:A")
        if not self.wait("ready$", 400, "both online menus up, ready"):
            return
        if not self.until(lambda: all(p.ui().get("account", {}).get("state") == "signed_in" for p in self.players), 60,
                          "not both clients are signed in (ui.json)"):
            return
        print(f"  A: signed in as {a.ui().get('account', {}).get('name')}, the online menu served by the client the game started")
        for kind in self.a.kinds:
            if not self.kind(kind):
                return
        print("both: B closes the online menu")
        for player in self.players:
            player.keys("10:B")
        if self.wait("away$", 20, "away after B"):
            time.sleep(3)
            if a.process.poll() is not None:
                self.fail(f"A's game ended with {a.process.poll()} after the online menu was closed")
            else:
                print("  A: the player's own game is back and runs")

    def stop(self):
        if self.run:
            for line in self.run.lines(r"RESULT|match \S+ go|queue|series|set |SET |lobby|LOBBY")[-24:]:
                print("    server:", line[line.find(" ", 20) + 1:][:160])
            self.run.close()
        # a client that was killed leaves its game: whatever of this run's games is left
        self.players = getattr(self, "everyone", self.players)
        self.pids()
        for player in self.players:
            if player.pid:
                subprocess.run(["taskkill", "/PID", str(player.pid), "/T", "/F"], capture_output=True, check=False)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--client", required=True, help="the folder of OPFGOnline.exe (made by launcher\\build.cmd; use a copy, "
                   "so that a rebuild there and this run do not lock each other)")
    p.add_argument("--game", default="op-jp", choices=("op-jp", "dbz-jp"), help="the game both play (build\\<game>, dist\\<game>)")
    p.add_argument("--exe", help="another zakuro.exe in place of the play build's (a build kept apart)")
    p.add_argument("--recomp", help="another recompiled library's folder in place of build\\op-jp\\recomp")
    p.add_argument("--launcher", help="another checkout for launcher\\tools\\e2e.py and server\\ (the launcher session's "
                   "worktree before its round is merged)")
    p.add_argument("--kinds", default="casual-series,ranked-set",
                   help="of casual, ranked, casual-series, ranked-set, lobby, lobby-private, lobby-cases (the last ends B's game: "
                        "put it last)")
    p.add_argument("--half-pick", default="", help="player B's buttons on the select in place of its pick, w/o the OK: the pick's time ends it")
    p.add_argument("--fight-keys", default="", help="player B's buttons in the first fight, as 600:DOWN,606:DOWN+LEFT,612:LEFT+CARD2")
    p.add_argument("--half-team", default="", help="with --half-pick: the fighters the session must agree on for that player, as 2,3")
    p.add_argument("--b-english", default="", help="with --b-without-cross: the folder build_english.py --out made without Dragon Ball's dumps: B's English")
    p.add_argument("--b-without-cross", action="store_true", help="player B's game lacks Dragon Ball's files (the cards and "
                   "the cost table in One Piece's mods folder): its CROSS BATTLE is grey, and it meets A in One Piece's roster")
    p.add_argument("--picks", default="1,3", help="how far down the fighter list each player picks")
    p.add_argument("--stages", default="2,1", help="how often each player moves the cursor on the stage select")
    p.add_argument("--time", type=int, default=40, help="the clock of each match, a count of 120 frames")
    p.add_argument("--package", default="", help="a player package with its game built: player A plays that one")
    p.add_argument("--lag", default="30:10:20", help="delay:jitter in ms and loss in a thousand, added by the core")
    p.add_argument("--shots", action="store_true", help="pictures of the two games' windows at each state, made by the app itself (they need no monitor)")
    p.add_argument("--shot-dir", default="", help="where the pictures go")
    p.add_argument("--keep", action="store_true")
    p.add_argument("--alone", action="store_true", help="player A opens the game alone (no launcher, no client of the test's): "
                   "the game starts the client itself on Grand Online (docs\\LAUNCHER.md 4.8); use with --kinds casual")
    a = p.parse_args()
    a.kinds = [kind.strip() for kind in a.kinds.split(",") if kind.strip()]
    a.half_team = [int(n) for n in a.half_team.split(",") if n.strip()]
    a.picks = [int(n) for n in a.picks.split(",")]
    a.stages = [int(n) for n in a.stages.split(",")]
    a.visible = False
    t = Test(a)
    try:
        t.start()
        t.play()
    finally:
        t.stop()
        for player in t.players:
            print(f"{player.who}: " + " | ".join(player.seen))
        if not a.keep and not t.failed:
            for _ in range(40):
                time.sleep(0.5)
                shutil.rmtree(t.work, ignore_errors=True)
                if not os.path.exists(t.work):
                    break
    left = f"(left in {t.work})" if os.path.exists(t.work) else "(its folder is deleted)"
    print("online test: FAILED\n  " + "\n  ".join(t.failed) + f"\n  {left}" if t.failed else "online test: PASSED")
    return 1 if t.failed else 0


if __name__ == "__main__":
    sys.exit(main())

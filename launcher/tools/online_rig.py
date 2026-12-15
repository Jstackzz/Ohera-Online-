r"""The online client with no window, for the game's own tests of its online menu (docs\LAUNCHER.md 4.7).

    python launcher\tools\online_rig.py --build <folder of OPFGOnline.exe> [--game "dist\Play One Piece.cmd"]
                                        [--players 2] [--work work\opfg-launcher\rig] [--seconds 0] [--stand-in]

It starts a local server on 127.0.0.1:7877 (never anything else), then one OPFGOnline.exe per player (a, b), each on
its own folder `<work>\<a|b>\` with its own settings, its own sign-in (e2eA<time>, e2eB<time>, registered on the
fly) and the game started at once with OPFG_MENUS=1 and OPFG_TEST_KEYS=1. Each client serves its game's online menu
exactly as the launcher does after PLAY: `ui.json` written, `ask.txt` read (LAUNCHER.md 4.5).

What a test uses, all under <work>:
    rig.json                    written once every game has its session folder: {"a": {"session": ..., "user": ...}, ...}
    <who>\sessions\<stamp>\     the game's session: cmd.txt, status.txt, ui.json, ask.txt, game.log
    <who>\keys.in               append a line `keys seq=10:DOWN,40:A` (OPFG_TEST_KEYS's command): the rig hands it to
                                that client, which writes it to cmd.txt in its own queue (no race for the file)
    <who>\client.log            what the client printed; <who>\opfg-launcher.log the client's own log
    server\server.log           the server's log
It ends after --seconds (0: when every game has closed, or Ctrl+C), stops the server and deletes <work> unless --keep.
The games play on their own data folder (<who>\gamedata: mods, saves), with the sound off (--mute). Their settings
are the play build's own (dist\op-jp\appdata\zakuro\settings.toml, read only): Zakuro reads %APPDATA%\zakuro and
the play command file sets APPDATA, as for a player's game started by the launcher. --stand-in runs launcher\tools\fake_game.py instead of the real game (OPFG_FAKE_ASKS works).

Scripted presses (--script-a, --script-b): steps "<condition>[+<seconds>]:<keys line>" separated by ';', run in
order, each once, the keys line appended to that player's keys.in once the condition holds (and that many seconds
more). A step that starts with '*' is outside that order and runs again each time its condition comes true anew
(the pick of every match of a series). Conditions, read from the game's status.txt and the client's ui.json:
    always            at once
    signed_in         ui.json's account is signed in
    status=<text>     the game's last status line starts with <text> ("ready", "ready at=select", "in_match", "away")
    queue=<state>     ui.json's queue.state (searching, found, accepted, connecting, starting, idle)
    series=<state>    ui.json's series.state (playing, choosing, waiting, over)
    select            the game is on the select and has not picked: "ready at=select", or a start already taken
                      there ("starting ... picking=1": the match was made at once, the game waits for the pick)
    picked            the game says "ready at=select picked=1"
    picking           a start was taken before the pick ("starting ... picking=1")
    repick            picking, or the game went to the select after its own CHARACTER SELECT ("ready at=select
                      choice=select" without picked=1)
    results=<n>       the client has reported n results of this game
    lobby, nolobby    ui.json has a lobby / none; lobbystate=<state> its state (waiting, open, starting, match, after)
    members=<n>       the lobby has n players; line=<text> one of its lines has that text
    listed=open|locked  the lobby the other player hosts is in lobbies.list (open; or locked, a password)
    join=<why>        lobbies.join was refused for that reason (password, full, gone, build, other)
    a&b               both hold
A step's line "ask <verb> ..." is written to the game's ask.txt as the game writes its asks (once the last is gone);
{code} in it is the code of the lobby the other player hosts.
--check casual (step 5 of ONLINE-IN-GAME.md, the game's own Casual): passes once both games have reported a result,
the server has the match, and both games are back on their online menu ("ready" with no "at=select"), within
--seconds (default 600 with --check). The default scripts press what the planned screens need (main menu: Down to
Grand Online, A; CASUAL is the first row: A; the select: tools\build\link_test.py's pick; the match found box:
A for yes); give your own with --script-a/--script-b when the screens differ.
--check casual-series (step 6, LAUNCHER.md 4.5's after-match menu): a Casual series of three matches: REMATCH from
both (the second start carries again=1: both keep their teams), CHARACTER SELECT from a (the third has no again=1:
both pick), then a leaves. Passes when the server closed the series as left after three matches, both games are back
on their online menu, ui.json says a "left" and b "they_left", and the starts are as said.
--check ranked-set: a Ranked set to its end (the server's first to 3), the loser taking REMATCH each time. Passes
when the server has the set won, both games are back on their online menu and ui.json says one "won", one "lost".
--check lobby (step 7, LAUNCHER.md 4.5's lobbies): a hosts a private lobby (password 4321); b lists it, joins with a
wrong password (refused: lobbies.join why=password), then the right one; both Ready, a match (each picks: the
start carries pick=), the after-match menu: REMATCH from both, a second match (again=1, no pick), then a BACK TO ROOM:
both back in the room; b leaves, a leaves (the lobby is gone). Then b hosts a public lobby, a finds it in the list
and joins, b (the host) leaves: a is the host. Every step is pressed on the game's own LOBBIES pages (LOBBY_A,
LOBBY_B); b picks 20 s after its start, and the check needs a to have seen it (ui.json pick: waiting).
In a step, {join} is the presses to the other player's lobby in this player's list and A on it, {join:DDDD} the same
and those four digits.
--choice test (default): the game answers the menu by itself from the ask's test= (OPFG_TEST_GAME_CHOICE). --choice
keys: the rows are pressed on the game's own menu (MENU_KEYS). Either way every pick after the first match is pressed
when the game waits for it (repick).
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import e2e  # noqa: E402  (the server, the settings file)

REPO = e2e.REPO


def main_checkout() -> str:
    """the repository's main checkout: dist and work are there, not in a worktree of it"""
    try:
        common = subprocess.run(["git", "rev-parse", "--path-format=absolute", "--git-common-dir"], cwd=REPO,
                                capture_output=True, text=True, check=True).stdout.strip()
        return os.path.dirname(os.path.abspath(common))
    except (OSError, subprocess.CalledProcessError):
        return REPO


MAIN = main_checkout()


# the default Casual scripts (--check casual): a's and b's presses through the planned screens (see the docstring)
# the whole pick by the game's rule (runtime round 16, link_test.py pick_keys(0)): the first fighter, START, Yes; the
# one select leads to the stage select, whose first stage A takes
PICK = "keys seq=10:A,70:START,130:A,460:A"
def script(row: str) -> str:
    """main menu: Grand Online; the online menu's row (CASUAL: A, RANKED: Down, A); the match found box takes the pad
    (runtime note, round 14): accept first, then the pick on the select"""
    return ("status=away+3:keys seq=10:DOWN,40:A;"                 # main menu: Grand Online, opened
            f"status=ready+2:keys seq={row};"                      # the online menu: CASUAL or RANKED
            "queue=found+1:keys seq=10:A;"                         # the match found box: yes
            "select+1:" + PICK)                                     # the select: fighter, CPU, stage


ROWS = {"casual": "10:A", "ranked": "10:DOWN,40:A", "casual-series": "10:A", "ranked-set": "10:DOWN,40:A", "lobby": ""}
# the series checks: what each game's menu answers, match after match (OPFG_TEST_GAME_CHOICE, the last repeats)
CHOICES = {"casual-series": ("rematch,select,leave", "rematch"), "ranked-set": ("rematch", "rematch")}
# a series' later matches: the pick once the game waits for it (a game that keeps its team, again=1, never asks)
REPICK = "*results=1&repick+1:" + PICK
# --choice keys: the presses on the game's menu (runtime round 15: rows REMATCH, CHARACTER SELECT, LEAVE; no press
# taken in its first second), once it is up: the game "ready at=select" after a result, ui.json choosing
MENU = "series=choosing&status=ready at=select"
MENU_KEYS = {"rematch": "keys seq=70:A", "select": "keys seq=70:DOWN,90:A", "leave": "keys seq=70:DOWN,90:DOWN,110:A"}


# a ranked set needs winners (a match nobody wins counts for nothing, and the clock is short in tests): a mashes
# its attack button through every fight of the set (the presses go to the game as any other, through cmd.txt)
MASH = "*status=in_match+2:keys seq=" + ",".join(f"{10 + 15 * i}:A" for i in range(100))


def menu_script(check: str, who: str) -> str:
    """the menu's presses: a's choices match after match in Casual; REMATCH whenever a ranked loser chooses (the
    winner has no say and presses nothing: its cursor is on LEAVE)"""
    choices = CHOICES[check]["ab".index(who)].split(",")
    if check == "ranked-set" or len(choices) == 1:
        return f"*{MENU}:{MENU_KEYS[choices[0]]}"
    return ";".join(f"results={n}&{MENU}:{MENU_KEYS[c]}" for n, c in enumerate(choices, 1))


# --check lobby (see the docstring): every lobby step pressed on the game's own LOBBIES pages (runtime round 16,
# tools\build\online_test.py): the online menu's third row LOBBIES (the list, its first row CREATE LOBBY), the
# create page (Private a step to the right, then CREATE and the four digits), a list row ({join}: the other's lobby,
# {join:DDDD} with the digits it asks for), the room (READY: the game goes to its select; B then A: LEAVE; alone,
# DOWN then A), B on the list: the online menu again. a picks at once, b 20 s late (the pick clock's wait is seen)
GRAND_ONLINE = "status=away+3:keys seq=10:DOWN,40:A"
LOBBIES = "keys seq=10:DOWN,40:DOWN,70:A"


def digits(have: str, want: str, at: int = 10) -> str:
    """the pad on four digits, the cursor on the first: UP till each is right, RIGHT between them, then A"""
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


LOBBY_PICKS = ("*picking+1:" + PICK, "*picking+20:" + PICK)
LOBBY_CHOICES = ("rematch,leave", "rematch")
LOBBY_MENU = "lobbystate=after&status=ready at=select"
LOBBY_A = ";".join([
    GRAND_ONLINE,
    "status=ready+2:" + LOBBIES,
    "nolobby&status=ready+2:keys seq=10:A,50:RIGHT,80:UP,110:A," + digits("0000", "4321", 170),  # private, 4321
    "lobbystate=open&status=ready+3:keys seq=10:A",                  # b is in: READY
    "results=2&lobbystate=waiting+2:keys seq=10:DOWN,40:A",          # b left the room after the two matches: LEAVE
    "nolobby&status=ready+2:keys seq=10:B",                          # the list: back to the online menu
    "nolobby&status=ready+3:" + LOBBIES,
    "listed=open+1:keys seq={join}",                                 # b's public lobby, no password
    "line=You are the host now.+2:keys seq=10:DOWN,40:A",            # b, its host, left: LEAVE
    "nolobby&status=ready+2:keys seq=10:B",
])
LOBBY_B = ";".join([
    GRAND_ONLINE,
    "status=ready+3:" + LOBBIES,
    "listed=locked+1:keys seq={join:1111}",                           # the wrong digits
    "join=password+1.5:keys seq=" + digits("1111", "4321"),           # asked again: the right ones
    "lobbystate=open&status=ready+3:keys seq=10:A",                   # READY
    "results=2&lobbystate=open&status=ready+3:keys seq=10:B,40:A",    # back in the room after a's BACK TO ROOM: LEAVE
    "nolobby&status=ready+2:keys seq=10:B",
    "nolobby&status=ready+3:" + LOBBIES,
    "nolobby&status=ready+2:keys seq=10:A,50:UP,80:A",                # CREATE LOBBY, public (Up: the last row)
    "members=2+4:keys seq=10:B,40:A",                                 # a is in: LEAVE
    "nolobby&status=ready+2:keys seq=10:B",
])


def lobby_script(who: str, choice: str) -> str:
    steps = (LOBBY_A if who == "a" else LOBBY_B).split(";")
    extra = [LOBBY_PICKS["ab".index(who)]]
    if choice == "keys":  # the menu's presses: in order after the Ready step (one choice: each time the menu is up)
        choices = LOBBY_CHOICES["ab".index(who)].split(",")
        if len(choices) == 1:
            extra.append(f"*{LOBBY_MENU}:{MENU_KEYS[choices[0]]}")
        else:
            at = next(i for i, st in enumerate(steps) if st.endswith(":keys seq=10:A") and "lobbystate=open" in st) + 1
            steps[at:at] = [f"results={n}&{LOBBY_MENU}:{MENU_KEYS[c]}" for n, c in enumerate(choices, 1)]
    return ";".join(steps + extra)


class Script:
    """--script-a/--script-b: presses written to keys.in as the game's status and ui.json say"""

    def __init__(self, text: str, folder: str):
        steps = [s.strip() for s in text.split(";") if s.strip()]
        self.steps = [s for s in steps if not s.startswith("*")]
        self.repeats = [{"step": s[1:], "was": False, "since": None} for s in steps if s.startswith("*")]
        self.folder = folder
        self.since = None
        self.other = None   # the other player's Script ({code}, listed=)
        self.hosted = ""    # the code of the last lobby this player hosted
        self.asks = 0
        self.done = not self.steps

    def session(self):
        d = os.path.join(self.folder, "sessions")
        names = sorted(os.listdir(d)) if os.path.isdir(d) else []
        return os.path.join(d, names[-1]) if names else None

    def read(self, name: str) -> str:
        s = self.session()
        try:
            with open(os.path.join(s, name), encoding="utf-8", errors="replace") as f:
                return f.read()
        except (OSError, TypeError):
            return ""

    def status(self) -> str:
        lines = self.read("status.txt").splitlines()
        return lines[-1].strip() if lines else ""

    def results(self) -> int:  # the client's own line for each result the game reported (draws too)
        for name in ("client.log", "opfg-launcher.log"):  # OPFGOnline's stdout; the launcher's own log (--client launcher)
            try:
                with open(os.path.join(self.folder, name), encoding="utf-8", errors="replace") as f:
                    n = len(re.findall(r"Reporting the result", f.read()))
            except OSError:
                continue
            if n or name == "opfg-launcher.log":
                return n
        return 0

    def condition(self, cond: str) -> bool:
        if "&" in cond:
            return all(self.condition(c) for c in cond.split("&"))
        name, _, arg = cond.partition("=")
        try:
            ui = json.loads(self.read("ui.json") or "{}")
        except ValueError:
            ui = {}
        lobby = ui.get("lobby") or {}
        if lobby and lobby.get("host") == ui.get("account", {}).get("name"):
            self.hosted = lobby.get("code", "")  # ({code} and listed= of the other player)
        if name == "always":
            return True
        if name == "signed_in":
            return ui.get("account", {}).get("state") == "signed_in"
        if name == "status":
            st = self.status()
            return st.startswith(arg) and (arg != "ready" or "at=select" not in st)
        if name == "select":
            st = self.status()
            return (st.startswith("ready at=select") and "picked=1" not in st) or "picking=1" in st
        if name == "picked":
            return "picked=1" in self.status()
        if name == "picking":
            return "picking=1" in self.status()
        if name == "repick":
            st = self.status()
            return "picking=1" in st or (st.startswith("ready at=select") and "choice=select" in st and "picked=1" not in st)
        if name == "queue":
            return ui.get("queue", {}).get("state") == arg
        if name == "series":
            return ui.get("series", {}).get("state") == arg
        if name == "results":
            return self.results() >= int(arg)
        if name == "lobby":
            return bool(lobby)
        if name == "nolobby":
            return not lobby
        if name == "lobbystate":
            return lobby.get("state") == arg
        if name == "members":
            return len(lobby.get("members", [])) == int(arg)
        if name == "line":
            return any(arg in line for line in lobby.get("lines", []))
        if name == "listed":
            code = self.other.hosted if self.other else ""
            return bool(code) and any(lb.get("code") == code and lb.get("locked") == (arg == "locked")
                                      for lb in ui.get("lobbies", {}).get("list", []))
        if name == "join":
            j = ui.get("lobbies", {}).get("join", {})
            return j.get("state") == "refused" and j.get("why") == arg
        print(f"unknown condition {cond}", flush=True)
        return False

    def press(self, cond: str, line: str) -> bool:
        if line.startswith("ask "):  # as the game writes its asks (LAUNCHER.md 4.5): once the last one is gone
            session = self.session()
            if not session or os.path.exists(os.path.join(session, "ask.txt")):
                return False
            if self.other is not None:
                line = line.replace("{code}", self.other.hosted)
            self.asks += 1
            tmp = os.path.join(session, "ask.txt.rig")
            with open(tmp, "w", encoding="utf-8") as f:
                f.write(f"ask n={1000 + self.asks} {line[4:]}\n")
            os.replace(tmp, os.path.join(session, "ask.txt"))
        else:
            if "{join" in line:  # the other player's lobby in this list: DOWN to its row (CREATE LOBBY is the first)
                try:
                    listed = [lb.get("code") for lb in json.loads(self.read("ui.json") or "{}").get("lobbies", {}).get("list", [])]
                except ValueError:
                    listed = []
                if not self.other or self.other.hosted not in listed:
                    return False
                row = 1 + listed.index(self.other.hosted)
                keys = [f"{10 + 16 * i}:DOWN" for i in range(row)] + [f"{10 + 16 * row + 14}:A"]
                pw = line.split("{join:")[1][:4] if "{join:" in line else ""
                if pw:
                    keys.append(digits("0000", pw, 10 + 16 * row + 64))
                line = line.replace("{join:" + pw + "}" if pw else "{join}", ",".join(keys))
            with open(os.path.join(self.folder, "keys.in"), "a", encoding="utf-8") as f:
                f.write(line + "\n")
        print(f"{os.path.basename(self.folder)}: {cond} -> {line}", flush=True)
        return True

    def step(self) -> None:
        for r in self.repeats:  # each time the condition comes true anew (and stays that many seconds)
            head, _, line = r["step"].partition(":")
            cond, _, wait = head.partition("+")
            if not self.condition(cond):
                r["was"], r["since"] = False, None
                continue
            if r["was"]:
                continue
            r["since"] = r["since"] or time.time()
            if time.time() - r["since"] >= float(wait or 0):
                self.press("*" + cond, line)
                r["was"], r["since"] = True, None
        if not self.steps:
            return
        head, _, line = self.steps[0].partition(":")
        cond, _, wait = head.partition("+")
        if not self.condition(cond):
            self.since = None
            return
        self.since = self.since or time.time()
        if time.time() - self.since < float(wait or 0):
            return
        if not self.press(cond, line):
            return
        self.steps.pop(0)
        self.since = None
        self.done = not self.steps


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--build", required=True, help="the folder of OPFGOnline.exe (made by launcher\\build.cmd)")
    ap.add_argument("--game", default=os.path.join(MAIN, "dist", "Play One Piece.cmd"), help="the play build's command file")
    ap.add_argument("--stand-in", action="store_true", help="the stand-in game (fake_game.py) instead of --game")
    ap.add_argument("--players", type=int, default=2, choices=(1, 2))
    ap.add_argument("--work", default=os.path.join(MAIN, "work", "opfg-launcher", "rig"))
    ap.add_argument("--seconds", type=float, default=0, help="end after this long (0: when the games have closed)")
    ap.add_argument("--keep", action="store_true", help="keep <work> at the end")
    ap.add_argument("--visible", action="store_true")
    ap.add_argument("--script-a", help="scripted presses for player a (see above)")
    ap.add_argument("--script-b", help="scripted presses for player b")
    ap.add_argument("--check", choices=tuple(ROWS), help="casual, ranked: step 5 (to a result); casual-series, ranked-set: "
                    "step 6 (the after-match menu, a series or set to its end); lobby: step 7 (see above)")
    ap.add_argument("--client", choices=("online", "launcher"), default="online",
                    help="online: OPFGOnline.exe (stdin --test-keys); launcher: Ohera Online.exe --play op with no window "
                         "(Qt offscreen, its own pages off), the presses through the game's keys.txt (e2e.py --real's way)")
    ap.add_argument("--choice", choices=("test", "keys"), default="test", help="how the after-match menu is answered (see above)")
    a = ap.parse_args()
    a.work = os.path.abspath(a.work)
    if a.check:
        a.players = 2
        a.seconds = a.seconds or (600 if a.check in ("casual", "ranked") else 1800)
        series = a.check in CHOICES
        def default(who: str) -> str:
            if a.check == "lobby":
                return lobby_script(who, a.choice)
            text = script(ROWS[a.check])
            if series:
                text += ";" + REPICK + (";" + menu_script(a.check, who) if a.choice == "keys" else "")
                text += ";" + MASH if a.check == "ranked-set" and who == "a" else ""
            return text
        a.script_a = a.script_a if a.script_a is not None else default("a")
        a.script_b = a.script_b if a.script_b is not None else default("b")
    e2e.REAL = None if a.stand_in else os.path.abspath(a.game)
    a.launcher, a.visible, a.snaps = os.path.abspath(a.build), False, False  # e2e.Run.launcher's (--client launcher)
    run = e2e.Run(a, "rig")  # the server on 127.0.0.1, its certificate; <work>\rig\...
    clients: dict[str, subprocess.Popen] = {}
    pumps = []
    try:
        for who in "ab"[: a.players]:
            folder = os.path.join(run.work, who)
            cfg = os.path.join(folder, "opfg-launcher.ini")
            e2e.ini(cfg, run.fp, e2e.PORT + 10 + "abcd".index(who), pages=False)
            env = dict(os.environ, OPFG_DEV_PASSWORD="e2e-password-123", OPFG_TEST_KEYS="1", OPFG_NO_ART_GRAB="1",
                       OPFG_FAKE_SECONDS="4")
            if a.check in CHOICES and a.choice == "test":  # the after-match menu's answers (the stand-in takes test= as the game does)
                env["OPFG_TEST_GAME_CHOICE"] = CHOICES[a.check]["ab".index(who)]
            if a.check == "lobby" and a.choice == "test":
                env["OPFG_TEST_LOBBY_CHOICE"] = LOBBY_CHOICES["ab".index(who)]
            if a.check == "lobby" and not e2e.REAL:
                print("--check lobby needs the real game (e2e.py --only menus is the stand-in's lobby check)", flush=True)
                return 2
            if a.check and not e2e.REAL:  # the stand-in takes no presses: its asks do what the presses would
                kind = "ranked" if a.check.startswith("ranked") else "casual"
                env["OPFG_FAKE_ASKS"] = f"signed_in:queue kind={kind} mode=battle;queue=found+1:accept"
            if e2e.REAL:
                data = os.path.join(folder, "gamedata")
                play = os.path.join(os.path.dirname(e2e.REAL), "op-jp", "appdata", "zakuro")
                os.makedirs(data, exist_ok=True)
                if os.path.isdir(os.path.join(play, "mods")):
                    shutil.copytree(os.path.join(play, "mods"), os.path.join(data, "mods"), dirs_exist_ok=True)
                env["OPFG_PLAY_ARGS"] = f'--mute --data "{data}"'
            user = f"e2e{who.upper()}{run.stamp}"
            keys = os.path.join(folder, "keys.in")
            os.makedirs(folder, exist_ok=True)
            open(keys, "w").close()
            if a.client == "launcher":  # e2e.py's way: the launcher with no window, its game, the presses in keys.txt
                extra = {k: v for k, v in env.items() if k.startswith("OPFG_") and k != "OPFG_PLAY_ARGS"}
                p = run.launcher(who, ["--play", "op"], extra, pages=False)
                clients[who] = p

                def pump_file(p=p, keys=keys, folder=folder):  # keys.in -> <session>\keys.txt, one line at a time
                    done = 0
                    while p.poll() is None:
                        with open(keys, encoding="utf-8") as f:
                            lines = f.read().splitlines()
                        session = Script("", folder).session()
                        if done < len(lines) and session and not os.path.exists(os.path.join(session, "keys.txt")):
                            tmp = os.path.join(session, "keys.txt.tmp")
                            with open(tmp, "w", encoding="utf-8") as f:
                                f.write(lines[done] + "\n")
                            os.replace(tmp, os.path.join(session, "keys.txt"))
                            print(f"{os.path.basename(folder)}: keys.txt <- {lines[done]}", flush=True)
                            done += 1
                        time.sleep(0.2)
                t = threading.Thread(target=pump_file, daemon=True)
                t.start()
                pumps.append(t)
                continue
            log = open(os.path.join(folder, "client.log"), "w", encoding="utf-8")
            p = subprocess.Popen([os.path.join(a.build, "OPFGOnline.exe"), "--config", cfg, "--user", user, "--register",
                                  "--play", "op", "--test-keys"],
                                 env=env, stdin=subprocess.PIPE, stdout=log, stderr=subprocess.STDOUT, text=True)
            clients[who] = p
            run.procs.append(p)

            def pump(p=p, keys=keys):  # keys.in -> the client's stdin, line by line
                done = 0
                while p.poll() is None:
                    with open(keys, encoding="utf-8") as f:
                        lines = f.read().splitlines()
                    for line in lines[done:]:
                        p.stdin.write(line + "\n")
                        p.stdin.flush()
                    done = len(lines)
                    time.sleep(0.2)
            t = threading.Thread(target=pump, daemon=True)
            t.start()
            pumps.append(t)

        def sessions():
            out = {}
            for who in clients:
                d = os.path.join(run.work, who, "sessions")
                names = sorted(os.listdir(d)) if os.path.isdir(d) else []
                if names:
                    out[who] = {"session": os.path.join(d, names[-1]), "user": f"e2e{who.upper()}{run.stamp}",
                                "keys": os.path.join(run.work, who, "keys.in")}
            return out
        if run.wait(lambda: len(sessions()) == len(clients), 60):
            with open(os.path.join(run.work, "rig.json"), "w", encoding="utf-8") as f:
                json.dump(sessions(), f, indent=1)
            print(json.dumps(sessions(), indent=1), flush=True)
        else:
            print("the games did not start: see <who>\\client.log", flush=True)
            a.keep = True
            return 1
        scripts = [Script(text, os.path.join(run.work, who)) for who, text in (("a", a.script_a), ("b", a.script_b))
                   if who in clients and text and e2e.REAL]
        if len(scripts) == 2:
            scripts[0].other, scripts[1].other = scripts[1], scripts[0]
        end = time.time() + a.seconds if a.seconds else None

        def ui(who: str) -> dict:
            try:
                return json.loads(Script("", os.path.join(run.work, who)).read("ui.json") or "{}")
            except ValueError:
                return {}

        def start_lines(who: str) -> list[str]:  # each start the client sent its game
            try:
                with open(os.path.join(run.work, who, "opfg-launcher.log"), encoding="utf-8", errors="replace") as f:
                    return [line for line in f if ": cmd start " in line]
            except OSError:
                return []

        def starts(who: str) -> list[bool]:  # again=1 on each start
            return [" again=1" in line for line in start_lines(who)]

        def picks(who: str) -> list[bool]:  # pick= on each start (the pick clock)
            return [" pick=" in line for line in start_lines(who)]

        waited = set()  # who saw the other still picking (ui.json pick: waiting, them_picked false, secs left)

        def passed() -> bool:
            games = [Script("", os.path.join(run.work, who)) for who in clients]
            for w in clients:
                pk = ui(w).get("pick") or {}
                if pk.get("state") == "waiting" and not pk.get("them_picked") and pk.get("secs", 0) > 0 and w not in waited:
                    waited.add(w)
                    print(f"{w}: the pick clock: {pk.get('text')}", flush=True)
            home = all(g.status().startswith("ready") and "at=select" not in g.status() for g in games)
            if a.check == "casual-series":
                return (home and all(g.results() >= 3 for g in games) and bool(run.lines(r"series \S+ over: left after 3"))
                        and [ui(w).get("series", {}).get("outcome") for w in "ab"] == ["left", "they_left"]
                        and all(starts(w)[:3] == [False, True, False] for w in "ab"))
            if a.check == "lobby":
                return (home and all(sc.done for sc in scripts) and all(not ui(w).get("lobby") for w in "ab")
                        and all(g.results() >= 2 for g in games) and "a" in waited
                        and all(starts(w)[:2] == [False, True] and picks(w)[:2] == [True, False] for w in "ab"))
            if a.check == "ranked-set":
                return (home and bool(run.lines(r"SET \S+ over: won"))
                        and sorted(ui(w).get("series", {}).get("outcome") for w in "ab") == ["lost", "won"])
            return home and all(g.results() >= 1 for g in games) and bool(run.lines(r"RESULT match="))
        while any(p.poll() is None for p in clients.values()) and (end is None or time.time() < end):
            for s in scripts:
                s.step()
            if a.check and passed():
                if e2e.REAL:
                    screens, text = e2e.check_screens(run)
                    print(f"[{'PASS' if screens else 'FAIL'}] screens: {text}", flush=True)
                    if not screens:
                        a.keep = True
                        return 1
                what = {"casual-series": "a Casual series: rematch (teams kept), character select, leave",
                        "ranked-set": "a Ranked set to its end",
                        "lobby": "pressed on the game's LOBBIES pages: a private lobby (wrong password refused, then "
                                 "joined), two matches (pick= with b picking 20 s late while a waited, then REMATCH from "
                                 "both: again=1), BACK TO ROOM, leave; a public lobby found in the list, joined, its host "
                                 "left"}.get(a.check, "both games found, played and reported a match")
                print(f"[PASS] {a.check} from the game's own menu: {what}, both back on their online menu; "
                      f"server: {'; '.join(run.lines(r'RESULT match=|series .* over|SET .* over'))}", flush=True)
                return 0
            time.sleep(0.5)
        if a.check:
            print(f"[FAIL] {a.check} from the game's own menu: last status " +
                  ", ".join(f"{who}={Script('', os.path.join(run.work, who)).status()!r} results="
                            f"{Script('', os.path.join(run.work, who)).results()} outcome={ui(who).get('series', {}).get('outcome')!r} "
                            f"again={starts(who)} pick={picks(who)} lobby={(ui(who).get('lobby') or {}).get('state')} "
                            f"steps left={[len(sc.steps) for sc in scripts]}" for who in clients), flush=True)
            a.keep = True
            return 1
        return 0
    except KeyboardInterrupt:
        return 0
    finally:
        for p in clients.values():
            if p.poll() is None:
                p.terminate()  # the client's job object takes its game with it
        run.close()
        if not a.keep:
            shutil.rmtree(run.work, ignore_errors=True)


if __name__ == "__main__":
    code = main()
    # (e2e.Run.close held everything the two sides wrote against contract/link.json)
    sys.exit(1 if e2e.UNFIT else code)

r"""End-to-end test of the launcher and the server on this PC, against the stand-in game (tools\fake_game.py).

    python launcher\tools\e2e.py --launcher <folder of Ohera Online.exe> [--work <folder>] [--only casual,lobby,...]
                                 [--visible] [--snaps]

Everything runs on 127.0.0.1: a fresh server (its own database and a throw-away certificate in the work folder),
launchers with their own settings files, signed in to test accounts made for the run, and the stand-in game as each
launcher's One Piece. Nothing is opened on the router and nothing leaves the PC. The launchers draw offscreen (no
window comes up) unless --visible.

Scenarios (each with a fresh server), and what passes:
  casual   A and B search Casual, accept, play to a result, then a rematch: two RESULT lines on the server
  lobby    A hosts a lobby, B joins and plays, C joins as a spectator: a RESULT, and C's stand-in game saw the result
  koth     A hosts a King of the Hill lobby, B and C join: two matches, and the server names a king
  desync   A and B search Casual, both stand-in games report a desync: the server gets a DESYNC_REPORT
  crash    A and B search Casual, A's stand-in game crashes in the match: the server gets a CRASH report
  watch    A and B play a lobby match, C joins to watch once it is under way: C's feed file is the players'
           session log's f, m, w, h and e lines, byte for byte
  pages    no test: a picture of each page of the launcher (home, online, casual, ranked, lobby, build, ...)
  build    two launchers search with different build ids (OPFG_BUILD_ID) for 15 s and are never paired
  menus    the game's own online menu (LAUNCHER.md 4.5), stand-in games driven by asks alone: Casual to a result,
           a rematch, leave; then a lobby created, listed, joined, both Ready, a match, both leave

--snaps saves pictures of A's launcher every 1.5 s into <work>\snaps-<scenario> (for looking at the pages).
Exit code 0 when every scenario passed. The work folder is deleted at the start of each run, never at the end.
"""
from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(REPO, "contract"))
import check as contract  # noqa: E402  the link's one description (contract\link.json)

FAKE = os.path.join(HERE, "fake_game.py")
PORT = 7877  # not MK3D's 7777: another project's tests may use that one on this PC


UNFIT: list[str] = []      # what the launchers or the games wrote that is not in contract\link.json, over the whole run
REAL: str | None = None  # --real: the play build's command file in place of the stand-in game


def ini(path: str, fp: str, game_port: int, extra: str = "", pages: bool = True) -> None:
    fake = (REAL or FAKE).replace("\\", "/")
    match_time = "match_time=10\n" if REAL else ""  # a short clock: nobody presses anything, each match is a draw
    text = f"""[server]
address=127.0.0.1:{PORT}
fingerprint={fp}
auto_connect=true

[games]
op\\exe={fake}

[online]
region=eu
max_ping=0
delay=2
game_port={game_port}
{match_time}pick_in_game=true
practice_while_waiting=false
search_again=false
match_sound=false

[account]
remember=false

[display]
mode=windowed
resolution=960x720

[dev]
udp_loopback=true
background=true
online_pages={'true' if pages else 'false'}
{extra}"""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="ascii") as f:
        f.write(text)


class Run:
    def __init__(self, a, name: str):
        self.a = a
        self.name = name
        self.work = os.path.join(a.work, name)
        shutil.rmtree(self.work, ignore_errors=True)
        os.makedirs(os.path.join(self.work, "server"))
        self.contract = contract.Watch(self.work)
        self.procs: list[subprocess.Popen] = []
        self.stamp = time.strftime("%H%M%S")
        # the certificate and the server
        subprocess.run([sys.executable, "-m", "server.makecert", "--out-dir", os.path.join(self.work, "server")],
                       cwd=REPO, check=True, capture_output=True)
        out = subprocess.run([sys.executable, "-c", "import sys; from server.makecert import fingerprint_of_pem as f; "
                              "print(f(sys.argv[1]))", os.path.join(self.work, "server", "server-cert.pem")],
                             cwd=REPO, check=True, capture_output=True, text=True).stdout.strip()
        self.fp = out
        self.server_log = os.path.join(self.work, "server", "server.log")
        self.server = subprocess.Popen(
            [sys.executable, "-m", "server", "--host", "127.0.0.1", "--port", str(PORT), "--udp-port", str(PORT + 1),
             "--db", os.path.join(self.work, "server", "e2e.sqlite"), "--allow-same-ip", "--log-file", self.server_log],
            cwd=REPO, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=subprocess.CREATE_NO_WINDOW)
        time.sleep(2)

    def launcher(self, who: str, args: list[str], env_extra: dict[str, str] | None = None, snaps: bool = False,
                 pages: bool = True):
        cfg = os.path.join(self.work, who, "opfg-launcher.ini")
        ini(cfg, self.fp, PORT + 10 + "abcd".index(who), pages=pages)
        env = dict(os.environ)
        env["OPFG_DEV_PASSWORD"] = "e2e-password-123"
        env["OPFG_FAKE_SECONDS"] = "4"
        env["OPFG_NO_ART_GRAB"] = "1"
        if not self.a.visible:
            env["QT_QPA_PLATFORM"] = "offscreen"
            env["QT_QPA_FONTDIR"] = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts")  # offscreen has none
        if snaps:
            env["OPFG_SNAP_EVERY"] = "1500"
            env["OPFG_SNAP_SIZE"] = "1120x720"
            args = args + ["--snap-dir", os.path.join(self.a.work, f"snaps-{self.name}")]
        if REAL:
            # each launcher's game on its own data folder (its mods, saves, kept states), so the two games do not
            # share a save. The settings are not there: Zakuro reads %APPDATA%\zakuro\settings.toml whatever --data
            # says, and the play build's command file sets APPDATA to dist\op-jp\appdata, so the games read the
            # player's own settings (one screen, wide, their buttons), as a player's game started by the launcher
            # does; check_screens below fails a run that did not. --mute keeps the sound off.
            data = os.path.join(self.work, who, "gamedata")
            play = os.path.join(os.path.dirname(REAL), "op-jp", "appdata", "zakuro")
            os.makedirs(data, exist_ok=True)
            if os.path.isdir(os.path.join(play, "mods")) and not os.path.isdir(os.path.join(data, "mods")):
                shutil.copytree(os.path.join(play, "mods"), os.path.join(data, "mods"))
            env["OPFG_PLAY_ARGS"] = f'--mute --data "{data}"'
        env.update(env_extra or {})
        exe = os.path.join(self.a.launcher, "Ohera Online.exe")
        p = subprocess.Popen([exe, "--config", cfg, "--user", f"e2e{who.upper()}{self.stamp}", "--register",
                              "--game", "op", "--mode", "battle"] + args, env=env)
        self.procs.append(p)
        return p

    def log(self) -> str:
        try:
            with open(self.server_log, encoding="utf-8", errors="replace") as f:
                return f.read()
        except OSError:
            return ""

    def statuses(self, who: str) -> list[str]:
        out = []
        sessions = os.path.join(self.work, who, "sessions")
        for d in sorted(os.listdir(sessions)) if os.path.isdir(sessions) else []:
            log = os.path.join(sessions, d, "game.log")
            if os.path.exists(log):
                with open(log, encoding="utf-8", errors="replace") as f:
                    out += [line.rstrip() for line in f]
        return out

    def wait(self, test, seconds: float) -> bool:
        end = time.time() + seconds
        while time.time() < end:
            if test():
                return True
            time.sleep(0.5)
        return False

    def close(self):
        # (only the games of these have the online menu, and with it a ui.json)
        UNFIT.extend(f"{self.name}: {error}" for error in self.contract.end(ui=self.name in ("menus", "cross", "rig")))
        for p in self.procs:
            if p.poll() is None:
                p.terminate()  # the launcher's job object takes its stand-in games with it
        for p in self.procs:
            try:
                p.wait(10)
            except subprocess.TimeoutExpired:
                p.kill()
        self.server.terminate()
        try:
            self.server.wait(10)
        except subprocess.TimeoutExpired:
            self.server.kill()

    def lines(self, pattern: str) -> list[str]:
        return [line for line in self.log().splitlines() if re.search(pattern, line)]


def play_screens() -> tuple[str, str]:
    r"""the play build's layout and wide (dist\op-jp\appdata\zakuro\settings.toml): what every real game must run with"""
    path = os.path.join(os.path.dirname(REAL), "op-jp", "appdata", "zakuro", "settings.toml")
    with open(path, encoding="utf-8") as f:
        text = f.read()
    layout = re.search(r'^layout\s*=\s*"([^"]+)"', text, re.M)
    wide = re.search(r'^wide\s*=\s*(\w+)', text, re.M)
    return (layout.group(1) if layout else "follow"), (wide.group(1) if wide else "false")


def check_screens(run: Run) -> tuple[bool, str]:
    """--real: every game the launchers started ran with the play build's layout and wide. The game logs
    `settings: <file> layout=<x> wide=<y> scale=<n>` at its start (Zakuro patch 0031); a game from before it shows
    `follow` only by its own `opfg::scene` lines, which no other layout writes"""
    layout, wide = play_screens()
    want = f"layout={layout} wide={wide}"
    seen = []
    for who in sorted(os.listdir(run.work)):
        text = "\n".join(run.statuses(who)) if os.path.isdir(os.path.join(run.work, who, "sessions")) else ""
        if not text:
            continue
        said = re.findall(r"settings: .* layout=(\w+) wide=(\w+)", text)
        if said:
            got = f"layout={said[-1][0]} wide={said[-1][1]}"
        elif re.search(r"opfg::scene\] (the top screen alone|both screens side by side)", text):
            got = f"layout=follow wide={wide} (by its scene lines: an app without the settings line)"
            got = want if layout == "follow" else got
        else:
            got = "not the play build's (no settings line, no follow)"
        seen.append((who, got))
    ok = bool(seen) and all(got == want for _, got in seen)
    return ok, f"{want} wanted; " + ", ".join(f"{who}: {got}" for who, got in seen)


def report(run: Run, ok: bool, what: str, pattern: str) -> bool:
    if REAL:
        screens, text = check_screens(run)
        print(f"[{'PASS' if screens else 'FAIL'}] {run.name} screens: {text}")
        ok = ok and screens
    print(f"[{'PASS' if ok else 'FAIL'}] {run.name}: {what}")
    for line in run.lines(pattern)[-12:]:
        print("    server:", line[line.find(" ", 20) + 1:][:200])
    return ok


def casual(a) -> bool:
    r = Run(a, "casual")
    try:
        args = ["--queue", "casual", "--auto-accept", "2", "--rematches", "1", "--rematch-choice", "rematch"]
        r.launcher("a", args, snaps=a.snaps)
        time.sleep(2)
        r.launcher("b", args)
        ok = r.wait(lambda: len(r.lines(r"RESULT match=")) >= 2, 420 if REAL else 120)
        return report(r, ok, "Casual match found, played to a result, then a rematch (2 results)",
                      r"signed in|queue|match \S+ go|RESULT|series|rematch")
    finally:
        r.close()


def lobby(a) -> bool:
    r = Run(a, "lobby")
    try:
        code = os.path.join(r.work, "lobby-code.txt")
        common = ["--lobby-name", f"e2e{r.stamp}", "--lobby-matches", "1", "--lobby-code-file", code]
        r.launcher("a", ["--lobby", "host"] + common, snaps=a.snaps)
        time.sleep(3)
        r.launcher("b", ["--lobby", "join"] + common)
        if REAL:  # the real game does not watch yet (watch=1 is "error bad command"): the two players alone
            played = r.wait(lambda: len(r.lines(r"RESULT match=")) >= 1, 300)
            return report(r, played, "lobby match played (real game, no spectator)", r"lobby|RESULT|left|error")
        time.sleep(2)
        r.launcher("c", ["--lobby", "watch"] + common, snaps=False)
        played = r.wait(lambda: len(r.lines(r"RESULT match=")) >= 1, 120)
        watched = r.wait(lambda: any(s.startswith("status: result") or "result winner=" in s for s in r.statuses("c"))
                         or len(r.lines(r"feed: \d+ bytes, [1-9]")) >= 1, 30)
        return report(r, played and watched, "lobby match played, a spectator in the lobby got the match's feed",
                      r"lobby|watch|feed|RESULT|spectat")
    finally:
        r.close()


def watch(a) -> bool:
    r"""A and B play a lobby match; C joins to watch once it is under way. C's launcher writes the lines the server
    passes on to <session>\\watch-<match>.feed: it must be A's session log's f, m, w, h and e lines, byte for byte."""
    if REAL:
        print("[SKIP] watch: the real game does not watch from a feed yet")
        return True
    r = Run(a, "watch")
    try:
        code = os.path.join(r.work, "lobby-code.txt")
        common = ["--lobby-name", f"watch{r.stamp}", "--lobby-matches", "1", "--lobby-code-file", code]
        r.launcher("a", ["--lobby", "host"] + common, env_extra={"OPFG_FAKE_SECONDS": "12"})
        time.sleep(3)
        r.launcher("b", ["--lobby", "join"] + common, env_extra={"OPFG_FAKE_SECONDS": "12"})
        def launcher_log(who: str) -> str:
            try:
                with open(os.path.join(r.work, who, "opfg-launcher.log"), encoding="utf-8", errors="replace") as fh:
                    return fh.read()
            except OSError:
                return ""

        under_way = r.wait(lambda: "status in_match" in launcher_log("a"), 120)
        time.sleep(4)  # late: some seconds of the fight are written already
        r.launcher("c", ["--lobby", "watch"] + common, snaps=False)
        played = r.wait(lambda: len(r.lines(r"RESULT match=")) >= 1, 120)
        watched = r.wait(lambda: any("watch: the feed ended" in s for s in r.statuses("c")), 60)

        def files(who: str, pattern: str) -> list[str]:
            out = []
            for root, _, names in os.walk(os.path.join(r.work, who)):
                out += [os.path.join(root, n) for n in names if re.fullmatch(pattern, n)]
            return out

        same, text = False, "no feed file"
        logs, feeds = files("a", r"net-.*\.log") + files("b", r"net-.*\.log"), files("c", r"watch-.*\.feed")
        if feeds and logs:
            with open(feeds[0], "rb") as fh:
                got = fh.read()
            for path in logs:
                with open(path, "rb") as fh:
                    want = b"".join(line for line in fh.read().splitlines(keepends=True) if line[:2] in
                                    (b"f ", b"m ", b"w ", b"h ", b"e "))
                if got == want:
                    same = True
            text = f"{len(got)} bytes, {got.count(b'\nw ')} frames; the player's log has {len(want)} bytes"
        print(f"  watcher's feed: {text}")
        return report(r, under_way and played and watched and same,
                      "a watcher who joined late got every line of the players' session log, byte for byte",
                      r"lobby|watch|feed|RESULT|spectat")
    finally:
        r.close()


def koth(a) -> bool:
    r = Run(a, "koth")
    try:
        code = os.path.join(r.work, "lobby-code.txt")
        common = ["--lobby-name", f"koth{r.stamp}", "--lobby-matches", "2", "--lobby-code-file", code]
        r.launcher("a", ["--lobby", "host", "--koth", "--rate", "5"] + common, snaps=a.snaps)
        time.sleep(3)
        r.launcher("b", ["--lobby", "join", "--rate", "7"] + common)
        time.sleep(1)
        r.launcher("c", ["--lobby", "join", "--rate", "9"] + common)
        ok = r.wait(lambda: len(r.lines(r"RESULT match=")) >= 2 and len(r.lines(r"is king")) >= 1, 180)
        return report(r, ok, "King of the Hill: two matches, the winner stays on as king, the line moves",
                      r"King of the Hill|is king|RESULT|line|plays|watches")
    finally:
        r.close()


def desync(a) -> bool:
    r = Run(a, "desync")
    try:
        args = ["--queue", "casual", "--auto-accept", "2"]
        env = {"OPFG_FAKE_RESULT": "desync"}
        r.launcher("a", args, env)
        time.sleep(2)
        r.launcher("b", args, env)
        ok = r.wait(lambda: len(r.lines(r"DESYNC_REPORT \S+ op")) >= 1, 120)
        return report(r, ok, "simulated desync: reported to the server with the game's log lines",
                      r"DESYNC|desync|RESULT")
    finally:
        r.close()


def crash(a) -> bool:
    r = Run(a, "crash")
    try:
        args = ["--queue", "casual", "--auto-accept", "2"]
        r.launcher("a", args, {"OPFG_FAKE_CRASH": "2"})
        time.sleep(2)
        r.launcher("b", args)
        ok = r.wait(lambda: len(r.lines(r"CRASH \S+ op")) >= 1, 120)
        return report(r, ok, "simulated crash in a match: a crash report reached the server",
                      r"CRASH|ABANDON|left|disconnect")
    finally:
        r.close()


def build(a) -> bool:
    r = Run(a, "build")
    try:
        args = ["--queue", "casual", "--auto-accept", "2"]
        r.launcher("a", args, {"OPFG_BUILD_ID": "aaaa000011112222"})
        time.sleep(2)
        r.launcher("b", args, {"OPFG_BUILD_ID": "bbbb000011112222"})
        r.wait(lambda: False, 15)
        apart = not r.lines(r"match \S+ go|RESULT")
        return report(r, apart, "different build ids searched for 15 s and were never paired", r"queue|go|RESULT")
    finally:
        r.close()


def menus(a) -> bool:
    """The game's own online menu (LAUNCHER.md 4.5): two launchers start their player's game (--play op, OPFG_MENUS=1)
    and do nothing themselves; each stand-in game is the player, writing asks from a script (OPFG_FAKE_ASKS) and
    answering the after-match menu (OPFG_FAKE_CHOICE). Casual: search, accept, a result, REMATCH from both (the next
    start says again=1: both keep their teams), a result, CHARACTER SELECT from A (no again=1: both pick), a result,
    LEAVE; then A creates a lobby, B lists and joins it, both Ready, a match to its result, both leave the lobby."""
    r = Run(a, "menus")
    try:
        code = os.path.join(r.work, "lobby-code.txt")
        common = {"OPFG_FAKE_CODE_FILE": code}
        r.launcher("a", ["--play", "op"], dict(common, OPFG_FAKE_CHOICE="rematch,select,leave", OPFG_FAKE_ASKS=(
            "signed_in:queue kind=casual mode=battle;queue=found+1:accept;"
            "series=over+2:lobby_create private=Off watchers=Off;"
            "members=2:lobby_act what=ready;results=4+3:lobby_act what=leave")), snaps=a.snaps, pages=False)
        time.sleep(2)
        r.launcher("b", ["--play", "op"], dict(common, OPFG_FAKE_CHOICE="rematch", OPFG_FAKE_ASKS=(
            "signed_in:queue kind=casual mode=battle;queue=found+1:accept;"
            "series=over+4:lobbies;code:lobby_join code={code};action=ready+1:lobby_act what=ready;"
            "results=4+3:lobby_act what=leave")), pages=False)
        casual_ok = r.wait(lambda: len(r.lines(r"RESULT match=")) >= 3 and bool(r.lines(r"series \S+ over: left")), 180)
        # who keeps the team (4.5): the series' second match after REMATCH from both, not the third (A's SELECT)
        def starts(w: str) -> list[bool]:  # again=1 on each start the launcher sent its game (its own log)
            try:
                with open(os.path.join(r.work, w, "opfg-launcher.log"), encoding="utf-8", errors="replace") as f:
                    return [" again=1" in line for line in f if ": cmd start " in line]
            except OSError:
                return []
        starts = {w: starts(w) for w in "ab"}
        print(f"    again=1 on the starts, a {starts['a']}, b {starts['b']}")
        casual_ok = casual_ok and all(v[:3] == [False, True, False] for v in starts.values())
        lobby_ok = casual_ok and r.wait(lambda: len(r.lines(r"RESULT match=")) >= 4, 120)
        left = lobby_ok and r.wait(lambda: all(any("menu: ask" in s and "lobby_act what=leave" in s for s in r.statuses(w))
                                               for w in "ab"), 30)
        selects = sum(1 for w in "ab" for s in r.statuses(w) if "ask n=" in s)
        print(f"    asks written by the two stand-in games: {selects}")
        return report(r, casual_ok and lobby_ok and left,
                      "in-game menus only: Casual result, rematch (teams kept), character select, leave; lobby create, join, "
                      "ready, a result, leave",
                      r"signed in|queue|match \S+ go|RESULT|series|lobby|left")
    finally:
        r.close()


def cross(a) -> bool:
    """A cross battle chosen from the game's own menu (LAUNCHER.md 4.9). A and B have games that say cross=1: both
    search Casual with roster=cross and meet; their games get `hold roster=cross` and `start ... roster=cross`. C's
    game cannot: its roster=cross search is refused by its launcher, its One Piece search never meets A or B, and A's
    cross lobby refuses it (why=roster) while B joins and plays it with roster=cross."""
    r = Run(a, "cross")
    try:
        code = os.path.join(r.work, "lobby-code.txt")
        common = {"OPFG_FAKE_CODE_FILE": code, "OPFG_FAKE_CHOICE": "leave"}
        r.launcher("a", ["--play", "op"], dict(common, OPFG_FAKE_CROSS="1", OPFG_FAKE_ASKS=(
            "signed_in:queue kind=casual mode=battle roster=cross;queue=found+1:accept;"
            "series=over+2:lobby_create private=Off roster=cross;"
            "members=2:lobby_act what=ready;results=2+3:lobby_act what=leave")), pages=False)
        time.sleep(2)
        r.launcher("b", ["--play", "op"], dict(common, OPFG_FAKE_CROSS="1", OPFG_FAKE_ASKS=(
            "signed_in:queue kind=casual mode=battle roster=cross;queue=found+1:accept;"
            "series=over+4:lobbies;code:lobby_join code={code};action=ready+1:lobby_act what=ready;"
            "results=2+3:lobby_act what=leave")), pages=False)
        r.launcher("c", ["--play", "op"], dict(common, OPFG_FAKE_ASKS=(
            "signed_in:queue kind=casual mode=battle roster=cross;signed_in+2:queue kind=casual mode=battle;"
            "code+3:lobby_join code={code}")), pages=False)

        def launcher_log(who: str) -> str:
            try:
                with open(os.path.join(r.work, who, "opfg-launcher.log"), encoding="utf-8", errors="replace") as fh:
                    return fh.read()
            except OSError:
                return ""

        def cmds(who: str, verb: str) -> list[str]:
            return [line.split(": cmd ", 1)[1] for line in launcher_log(who).splitlines() if f": cmd {verb}" in line]

        played = r.wait(lambda: len(r.lines(r"RESULT match=")) >= 2, 180)
        refused = r.wait(lambda: "cross battle lobby" in launcher_log("c"), 30)
        r.wait(lambda: all("lobby_act what=leave" in launcher_log(w) for w in "ab"), 30)
        holds = {w: cmds(w, "hold") for w in "abc"}
        starts = {w: cmds(w, "start") for w in "abc"}
        for w in "abc":
            print(f"    {w}: holds {holds[w]}, starts {[(s.split(' roster=')[1].split()[0] if ' roster=' in s else '-') for s in starts[w]]}")
        cross_ok = all(any("roster=cross" in h for h in holds[w]) for w in "ab") and (
            all(len(starts[w]) >= 2 and "roster=cross" in starts[w][0] and "roster=cross" in starts[w][1] for w in "ab"))
        no = "queue not done: Needs Dragon Ball's files" in launcher_log("c")
        c_ok = not starts["c"] and not any("roster=" in h for h in holds["c"]) and no
        print(f"    c: its cross search refused {no}, "
              f"never matched {not starts['c']}, the cross lobby refused it {refused}")
        return report(r, played and cross_ok and c_ok and refused,
                      "a cross battle searched from the game's menu, a cross lobby; a game without them kept out",
                      r"signed in|queue|match \S+ go|RESULT|lobby|roster")
    finally:
        r.close()


def pages(a) -> bool:
    r"""Pictures of the launcher's pages, signed in to the local server: <work>\pages\<page>\page-<page>.png."""
    r = Run(a, "pages")
    names = ["home", "online", "casual", "ranked", "lobby", "build", "settings", "leaderboard"]
    try:
        for i, page in enumerate(names):
            out = os.path.join(a.work, "pages", page)
            env = {"OPFG_SNAP_SIZE": "1120x720"}
            p = r.launcher("a", ["--page", page, "--snap-dir", out], env)
            r.wait(lambda: os.path.isdir(out) and any(f.startswith("page-") for f in os.listdir(out)), 20)
            time.sleep(1)
            p.terminate()
            p.wait(10)
        made = [n for n in names if os.path.isdir(os.path.join(a.work, "pages", n))
                and any(f.endswith(".png") for f in os.listdir(os.path.join(a.work, "pages", n)))]
        print(f"[{'PASS' if len(made) == len(names) else 'FAIL'}] pages: pictures of {', '.join(made)}")
        return len(made) == len(names)
    finally:
        r.close()


SCENARIOS = {"casual": casual, "lobby": lobby, "koth": koth, "desync": desync, "crash": crash, "build": build,
             "menus": menus, "watch": watch, "cross": cross, "pages": pages}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--launcher", required=True, help="the folder of Ohera Online.exe (made by launcher\\build.cmd)")
    ap.add_argument("--work", default=os.path.join(REPO, "work", "opfg-launcher", "e2e"))
    ap.add_argument("--only", default=",".join(SCENARIOS))
    ap.add_argument("--visible", action="store_true", help="show the launchers' windows")
    ap.add_argument("--snaps", action="store_true", help="pictures of A's launcher in <work>\\snaps-<scenario>")
    ap.add_argument("--real", metavar="CMD", help="the real game: the play build's command file (dist\\Play One Piece.cmd) "
                    "in place of the stand-in; casual and lobby only, each game on its own data folder in the work folder")
    a = ap.parse_args()
    global REAL
    REAL = os.path.abspath(a.real) if a.real else None
    a.work = os.path.abspath(a.work)
    a.launcher = os.path.abspath(a.launcher)
    if not a.visible:  # Qt's offscreen platform beside the launcher (windeployqt leaves it out)
        plugin = os.path.join(a.launcher, "platforms", "qoffscreen.dll")
        if not os.path.exists(plugin):
            for qt in (os.environ.get("QT_DIR", ""), os.path.join(REPO, "..", "mk3d-rollback", "external", "qt", "6.12.0", "msvc2022_64"),
                       os.path.join(REPO, "..", "..", "mk3d-rollback", "external", "qt", "6.12.0", "msvc2022_64")):
                src = os.path.join(qt, "plugins", "platforms", "qoffscreen.dll")
                if qt and os.path.exists(src):
                    shutil.copyfile(src, plugin)
                    break
    results = {}
    for name in [n.strip() for n in a.only.split(",") if n.strip()]:
        results[name] = SCENARIOS[name](a)
    results["contract"] = not UNFIT
    print("summary:", ", ".join(f"{k} {'passed' if v else 'FAILED'}" for k, v in results.items()))
    return 0 if all(results.values()) else 1


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""Development stand-in for a game executable: speaks the launcher <-> game file protocol
(docs/LAUNCHER.md, "The game link") without any game, so the launcher can be tested end to end.

Point a game's "Executable" in the launcher's Settings at this file (the launcher runs .py files
with Python). It reads OPFG_STATUS and OPFG_CMD from the environment, like the real game.

    booting -> ready
    start (online)        binds local_port, exchanges heartbeats with remote, writes in_match;
                          after OPFG_FAKE_SECONDS (default 6) writes a result derived from the seed (one
                          round, as OPFG's versus: `rounds` is ignored; OPFG_FAKE_RESULT=draw gives winner=0),
                          so both sides of a match always agree; disconnected if the peer goes quiet,
                          "error no connection" if it never answers. Picks, stage and `save=` are the game's
                          own (decision 18): the stand-in takes none
    start mode=practice   in_match match=practice until park
    park                  back to ready
    hold                  back to "ready at=select" (the games' wait on the character select screen), and after
                          OPFG_FAKE_PICK seconds (default 1) "ready at=select picked=1", as a player who picked; a start of
                          an online battle is taken there, any other gets "error not at the hold point" and
                          then "ready"
    ask id=<match> select=0|1 test=<choice>   a second later the status carries "choice=<choice>" (none: never;
                          select without select=1: rematch; with choose=0 only leave), as the games' after-match menu answers in tests; the
                          same id again (what the other player took) changes nothing; no id: the menu goes away
    rematch [seed=N]      another match with the same peer
    quit                  exit

OPFG_FAKE_FIGHTERS=3.0,4.1 names the two fighters in every result (p1_char, p2_char), which a series' instant
rematch starts with.
OPFG_FAKE_CRASH=<seconds> crashes that many seconds into an online match: a "crash: ..." line in game.log, then exit
code 0xC0000005 (an access violation), as the real game would.
OPFG_FAKE_CROSS=1 adds cross=1 to every ready line (a game that can play a cross battle, LAUNCHER.md 4.9).
Other knobs: OPFG_FAKE_BOOT (seconds before "ready", default 1.5), OPFG_FAKE_RESULT=desync to
report "desync frame=600" instead of a result (its game.log, beside status.txt, then has a match's
lines as a real game writes them, for the launcher's desync report), OPFG_FAKE_DROP_STARTS=N to
take the first N starts and do nothing with them (a start lost on its way: the launcher sends it
again). A start for the match it already took is ignored, as the games do.

Menus mode (OPFG_MENUS=1, the player's own game of docs/LAUNCHER.md 4.5, started by the launcher's --play): it says
"booting", "away" (the game's main menu), then "ready" (its online menu open); `park` brings "ready" back, a start
that comes while "away" is answered with "away" and not taken. It reads ui.json from its session folder and writes
asks (ask.txt) from a script:

    OPFG_FAKE_ASKS="signed_in:queue kind=casual mode=battle;queue=found+2:accept"

Steps are separated by ';' (or '|', for tools/online-e2e.ps1 -EnvA/-EnvB, which split on ';') and run in order, each once: "<condition>[+<seconds>]:<ask>", the ask written once the
condition holds (and that many seconds more). Conditions:
    always            at once
    signed_in         ui.json's account is signed in
    ready / away      the game's own status (ready: its online menu)
    select            on the select for online: after a `queue` ask or a lobby's `lobby_act what=ready` the game
                      goes there by itself ("ready at=select", then "picked=1"), as LAUNCHER.md 4.5 asks of the
                      game; `cancel`, `unready` and leaving the lobby bring "ready" (the online menu) back
    queue=<state>     ui.json's queue.state (searching, found, accepted, connecting, starting, idle)
    series=<state>    ui.json's series.state (playing, choosing, waiting, over)
    lobby / nolobby   the player is in a lobby / is not
    members=<n>       the lobby has at least n members
    action=<key>      the lobby offers that action, enabled
    listed            the open lobbies' list is not empty
    results=<n>       this game has reported n results
    code              OPFG_FAKE_CODE_FILE holds a lobby's code
The ask is a line as the game writes it ("lobby_act what=ready"), values percent-encoded by this script.
{first} in it is the first listed lobby's code, {code} what OPFG_FAKE_CODE_FILE holds: a game that hosts a lobby
writes its code there (the other player joins by the code). "!away", "!ready" and "!quit" instead of an ask change
the game's own status (the player leaving the online menu, coming back) or close it.
OPFG_FAKE_CHOICE=leave,rematch: the after-match menu's answers when the launcher's `ask` has no test= (the last one
repeats; default none). Every ask and every change of ui.json's queue, series, lobby and message goes to game.log as
"menu: ..." lines.
"""

from __future__ import annotations

import json
import os
import socket
import sys
import time
import urllib.parse


def simulated_result(seed: int, rounds: int = 3) -> tuple[int, int, int]:
    """(winner, p1_rounds, p2_rounds) from the seed, the same rule as server/client.py."""
    need = rounds // 2 + 1
    winner = 1 if seed % 2 == 0 else 2
    loser_rounds = (seed >> 1) % need
    return (winner, need, loser_rounds) if winner == 1 else (winner, loser_rounds, need)


def log(text: str) -> None:
    print(f"[fake_game {os.environ.get('OPFG_INSTANCE', '1')}] {text}", flush=True)


def write_atomic(path: str, text: str) -> None:
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="ascii", newline="\n") as fh:
        fh.write(text + "\n")
    for _ in range(200):
        try:
            os.replace(tmp, path)
            return
        except PermissionError:
            time.sleep(0.005)
    log(f"could not replace {path}")


def take_command(path: str) -> str | None:
    taken = path + ".taken"
    try:
        os.replace(path, taken)
    except FileNotFoundError:
        return None
    except PermissionError:
        return None
    with open(taken, encoding="ascii", errors="replace") as fh:
        return fh.readline().strip()


def parse(line: str) -> tuple[str, dict[str, str]]:
    verb, *rest = line.split()
    keys = {}
    for token in rest:
        if "=" in token:
            k, _, v = token.partition("=")
            keys[k] = v
    return verb, keys


class FakeGame:
    def __init__(self, status_path: str, cmd_path: str) -> None:
        self.status_path = status_path
        self.cmd_path = cmd_path
        self.match_seconds = float(os.environ.get("OPFG_FAKE_SECONDS", "6"))
        self.drop_starts = int(os.environ.get("OPFG_FAKE_DROP_STARTS", "0"))
        self.crash_after = float(os.environ.get("OPFG_FAKE_CRASH", "0"))
        self.sock: socket.socket | None = None
        self.state = "booting"
        self.start: dict[str, str] = {}
        self.match = ""
        self.started_at = 0.0
        self.connected_at = 0.0
        self.last_peer = 0.0
        self.last_send = 0.0
        self.sent = 0
        self.at_select = False   # ready on the select screen (hold)
        self.picked = False      # the player has picked there (decision 18)
        self.pick_at = 0.0
        self.ask_id = ""         # the after-match menu's match
        self.choice = ""         # the ask's answer, and when it goes into the status
        self.choice_at = 0.0
        self.to_menu_at = 0.0    # a start refused on the select screen: "ready" (the main menu's) then
        # menus mode (3.6): the player's own game, its online menu driven by OPFG_FAKE_ASKS
        self.menus = os.environ.get("OPFG_MENUS") == "1"
        self.session = os.path.dirname(os.path.abspath(status_path))
        self.away = False
        steps = os.environ.get("OPFG_FAKE_ASKS", "").replace("|", ";")  # '|' too: online-e2e.ps1 -EnvA splits on ';'
        self.steps = [s.strip() for s in steps.split(";") if s.strip()]
        if os.environ.get("OPFG_ONLINE_OPEN") == "1":
            self.steps = []  # started again for a side mode's match: the script was the first game's, and is done
        self.step_due = 0.0      # the current step's condition held: its ask goes out then
        self.asks_sent = 0
        self.ui: dict = {}
        self.ui_read = 0.0
        self.ui_seen = ""
        self.results = 0
        self.choices = [c for c in os.environ.get("OPFG_FAKE_CHOICE", "").split(",") if c]
        self.choices_used = 0
        self.code_file = os.environ.get("OPFG_FAKE_CODE_FILE", "")
        self.at_practice = False  # practising while a search runs ("ready at=practice"), as the games do by themselves

    def ready_line(self) -> str:
        return ("ready at=select picked=1" if self.picked else "ready at=select") if self.at_select else "ready at=practice" if self.at_practice else "ready"

    def status(self, line: str) -> None:
        # OPFG_FAKE_CROSS=1: a game with Dragon Ball's fighters and the cross select (LAUNCHER.md 4.9) says so in
        # every ready line, also the first: an ask may come right after it
        if line.startswith("ready") and os.environ.get("OPFG_FAKE_CROSS") == "1":
            line += " cross=1"
        log(f"status: {line}")
        write_atomic(self.status_path, line)

    def game_log(self, *lines: str) -> None:
        """Lines as a real game's game.log has them (beside status.txt), what the launcher's reports read."""
        path = os.path.join(os.path.dirname(os.path.abspath(self.status_path)), "game.log")
        t = time.monotonic()
        with open(path, "a", encoding="ascii") as f:
            for line in lines:
                f.write(f"[{t:9.3f}] {line}\n")

    def close_socket(self) -> None:
        if self.sock is not None:
            self.sock.close()
            self.sock = None

    def write_net(self, text: str) -> None:
        if text:
            with open(self.net_log, "a", encoding="ascii", newline="") as fh:
                fh.write(text)

    def begin(self, keys: dict[str, str]) -> None:
        self.close_socket()
        self.start = keys
        self.match = keys.get("match", "match")
        self.started_at = time.monotonic()
        self.connected_at = 0.0
        self.last_peer = 0.0
        if keys.get("mode") == "practice":
            self.state = "practice"
            self.status("in_match match=practice")
            return
        self.net_log, self.net_frames = "", 0
        if keys.get("watch") == "1" and ":" in keys.get("feed", "") and not keys["feed"].split(":")[-1].isdigit():
            # OPFG's watcher (LAUNCHER.md 4.5 Watching): the feed is a file the launcher appends to; follow it
            self.watch_file, self.watch_seen = keys["feed"], ""
            self.state = "watching"
            self.status(f"starting match={self.match}")
            log(f"watching match {self.match} from {self.watch_file}")
            return
        port = int(keys.get("local_port", "7001"))
        host, _, rport = keys.get("remote", "127.0.0.1:7002").partition(":")
        self.remote = (host, int(rport))
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        # a loopback peer needs no public socket (and then Windows asks nothing about the firewall)
        self.sock.bind(("127.0.0.1" if host.startswith("127.") else "0.0.0.0", port))
        self.sock.setblocking(False)
        self.state = "connecting"
        if self.menus:  # the player's own game says it took the start at once (from practice too)
            if self.at_practice:
                log("the match's start taken in practice: practice left")
            self.at_practice = False
            self.status(f"starting match={self.match}")
        log(f"side {keys.get('side')} on udp {port} -> {self.remote}, seed {keys.get('seed')}")

    def handle(self, line: str) -> bool:
        log(f"cmd: {line}")
        verb, keys = parse(line)
        if verb == "quit":
            self.close_socket()
            return False
        if verb == "park":
            self.close_socket()
            self.state = "ready"
            self.at_select = False
            self.at_practice = False
            self.choice_at = 0.0
            self.status("ready")
        elif verb == "hold":
            # (a lobby match's too since round 10: its after-match menu comes over the select, LAUNCHER.md 4.5)
            self.close_socket()
            self.state = "ready"
            self.at_select = True
            self.picked = False
            self.pick_at = time.monotonic() + float(os.environ.get("OPFG_FAKE_PICK", "1"))
            self.status(self.ready_line())
        elif verb == "start" and self.menus and self.away:
            # the player is elsewhere in the game: nothing starts here, and the game says where it is
            log("a start while away from the online menu: not taken")
            self.status("away")
        elif verb == "ask":
            if keys.get("id") and keys.get("id") == self.ask_id:
                return True
            self.ask_id = keys.get("id", "")
            self.choice_at = 0.0
            test = keys.get("test", "")
            if not test and self.ask_id and self.choices:
                test = self.choices[min(self.choices_used, len(self.choices) - 1)]
                self.choices_used += 1
            if keys.get("choose") == "0" and test != "leave":
                test = ""  # no say (a ranked set's winner): only MAIN MENU is theirs
            if self.ask_id and test and test != "none":
                self.choice = "rematch" if test == "select" and keys.get("select") != "1" else test
                self.choice_at = time.monotonic() + 1.0
        elif verb == "start" and self.state == "ready" and self.at_select and (
                keys.get("mode", "battle") != "battle" or keys.get("watch") == "1" or not keys.get("remote")):
            log("a start that cannot begin on the select screen: to the main menu first")
            self.status("error not at the hold point")
            self.at_select = False
            self.state = "to_menu"
            self.to_menu_at = time.monotonic() + 0.5
        elif verb == "start":
            if self.state != "ready" and self.start and keys.get("match") == self.match:
                log(f"start of match {self.match} again: already taken")  # as the games' link.cpp
            elif self.drop_starts > 0:
                # a start lost on its way (its file held by another program): the game stays at its hold point
                self.drop_starts -= 1
                log("start dropped (OPFG_FAKE_DROP_STARTS)")
            else:
                if self.at_select:
                    log(f"start from the select screen ({'picked' if self.picked else 'nothing picked: the default team'})")
                self.picked = False
                self.at_select = False
                self.choice_at = 0.0
                self.begin(keys)
        elif verb == "rematch" and self.start:
            again = dict(self.start)
            again.update(keys)
            self.begin(again)
        else:
            self.status(f"error bad command {verb}")
        return True

    def pump_network(self, now: float) -> None:
        if self.sock is None:
            return
        if now - self.last_send >= 0.1:
            self.sent += 1
            hb = {"type": "hb", "match": self.match, "side": int(self.start.get("side", "1")), "n": self.sent}
            try:
                self.sock.sendto(json.dumps(hb).encode(), self.remote)
            except OSError:
                pass
            self.last_send = now
        while True:
            try:
                data, _ = self.sock.recvfrom(2048)
            except (BlockingIOError, ConnectionResetError, OSError):
                break
            try:
                msg = json.loads(data)
            except ValueError:
                continue
            if msg.get("type") == "hb" and msg.get("match") == self.match:
                self.last_peer = now

    def step(self, now: float) -> None:
        if self.state == "ready" and self.at_select and not self.picked and self.pick_at and now >= self.pick_at:
            self.picked = True
            self.status(self.ready_line())
        if self.state == "connecting":
            self.pump_network(now)
            if self.last_peer:
                self.state = "playing"
                self.connected_at = now
                self.status(f"in_match match={self.match}")
                # the session log a watcher's feed is made of (rollback round 9): the record, the match, then words
                template = os.environ.get("OP_NET_LOG", "")
                if template:
                    self.net_log = template.replace("{match}", self.match)
                    self.write_net(f"# stand-in session {self.match}\n"
                                   f"f 1 build=stand-in start=0 stage=1 rounds=1 time=99 p1=500 p2=503 x1=- x2=- "
                                   f"mods=0 3d=0\nm 1 {self.start.get('seed', '0')} 0 0 0\n")
            elif now - self.started_at > 10:
                self.close_socket()
                self.state = "over"
                self.status("error no connection")
        elif self.state == "watching":
            try:
                with open(self.watch_file, encoding="ascii", errors="replace") as fh:
                    seen = fh.read()
            except OSError:
                seen = ""
            if seen != self.watch_seen:
                if "\nm " in seen and "\nm " not in self.watch_seen:
                    self.status(f"in_match match={self.match}")
                self.watch_seen = seen
                self.watch_last = now
                if "\ne " in seen or seen.startswith("e "):
                    self.state = "over"
                    frames = seen.count("\nw ")
                    log(f"watched match {self.match} to its end: {frames} frames, {len(seen)} bytes")
                    self.game_log(f"watch: the feed ended, {frames} frames, {len(seen)} bytes")
                    self.status(f"result winner=0 p1_rounds=0 p2_rounds=0 match={self.match}")
                    self.results += 1
            elif now - getattr(self, "watch_last", now) > 15 and now - self.started_at > 60:
                self.state = "over"
                self.status("error the watched feed stopped")
        elif self.state == "playing":
            self.pump_network(now)
            if self.net_log:
                frames = int((now - self.connected_at) * 60)
                text = "".join(f"w {i} {i & 0xff:x} {(i * 7) & 0xff:x}\n" + (f"h {i} {i * 2654435761 & 0xffffffff:08x}\n"
                                                                             if i % 30 == 0 else "")
                               for i in range(self.net_frames, frames))
                self.net_frames = max(self.net_frames, frames)
                self.write_net(text)
            if now - self.last_peer > 3:
                self.close_socket()
                self.state = "over"
                self.status(f"disconnected match={self.match}")
            elif self.crash_after and now - self.connected_at >= self.crash_after:
                # a simulated crash (OPFG_FAKE_CRASH): the crash line the real game writes, then an access violation's code
                self.game_log("crash: C0000005 at fake_game.py+0x1234 on the game thread (simulated)")
                log("crashing (OPFG_FAKE_CRASH)")
                import ctypes  # os._exit cannot give a code above 255 on Windows
                ctypes.windll.kernel32.ExitProcess.argtypes = [ctypes.c_uint]
                ctypes.windll.kernel32.ExitProcess(0xC0000005)
            elif now - self.connected_at >= self.match_seconds:
                self.state = "over"
                if os.environ.get("OPFG_FAKE_RESULT") == "desync":
                    side = self.start.get("side", "1")
                    self.game_log(f"link: start battle ( vs ), match {self.match}, online, death traps",
                                  f"netplay: UDP {self.start.get('local_port', '0')}, side {side}, rollback",
                                  "netplay: arena 4, costumes 1 and 0",
                                  "netplay: match 1 in sync with rollback, 2 frames of delay",
                                  "error: netplay: DESYNC at frame 600 (ours 1234ABCD/00000001, theirs "
                                  "5678EF00/00000001)")
                    self.status(f"desync frame=600 match={self.match}")
                else:
                    seed = int(self.start.get("seed", "0"))
                    winner, r1, r2 = simulated_result(seed, 1)  # one round (decision 21)
                    if os.environ.get("OPFG_FAKE_RESULT") == "draw":
                        winner, r1, r2 = 0, 0, 0
                    fighters = os.environ.get("OPFG_FAKE_FIGHTERS", "").split(",")
                    named = f" p1_char={fighters[0]} p2_char={fighters[1]}" if len(fighters) == 2 else ""
                    self.status(f"result winner={winner} p1_rounds={r1} p2_rounds={r2}{named} match={self.match}")
                self.results += 1
                if self.net_log:
                    self.write_net("e left\n")
                    self.net_log = ""
        elif self.state == "over":
            self.pump_network(now)  # keep answering the peer until park
        elif self.state == "to_menu" and now >= self.to_menu_at:
            self.state = "ready"
            self.status("ready")
        elif self.state == "ready" and self.choice_at and now >= self.choice_at:
            self.choice_at = 0.0
            self.status(f"{self.ready_line()} choice={self.choice}")

    # --- menus mode (docs/PROTOCOL.md 3.6) ---

    def read_ui(self, now: float) -> None:
        if now - self.ui_read < 0.2:
            return
        self.ui_read = now
        try:
            with open(os.path.join(self.session, "ui.json"), encoding="utf-8") as fh:
                self.ui = json.load(fh)
        except (OSError, ValueError):
            return
        lobby = self.ui.get("lobby") or {}
        seen = (f"queue={self.ui['queue']['state']} series={self.ui['series']['state']} "
                f"lobby={lobby.get('code', '-')}/{lobby.get('state', '-')} "
                f"members={','.join(m['name'] + ':' + m['text'] for m in lobby.get('members', []))} "
                f"actions={','.join(a['key'] for a in lobby.get('actions', []))} "
                f"message={self.ui['message']['id']}:{self.ui['message']['text']}")
        if seen != self.ui_seen:
            self.ui_seen = seen
            self.game_log(f"menu: ui {seen}")
        account = self.ui.get("account", {})
        if self.code_file and lobby.get("code") and lobby.get("host") == account.get("name"):
            try:
                with open(self.code_file, encoding="ascii") as fh:
                    known = fh.read().strip()
            except OSError:
                known = ""
            if known != lobby["code"]:
                write_atomic(self.code_file, lobby["code"])

    def condition(self, cond: str) -> bool:
        ui = self.ui
        if not ui:
            return cond == "always"
        name, _, arg = cond.partition("=")
        lobby = ui.get("lobby") or {}
        if name == "always":
            return True
        if name == "signed_in":
            return ui["account"]["state"] == "signed_in"
        if name == "ready":
            return self.state == "ready" and not self.away and not self.at_select and not self.at_practice
        if name == "select":
            return self.state == "ready" and self.at_select
        if name == "away":
            return self.away
        if name == "queue":
            return ui["queue"]["state"] == arg
        if name == "series":
            return ui["series"]["state"] == arg
        if name == "lobby":
            return bool(lobby)
        if name == "nolobby":
            return not lobby
        if name == "members":
            return len(lobby.get("members", [])) >= int(arg)
        if name == "action":
            return any(a["key"] == arg and a.get("enabled", True) for a in lobby.get("actions", []))
        if name == "listed":
            return bool(ui["lobbies"]["list"])
        if name == "results":
            return self.results >= int(arg)
        if name == "code":
            try:
                with open(self.code_file, encoding="ascii") as fh:
                    return len(fh.read().strip()) == 5
            except OSError:
                return False
        log(f"unknown condition {cond}")
        return False

    def ask(self, line: str) -> None:
        if line == "!away":
            self.away = True
            self.at_practice = False
            self.status("away")
            return
        if line == "!ready":
            self.away = False
            self.status(self.ready_line())
            return
        if line == "!quit":
            raise SystemExit(0)
        listed = self.ui.get("lobbies", {}).get("list", [])
        code = ""
        if self.code_file:
            try:
                with open(self.code_file, encoding="ascii") as fh:
                    code = fh.read().strip()
            except OSError:
                pass
        line = line.replace("{first}", listed[0]["code"] if listed else "").replace("{code}", code)
        verb, *rest = line.split()
        tokens = [verb]
        for token in rest:
            k, _, v = token.partition("=")
            tokens.append(f"{k}={urllib.parse.quote(v, safe='_.-')}")
        self.asks_sent += 1
        text = f"ask n={self.asks_sent} " + " ".join(tokens)
        write_atomic(os.path.join(self.session, "ask.txt"), text)
        self.game_log(f"menu: {text}")
        log(text)
        # LAUNCHER.md 4.5: a search or a lobby's Ready sends the game to its own select for online (the player picks
        # while it runs, decision 18); cancelled, not ready or out of the lobby, back to the online menu
        what = dict(t.partition("=")[::2] for t in rest).get("what", "")
        if (verb == "queue" or (verb == "lobby_act" and what == "ready")) and self.state == "ready" and not self.at_select:
            self.to_select()
        elif (verb == "cancel" or (verb == "lobby_act" and what in ("unready", "leave"))) and self.state == "ready"                 and self.at_select:
            self.at_select = False
            self.status(self.ready_line())

    def to_select(self) -> None:
        self.at_select = True
        self.picked = False
        self.pick_at = time.monotonic() + float(os.environ.get("OPFG_FAKE_PICK", "1"))
        self.status(self.ready_line())

    def menu_step(self, now: float) -> None:
        self.read_ui(now)
        if not self.steps or os.path.exists(os.path.join(self.session, "ask.txt")):
            return  # the launcher has not taken the last ask yet
        cond, _, line = self.steps[0].partition(":")
        cond, _, delay = cond.partition("+")
        if not self.step_due:
            if not self.condition(cond):
                return
            self.step_due = now + float(delay or 0)
        if now < self.step_due:
            return
        self.step_due = 0.0
        self.steps.pop(0)
        self.ask(line.strip())

    def run(self) -> int:
        self.game_log("Fake game (launcher/tools/fake_game.py)", f"CPU: {os.environ.get('PROCESSOR_IDENTIFIER', '?')}",
                      "Game: default.xbe in fake, sha1 0000000000000000000000000000000000000000")
        self.status("booting")
        time.sleep(float(os.environ.get("OPFG_FAKE_BOOT", "1.5")))
        if self.menus:
            # at the game's main menu first; the online menu opens a moment later (by itself with OPFG_ONLINE_OPEN,
            # as the player would open it otherwise)
            self.away = True
            self.status("away")
            time.sleep(0.5)
            self.away = False
        self.state = "ready"
        self.status("ready")
        while True:
            line = take_command(self.cmd_path)
            if line and not self.handle(line):
                log("bye")
                return 0
            now = time.monotonic()
            self.step(now)
            if self.menus:
                self.menu_step(now)
            time.sleep(0.02)


def main() -> int:
    status_path, cmd_path = os.environ.get("OPFG_STATUS"), os.environ.get("OPFG_CMD")
    if not status_path or not cmd_path:
        if os.environ.get("OPFG_GAME"):  # started plainly by the launcher: single player or practice, until closed
            practice = os.environ.get("OPFG_TRAINING") == "1"
            log(f"plain game ({'practice' if practice else 'single player'}): runs until closed")
            while True:
                time.sleep(1)
        print("run me from the OPFG launcher (OPFG_STATUS and OPFG_CMD are not set)", file=sys.stderr)
        return 2
    return FakeGame(status_path, cmd_path).run()


if __name__ == "__main__":
    sys.exit(main())

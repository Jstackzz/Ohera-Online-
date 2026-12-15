"""Presses that wait for what they change, for the tests of the online menu (try_online.py, online_test.py, link_test.py).

The game's log says what its window shows: `our list: ...` for every change of a select's list (the tab, the row under
the cursor, whether it is picked, the question, the stage under the cursor), `the game shows ...` for every screen. A
Picker looks at that, presses the one button that comes next, and presses the next one once the list changed (or the
same one again when nothing changed for a while: a press can get lost while the game is busy). No frame is counted.

`Player.pick`, `.answer` and `.leave_training` of online_test.py run these beside the test (`run`), so a test only says
what is to be picked and waits for what it is after.
"""
import re
import threading
import time

# the fighters by their place in each game's list, for a test that says how far down
ONE_PIECE = "lufy zoro sanj robi fran nami chop usop brok sabo bart akai dofy jinb hanc tlow ukid fuji tech teso luci cave asce".split()
DRAGON_BALL = "gkn crr gsn pic rad nap vgn gnu frz gks vgs trk jet gss cel ghn ghs buz buj gtk gkg bil bdk bri sgs".split()
AGAIN = 1.5   # seconds without a change before the same press goes out again


def list_up(log):
    """the list that is up now, as the app logs it; "" with none"""
    lines = re.findall(r"our list(?:: (.*)| is off)", log)
    return lines[-1].strip() if lines else ""


def box(log):
    """the game's message box on the top screen, as the app logs it (Dragon Ball's question is one); "" with none"""
    lines = re.findall(r"the game's box (?:on the top screen: (.*)|is gone)", log)
    return lines[-1].strip() if lines else ""


def shows(log):
    """the screen the game shows now: Select, Stage, Fight { paused: false }, Result, Listed, Menu"""
    lines = re.findall(r"the game shows (.*)", log)
    return lines[-1].strip() if lines else ""


class Presser:
    """one press at a time"""

    def __init__(self, player):
        self.player = player
        self.seen = None     # what stood there when the last press went out
        self.at = 0.0

    def ready(self, seen):
        return seen != self.seen and time.monotonic() - self.at > 0.2 or time.monotonic() - self.at > AGAIN

    def press(self, button, seen):
        if self.ready(seen):
            self.seen, self.at = seen, time.monotonic()
            self.player.keys(f"2:{button}")


class Picker(Presser):
    """a team and a stage on the game's character select and stage select. `team`: the members' file names as the log
    has them (`lufy`) or a number, the place in the fighters' list, a Dragon Ball member as `DB:GKN`, an assist as `A:...` or `DB:A:...`; `None` for a team that
    stands on the slots already (START alone). `stage`: how far down the stage list"""

    def __init__(self, player, team, stage=0):
        super().__init__(player)
        self.team, self.left, self.stage = team, list(team or []), stage
        self.taken = False      # A went out on the stage

    def done(self):
        return self.taken and not list_up(self.player.log()).lower().startswith("stage")

    def step(self):
        """to be called over and over while the select is this player's. True when a stage was taken"""
        log = self.player.log()
        now, asked = list_up(log), box(log)
        if asked:
            self.press("A" if "w/ OK" in asked else "LEFT", asked)
            return False
        if not now:
            return False
        own = now.startswith("TEAM ")
        if own:     # Dragon Ball's own select: its head says the tab
            on = re.search(r"\(Chara_Name(\w+)\)( \(picked\))?$", now)
            now = f"{'assists' if 'ASSISTS' in now else 'fighters'}, the cursor on {on.group(1)}{on.group(2) or ''}" if on else ""
        now = re.sub(r"^STAGE, .* row (\d+) .*", r"stages, the cursor on stage \1", now)
        if "the question w/" in now:
            self.press("A" if "w/ Yes" in now else "LEFT", now)
        elif "the box " in now:
            self.press("A", now)
        elif now.startswith("stages"):
            row = int(re.search(r"on stage (\d+)", now).group(1))
            if row == self.stage:
                self.press("A", now)
                self.taken = True
                return True
            self.press("DOWN" if row < self.stage else "UP", now)
        elif re.match(r"(Dragon Ball's )?(fighters|assists)", now):
            self.member(now, DRAGON_BALL if own else ONE_PIECE)
        return False

    def member(self, now, names=ONE_PIECE):
        if not self.left:
            return self.press("START", now)
        want = self.left[0] if isinstance(self.left[0], str) else names[self.left[0]]
        guest, assist, name = want.startswith("DB:"), "A:" in want, want.split(":")[-1]
        if (now.startswith("Dragon Ball's"), "assists" in now.split(",")[0]) != (guest, assist):
            # (with nobody picked R goes between the two games' fighters, else through the four tabs)
            return self.press("R", now)
        on = re.search(r"the cursor on (\S+?)( \(picked\))?(,|$)", now)
        if on and on.group(1).lower() == name.lower():
            if on.group(2):
                self.left.pop(0)
                return self.member(now, names)
            return self.press("A", now)
        self.press("DOWN", now)


class Answer(Presser):
    """the box of a match found: `accept` (A) or `decline` (B). The box takes a button once all were up for a moment"""

    def __init__(self, player, word):
        super().__init__(player)
        self.word = word
        self.before = self.count()
        self.at = time.monotonic()      # (the first press after AGAIN: the box is looked at)

    def count(self):
        return len(re.findall(rf"menu: ask n=\d+ {self.word}", self.player.log()))

    def done(self):
        return self.count() > self.before

    def step(self):
        if not self.done() and time.monotonic() - self.at > AGAIN:
            self.at = time.monotonic()
            self.player.keys("2:A" if self.word == "accept" else "2:B")


class Leaver(Presser):
    """out of the training of a search: its pause menu, Main Menu (the third row), OK; from a select, B"""

    def done(self):
        return not self.player.status().startswith("ready at=select")

    def step(self):
        if self.done():
            return
        log = self.player.log()
        now, asked, screen = list_up(log), box(log), shows(log)
        if asked:
            self.press("A" if "w/ OK of" in asked else "UP", asked)
        elif now.startswith("the pause menu"):
            row = int(re.search(r"on row (\d+)", now).group(1))
            self.press("A" if row == 2 else "UP" if row > 2 else "DOWN", now)
        elif screen.startswith("Fight"):
            self.press("START", screen)
        elif now and time.monotonic() - self.at > 3:
            # (only while a list is up, and slowly: a second B would close the online menu behind the select)
            self.press("B", now)


def run(player, what, seconds=120):
    """steps it in the background till it is done, or the next one for this player begins"""
    player.hands = what

    def go():
        end = time.monotonic() + seconds
        while player.hands is what and not what.done() and time.monotonic() < end:
            what.step()
            time.sleep(0.05)
        if player.hands is what and not what.done():
            print(f"  {player.who}: the presses of {type(what).__name__} came to nothing in {seconds} s: "
                  f"{list_up(player.log())!r}, {box(player.log())!r}, {shows(player.log())!r}", flush=True)

    threading.Thread(target=go, daemon=True).start()

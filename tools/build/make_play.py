r"""Make the file the owner double-clicks to play: dist\Play One Piece.cmd

    python -I tools\build\make_play.py              after tools\build\build.py
    python -I tools\build\make_play.py --settings   also put the settings back to ours (keys and buttons are lost)

It starts our Zakuro (external\zakuro, branch opfg) in a window on the prepared game with the recompiled
library. Everything the game and Zakuro write stays in dist\op-jp\appdata\ (save data, save states, Zakuro's
settings and log, the shader cache): the .cmd points APPDATA and LOCALAPPDATA there, for that one program only,
which is how ExtremeFighters keeps its install portable. Nothing is copied, the .cmd names the files where
build.py left them, so it only works in this checkout.

The first time, it writes dist\op-jp\appdata\zakuro\settings.toml with what differs from Zakuro's defaults:
the arrangement that follows the game (a fight on the top screen alone, a menu on both screens side by side,
never one screen inside the other: STATUS.md decision 30), the five touch zones of a fight on keys and
controller buttons, and the controller's bottom button as the 3DS A button (confirm) with the right one as 3DS
B (back), the way a PC player expects them (docs\BUILD.md has the table; decision 31). A settings file that is
there keeps everything in it, except what an older run of this script wrote as our default and a decision has
changed since: OURS_BEFORE below (the small bottom screen over the top one, and the two buttons the other way
round).
With mods\ given (--english <folder made by tools\formats\build_english.py>), it copies that folder's files
into Zakuro's mods folder.

A new player's save. On a first boot the game shows three dialogs about carrying data over from the demo
version (nobody here has one), and answering the last of them with the 3DS B button, which is the bottom button
of an Xbox controller, leads back to the one before, for ever. So when the play build has no save yet, this
script lets the game make its first save in a headless run (tools\build\drive.py, the dialogs answered by
script) and sets the one thing the game itself sets when the dialogs are answered: the first-boot flag (file
offset 0x9F0, docs\engine\SAVE.md), with the block's checksum redone. Nothing else is
changed but the unlock bits: every fighter and assist is open, as online. A save that is there keeps all else.
--no-save leaves this step out; --dist <folder> makes the play build somewhere else than dist\.

Two more files for One Piece, beside it: dist\Watch Netplay Test.cmd (tools\build\link_test.py --watch: a netplay
match between two made-up players, to look at) and dist\Try Online Menu.cmd (tools\build\try_online.py: the game's
online menu to play by hand, a stand-in opponent on this PC following every search), and that again as
dist\Try Online Menu (game opened alone).cmd (--alone: the game is opened as Play One Piece opens it and starts the
online client itself on Grand Online) and dist\Try Watching A Lobby.cmd (--watch: two stand-ins play in a lobby
with Watchers on and the player joins their room to watch).

--game dbz-jp makes dist\Play Dragon Ball.cmd the same way (docs\RUNTIME.md round 19): the same settings and keys,
a data folder of its own (dist\dbz-jp\appdata), its English files with --english build\dbz-jp\english, and as its save
the three files a headless first boot writes once it is in the main menu (DBZ_FIRST_BOOT). Offline only.

dist\ is ignored by git: the .cmd holds no game data, but it is made, not written.
"""
import argparse
import os
import re
import shutil
import struct
import subprocess
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))

GAMES = {
    "op-jp": {"title": "One Piece", "title_id": "000400000018EA00"},
    # Dragon Ball Z: Extreme Butoden (Japan) 1.6.0, offline only (docs\RUNTIME.md round 19): the same settings
    # and keys (its fight's touch zones are One Piece's, docs\engine\DBZ-SCREEN.md section 6)
    "dbz-jp": {"title": "Dragon Ball", "title_id": "0004000000163C00"},
}

# The five zones of the bottom screen in a fight, from docs\engine\MAP.md section 3 (device keys 12 to 16,
# pad bits 0x100000 to 0x1000000). A held key or button touches the middle of its zone, and the game's own
# code turns that into the pad bit. (zone, key, controller button, right stick, x, y)
# (zone, key, controller button, way of the right stick, x, y, card). card: the key and the button are the
# button of that card of a fight (decision 33): alone the switch to the card's fighter, after a quarter circle
# forward or back the card's upper or lower assist; outside a fight a touch on the spot
ZONES = [
    (12, "Digit3", None, "left", 58, 110, None),
    (13, "Digit4", "LeftTrigger2", "up", 162, 70, 2),
    (14, "Digit5", None, "down", 162, 150, None),
    (15, "Digit6", "RightTrigger2", "right", 266, 70, 3),
    (16, "Digit7", "RightThumb", None, 266, 150, None),
]

SETTINGS = """\
# written by tools\\build\\make_play.py; Zakuro rewrites this file when a setting changes in its menu
layout = "follow"
# a fight shows 16:9, more of its scene at the sides, nothing stretched: STATUS.md decisions 52 and 53
wide = true
scale = 3
recompiled = true

# the bottom button confirms (3DS A), the right one goes back (3DS B): STATUS.md decision 31
[pad]
a = "South"
b = "East"
"""

# What an older play build's settings hold as the default of that day, and what it is now:
# (table, {key: old value}, {key: new value}). Only an exact match of all the old values is changed, so a
# player's own choice in Zakuro's menu stays.
# No button or key is in this list: the pad's confirm and back were (East and South before decision 31, of
# 2026-12-03), but every package a player has was made after that day, so those two values in a player's file
# are the player's own choice (the game's CONTROLS screen, round 30) and Check and build leaves them alone.
OURS_BEFORE = [
    ("", {"layout": "top_inset"}, {"layout": "follow"}),
]

# dist\Watch Netplay Test.cmd: tools\build\link_test.py --watch, a netplay match to look at
WATCH = """\
@echo off
rem made by tools\\build\\make_play.py: do not edit, run the script again
title OPFG: watch a netplay test
where python >nul 2>nul || (echo Python is not on the PATH: this test is a Python script. & pause & exit /b 1)
python -I "{root}\\tools\\build\\link_test.py" --watch --zakuro "{zakuro}" --build "{build}" %OPFG_WATCH_ARGS% %*
echo.
echo This window closes by itself in a minute, or with a key.
timeout /t 60 >nul
"""

# dist\Try Online Menu.cmd: tools\build\try_online.py, the online menu by hand against a stand-in on this PC
TRY = """\
@echo off
rem made by tools\\build\\make_play.py: do not edit, run the script again
title OPFG: try the online menu{title}
where python >nul 2>nul || (echo Python is not on the PATH: this is a Python script. & pause & exit /b 1)
python -I "{root}\\tools\\build\\try_online.py" --exe "{exe}" --build "{build}" {more}%OPFG_TRY_ARGS% %*
echo.
echo This window closes by itself in half a minute, or with a key.
"%SystemRoot%\\System32\\timeout.exe" /t 30 >nul
"""

CMD = """\
@echo off
rem made by tools\\build\\make_play.py: do not edit, run the script again
setlocal
set "ROOT={root}"
set "APPDATA={appdata}"
set "LOCALAPPDATA={appdata}\\local"
if not exist "{exe}" (
  echo Zakuro is not built: run  python -I tools\\build\\build.py  in %ROOT%
  if not defined OPFG_GAME pause
  exit /b 1
)
if not exist "{library}" (
  echo The game is not recompiled: run  python -I tools\\build\\build.py  in %ROOT%
  if not defined OPFG_GAME pause
  exit /b 1
)
rem Started by the launcher (it sets OPFG_GAME): stay until the game ends and hand its exit code on, so that the
rem launcher has a process to watch. Double-clicked: start the game and let this window go.
if not defined OPFG_GAME goto own
"{exe}" "{game}" --recompiled "{recomp}" %OPFG_PLAY_ARGS% %*
exit /b %ERRORLEVEL%
:own
start "" "{exe}" "{game}" --recompiled "{recomp}" %OPFG_PLAY_ARGS% %*
"""


# a first boot's dialogs answered: OK, OK, up to OK, OK (the 3DS A button), and the game writes its first save
FIRST_BOOT = "400:A,520:A,640:UP,700:A"
FIRST_BOOT_FRAMES = 1500
SAVE_NAME = "OP_SAVEDATA.DAT"
SAVE_BLOCK = 0x8000
SAVE_VERSION = (0x10, 0x1770)   # file offset and value: One Piece 1.1.0 (tools\save\mksave.py)
FIRST_BOOT_FLAG = 0x9F0         # 0: the dialogs come; the game sets 1 in memory when they are answered


def save_checksum(block):
    """16-bit end-around-carry sum of the block's words; 0xFFFF for a block the game takes (docs/engine/SAVE.md)"""
    s = 0
    for (w,) in struct.iter_unpack("<H", block):
        s += w
        s = (s & 0xFFFF) + (s >> 16)
    return s


def past_the_dialogs(save):
    """block 0 of a first boot's save with the first-boot flag set and the checksum redone; nothing else changes"""
    block = bytearray(save[:SAVE_BLOCK])
    version = struct.unpack_from("<I", block, SAVE_VERSION[0])[0]
    if len(block) != SAVE_BLOCK or save_checksum(block) != 0xFFFF or version != SAVE_VERSION[1]:
        sys.exit(f"the game's first save is not what this script knows (size {len(save):#x}, version {version:#x}, "
                 f"sum {save_checksum(block):#x}): no save prepared")
    struct.pack_into("<I", block, FIRST_BOOT_FLAG, 1)
    struct.pack_into("<H", block, 0, 0)
    struct.pack_into("<H", block, 0, 0xFFFF - save_checksum(block))
    assert save_checksum(block) == 0xFFFF
    return bytes(block)


# Dragon Ball's first boot (seen in headless runs, docs/RUNTIME.md round 19): the same four dialogs about the
# demo's data, answered OK, OK, up to OK, OK; Start leaves the opening; the title's notice takes a press once it
# has stood 20 seconds; then the game tells of each thing the update unlocked, one after another w/o a press, for
# a minute and a half; Start, A (a new game) and A (the first of three saves) lead to the main menu, where the
# save is written. w/ that save the next boot has neither dialogs nor notice nor those messages
DBZ_FIRST_BOOT = "300:A,480:A,640:UP,700:A,2300:START,3400:A,9500:START,9800:A,10100:A"
DBZ_FIRST_BOOT_FRAMES = 10600
# Everything open offline too (the owner, 2026-12-18): every fighter and assist of the player's own save, as online.
# The same bits as the netplay save's (tools\save\mksave.py, link.rs of the app); nothing else of the save changes.
OP_UNLOCKS = (0xDC, range(125))                          # 23 fighters and 102 assists
DBZ_SAVES = ("SYSTEM0.DAT", "SYSTEM1.DAT", "SYSTEM2.DAT")  # three profiles, each with One Piece's header and checksum
DBZ_PROFILE = 0x2B80
DBZ_UNLOCKS = (0xE4, [n for n in range(0x9B) if n not in (49, 50, 104, 110, 122, 123, 126, 134)])  # 25 fighters, the assists


def unlock_all(path, size, at, bits):
    """sets the unlock bits of one save file where it lies; returns how many were closed. A file that is not a save
    this script knows stays as it is."""
    with open(path, "rb") as f:
        save = bytearray(f.read())
    block = save[:size]
    if len(block) != size or block[8:12] != b"Save" or save_checksum(block) != 0xFFFF:
        print("not a save this script knows, left as it is:", path)
        return 0
    closed = [n for n in bits if not block[at + (n >> 3)] >> (n & 7) & 1]
    if not closed:
        return 0
    for n in closed:
        block[at + (n >> 3)] |= 1 << (n & 7)
    struct.pack_into("<H", block, 0, 0)
    struct.pack_into("<H", block, 0, 0xFFFF - save_checksum(block))
    assert save_checksum(block) == 0xFFFF
    save[:size] = block
    with open(path + ".new", "wb") as f:
        f.write(save)
    os.replace(path + ".new", path)
    return len(closed)


def everything_open(a, g, data):
    """the play build's own save, new or a player's of long ago: every fighter and assist unlocked"""
    folder = os.path.join(data, "user", "savedata", g["title_id"])
    names, size, (at, bits) = (DBZ_SAVES, DBZ_PROFILE, DBZ_UNLOCKS) if a.game == "dbz-jp" else ((SAVE_NAME,), SAVE_BLOCK, OP_UNLOCKS)
    opened = sum(unlock_all(os.path.join(folder, name), size, at, bits) for name in names if os.path.exists(os.path.join(folder, name)))
    print(f"the save has every fighter and assist unlocked ({opened} opened now): {folder}")


DBZ_SAVE_NAME = "SYSTEM0.DAT"


def first_save_dbz(a, g, data, zakuro, build):
    """Dragon Ball's save when the play build has none: the save folder a headless first boot wrote, as it is"""
    target = os.path.join(data, "user", "savedata", g["title_id"])
    if os.path.exists(os.path.join(target, DBZ_SAVE_NAME)):
        print("the save is there and stays as it is:", target)
        return
    name = "make-play-first-save-dbz"
    run = os.path.join(ROOT, "work", "opfg-runtime", name)
    scratch = os.path.join(run, "data")
    shutil.rmtree(run, ignore_errors=True)
    drive = [sys.executable, "-I", "-X", "utf8", os.path.join(ROOT, "tools", "build", "drive.py"), name, "--game", a.game, "--frames",
             str(DBZ_FIRST_BOOT_FRAMES), "--data", scratch, "--input", DBZ_FIRST_BOOT, "--zakuro", zakuro, "--build", build]
    try:
        done = subprocess.run(drive, capture_output=True, text=True, encoding="utf-8", errors="replace")
        made = os.path.join(scratch, "user", "savedata", g["title_id"])
        if done.returncode != 0 or not os.path.exists(os.path.join(made, DBZ_SAVE_NAME)):
            sys.exit(f"the headless first boot made no save (exit {done.returncode}):\n{done.stdout[-600:]}{done.stderr[-600:]}")
        os.makedirs(os.path.dirname(target), exist_ok=True)
        shutil.copytree(made, target, dirs_exist_ok=True)
        if os.path.exists(made + ".format"):
            shutil.copyfile(made + ".format", target + ".format")
        print(f"wrote a new player's save, past the first-boot dialogs: {target}")
    finally:
        shutil.rmtree(run, ignore_errors=True)


def first_save(a, g, data, zakuro, build):
    """the play build's save when it has none: the game's own first save, past the first-boot dialogs"""
    if a.game == "dbz-jp":
        return first_save_dbz(a, g, data, zakuro, build)
    target = os.path.join(data, "user", "savedata", g["title_id"], SAVE_NAME)
    if os.path.exists(target):
        print("the save is there and stays as it is:", target)
        return
    name = "make-play-first-save"
    run = os.path.join(ROOT, "work", "opfg-runtime", name)
    scratch = os.path.join(run, "data")
    shutil.rmtree(run, ignore_errors=True)
    drive = [sys.executable, "-I", "-X", "utf8", os.path.join(ROOT, "tools", "build", "drive.py"), name, "--frames", str(FIRST_BOOT_FRAMES),
             "--data", scratch, "--input", FIRST_BOOT, "--zakuro", zakuro, "--build", build]
    try:
        done = subprocess.run(drive, capture_output=True, text=True, encoding="utf-8", errors="replace")
        made = os.path.join(scratch, "user", "savedata", g["title_id"], SAVE_NAME)
        if done.returncode != 0 or not os.path.exists(made):
            sys.exit(f"the headless first boot made no save (exit {done.returncode}):\n{done.stdout[-600:]}{done.stderr[-600:]}")
        with open(made, "rb") as f:
            save = f.read()
        # the game wrote its save after the last answer: the file has grown past block 0 (SAVE.md, boot 1)
        if len(save) <= SAVE_BLOCK:
            sys.exit(f"the headless first boot did not get past the dialogs (the save is {len(save):#x} bytes): no save prepared")
        block = past_the_dialogs(save)
        os.makedirs(os.path.dirname(target), exist_ok=True)
        with open(target, "wb") as f:
            f.write(block)
        print(f"wrote a new player's save, past the first-boot dialogs: {target}")
    finally:
        shutil.rmtree(run, ignore_errors=True)


def bring_up_to_date(text):
    """an older play build's settings with our defaults of today (OURS_BEFORE); returns (text, what changed)"""
    lines = text.split("\n")
    said = []
    for table, old, new in OURS_BEFORE:
        at, here = {}, table == ""
        for i, line in enumerate(lines):
            head = re.match(r"\s*\[+\s*([^\]]*?)\s*\]+\s*(#.*)?$", line)
            if head:
                here = head.group(1) == table
                continue
            pair = re.match(r'\s*(\w+)\s*=\s*"([^"]*)"\s*$', line)
            if here and pair and pair.group(1) in old:
                at[pair.group(1)] = (i, pair.group(2))
        if set(at) == set(old) and all(at[k][1] == v for k, v in old.items()):
            for k, v in new.items():
                lines[at[k][0]] = f'{k} = "{v}"'
            said.append(", ".join(f"{k} = {v}" for k, v in new.items()) + (f" in [{table}]" if table else ""))
    # the entries of the cards' buttons as an older run wrote them (the same button on the same spot) get `card`
    i = 0
    while i < len(lines):
        i += 1
        if not re.match(r"\s*\[\[\s*touch_buttons\s*\]\]", lines[i - 1]):
            continue
        entry, j = {}, i
        while j < len(lines) and not re.match(r"\s*\[", lines[j]):
            pair = re.match(r'\s*(\w+)\s*=\s*"?([^"]*?)"?\s*$', lines[j])
            if pair:
                entry[pair.group(1)] = (pair.group(2), j)
            j += 1
        for _zone, _key, button, _stick, x, y, card in ZONES:
            if card and "card" not in entry and [entry.get(k, ("",))[0] for k in ("button", "x", "y")] == [button, str(x), str(y)]:
                lines.insert(entry["y"][1] + 1, f"card = {card}")
                said.append(f"card = {card} on the touch button of {button}")
    return "\n".join(lines), said


def settings_text():
    out = [SETTINGS]
    for zone, key, button, stick, x, y, card in ZONES:
        out.append(f"\n# touch zone {zone}\n[[touch_buttons]]\nkey = \"{key}\"\n")
        if button:
            out.append(f"button = \"{button}\"\n")
        if stick:
            out.append(f"stick = \"{stick}\"\n")
        out.append(f"x = {x}\ny = {y}\n")
        if card:
            out.append(f"card = {card}\n")
    return "".join(out)


def main():
    sys.stdout.reconfigure(errors="replace")  # a folder's name the console has no letters for
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--game", default="op-jp", choices=sorted(GAMES))
    ap.add_argument("--build", help="another build folder in place of build\\<game> (build.py --build)")
    ap.add_argument("--zakuro", help="the Zakuro tree to run (else OPFG_ZAKURO, else external\\zakuro)")
    ap.add_argument("--settings", action="store_true", help="write the settings again")
    ap.add_argument("--english", help="a folder made by tools\\formats\\build_english.py (holds <title id>\\romfs)")
    ap.add_argument("--no-english", action="store_true", help="take the English files out again")
    ap.add_argument("--no-save", action="store_true", help="do not prepare a new player's save (the first-boot dialogs come)")
    ap.add_argument("--dist", help="the folder the play build is made in (else dist\\ of this checkout)")
    a = ap.parse_args()
    g = GAMES[a.game]

    zakuro = os.path.abspath(a.zakuro or os.environ.get("OPFG_ZAKURO") or os.path.join(ROOT, "external", "zakuro"))
    exe = os.path.join(zakuro, "target", "release", "zakuro.exe")
    packed = os.path.exists(os.path.join(ROOT, "package.json"))  # a player package (make_package.py)
    if packed:
        exe = os.path.join(ROOT, "app", "zakuro.exe")
    build = os.path.abspath(a.build) if a.build else os.path.join(ROOT, "build", a.game)
    recomp = os.path.join(build, "recomp")
    game = os.path.join(build, "game", f"{a.game}-base.cxi")
    for need in (exe, game, os.path.join(recomp, g["title_id"] + ".dll")):
        if not os.path.exists(need):
            sys.exit(f"{need} is missing: run tools\\build\\build.py first")

    dist = os.path.abspath(a.dist) if a.dist else os.path.join(ROOT, "dist")
    appdata = os.path.join(dist, a.game, "appdata")
    data = os.path.join(appdata, "zakuro")
    os.makedirs(data, exist_ok=True)
    os.makedirs(os.path.join(appdata, "local"), exist_ok=True)

    settings = os.path.join(data, "settings.toml")
    if a.settings or not os.path.exists(settings):
        with open(settings, "w", encoding="utf-8", newline="\n") as f:
            f.write(settings_text())
        print("wrote", settings)
    else:
        with open(settings, encoding="utf-8") as f:
            text = f.read()
        text, said = bring_up_to_date(text)
        if said:
            with open(settings, "w", encoding="utf-8", newline="\n") as f:
                f.write(text)
            print("brought", settings, "up to date:", "; ".join(said))

    mods = os.path.join(data, "mods", g["title_id"])
    if a.no_english and os.path.isdir(mods):
        shutil.rmtree(mods)
        print("removed", mods)
    if a.english:
        source = os.path.join(os.path.abspath(a.english), g["title_id"])
        if not os.path.isdir(os.path.join(source, "romfs")):
            sys.exit(f"no {g['title_id']}\\romfs in {a.english}")
        shutil.copytree(source, mods, dirs_exist_ok=True)
        print("copied the English files to", mods)
        # the select of a cross session prices Dragon Ball's assists by Dragon Ball's own table: from the owner's
        # copy of that game when it is here (without it each costs 1)
        for part in ("update", "base") if a.game == "op-jp" else ():
            costs = os.path.join(ROOT, "game", "dbz-jp", part, "c0", "romfs", "data_n3ds", "DBZ_AllCharRatioList_JP.dat")
            if os.path.isfile(costs):
                os.makedirs(os.path.join(mods, "romfs", "data_n3ds"), exist_ok=True)
                shutil.copy2(costs, os.path.join(mods, "romfs", "data_n3ds", os.path.basename(costs)))
                print("copied Dragon Ball's costs to", mods)
                break

    if not a.no_save:
        first_save(a, g, data, zakuro, build)
        everything_open(a, g, data)

    cmd = os.path.join(dist, f"Play {g['title']}.cmd")
    with open(cmd, "w", encoding="ascii", newline="\r\n") as f:
        text = CMD.format(root=ROOT, appdata=appdata, exe=exe, game=game, recomp=recomp,
                          library=os.path.join(recomp, g["title_id"] + ".dll"))
        if packed:
            # the package can be moved, and cmd reads a file in the console's code page: no path of this PC in it
            text = text.replace(ROOT, "%~dp0..").replace(r"run  python -I tools\build\build.py  in %ROOT%",
                                                         "press Build game in Ohera Online")
        f.write(text)
    print("wrote", cmd)
    if a.game == "op-jp" and not packed:
        watch = os.path.join(dist, "Watch Netplay Test.cmd")
        with open(watch, "w", encoding="ascii", newline="\r\n") as f:
            f.write(WATCH.format(root=ROOT, zakuro=zakuro, build=build))
        print("wrote", watch)
        online = os.path.join(dist, "Try Online Menu.cmd")
        with open(online, "w", encoding="ascii", newline="\r\n") as f:
            f.write(TRY.format(root=ROOT, exe=exe, build=build, title="", more=""))
        print("wrote", online)
        # the same with the player's game opened alone, as Play One Piece opens it (docs\LAUNCHER.md 4.8): the game
        # starts the online client itself when Grand Online is taken
        alone = os.path.join(dist, "Try Online Menu (game opened alone).cmd")
        with open(alone, "w", encoding="ascii", newline="\r\n") as f:
            f.write(TRY.format(root=ROOT, exe=exe, build=build, title=", the game opened alone", more="--alone "))
        print("wrote", alone)
        # two stand-ins play in a lobby with Watchers on, the player joins their room to watch (LAUNCHER.md 4.5)
        watching = os.path.join(dist, "Try Watching A Lobby.cmd")
        with open(watching, "w", encoding="ascii", newline="\r\n") as f:
            f.write(TRY.format(root=ROOT, exe=exe, build=build, title=", watching a lobby", more="--watch "))
        print("wrote", watching)
        # cross battles, which are behind the app's switch: the same tool with the switch on in both games. The
        # player's select has four tabs (both games' fighters and assists), the stand-in picks a Dragon Ball fighter
        crossing = os.path.join(dist, "Try Cross Battle.cmd")
        with open(crossing, "w", encoding="ascii", newline="\r\n") as f:
            f.write(TRY.format(root=ROOT, exe=exe, build=build, title=", a cross battle", more="--cross "))
        print("wrote", crossing)


if __name__ == "__main__":
    main()

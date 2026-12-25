# Ohera Online

Ohera Online plays two Nintendo 3DS fighting games on a Windows PC, with rollback netcode so that two players can fight
each other online without the game stuttering on a slow connection:

- **One Piece: Great Pirate Colosseum** (Japan, version 1.1.0)
- **Dragon Ball Z: Extreme Butoden** (Japan, version 1.6.0), optional, needed for the cross battle

There is a launcher with sign-in, a Casual and a Ranked search, lobbies, watching a fight, and the game's own online menu.
In a **cross battle** a team from one game fights a team from the other; **mixed teams** (fighters and assists of both
games in one team) work too, as a best effort. The English text is ours; the games are Japanese.

**One Piece is the game; Dragon Ball is an add-on to it.** The launcher's home shows one game. With Dragon Ball's files
added, press Right on CASUAL, RANKED or TRAINING in the game's main menu to get the cross battle kind: **Cross Battle
Training** is training with the fighters, assists and stages of both games. A cross battle is played on every stage
of the two games, 31 in all; thirteen of Dragon Ball's are taken by Build game from your own Dragon Ball files.

**ARCADE**, a row of the game's main menu, is fight after fight against the CPU: **One Piece Arcade** and **Cross Battle
Arcade** are eight fights, **One Piece Unlimited** and **Cross Battle Unlimited** go on until you lose and keep your
best streak. You choose your team once; the CPU's team and the stage are new each fight, and the CPU gets harder as you
go (its level from the game's easy to its hard, and its team from one fighter to three). After a loss you choose
REMATCH, NEW CHARACTERS or QUIT. The two cross battle modes need Dragon Ball's files and give the CPU mixed teams.

**This project does not contain, offer or link to any game.** You need your own copy of each game, dumped from a
3DS you own. The launcher turns your files into a game on your own PC; nothing leaves your PC while it does.

Ohera Online is not affiliated with, endorsed by or connected to the rights holders of One Piece: Great Pirate Colosseum
or Dragon Ball Z: Extreme Butoden, or to Nintendo. All names belong to their owners.

## What you need

- Windows 10 or 11, 64-bit, a graphics card that supports Vulkan or OpenGL, and about 1.5 GB of free disk space.
- Your own **decrypted** dumps (the game's own files, not a ROM from somewhere else):
  - One Piece: Great Pirate Colosseum, the game (`.3ds`, `.cci` or `.cia`) and its **1.1.0 update** (`.cia`).
  - Optional, for the cross battle: Dragon Ball Z: Extreme Butoden (Japan) with its 1.6.0 update. Players with and
    without it meet online all the same; only a cross battle needs it on both sides. The USA game is not needed: One
    Piece's English is the same without it.
  - The launcher recognises a dump by what is inside it, not by its file name, and says in words what is wrong with a
    file that does not fit.

## What the package holds

The zip `Ohera-Online-0.1.7.zip` unpacks to one folder, **Ohera Online**:

| What | Is |
|---|---|
| `Ohera Online.exe` and `OPFGOnline.exe` | the launcher, and the online client the game starts by itself |
| `app\` | the 3DS runtime (Zakuro with our changes) and the recompiler (3dsrecomp) |
| `toolchain\`, `python\`, `tools\`, `overrides\`, `text\` | what Build game uses: a small compiler, Python, our scripts, our English text and our hand-written replacement code |
| `licenses\`, `NOTICE.txt`, `LICENSE` | every licence, and which part is under which |

The package holds nothing of the games. The check that makes it fails if it finds anything of them, and `NOTICE.txt` says
so again. Check the zip against `Ohera-Online-0.1.7.zip.sha256` (`certutil -hashfile <file> SHA256`).

## Install and Build game

1. Unzip the folder anywhere you can write to (for example `Documents`). A folder name with spaces is fine.
2. Start **Ohera Online.exe**. If Windows asks about the firewall, allow it only on a private network; online play needs
   it (see below).
3. On the first run choose **BUILD GAME**.
4. Give the launcher the two One Piece files: the game and its 1.1.0 update. Add the Dragon Ball ones if you have them.
5. Press **CHECK AND BUILD**. It carves the files, checks them, builds the English, and recompiles the game's code into a
   library that runs on your PC. That takes about four minutes on a recent PC and about 1 GB of disk at its peak; the
   progress shows in the launcher. Your files are only read, never changed.
6. Press **PLAY**. The first start prepares the online save and takes a few seconds.

**Every fighter and assist is unlocked, offline as well as online.** If you built your game with 0.1.0 or 0.1.1, unzip the
new version over the old folder and press CHECK AND BUILD once more: it takes a few seconds, builds nothing again, and
opens everything in the save you have. Nothing else in your save changes.

**Coming from an older version:** press **CHECK AND BUILD** once more after the update; the launcher tells you when it
is needed. From 0.1.4 or older it builds the game's changed code again (about four minutes); from 0.1.5 it only lays the
pictures of Dragon Ball's stages for the cross battle's stage select (about two minutes). From 0.1.6 nothing is needed:
update and play. Your save and your settings stay.

If the build stops, the launcher says why (a wrong file, a file cut short, a full disk). Fix that and press the button
again; it carries on from what it already made.

## Controls

The game takes a keyboard or a controller. **CONTROLS**, the last row of the game's main menu, changes them: choose a
row, press A, then press the button or key you want there. A change is saved at once and stays through restarts and
updates.

| 3DS button | Keyboard | Xbox controller | In a fight |
|---|---|---|---|
| A / B / X / Y | `X` / `Z` / `S` / `A` | A / B / Y / X | A: Akuma Drive (special), B: Emergency Evade, X: Light Attack, Y: Strong Attack |
| L / R | `Q` / `W` | LB / RB | LB: Skill Trigger, RB: Force Trigger |
| D-pad, Circle Pad | arrows, `I` `J` `K` `L` | D-pad, left stick | move, jump, crouch |
| Start / Select | Enter / Backspace | Start / Back | START pauses |
| Second and third assist | `4` and `6` | LT and RT | quarter circle forward + the button calls the upper assist, quarter circle back the lower one; the button alone switches to that fighter |

Menus: the bottom button of the controller (A) confirms and the right one (B) goes back. The game opens in **full screen**; **F11** switches to a
window and back, and Settings, then display mode "windowed" in the launcher makes it open in a window every time.
**Esc** (or the controller's Home button) opens the runtime's own menu with its settings.

**With an arcade stick** that reports itself as an Xbox controller the buttons are the same eight, and the lever is the
D-pad or the left stick. Usual places: the lower row is A, B, RT, LT and the upper row X, Y, RB, LB. If your stick
differs, set its buttons in the game's CONTROLS; the lever and two buttons are enough to use it.

## Playing online

- **The launcher is set to the Ohera Online server already.** Make an account in the launcher, press PLAY, take Grand Online
  in the game's main menu, and choose Casual, Ranked or a lobby there. Keep the launcher open while you play. Settings, then Server takes the address of another server.
- **A server of your own** is in the sources: `python -m server --host 0.0.0.0 --port 7777` (Python 3.11 or newer; it needs
  the `cryptography` package or OpenSSL to make its certificate the first time). It makes a certificate whose
  fingerprint the launcher shows the first time you connect; compare it with what the server's owner tells you. Open TCP
  7777 and UDP 7778 on that PC's router, or run it with `--upnp`. Players can also hide their address: their matches are
  then relayed through the server.
- Both players must have **the same version** of Ohera Online and the same built game. The launcher compares them before a
  match and says in words which part differs (another version, another mods folder, another save or game file). A player
  on 0.1.7 and one on 0.1.6 or older do not meet until the older one has updated.
- Matches have only been played between two games on **one PC** so far. A match between two PCs, at home or across the
  Internet, is not tested yet.

## Known faults

- Only tested by its makers on a few Windows 11 PCs; one against two controllers, an arcade stick and Windows 10 are not
  tried.
- Online play between two PCs is not tried yet (see above).
- Dragon Ball's Adventure, World Tournament and Quest modes have not been looked at in English yet, and its opening film is
  Japanese. A thin vertical line can show in the middle of some menu pictures.
- Dragon Ball has no game of its own here: its fighters, assists and stages come into One Piece's cross battle.
- Cross Battle Training, the CONTROLS screen and the added cross battle stages have been tried with scripted input only,
  not yet with a controller in hand. On an added stage the music is one of a cross battle's six pieces.
- ARCADE has been tried with scripted input only. The CPU has the game's own three levels, so it gets harder in steps.
  Every Arcade fight counts as a VS Battle fight in the game's records, and the game shows its result, stage select and
  loading screens between two fights.
- Windows only, 64-bit. No Linux or macOS build.
- The launcher updates itself: when a newer version is out, it offers it once it is connected. Unzipping the next zip over
  the folder does the same by hand.

## Building from the sources

You need: Windows, Git, Python 3.11 or newer, Rust (stable, MSVC target), an LLVM release (clang 23), CMake with Ninja, the
Visual Studio Build Tools, and Qt 6.12 for the launcher. The sources need no Internet beyond cloning the two projects
below at the commits pinned in `tools\build\build.py`.

```
python -I tools\build\build.py --base <the game> --update <its 1.1.0 update>
python -I tools\build\make_play.py
```

`docs\BUILD.md` explains every step, what is pinned and why. The launcher is built with `launcher\build.cmd`
(`QT_DIR` points to Qt; `OUT` names the output folder), the server's tests with `python -m pytest server\tests`. The
package is made by `tools\build\make_package.py --out <folder> --zip <file>` from a checkout whose changes are all
committed. `tools\publish\export.py` makes the clean copy of the sources for publishing, with the checks that nothing
private and nothing of the games is in it.

The documents worth reading first: `docs\BUILD.md` (building and running), `docs\TARGETS.md` (exactly which game files
this is built against), `docs\LAUNCHER.md` (the launcher and its contract with the game), `docs\engine\` (what we found
out about the games' engines) and `docs\formats\` (their file formats and text).

## Licence

Everything written for Ohera Online is under the **MIT licence** (`LICENSE`). What it uses keeps its own licence:
Zakuro (MIT), 3dsrecomp (MIT, as its metadata says), Qt 6 (LGPL 3), SDL 3 (zlib), LLVM (Apache 2.0 with LLVM exceptions),
Python (PSF), the Rust libraries inside the app (listed with their texts), and Microsoft's Visual C++ runtime DLLs. The full
texts are in `licenses\` and `NOTICE.txt`; the same script that makes the package makes them.

## Thanks

To fearkov for [Zakuro](https://github.com/fearkov/zakuro) and [3dsrecomp](https://github.com/fearkov/3dsrecomp), which
this is built on, and to kensaiken for [ExtremeFighters](https://github.com/kensaiken/ExtremeFighters), whose way of playing
Dragon Ball on a PC we looked at.

# Building and running

Checked 2026-12-02 on Windows 11 (RTX 5080), from the state this file describes. Maintainer: the runtime session.

## From a clean checkout

```
python -I tools\build\build.py
python -I tools\build\drive.py first --frames 900 --dump-every 300
```

The first command clones and builds the tools, prepares the images, recompiles One Piece 1.1.0 and checks the
result against the interpreter. The second runs the game for 900 frames with no window and leaves pictures of
frames 300, 600 and 900 in `work\opfg-runtime\first\sheet.png`.

## Playing it: `dist\Play One Piece.cmd`

```
python -I tools\formats\build_english.py --op game\op-jp --dbz-jp game\dbz-jp --dbz-usa game\dbz-usa --out build\op-jp\english
python -I tools\build\make_play.py --no-english --english build\op-jp\english
```

then double-click **`dist\Play One Piece.cmd`** (leave out the first line and `--english` for the Japanese
game; `--no-english` first takes an older English out, so that no file of it stays behind). It starts our
Zakuro in a 1200×720 window on the prepared game with the recompiled library. Zakuro
finds the update because it lies beside the game, and says so in its log (`the update to v2.0.0 from …`,
`running recompiled code from …, 141000 entry points`).

Everything it writes stays in `dist\op-jp\appdata\` (the `.cmd` points `APPDATA` and `LOCALAPPDATA` there for
that one program, the way ExtremeFighters keeps its install portable): `zakuro\user\savedata\` the game's
save, `zakuro\states\` save states, `zakuro\settings.toml`, `zakuro\zakuro.log`, `zakuro\mods\` the English
file, `local\` the shader cache. Delete `dist\op-jp\appdata\zakuro\user` for a first boot.

**`dist\Watch Netplay Test.cmd`** (`make_play.py` writes it; it runs `link_test.py --watch`): two games open side
by side and play a netplay match and a rematch on a 30:10:20 line, made-up players, our HUD on, game 1 with sound;
about three minutes, they end by themselves. It plays in `dist\watch-netplay-test\` (own settings and netplay
save, never the play build's `appdata`), deleted at the end. Hands off keyboard and stick meanwhile.

**`dist\Try Online Menu.cmd`** (`make_play.py` writes it; it runs `tools\build\try_online.py`): the game's online
menu to play by hand. It starts the project's server on 127.0.0.1:7937, two of the launcher's clients without a
window (`OPFGOnline.exe`, signed in as `You` and `Stand-In`) and their two games. The first game is the
player's: the play build's settings as they are (screens, controller, sound), its window in front, nothing
pressed by script. The second is a stand-in opponent: silent, minimised, its buttons pressed by the script. It
joins the player's search eight seconds after it began (Casual or Ranked, whichever the player chose), accepts,
picks, fights as a made-up player, and leaves the search when the player cancels. The pick is one character
select (team, Yes, then the stage), with the pick's clock in the line at the top right once the match is made.
After a match each game shows
its own result screen for six seconds and then the after-match menu (REMATCH, CHARACTER SELECT, LEAVE): the
stand-in takes REMATCH once the player has taken REMATCH or CHARACTER SELECT (and picks again when the launcher
sends it to the select); in a Ranked set, where only the loser of a match chooses, it takes REMATCH by itself
when it lost and waits when it won; after the player's LEAVE both are back on the online menu and it follows the
next search. `set OPFG_TRY_ARGS=--stand-in-leaves 1` before the start makes the stand-in take LEAVE itself after
the first match of a series. **Lobbies** (round 16): when the player has looked at the list of lobbies for five
seconds and made none, the stand-in opens one, a private one with the password 1 2 3 4, so that its row and the
digit picker can be tried (`--stand-in-lobby public` or `none` for another kind or none); when the player makes
a lobby, the stand-in leaves its own and joins the player's from its list (a private one with the digits it
reads from the player's room in the launcher's file); in a room of two it takes READY a few seconds after both
are there, so the player's READY starts the match, and it answers the after-match menu of a lobby as in a
series. Closing the player's game (or the console) ends everything, and the run's folder
`dist\try-online-menu\` is deleted; the play build's `appdata` is read, never written. What the two games
prepare for netplay is kept in `build\try-online\netplay\a` and `\b` (37 MB each, `OPFG_NETPLAY_DIR`), so only
the first start after a new build of the game takes its quarter of a minute, behind the cover GETTING ONLINE PLAY
READY (`--fresh` prepares in the run's folder instead, as a first start). A second start while one
runs says so and stops. The client is built on the first start (`launcher\build.cmd` into
`build\try-online\client-build`, which fetches SDL 3's source: the Internet is needed once) and the five things
it needs to run are kept in `build\try-online\client\` (13 MB); it is built again when the launcher's sources
are newer. `try_online.py --test main|decline|idle|series|set|left|lobby` is the same code with the first player
pressed by script (`series`: a Casual series of match, REMATCH, CHARACTER SELECT, LEAVE; `set`: a Ranked set to
its end; `left`, with `--stand-in-leaves 1`: the stand-in leaves first; `lobby`: the stand-in's private lobby
joined with a wrong and then the right password, a match, BACK TO ROOM, then a lobby of the player's own that
the stand-in joins, a match, REMATCH, BACK TO ROOM, leave). `--client <folder>` and `--launcher <checkout>` take
another client and another checkout's `server\` (the launcher session's worktree before its round is merged); an
`--exe` that is not the play build's prepares as with `--fresh`, so a test build does not replace the play
build's kept states.

**The English of round 4** (`text\en\` and `tools\formats\` as on `main` at `6f870ae`: 82 files, the message
table and 55 layout containers with the menu pictures) is what `dist\` holds now. Checked 2026-12-02 on the
shared library (build id `f72933f7c5522fcb`) and `opfg` at `2cb2aa1`:

- with the harness, from a new save: the first dialogs, the main menu (Build a Pirate Crew, Online, VS Battle,
  Local Play, Training, Item Shop, Extras, Records, and the INFO line), VS Battle's two choices, and the
  character select (headings, Battle Characters / Assist Characters, the fighters' names, Info, Crew, Back)
  are English, pictures included; **Extras opens** (Profile, Gallery, Options, Data Link) and **Options under
  it opens** (Time Limit, Difficulty, Buttons, Delete Data); a VS fight against the CPU starts and runs on the
  GPU renderer (script in `docs\RUNTIME.md`);
- with the play build itself, one short start (16 s, picture of the game's window only): the log says
  `mods from …\mods\000400000018EA00: 80 files replaced, 1 added` and `mods over the update's files: 3 replaced,
  78 added`, `the game's hand-written functions are linked, build id f72933f7c5522fcb`, and the first dialog
  is English in the window.

**Round 5: `dist\` holds the English of `main` at `c140176` now** (83 files; `build_english.py` says
`check: ok` and names 405 strings wider than 1.5 times their Japanese). Checked 2026-12-02 with the harness on
a new save, library `f349c6181f58d961`, pictures looked at:

- **Item Shop**: the heading, the list (Mini Party Set, Party Set, Super Party Set, Wanted Poster, 100M+
  Poster), the description, Owned, Points, the INFO line, and the dialog `Not enough points` / `OK`;
- **Options' pages**: Time Limit (30, 60, 99, `SET`, Restore Defaults) and **the key-config sheet** (Buttons:
  Light Attack, Strong Attack, Akuma Drive, Emergency Evade, Force Trigger, Skill Trigger, Restore Defaults;
  an assignment changed by a press shows);
- **the result screen** of a VS fight lost to the CPU: Results, the WANTED sheet with Bounty, Points and Total,
  the `Reward` box with `LOSE`, and `Next` below.

**Round 6:** the play build runs `opfg` at `23efdab` and the library `a6159980de9dbe91` (the `.cmd` starts
`external\zakuro\target\release\zakuro.exe` on `build\op-jp`, so a rebuild is the refresh); `text\en\` and
`tools\formats\` on `main` at `6bf4b75` are as at `c140176`, so the English in `dist\` is still the current
one. `link_test.py --cmd --only match` passed through the command file; `dist\` is a first boot.

The play build's own window was not opened again for this; the launcher's game runs on the same mods folder
(`link_test.py` copies it). Not looked at in English: the crew builder, the gallery, Records, the Difficulty
page, a won fight's result, the texts during a fight. `python -I tools\build\make_play.py --no-english` takes
the English out again.

**A new player's save, and the first-boot dialogs (2026-12-02, after the owner's first play).** On a first
boot the game shows three dialogs about carrying data over from the demo version: "Data played in the demo can
be carried over" (OK), "No demo save data was found" (OK), and "If you do not carry over now … Are you sure?"
(OK / Cancel, the cursor on Cancel). The owner could not get past them: after OK on the third, the second came
back, every time.

- **Reproduced** with the harness on a new save: with the **3DS B** button in place of A
  (`400:B,520:B,640:UP,700:B`, and round again) the first two dialogs close, and on the third B is "Cancel"
  wherever the cursor stands: the game looks for the demo's data again (the `fs: unknown archive 0x567890B4`
  line, one each time) and shows "No demo save data was found" again; the save file stays at 0x8000 bytes.
  That is the owner's picture and log exactly. With A the same presses go through, also late
  (`700:A,1000:A,1300:UP,1500:A`) and held long (30 frames each): the file grows to 0x10000. Y, X and START do
  nothing on these dialogs.
- **So the game got B.** Which key that was is inferred, not seen: 3DS B is `Z` on the keyboard and the
  **bottom button of an Xbox controller (its A)**, since the play build's controller layout puts the 3DS buttons
  where the 3DS has them (table below): the button every PC game confirms with is "back" here. Keyboard `X`
  is 3DS A by the settings file and the code; that path was not run in the window (the owner was playing).
  Nothing is wrong in the file service: the save to slot 1 was never asked for.
- **The fix: the play build starts past these dialogs.** `make_play.py` now gives a play build that has no
  save the game's own first save with the first-boot flag set (file offset `0x9F0`, `docs\engine\SAVE.md`)
  and the checksum redone: a headless first boot with the dialogs answered by script, about 20 s. Nothing is
  unlocked: `mksave.py` shows it as 4 fighters of 23 (500, 501, 510, 515), 0 assists, flag 1. Run, into a
  test folder (`--dist work\opfg-runtime\dist-test`): the harness boots that save with no dialog (logos, the
  opening, the main menu), VS Battle's character select offers those four fighters, and the boot leaves the
  file as it was. A save that is already there is never touched; `--no-save` leaves the step out.
- `dist\` itself was not remade for this (the owner was playing in it, on the save the coordinator made with
  `mksave.py`; the save of the looping boot is `dist\op-jp\first-boot-save.bak`).

**Round 7 (2026-12-03): the play build remade, the owner's save kept.** `make_play.py --no-english --english
build\op-jp\english` on `main` at `d34f31c`, with no `zakuro.exe` running:

- the English of `main` at `d34f31c` (the Extras submenus, the faults fixed): `build_english.py` wrote 85
  files and says `check: ok`; 84 of them are the One Piece mods folder of `dist\`;
- **the controller's bottom button is 3DS A (confirm) and the right one 3DS B (back)**, decision 31. A new
  settings file gets it from `make_play.py`; the owner's settings file had the two the other way round as the
  default of that day and was brought up to date (`a = "South"`, `b = "East"` in `[pad]`, nothing else in the
  file changed; a player's own choice in Zakuro's menu would have been left alone);
- the save is the one that was there, byte for byte (SHA-1 the same before and after; `mksave.py` shows 23 of
  23 fighters, 102 of 102 assists, first-boot flag 1). A play build without a save starts past the first-boot
  dialogs with nothing unlocked, as above.

Not opened in its window for this item; the pictures of item 2 below are of the same build.

**Round 8 (2026-12-03): the play build remade with the flicker fix.** `opfg` holds the rollback session's
`6b94f28` and `c990700` as `b2e0901` and `c3718fc` (patches 0017 and 0018, the core only; no new library, build
id `a6159980de9dbe91`). Checked with no `zakuro.exe` running:

- `python -I tools\build\link_test.py --only match` passes on its 30:10:20 line, with the app built from
  `c3718fc`: both games go booting, ready, picked, starting, in_match, both report `result winner=1 p1_rounds=1
  p2_rounds=0`, the teams and the stage agreed, the rematch and the park follow, both exit 0. **The picture
  itself was not looked at in a window** (a test window opens behind the others and nothing is presented in it;
  its pictures come out blank); that the pictures after a correction are the straight run's is the rollback
  session's count in `docs\ROLLBACK.md` ("The flicker after a correction": 0 bad pictures of 3,712 on 30:10:20
  and of 3,795 on 120:40:150), made headless on the same two commits;
- `make_play.py --no-english --english build\op-jp\english` again: the save and the settings file are the
  ones that were there, byte for byte (SHA-1 the same before and after); the English is the same 84 files
  (nothing under `tools\formats` changed since `d34f31c`).

**Round 20 (2026-12-09): the English of `main` as it builds today.** `build_english.py` into
`build\op-jp\english` and `make_play.py --no-english --english build\op-jp\english`: 86 files (52 changed, 2 new).
The save and the settings file are the ones that were there, byte for byte. A launcher's game now says
`state=afb571e2226523c0 mods=d24f57592d4dcb77`.

| What | Keyboard | Controller (Xbox names) |
|---|---|---|
| 3DS A / B / X / Y | `X` / `Z` / `S` / `A` | A / B / Y / X (confirm at the bottom, decision 31) |
| 3DS L / R | `Q` / `W` | LB / RB |
| D-pad | arrow keys | D-pad |
| Circle Pad | `I` `J` `K` `L` | left stick |
| START / SELECT | Enter / Backspace | Start / Back |
| **First fighter's card** (touch zone 12) | `3` | right stick left |
| **Second card's button** (decision 33, below) | `4` | **LT** |
| **Third card's button** | `6` | **RT** |
| Second card's lower half, third card's lower half, touched directly (zones 14, 16) | `5`, `7` | right stick down, right stick click |
| Second and third card's upper half, touched directly (zones 13, 15) | | right stick up, right stick right |
| Full screen (a player's game opens full screen: patch 0083) | F11 | |
| Zakuro's menu (settings, rebinding the 3DS buttons) | Esc | Home |
| The buttons and keys, with the stick alone (patch 0084) | CONTROLS, the main menu's last row | the same |
| Pause / save state / load state / next screen arrangement | F1 / F5 / F8 / F9 | |

The screens arrange themselves (decision 30): a fight is the top screen alone, a menu and the pause menu are
both screens side by side. No key hides or shows a screen any more (F10 did until round 7; it does nothing in
the arrangement the play build uses).

**The main menu is one list** since round 8 (decision 35): it shows on the top screen alone, Down goes to the
next entry and Up to the one before (Build a Pirate Crew, Grand Online once it is open, VS Battle, Local Play,
Training, Item Shop, Extras, Records), Left and Right do nothing there, A opens the entry, B goes back to the
title.

In a fight the bottom screen's cards are not seen; our own small HUD under the life bars stands in for them
since round 8 (each fighter's life, each assist framed gold when it can be called, the team gauge as seven pips:
`docs\RUNTIME.md`, round 8 item 2). Since round 10 each box shows the member's face, read from the player's own
game when the fight starts (a fighter's face of the life bar, the head of an assist's card; a plain box where the
game has no such file), and a small **LT** and **RT** stand under the cards those triggers belong to, on the
side played here (`docs\RUNTIME.md`, round 10 item 2).

**The controller or arcade stick, button by button, since round 7** (from the code, the play build's
`settings.toml` and the game's own button sheet under Options, Buttons, as a save has it by default; **not
pressed on a controller or a stick**, there is none on this side; the owner's play of 2026-12-02 confirms LT and
RT, and that 3DS A is the special attack). The log's `No mapping found for UUID 00000000-… Default mapping will
be used` is what gilrs 0.11 says for every controller Windows itself reports as a gamepad (its
Windows.Gaming.Input back end gives such a pad no UUID); the default is the right one, A / B / X / Y arrive as
south / east / west / north. An arcade stick that reports itself as an Xbox controller is the same eight
buttons; the column "on a stick" is where they usually sit (two rows of four, the owner's stick not seen).

| Xbox button | On a stick (usual) | 3DS button | In the menus | **In a fight** |
|---|---|---|---|---|
| **A** (bottom) | lower row, 1st | A | **confirm** | **Akuma Drive** (the special attack) |
| **B** (right) | lower row, 2nd | B | **back / cancel** | **Emergency Evade** |
| X (left) | upper row, 1st | Y | | **Light Attack** |
| Y (top) | upper row, 2nd | X | Info on the character select | **Strong Attack** |
| RB | upper row, 3rd | R | switch lists | **Force Trigger** |
| LB | upper row, 4th | L | switch lists | **Skill Trigger** |
| RT | lower row, 3rd | the third card's button | touches zone 15 | **third card**: alone, the switch to its fighter; on a card of assists, **quarter circle forward + RT the upper assist, quarter circle back + RT the lower one**, RT alone nothing |
| LT | lower row, 4th | the second card's button | touches zone 13 | **second card**: the same with LT |
| D-pad / left stick | the lever (either, by the stick's own switch) | D-pad / Circle Pad | move | move, jump, crouch |
| Start / Back | Start / Back (Options / Share) | START / SELECT | START goes on from the title | START pauses |
| Home (Guide) | Home | | Zakuro's menu | Zakuro's menu |
| right stick, right stick click | none | zones 12 to 15, 16 | | the first card and each half touched directly; **nothing needs it** since round 9: every assist is on LT or RT with a motion, and the first card is only ever the first fighter (key `3` for a stick player who wants to switch back by button: the first card has no controller button but the right stick) |

Before round 7 the bottom button was 3DS B, by where the buttons sit on a 3DS: an Xbox player's confirm
button was the game's "back", and that was the first-boot loop. ZL / ZR and the C stick are not sent. The
game's button sheet (Options, Buttons) still names the 3DS letters: its "A" is the controller's A now, its
"X" and "Y" are the controller's Y and X (top and left, as on a 3DS).

**The cards' buttons (decision 33, since round 9).** The fight's bottom screen has three cards: the first
is always the first fighter, the second and the third hold a fighter each or two assists one over the other
(with one fighter: assists on both; with two: assists on the third). LT is the second card's button and RT
the third's (keys `4` and `6`):

| The card holds | The button alone | Quarter circle forward, then the button | Quarter circle back, then the button |
|---|---|---|---|
| a fighter | **switches to it** | the same | the same |
| two assists | **nothing** | **calls the upper assist** (the first of the two in the HUD's row) | **calls the lower assist** (the second) |
| one assist (a team of 2 + 1) | nothing | calls it | nothing |

- The motion is down, down-forward, forward on the D-pad or the lever (back: down, down-back, back), each
  for at least a frame, the whole of it inside 24 frames (0.4 s), and the button no later than 10 frames
  after the lever reached forward (it may still be held there or be let go). Forward is where the player's
  fighter faces at the moment of the button, read from the game (`char + 0x19C8`).
- The game gets a finger on that half of the card and nothing else, for as long as the button is held; the
  directions go to the game as they are. LT and RT are no buttons of the game, so the fighter's own
  quarter-circle move does not come out with the call; it does come out if an attack button follows inside
  the game's own input window, as after any quarter circle (inferred from how the game reads commands, not
  tried).
- The game refuses a call or a switch at times (the fighter is being hit or lies on the ground, the wait is
  not over, the gauge is short): the HUD's square is gold when the call can be made.
- Outside a fight that is being played (menus, the pause menu, another game) the two buttons touch their
  spot as before. The setting is `card = 2` / `card = 3` in the two `[[touch_buttons]]` entries of
  `settings.toml`; `make_play.py` writes it and adds it to a settings file an older run wrote (the owner's:
  two lines added, nothing else changed).

With three fighters a card is one fighter and either half switches to it. With fewer fighters the halves of
the free cards are the assist characters (`docs\engine\MAP.md` section 3). The mouse on the bottom screen's
picture still touches it wherever that screen shows (the menus, the pause menu), for menus that want a touch. The zone keys and buttons are the `[[touch_buttons]]`
entries of `settings.toml` (a key, a controller button, a way of the right stick, and the spot); Zakuro's menu
does not show them yet, edit the file to change them.

**Wide screen.** `wide = true` in `settings.toml` (off in Zakuro's code, on in the play build: `make_play.py` writes it) shows a
fight 16:9, more stage at the sides, nothing stretched; all else stays 400 wide. Picture only: take the line out to go back.

**Grand Online.** The main menu's second entry is open (no lock) and opens a screen of ours over the top screen.
Opened alone (this file, no launcher), the game looks for the online client itself (round 17, `LAUNCHER.md` 4.8):
`<Local AppData>\OPFG\client.txt`, in the known folder and not in the `LOCALAPPDATA` variable (which this file
sets to the play build's own folder), written by the launcher each time it starts; `OPFG_CLIENT_FILE=<file>`
names another one, for tests. With a client named there, the game makes a session folder
`<sessions>\op-<date>-<time>-alone`, starts `OPFGOnline.exe --attach <that folder> --pid <its own> --play op
--config <the launcher's settings>` without a window, shows CONNECTING TO OHERA ONLINE while the client comes up
(its `online.txt`: `starting`, `ready`, or `error <why> text=<sentence>`, which is shown with B only; no file
after 10 s: THE ONLINE CLIENT DID NOT START.), and from `ready` on it is the launcher's game on that folder: the
online menu, as under the launcher. B on the online menu gives the player's own game back as it stood when Grand
Online was chosen. The client stays for a second visit (it is started anew only when its `ui.json` is older than
5 s) and ends by itself when the game does. Without that file, or with its exe gone, the screen says ONLINE PLAY
NEEDS THE LAUNCHER as before, and B goes back. The player's save is not changed by any of it (`docs\RUNTIME.md`,
rounds 13 and 17). Nothing is installed on this PC yet: the launcher writes the file once it is.

**Why the zones are done on the host side, not in the game.** A held key or button puts a finger on the
middle of its zone; the game's own code (`touch_zone_test`, MAP.md section 3) turns that into the pad bit
`0x100000` … `0x1000000`, and from there it reaches the 16-bit input word like any button. So the bits
arrive exactly as on a console, nothing in the recompiled game changes (both netplay sides keep one
identical library, and the interpreter fallback behaves the same), and the same mapping serves Dragon Ball.
The other way, an override that sets device keys 12 to 16 inside `device_update`, would need a game-side
function replaced per game and per version for no gain: the 3DS pad has no spare bits to carry five more
buttons into it anyway, so the host would still need a side channel. The cost of the host side: a zone key
pressed in a menu touches that spot of the menu, and only one zone is held at a time (the input word holds
one touch action at a time too). ExtremeFighters does the same for Dragon Ball (its triggers tap a card).

`tools\build\window_test.ps1` starts the play build, posts key presses to its window and closes it again, for
checks that need the real window (its header has the steps). Its pictures are of the game's window alone
(Windows.Graphics.Capture through ffmpeg's `gfxcapture`, ffmpeg 8 or later), never of the screen, and the
window is not kept over the others any more; it still opens on the screen of whoever sits at the PC, so such a
test is kept short and the harness is used wherever it can answer the question.

### What it needs

- Git, Python 3 (standard library only), Rust stable with the MSVC toolchain. Zakuro's `rust-toolchain.toml`
  asks for `stable` with `rustfmt` and `clippy`: the first `cargo` run inside `external\zakuro` makes rustup
  fetch them.
- An LLVM release, for the stand-alone compiler that `build.py` makes from it in `build\toolchain` and compiles with
  since round 27 (decision 123; `--full-llvm` is the old way, with Visual Studio's runtime, another build id;
  `--llvm <bin folder>` any other compiler). The release is `OPFG_LLVM`, else `..\mk9-rollback\external\llvm\bin` (clang 23.1.4, used for
  everything here), else `PATH`.
- The player's own dumps, read only, under any names: `--base <the game's .3ds/.cci/.cia> --update <the
  update's .cia>` (both decrypted). Without them the owner's file names (in `GAMES` in `tools\build\build.py`)
  are looked for in `--dumps <folder>`, else `OPFG_DUMPS`, else `<your dumps folder>`. A dump is known
  by what is inside it, not by the hash of the file (a decrypting tool rebuilds the file around the same
  content): the `images` step reads the title id and the SHA-1 of the decompressed program out of each carved
  image and stops unless they are the ones `docs\TARGETS.md` names (`000400000018EA00`, cart program
  `7a750ddb…`, update program `0c7830ba…`).
- Zakuro is built in `external\zakuro`. Another tree (the rollback session's `external\zakuro-rollback`) is
  named with `--zakuro <folder>` or `OPFG_ZAKURO` for `build.py`, `drive.py` and `make_play.py`; such a tree
  is only built and run, never cloned, reset or patched.
- About 3 GB of disk: `external\` 2.2 GB (almost all of it Zakuro's `target\`), `build\op-jp\` 0.8 GB.
- Time on this machine: the recompile is 68 s (180 C files); the Rust builds are a few minutes each the
  first time.

### What is pinned

| In `external\` | Commit | What it is |
|---|---|---|
| `zakuro` (fearkov/zakuro, MIT) | `14e5786904727f8438600741e6b74b65be5e9f42` | v0.2.33: the 3DS runtime (HLE of the system, software and Vulkan renderers, the app) |
| `3dsrecomp` (fearkov/3dsrecomp, MIT) | `730fbac3b104a904d1a3d2faab8b3c903fad7a09` | the static recompiler (ARM to C). **Not** its newest commit: it is the one Zakuro v0.2.33's `Cargo.lock` names for the interface crate `recomp-abi`, so the library 3dsrecomp builds and the host that loads it agree (interface v8) |
| `ExtremeFighters` (kensaiken/ExtremeFighters) | `0132bffdcdf919ef9e438c172ceb3e990bd6ad67` | v0.5.1: the Dragon Ball project, **read only as a reference**, not built. It pins Zakuro v0.2.32 and 3dsrecomp `df82e6e3` |

The pins are in `PINS` in `tools\build\build.py`. To move one: change it there, run
`python -I tools\build\build.py --repin --force`, then the checks in `docs\RUNTIME.md`.

### The steps (`--step tools | images | recomp | verify`)

A step is skipped when its output is there; `--force` redoes it.

1. **tools**: clone the three into `external\` at the pins, apply `patches\<name>\*.patch`, then
   `cargo build --release --locked` for 3dsrecomp (`--features verify`), Zakuro's headless harness
   (`-p zakuro-core --example boot`) and the Zakuro app (`-p zakuro`). An `external\` checkout that is already
   there is left alone (a warning says when it is not at pin + patches); `--repin` puts it back.
2. **images**: the tools refuse both of the owner's One Piece dumps as they are, so `tools\build\carve_ncch.py`
   cuts the program container (content 0, an NCCH) out of each:
   - the cart dump is decrypted but its header still says "encrypted" (crypto flags `01`/`00`), so Zakuro and
     3dsrecomp stop with `this NCCH is encrypted (crypto method 0x01)`. The carved copy has the flags set to
     "not encrypted", after checking that the ExeFS really reads as plain data;
   - 3dsrecomp does not take an update package (`this .cia is an update, not a game`). The carved copy of the
     update's program is a plain `.cxi` with the game's title id written in place of the update's
     (`0004000E…` to `00040000…`), so the library gets the name Zakuro looks for.

   Result: `build\op-jp\game\op-jp-base.cxi` (what Zakuro runs), `build\op-jp\game\op-jp-update.cia` (a copy,
   so that it lies beside the game), `build\op-jp\code\op-jp-1.1.0.cxi` (what 3dsrecomp reads).
3. **recomp**: `3dsrecomp analyze` (prints what it found) and `3dsrecomp build <code cxi> build\op-jp\recomp`
   with `CC`/`AR` set. Result: `build\op-jp\recomp\000400000018EA00.dll` and the C it came from
   (`code000.c` … `code177.c`, `entries.c`, `natives.c`, headers). **The C is game code: it stays in `build\`.**
4. **verify**: `3dsrecomp verify <code cxi> <dll> 5000` runs recompiled functions and Zakuro's interpreter on
   the same random inputs. The step fails unless every line says `0 mismatched`, or every mismatch it names is
   at an overridden function (an override that does something else than the game's function is a mismatch by
   design; they are printed).

### Overrides, another output folder, and the build id

**Overrides** are functions written by hand in C that run instead of the game's (3dsrecomp's
`docs\overrides.md` says how to write one: `RECOMP_OVERRIDE(0x…) { … }`, `RECOMP_ORIGINAL` for the game's
own). The rollback session writes them; the build only carries them:

- the `recomp` step compiles in the `.c` files of **`overrides\<game>\`** (`overrides\op-jp\`; the folder
  itself, not its subfolders). `.h` files beside them can be included. `--overrides <folder or file>` or
  `OPFG_OVERRIDES` names another place, `--no-overrides` builds without any;
- **`--out <folder>`** writes the library (and the C) somewhere else than `build\<game>\recomp`, so a
  session can build its own library with its own overrides and leave the shared one alone:

  ```
  python -I tools\build\build.py --step recomp --out work\opfg-rollback\recomp --overrides ..\opfg-wt\rollback\overrides\op-jp
  python -I tools\build\build.py --step verify --out work\opfg-rollback\recomp --overrides ..\opfg-wt\rollback\overrides\op-jp
  python -I tools\build\drive.py run1 --recomp work\opfg-rollback\recomp --frames 900 …
  ```

  (the harness takes the library as `ZAKURO_RECOMPILED=<dll>`, the app as `--recompiled <folder>`). A build
  is about 70 s on a quiet PC and 0.9 GB of C and objects, so delete such a folder when it is done with.
- **`--build <folder>`** takes another build folder in place of `build\<game>` altogether: the images
  (`game\`, `code\`), the library (`recomp\`, unless `--out` names one) and the empty `no-hints\` all go under
  it. `drive.py`, `make_play.py` and `link_test.py` take the same switch and read the game and the library
  from there (`--recomp` still names a library alone). The folder holds game code, so it belongs in an
  ignored place (`build\`, `work\`) or outside the repository:

  ```
  python -I tools\build\build.py --build work\opfg-runtime\b2 --step images
  python -I tools\build\build.py --build work\opfg-runtime\b2 --step recomp
  python -I tools\build\drive.py run1 --build work\opfg-runtime\b2 --hw --frames 900 …
  python -I tools\build\make_play.py --build work\opfg-runtime\b2
  ```

  Run 2026-12-02 (round 5): the two steps gave the same build id as the shared library
  (`f349c6181f58d961`; the library in 119 s with other work on the PC, 0.8 GB with the images), the harness
  ran 900 frames from that folder, and `link_test.py --cmd --only desync` passed with the play build's command
  file pointing there (`dist\Play One Piece.cmd` names full paths now; it was put back on `build\op-jp`
  after). Not run: the `verify` step there, and a folder on another drive.

**The build id** is 16 hex digits: the first 64 bits of the SHA-256 of these lines,

```
opfg build id 2
title <title id>
program <SHA-1 of the decompressed program that was recompiled>
3dsrecomp <git tree hash of external\3dsrecomp> (and a hash of uncommitted changes, if any)
compiler <first line of clang --version>
linker <the linker clang runs and its version, e.g. LLD 23.1.4>                                  (since round 26)
runtime msvc <version> sdk <version>, or: opfg <SHA-256 of the stand-alone compiler's own files>    (since round 26)
override <file name> <SHA-256 of the file, line ends as LF>     one per .c and .h, by name
```

**The stand-alone compiler** (round 26): `python -I tools\build\toolchain.py --out <folder>` makes a folder of clang, lld
and llvm-ar that needs nothing of Visual Studio or the Windows SDK, and `build.py --step recomp --llvm <folder>\bin
--out <another folder>` builds the library with it. Results and sizes: `LAUNCHER.md`, "The one compiler". Since
round 27 it is the normal compiler: `build.py` makes it in `build\toolchain` by itself, again when our files of it change.

Two libraries with one id were made from the same program by the same recompiler and compiler with the same
hand-written functions. It is in two places:

- **in the library**: an exported string, `opfg_build_id` (`GetProcAddress(library, "opfg_build_id")` gives
  a `const char *`). This is the one to compare when two players connect: it cannot be separated from the
  library;
- **beside it**: `<title id>.buildid`, JSON with `id`, the lines above as `made_of` (so a difference can be
  explained) and the SHA-256 of the `.dll`.

The `recomp` step is skipped when the library in the folder carries the id the present inputs give, and
builds again when it does not (an override changed, the pin moved, another compiler): a stale library is
never left in place. A checked example: a library with one pass-through override, built with `--out`, runs
the gate fight to the same memory as the plain one, and has another id.

**The shared library's id since round 18 (2026-12-09): `3f50c8dced23c0e8`**: the five files of `overrides\op-jp`
on `main` at `eef7e4e` (the rollback session's round 11: `opfg_net.c` writes the session's type byte 5 for a
team with an id 200..224, `opfg_cards.c` steps over the cards of ids below 500 on the VERSUS screen; the
`real-cards` subfolder is a variant and is not compiled in). It is the id the rollback session built from the
same files; verify: 0 mismatched. Before it: `2ee85c9538cc1488` (rounds 14 to 17).

**The shared library's id on 2026-12-03, round 13: `5903883352fa9b67`.** That is One Piece 1.1.0 with the
four files of `overrides\op-jp`: the three of the id before and the runtime session's `opfg_online.c` (Grand
Online open in the main menu and given to our own screen, decision 23: `docs\RUNTIME.md`, round 13 item 2);
verify 0 mismatched. Every checkout that plays against this one has to build with the same four files, and
its menu scripts press Down twice for VS Battle, the third entry of the main menu now.

The id before (2026-12-03, round 8): `60dc872eac335f25`. That was One Piece 1.1.0 with the
three files of `overrides\op-jp`: the rollback session's `opfg_link.h` and `opfg_net.c` as on `main` at
`5d0763c`, and the runtime session's `opfg_menu.c` (the main menu's entries as one list, decision 35:
`docs\RUNTIME.md`, round 8 item 3); verify 0 mismatched. Every checkout that plays against this one has to
build with the same three files.

The id before (2026-12-02, round 6): `a6159980de9dbe91`. That was One Piece 1.1.0 with
the two files of `overrides\op-jp` as they are on `main` at `6bf4b75` (`opfg_link.h`, `opfg_net.c`: round 5 of
the rollback session took the fix-up for script event `0x16` out; the link struct between core and library is
still version 4), verify 0 mismatched. It is the id the rollback session got for its own library. Earlier ids:
`f349c6181f58d961` (the overrides of `acaffb0`, rounds 4 and 5), `f72933f7c5522fcb` (the overrides of
`6f870ae`, link version 3: a core of `360b534` does not find that library's functions) and `d85471f46142341a`
(no overrides, round 3). Anyone who builds from this checkout with the pinned tools gets the
same id; it changes when a file in `overrides\op-jp` changes, and core and library have to be of one round.

What is **not** in the id: Zakuro. Two players also need the same Zakuro core (`docs\ROLLBACK.md`); that
is a version to compare beside this id. And the id says the inputs were equal, not that the `.dll` files are
byte for byte equal (the linker's output was not compared across machines).

**Hints are kept out.** 3dsrecomp adds entry points from `%APPDATA%\3dsrecomp\<title id>.hints`, a list a
player's own Zakuro writes of places it had to interpret. That would give each player a library of their
own, so the build runs 3dsrecomp with `APPDATA` set to an empty folder (`build\<game>\no-hints`). The list
our runs wrote (`build\op-jp\recomp\000400000018EA00.hints`, about 11,000 places, the 0.02 – 0.36 % still
interpreted) could become a tracked input later, the same for everyone; it is not used now.

Numbers of the checked build: 16,525 functions found, 92.5 % of the 3,816 KiB of text taken as code, 564 Thumb
functions, no CRO modules; 141,000 entry points; verify 5,000 functions and 52,300 runs of the native helpers,
0 mismatched.

### Two games: `--game op-jp` and `--game dbz-jp`

`GAMES` in `build.py` has two entries. `op-jp` is the default and the one everything above is about. `dbz-jp`
(round 17, Phase 3's first step) is Dragon Ball Z: Extreme Butoden, the Japanese game with its update 1.6.0:

    python -I tools\build\build.py --game dbz-jp --step images
    python -I tools\build\build.py --game dbz-jp --step recomp --no-overrides
    python -I tools\build\build.py --game dbz-jp --step verify --no-overrides
    python -I tools\build\drive.py <run> --game dbz-jp --frames 2400 --hw --dump 2399

It builds into `build\dbz-jp` (its own `game`, `code`, `recomp`, its own build id) and touches nothing of
`build\op-jp`. `--no-overrides`: the overrides in `overrides\op-jp` are One Piece's. What it reached and what
differs is in `docs\RUNTIME.md` under the Dragon Ball heading. (Step 2 of the
first runtime task, ExtremeFighters' recipe rebuilt on the Dragon Ball USA cart, was skipped back then: One
Piece booted and reached a fight on the first try.)

**Its play build** (round 19; online since round 20), `dist\Play Dragon Ball.cmd`:

    python -I tools\build\build.py --game dbz-jp --step recomp
    python -I tools\formats\build_english.py --op game\op-jp --dbz-jp game\dbz-jp --dbz-usa game\dbz-usa --out <D>
    python -I tools\formats\dbz_english.py --dbz-jp game\dbz-jp --dbz-usa game\dbz-usa --out <D>
    (move <D>\0004000000163C00 to build\dbz-jp\english\, delete <D>)
    python -I tools\build\make_play.py --game dbz-jp --english build\dbz-jp\english
    python -I tools\build\dbz_test.py

The first line builds the library with `overrides\dbz-jp` (the default now that the folder is there).
`make_play.py --game dbz-jp` writes `dist\dbz-jp\appdata` (One Piece's settings and keys, the English files,
and a new player's save: a headless first boot of 10,600 frames through the game's dialogs, its notice and
its messages about what the update unlocked, into the main menu) and the command file. `dbz_test.py` plays a
real game by script in a folder of its own (`work\opfg-runtime\dbz-test`) and checks the app's log; it does
not touch `dist\`.

**Online (round 20).** The library takes `overrides\dbz-jp\opfg_online.c` with the rest of the folder: the sixth
row of Dragon Ball's main menu opens our online menu (build id `f7ca11bad6c1c731` on this PC since round 21, with rollback's library 8; `d4fad7539472b7e3` before). Two real games
through the launcher's client and the project's server on 127.0.0.1, by script:

    python -I tools\build\online_test.py --game dbz-jp --client build\try-online\client --kinds casual-series

It also compares the state hashes the two games' sessions wrote, match by match (for One Piece too). The
first start of a build makes Dragon Ball's netplay save and states: two boots, 17,200 frames.

## The launcher's game (`OPFG_NET=1`)

Checked 2026-12-02 (round 5) with `python -I tools\build\link_test.py` (two real games on this PC, `opfg` at
`ed9f652`, and again at `ed55c04`; library `f349c6181f58d961`) and again in round 6 (`opfg` at `23efdab`,
library `a6159980de9dbe91`; parts `match`, `desync`, `gone`, `refuse`, and `match` once more through
`dist\Play One Piece.cmd`); the table says what was run. The launcher session played its own
Casual, rematch and lobby runs against the round 4 game (`docs\LAUNCHER.md`).

**How the launcher starts it.** Either way works, and every `OPFG_*` variable and every extra argument reaches
Zakuro:

- `cmd /c "dist\Play One Piece.cmd" [arguments]`, as `docs\LAUNCHER.md` 4.1 says. The file sets only `APPDATA`
  and `LOCALAPPDATA` (the play build's own data folder) and passes the rest of the environment on. **When
  `OPFG_GAME` is set** (the launcher always sets it) the file runs the game in the foreground, stays until the
  game ends and returns the game's exit code, so the `cmd.exe` the launcher started is a process to watch and
  to put into its job object; an exception's code (`0xC…`) comes through. Without `OPFG_GAME` (a double
  click) it starts the game and returns at once, as before. Run: `link_test.py --cmd` (exit code 0 after
  `quit`, `C000041D` after the test crash).
- or directly, to hold the game's own process:
  `external\zakuro\target\release\zakuro.exe build\op-jp\game\op-jp-base.cxi --recompiled build\op-jp\recomp`
  with `APPDATA=dist\op-jp\appdata` and `LOCALAPPDATA=dist\op-jp\appdata\local` (full paths). Useful
  arguments: `--data <folder>` (another data folder), `--mute`, `--fullscreen`, `--at x,y`, `--scale n`.

**What the game does with `OPFG_NET=1`** (patches 0009 and 0010, `crates\zakuro\src\link.rs`; without the
variable nothing changes). It needs `OPFG_CMD` and `OPFG_STATUS`; `OPFG_LOG` takes the log in place of
`zakuro.log`; `OP_NET_LOG` (with `{match}`) is given to the core as the session's log (one file a session: a
rematch goes on in the first match's file); `OPFG_INSTANCE` 2 and up is the second game of a one-PC test.
`%XX` in a command's values is decoded.

| Launcher | Game | Run |
|---|---|---|
| started | `booting`, then `ready` at the main menu | yes |
| `hold` | the session (if any) is ended, the state at VS Battle's character select is loaded, `ready at=select`. A `hold` that comes while the player is still picking there changes nothing; after a pick it gives a fresh select | yes, from the main menu and after a result |
| the player picks on the character select, comes to the stage select, moves its cursor (up, down) and presses A | `ready at=select picked=1` at that A: the pick is whole, team and stage. On the stage select only up and down reach the game; A is kept from it (the game would start an offline fight) and after it nothing gets through, so the game stays on the stage select | yes (scripted presses) |
| `start mode=battle side= local_port= remote= delay= seed= match= [time=] [stage=] [pick=] …` | with a pick made: `System::session_start` at once. On the select without a whole pick: `starting match=<id> picking=1` until the player has picked team and stage, or 30 s (`pick=<seconds>`) pass: then the team picked with the stage under the cursor, or with no team picked the first fighter alone. Then `starting match=` while the core says `Connecting` or `Loading`, `in_match match=`, and `result winner=1\|2\|0 p1_rounds= p2_rounds= match=` (one round a match, decision 21; 0 is a draw, decision 26) | yes: one game picked before the start, the other after it; `winner=1` on both, and a draw in round 4. The 30 s running out: no |
| `rematch [match=]` | on a result: `session_choose(Again)`, `starting`, `in_match`, `result` again with the same teams; with the session gone: a new session with the kept `start` | yes (the first way) |
| `park` | `session_end`, the hold state is loaded, `ready` | yes |
| `start mode=practice` | from the hold state by script into a training fight, `in_match match=practice` | yes (round 4) |
| `quit` | `session_end`, the window closes, exit code 0 | yes |
| the two simulations differ | `desync frame=N match=` on both | yes: game 2 flipped a bit before frame 300 (`OPFG_TEST_DESYNC`), both said `desync frame=330` |
| the other side goes | `disconnected match=` (decision 21: gone either way) | yes: game 2's process killed in the match, game 1 said it about 5 s later |
| the core refuses or fails | `error <the core's reason>` (another build, another start state, a team that is none, the fight did not load) | yes, a team that is none (`link_test.py --only refuse`: three fighters and two assists): both games said `error player 1's team is not one the game allows: 3 fighters leave room for 0 assists, 2 picked (…)`. The others: no |
| nobody answers a `start` for 20 s | `error no connection` | no |
| `ask id=<series>/<n> select= secs= opponent= me= ranked= wins= need= [match=] [choose=0] [them=] [waits=1] [default=] [test=<choice>]` | without `OPFG_MENUS`: taken and ignored (the launcher draws the menu after a match). With it (round 15, `LAUNCHER.md` 4.5): **the after-match menu**. After its `result` line the game keeps its own result screen for 6 s whatever comes (`hold`, `park` and `ask` are claimed at once and done when the 6 s are over). Then, with an ask, `hold` ends the session, leaves the game on its result screen and draws the menu over the top screen; the status is `ready at=select`. The player's row goes out on that line: `choice=rematch`, `choice=select` (the game loads its character select at once; `picked=1` after the pick) or `choice=leave` (kept for 3 s for the launcher's `park`, then the game goes to the online menu itself). A second ask line of the same id sets the clock and the other player's choice anew. When `secs` runs out the game writes nothing (the launcher answers with `default`). `test=` answers by itself a second after the menu came up. A LEAVE after another choice goes out as the ask `leave` in `ask.txt` | yes: `online_test.py` (round 15): a Casual series and a Ranked set |
| `start … again=1` (a series' next match) | this side plays its last team on its last stage again, straight to the fight from wherever it is (the result screen under the menu). Without `again=1`: a game that is still on the result screen goes to its character select first, `starting match=<id> picking=1`. A launcher whose `ask` has no `match=` (one from before round 15) is taken as not saying `again`: then the game goes by the player's own choice (REMATCH: the last team; CHARACTER SELECT: the pick) | yes, both ways: `online_test.py` with the launcher's client of round 15 and with the one before |
| started with `OPFG_MENUS=1` (the launcher's menu contract, `LAUNCHER.md` 4.5) | `away` at the main menu, `ready` only while our online screen is up (Grand Online chosen), `away` again after B; a `start` sent while `away` is answered `away` and not taken | yes: `link_test.py --only online` (round 13) |
| `OPFG_MENUS=1`: the online menu (round 14, `LAUNCHER.md` 4.5) | while our screen is up the game reads `<session>\ui.json` five times a second and draws it; a file missing or without a new `t` for 5 s: the screen says the launcher is not answering, B only. A choice goes out as one line in `<session>\ask.txt` (`ask n=<count> <verb> key=value`, the next only once the launcher has taken the file): `queue kind=casual` or `ranked` with `mode=battle`, `cancel`, `accept`, `decline`, `leave`, `set key=<key> value=<value>` | yes: `link_test.py --only menu` against a made-up launcher, `online_test.py` against the launcher's client |
| CASUAL or RANKED chosen | the `queue` ask, the character select state at once, `ready at=select` (`picked=1` after the stage); the search's state is drawn over the top screen there. `queue.state` `found`: a box takes the pad, A writes `accept`, B `decline`. B out of the select (to the VS menu): `cancel`, the online menu again, `ready`. The queue `idle` there for 3 s with no series: back to the online menu by itself | yes, both tests |
| `hold` while `ready` on the online menu | the select, `ready at=select`; `park`: the main menu with the online menu up, `ready` | yes |
| LOBBIES chosen (round 16, step 7; `LAUNCHER.md` 4.5 as of the launcher's round 10) | the ask `lobbies` (again every 45 s while the list is looked at) and the list from `ui.json` `lobbies.list`, its first row CREATE LOBBY. CREATE LOBBY: the rows of `lobby_options`, stepped with left and right; CREATE writes `lobby_create <key>=<value> …`, and with `private=On` first asks for four digits on the pad (up and down per digit, left and right between them), sent as `password=`. A on an `open` lobby: `lobby_join code=<code>`, on a `locked` one the digits first; `lobbies.join` `refused` `password` brings the digits back (a second refusal that reads the same counts after 2.5 s), the other reasons a line on the list. While `ui.json` has a `lobby` the menu is **the room**: the members with their wins, the launcher's sentence and last event, the rows of `lobby.actions`. `ready` there writes `lobby_act what=ready` and loads the character select at once (`ready at=select`; the line at the top right says what the room waits for, then the countdown); B out of the select writes `lobby_act what=unready` and the room is back; every other row writes `lobby_act what=<key>`. The match's `start` comes on the select with `pick=`. After the result the `ask … lobby=1` is the after-match menu with BACK TO ROOM as its third row (`choice=leave`); `park` brings the room back. A launcher without the `pick` object in `ui.json` (before its round 10) keeps LOBBIES grey: LOBBIES NEED A NEWER LAUNCHER | yes: `online_test.py --kinds lobby,lobby-private` with the launcher's client of its round 10; the pages themselves by unit tests and drawn pictures, not seen in the window |
| started with `OPFG_ONLINE_OPEN=1` too | the online menu opens by itself once the main menu stands: `booting`, `away`, `ready` | yes: `link_test.py --only open` |
| `watch=1`, `mode=training`, anything else | `error bad command …`; a `start` away from the hold point: `error not at the hold point` | no |
| the game dies | the last line of the log is `crash: <code> at <module>+<offset> on thread <id>` (an exception nothing handles), or `crash: panic at zakuro+0x0 …` (a panic); the exit code is the exception's | yes: `crash: C0000005 at zakuro.exe+0x…`, exit code `C000041D` (the test's fault is inside a window callback) |

What it does with the keys of `start`: `side`, `local_port`, `remote`, `delay`, `seed`, `time` (the clock's
count, 0 or absent = 99) and `match` go to the core; `stage=<n>` (a test key: the stage's id, 0 to 14, which
is its place in the stage select's list; it goes before the player's choice) too. `rounds` is carried and ignored, `seed` of a `rematch` is not used (the
core makes the next seeds). `save=`, `build=`, the names, the ranks and `feed=` are read and not used:
the game makes the netplay save itself (below), the core compares the build ids in the greeting. `p1=` / `p2=`
are test keys that name the local side's team as the core reads it (`500+501+502/523+524`); a start that has
one does not wait for a pick.

**The pick** (decision 18) is the player's own: on the character select the launcher's `hold` put the game on,
they pick their team, say Yes to "Go with these members?" and arrive at the stage select; the core notes the team
there (`session_pick`). **One select** (round 16): that screen is VS Battle's, which goes round a second time for
the CPU's team. Its update decides that in its step 4 from one byte of the select's object, "which team is being
picked" (`*0x005269C8 + 0x25A`; the engine-map session's note of 2026-12-04, `engine-charsel-flow.md`): the app
writes 1 there in the first frame of the closing that follows the Yes (step byte `+0x248` = 6, at least 120
frames long), and the game takes its own "both teams done" way to the stage select. No library change, so the
build id and the harness are as they were; the states' own making still goes through both selects (its script is
unchanged, so the start state is the same bytes).

**The pick's clock** (round 16). A `start` that finds the player still picking waits `pick=<seconds>` (60 without
the key) and says `starting … picking=1`; the seconds left are drawn in the line at the top right (PICK YOUR
TEAM, then PICK THE STAGE). When they run out: on the stage select the stage under the cursor is taken; right
after the Yes the game's own way to the stage select is waited for (six seconds at most), so a confirmed team is
never dropped; on the character select **what stands in the slots is the team** (the select's pick, five ids at
`*0x005269C8 + 0x250`, read as its commit would lay them out) with the first stage; only with empty slots it is
the first fighter alone. The side that is ready first waits in the session's connecting state with the game
standing still: the line says `<NAME> IS PICKING` with the launcher's clock (`pick` in `ui.json`) or CONNECTING
TO `<NAME>`, and `error no connection` comes 20 s after the other is known to have picked (90 s when the
launcher does not say). `link_test.py --only clock` runs the three ends with two real games.

**The stage** (round 6) is picked on that stage select: up and down move through the list of fifteen, A says
"this one". The app reads the stage from the game's memory: the stage select's screen object (`*0x00526A58`)
has the cursor's row on the screen in byte `+0x240` and how far the list is scrolled in byte `+0x241`; their
sum is the stage's id. Checked by letting A through in a test build: the game then writes that same number into
the object's byte `+0x251`, which its exit takes (`docs\engine\TEAMS.md`), with the cursor on 0, 2, 7 and 14
(up from the top wraps to the last). Left, right, L and R change nothing there. Every player picks a stage, since
nobody knows at that moment who will host; the app gives its player's stage to the core, and the core takes
**side 1's (the host's)** for the match and carries it to the guest in the greeting. Run: `link_test.py`, game 1
(host) chose stage 2 and game 2 stage 1; both cores' logs say `stage: 2`. Not looked at: the picture (that the
fight is drawn on that stage), and a stage id above 14 (a wrong byte read as 18 in a first try gave `error the
fight did not load in 3600 frames`: neither the app nor the core checks the number).

**Its own save and its kept states.** A match loads a state over the running game and the game writes its
save at the result, so the launcher's game never plays on the player's save. Under `<data>\netplay\<title id>\`
(`dist\op-jp\appdata\zakuro\netplay\000400000018EA00\`) it keeps:

- `user\` (`user-2\` for a second game on one PC): the save folder it plays on;
- `hold-<key>.state`, `select-<key>.state`, `start-<key>.state`: the main menu (frame 2030), the character
  select of VS Battle (2450) and versus CPU's stage select (3400, the start of every match: decision 18);
- `online-<key>.state` (round 14): the main menu with the cursor on Grand Online (frame 2058), what a game with
  `OPFG_MENUS=1` goes back to from a search or a match, our online menu over it;
- `save-<key>\`: the netplay save as it was when the start state was made; it is put back before every session.

**The game makes them itself on its first run for a build**, the way `net.py start` does with the harness, on
the fixed clock of the harness (`3900000000000`), with the name `Player` and one fixed console id:

1. a first boot on an empty save, 1,500 frames with `400:A,520:A,640:UP,700:A`: the game writes its first save;
2. **the netplay save** is made of that file in place: every fighter and assist unlocked, no first-boot
   dialogs, the save's random number fixed (decision 25; the same changes as `tools\save\mksave.py`, written
   again in the app because a player has no Python). `link_test.py` compares the kept save with `mksave.py`'s
   own expected SHA-256 (`9b8eaed0…9b42`): equal;
3. the game boots again on it with `1560:START,1800:START,2040:DOWN,2060:DOWN,…,3070:A` to the stage select, and the
   three states are saved on the way.

It runs as fast as it goes (8 s for one game here, a quarter of a minute for two at once; the status stays
`booting`), and **nothing of it is seen or heard** (round 16): the window shows a dark cover with the one line
GETTING ONLINE PLAY READY in the menu's look, the game's picture is not presented and its sound is thrown away
(the same for a game that waits for another's states, and for the walk into training: GETTING PRACTICE READY).
**The states are kept from start to start**: a start that finds them is at the main menu in half a second.
`OPFG_NETPLAY_DIR=<folder>` puts them somewhere else than `<data>\netplay` (for a game whose data folder is made
anew each time: `try_online.py`). `<key>` is a hash of the library's
build id, the program file, the game's own file (round 16) and the files of the mods folder: a new build, a new
Zakuro or another English makes new states, and the old ones are deleted. The kept save's files are summed when
it is kept (`save-<key>.sum`) and a start that finds another sum makes everything again. The 3D slider is 0 for a
launcher's game whatever the settings say (round 16; it lies in memory the greeting hashes: the rollback
session's `rollback-kept-states.md` has what is and is not in a state). Two players' start states have to be the same (the greeting
compares a hash of memory): they are when both have the same library, the same Zakuro, the same mods (so
**the same English**), the same renderer setting and system language. That two different PCs get the same
state is not tested (one PC here). About 29 MB on disk.

**Which settings a started game reads.** Zakuro reads `%APPDATA%\zakuro\settings.toml` and nothing else;
`--data <folder>` moves the saves, the mods, the states and the log, **not the settings**. Whoever starts the
game with a data folder of its own (a test, a launcher) has to set `APPDATA` so that the player's settings are
found, or go through `dist\Play One Piece.cmd`, which sets it to the play build's. The game says in its log
which file it read: `settings: <file> layout=<x> wide=<y> scale=<n>`. `link_test.py` and `online_test.py` fail
when a game they started did not run with the play build's `layout` and `wide`.

**For tests** (round 14). With `OPFG_TEST_KEYS=1` the launcher's game also takes `<session>\keys.txt`: one line,
`keys seq=10:DOWN,40:A` (frames from now, as the `keys` command), claimed by renaming it to `keys.txt.taken`, so
a test presses the player's buttons without writing into the launcher's `cmd.txt`. `OPFG_TEST_INPUT=<script>`
does the same for a game started **without** the link, by the game's frame from its start (a script as
`ZAKURO_INPUT` of the harness): `link_test.py --only plain` tries the play build's own path with it.
`link_test.py --only client --client <folder of OPFGOnline.exe>` (round 17) is the game opened alone with a
client installed: a `client.txt` of the test's own through `OPFG_CLIENT_FILE`, Grand Online pressed, the client
started by the game and its menu served, B and the player's own game back, a second visit on the same client,
and the client gone with the game. `link_test.py --only cards` (round 17) is the second card's button in a
session of two games, two fighters a side: each side presses `CARD2` four times and must have gone to its second
fighter and back twice, with the same result on both.
`link_test.py --only select` (round 18) is the game alone into VS Battle on a new save: the character select
and the stage select with the app's own list beside the top screen (the log says the arrangement and what the
list shows at every press), the game's message box, Y for the crews, both picks, the stage, the fight.
`python -I tools\build\online_test.py --client <folder of OPFGOnline.exe>` is the check of steps 5 to 7: the
launcher's server on 127.0.0.1 (port 7957), two of its clients without a window, two real games. `--kinds`
takes `casual` and `ranked` (one match from the game's own menu, then LEAVE on the after-match menu; round 14's
check with the menu added), `casual-series` (match, REMATCH by both, CHARACTER SELECT and another fighter, LEAVE),
`ranked-set` (a set to its end: after each match the loser chooses, the winner has no say; with a launcher that
writes `pick` the one who kept its team must have seen that the other still picks), `lobby` (A creates a lobby
from the menu, B joins it from its list, READY, back from the select and READY again, the match with the pick's
clock, the lobby's after-match menu, REMATCH by both, BACK TO ROOM, both leave) and `lobby-private` (Private On
and four digits picked on the pad; B picks a wrong password, is refused and asked again, then the right one; a
match, BACK TO ROOM, leave) and `lobby-cases` (round 17, what `lobby` leaves out: one side picks 30 s late
while the other waits on the launcher's `pick` and does not give up; CHARACTER SELECT by both after the match
and other fighters; nobody presses on the after-match menu until its clock is out; the other player's game and
client closed under that menu); the default is the two long ones of steps 5 and 6. `--exe` and `--recomp` take
another `zakuro.exe` and another library's folder, `--launcher` another checkout for the server and the
launcher's `e2e.py` (`docs\RUNTIME.md`, rounds 14 to 16). A test's key script also knows `CARD2` and `CARD3`, the buttons of the
second and third card (`keys seq=500:DOWN,503:DOWN+RIGHT,506:RIGHT,509:CARD2`; asked for by the rollback
session).

**Not there yet.** Something on the screen that says "stage chosen, waiting" after the A on the stage select
(the game just stands there). Assists in a pick made by script (the played match was one
fighter against one; the core's pair runs have teams with assists). Spectating (`watch=1`, `feed=`), online
training and the names over the health bars. Going back from the stage select to change a pick (a new `hold`
does it). Pausing the game, its menu (Esc), fast forward and loading a state by key are not blocked during a
session; any of them breaks it. Pictures of the played match: the screen was off or locked when it ran, and a
window capture then gives a blank picture, so that run is known from the status lines and the core's log only.

## Driving the game without a window

`tools\build\drive.py` (its header lists every option) wraps Zakuro's harness
`external\zakuro\crates\zakuro-core\examples\boot.rs`, which is steered by environment switches (`ZAKURO_INPUT`,
`ZAKURO_DUMP_AT`, `ZAKURO_SAVE_AT`, `ZAKURO_LOAD`, `ZAKURO_WAV`, `ZAKURO_DUMP_MEM`, `ZAKURO_RECORD`/`REPLAY`, …;
search that file for `ZAKURO_`). The driver adds: the update and the library, a **fixed start clock**
(`ZAKURO_CLOCK`, without it two runs differ), a save folder of its own (`work\opfg-runtime\data`; give
`--data <folder>` for another, a new folder is a first boot), `a-b:BUTTON` to hold a button, and PNGs with a labelled contact
sheet instead of raw PPM dumps. It opens no window and plays no sound. Software drawing is the default
(about 15 ms a frame); `--hw` draws on the GPU (about 0.5 ms a frame).

From a fresh save folder to a fight (checked; frames are harness frames from boot):

```
python -I tools\build\drive.py fight --hw --frames 4700 --dump-every 100:3600 --data work\opfg-runtime\data_fight --input 400:A,520:A,640:UP,700:A,1560:START,1800:START,2040:DOWN,2060:DOWN,2100:A,2280:A,2460:A,2520:START,2640:A,2880:DOWN,2920:A,2980:START,3070:A,3420:A,3540:A --input 4240-4290:RIGHT,4296:Y,4308:Y,4320:Y,4332:X,4344:X,4360-4400:RIGHT,4410:Y,4422:Y,4434:Y,4446:X,4458:A
```

| Frames | What is on screen | Input |
|---|---|---|
| 400 – 700 | three first-boot dialogs about the demo's save data | `A`, `A`, `UP` then `A` (answer "no") |
| ~800 – 1500 | piracy warning, Bandai Namco, Arc System Works, CRIWARE | |
| 1560, 1800 | opening movie, then the title screen ("Ver. 1.1.0") | `START` skips the movie, `START` again enters |
| 2040 – 2100 | main menu | `DOWN`, `A`: VS Battle |
| 2280 – 2460 | VS menu | `A`, `A`: against the CPU, normal |
| 2520 – 3070 | character and support select | the six inputs from 2520 to 3070: ends with Luffy against the CPU's Zoro |
| 3420, 3540 | stage select, then the VERSUS screen | `A`, `A` |
| ~3660 – 4200 | fight intro, READY (4140), FIGHT (4200) | |
| 4240 on | the fight | the second `--input` line: walk, punch, jump |

`--save 2030:menu.state` and `--load menu.state` (also 3400 at the stage select, 4236 just after FIGHT) cut
the wait; a state file is 9 to 12 MB of game memory, so it stays in `work\`.

## Our changes to Zakuro and 3dsrecomp: a patch series

**Nothing in Zakuro or 3dsrecomp had to be changed to pass the Phase 0 gate**, and 3dsrecomp is still
unchanged. The image carving above is ours and outside their trees. Zakuro now carries the series below:
**one Zakuro for everything** (play build, driver, sync test), branch `opfg` in `external\zakuro`.

| Patch | From | Touches | What it does |
|---|---|---|---|
| `0001-Top-screen-with-the-bottom-one-inset-…` | runtime | the app (`zakuro`: `lib.rs`, `settings.rs`, `input.rs`, `gamepad.rs`) and the screen arrangement in `zakuro-gpu\src\backend\mod.rs` | a screen arrangement `top_inset` (top screen fills the window, the bottom one at 30 % height over its lower right corner, F10 hides it), and `[[touch_buttons]]` in the settings: a key, a controller button or a push of the right stick holds a touch on a spot of the bottom screen. Two unit tests. Off unless the settings ask for it |
| `0002-OPFG-harness-switches-for-determinism-tests` | rollback (`dceebbe`) | `zakuro-core\examples\boot.rs` | the harness switches of `docs\ROLLBACK.md` (`ZAKURO_RECORD`, `ZAKURO_PLAY`, `ZAKURO_HASH…`, `ZAKURO_WATCH`, `ZAKURO_POKE`, `ZAKURO_MAPS`) |
| `0003-OPFG-rollback-checkpoints-going-back-silent-…` | rollback (`c902dac`) | `zakuro-core` (`rollback\`, `memory\`, `lib.rs`, `state\`), `zakuro-gpu` (`lib.rs`, `state.rs`, `raster.rs`), the harness | checkpoints by written pages, going back, frames run again without output, the sync test (`OPFG_SYNCTEST`); all of it idle unless switched on. `docs\ROLLBACK.md`, "What changed in Zakuro" |
| `0004-OPFG-the-game-s-network-fight-fed-by-the-host-…` | rollback (`f27f462`) | `zakuro-core` (`rollback\net.rs`, `link.rs`, `regions.rs`, `checkpoint.rs`, `lib.rs`, `loader.rs`), `Cargo.toml`, the harness | the game's own network fight fed by the host through the library's `opfg_link`, sessions with rollback over the session layer (`netplay\session`); `docs\ROLLBACK.md` round 3 |
| `0005-OPFG-matches-of-a-session-…` | rollback (`a196386`) | `zakuro-core\src\rollback\net.rs`, `lib.rs` | the end of a match, another from the kept start state, leaving |
| `0006-OPFG-the-session-layer-from-netplay-session-…` | runtime | `Cargo.toml` | the `opfg-session` crate is taken from `..\..\netplay\session`, which from `external\zakuro` is this repository's own copy in any checkout |
| `0007-OPFG-a-session-the-app-starts-watches-and-ends-with-…` | rollback (`aec98b0`) | `zakuro-core\src\rollback\` (`net.rs`, `link.rs`, `checkpoint.rs`), `rollback.rs`, the harness | the call for the front end (`System::session_start`, `session_state`, `session_choose`, `session_end`, `session_pick`), the greeting that carries the fight, own role on each side, link struct version 4; `docs\ROLLBACK.md` round 4 |
| `0008-OPFG-the-test-fault-for-a-desync-flips-its-bit-every-…` | rollback (`470c709`) | `zakuro-core\src\rollback\net.rs` | the harness's test fault for a desync |
| `0009-OPFG-the-game-side-of-the-launcher-s-link` | runtime | the app (`zakuro`: `link.rs` new, `lib.rs`, `report.rs`) | with `OPFG_NET=1`: `status.txt`, `cmd.txt`, the log to `OPFG_LOG`, the `crash:` line, the kept states, a session through the core's call ("The launcher's game" above). Two unit tests. Idle without the variable |
| `0010-OPFG-the-launcher-s-game-on-the-netplay-save-waiting-…` | runtime | the app (`link.rs`, `lib.rs`) | the netplay save made in the app (two boots), `hold` and the pick (`picked=1`, `picking=1`), `%XX` decoded, a test's key presses. Four unit tests in `link.rs` now (run: pass) |
| `0011-OPFG-a-team-outside-the-game-s-own-rule-is-refused-…` | rollback (`8d8ed57`) | the core (`rollback\net.rs`) | `Team::check`: three columns, each one fighter or two assists (decision 24); both sides refuse with the same words when the greetings are in. The judge's word and the fighters' life in the session's log |
| `0012-OPFG-a-hashed-range-that-hangs-off-a-null-pointer-…` | rollback (`f58ad9d`) | the core (`rollback\regions.rs`) | between two fights the state hash read unmapped pages through a null pointer (the 153 warnings at a rematch); such a range is empty now |
| `0013-OPFG-after-a-correction-the-corrected-sound-takes-…` | rollback (`015e36f`) | the core (`rollback\net.rs`) | the step in the sound after a correction is taken back over 128 samples (`OPFG_TEST_SEAM=0`: not); corrected frames that sounded different are counted; `OPFG_TEST_SOUND` writes the samples for `net.py sound` |
| `0014-OPFG-the-stage-the-player-chooses-on-the-game-s-own-…` | runtime | the app (`link.rs`) | on the stage select only the cursor moves, A ends the pick; the stage's id read from the screen object goes into `SessionSetup.stage` ("The launcher's game" above) |
| `0015-OPFG-the-sound-ends-and-starts-w-o-a-step-when-a-…` | runtime | the app (`audio.rs`) | the sound queue's last 128 samples go quiet and it comes back in as slowly; running dry in a tick that gave no sound is not counted as falling behind. Two unit tests, two of upstream's adjusted for the fade ("The sound in a tick that waits" in `docs\RUNTIME.md`) |
| `0016-OPFG-no-screen-inside-the-other-the-arrangement-foll…` | runtime | the app (`scene.rs`, `lib.rs`, `settings.rs`) and `zakuro-gpu\src\backend\mod.rs` | the arrangement `follow` (what `top_inset` in a settings file now means): the app reads the game's scene after every frame and shows a fight on the top screen alone, a menu and the pause menu on both screens side by side; the inset of patch 0001 is gone; on the title, confirm goes on as START does. Four unit tests. `docs\RUNTIME.md`, round 7 item 2 |
| `0017-OPFG-the-last-frame-run-again-keeps-the-game-s-drawi…` | rollback (`6b94f28`) | the core (`rollback\`, `lib.rs`), the harness | the newest frame a correction runs again keeps the game's drawing: no black picture after a correction (`OPFG_TEST_SHOW=skip`: the old way). `ZAKURO_SCREEN_LOG` in the harness for the count. `docs\ROLLBACK.md`, "The flicker after a correction" |
| `0018-OPFG-a-session-runs-every-frame-again-with-the-game-…` | rollback (`c990700`) | the core (`rollback\net.rs`) | a session runs every frame again with the game's drawing on, so no earlier picture comes back after a deep correction (`OPFG_QUIET=link`: skip it in all but the last, for a PC that needs the time). This changes decision 13 |
| `0019-opfg-our-fight-HUD-over-the-top-screen-teams-life-as…` | runtime | the app (`hud.rs`, `lib.rs`, `examples\hud_picture.rs`) | our fight HUD: while a fight is on and the bottom screen is not shown, each team's fighters (life, who is in play), assists (can it be called, its wait running down, its cost) and gauge as plain boxes under the game's bars. Read only. Four unit tests; `tools\build\hud_picture.py` composes it over a harness picture. `docs\RUNTIME.md`, round 8 item 2 |
| `0020-OPFG-the-main-menu-on-the-top-screen-alone` | runtime | the app (`scene.rs`) | the main menu's scene shows the top screen alone in the arrangement `follow`; with the library's `opfg_menu.c` Up and Down walk every entry there. One unit test widened |
| `0021-OPFG-a-card-s-button-the-switch-alone-an-assist-afte…` | runtime | the app (`cards.rs`, `lib.rs`, `settings.rs`, `input.rs`, `gamepad.rs`, `link.rs`, `hud.rs`) | a touch button with `card = 2` or `3` is that card's button in a fight: the switch alone on a fighter's card, an assist after a quarter circle on a card of assists (forward the upper, back the lower), nothing alone there. The HUD draws a line under the assists of one card; the log names calls, switches and the gauge going down. Seven unit tests. `docs\RUNTIME.md`, round 9 item 2 |
| `0022-OPFG-the-fight-HUD-shows-the-members-faces-from-the-…` | runtime | the app (`faces.rs`, `hud.rs`, `lib.rs`, `examples\hud_picture.rs`) | the HUD's second version: a fighter's plate shows the face of the game's own life bar, an assist's square the head of its card, read from the RomFS of the player's own game image when the fight's HUD comes on (nothing of the game is in the patch; a plain box where the game has no such file); LT and RT, letters of our own, under the local side's second and third card; the log names the teams and how many have a face. Six unit tests more (88). `docs\RUNTIME.md`, round 10 item 2 |
| `0023-OPFG-a-wider-view-of-the-top-screen-s-scene-off-by-d…` | runtime | the GPU (`raster.rs`, `raster\hardware.rs`) | a trial, off by default: with `ZAKURO_WIDE=426.67` (or `set_top_view`) every draw to the top screen is squeezed along the screen's width, so its 400 pixels hold a scene 426.67 wide, to be shown 16:9 by `top_shape`; a cover (the game's fade) keeps its place. The picture only: no byte of the game's memory changes. One unit test. `docs\RUNTIME.md`, round 11 |
| `0024-OPFG-the-setting-wide-a-fight-of-One-Piece-shows-16-…` | runtime | the app (`settings.rs`, `scene.rs`, `hud.rs`, `lib.rs`) | the setting `wide` (off by default): the fight's own scene is drawn with the wider view of 0023 and shown 16:9, the menus, the VERSUS screen, the loading, the result and the pause as before; the window sized for 16:9; our HUD on the middle 400. Two unit tests more (90). `docs\RUNTIME.md`, round 12 item 1 |
| `0025-OPFG-the-wider-view-what-goes-from-side-to-side-of-t…` | runtime | the GPU (`raster.rs`) | the rule for covers of 0023 takes what is at or past both sides of the console's screen (it asked for 1 % past them): one of READY's two black bands ended 13 units short of the wider view's side. `docs\RUNTIME.md`, round 12 item 2 |
| `0026-OPFG-the-log-says-when-the-fight-s-objects-exist-and…` | runtime | the app (`lib.rs`) | two lines of the log, `the fight's objects exist` and `are gone`: what the wide view goes by. `docs\RUNTIME.md`, round 12 item 3 |
| `0027-OPFG-Grand-Online-opens-an-online-screen-of-ours-awa…` | runtime | the app (`online.rs`, `lib.rs`, `link.rs`, `scene.rs`, the example `online_picture`), `Cargo.lock` (`serde_json`, which the GPU crate already used) | Grand Online of the main menu opens our own screen over the top screen, B closes it; with `OPFG_MENUS=1` the launcher's game says `away` at the main menu and `ready` while the screen is up; the first drawing of the online menu from the launcher's `ui.json`, by the example only; the menu script presses Down twice for VS Battle. `docs\RUNTIME.md`, round 13 items 2 and 3 |
| `0028-OPFG-the-online-menu-behind-Grand-Online-the-launche…` | runtime | the app (`online.rs`, `link.rs`, `lib.rs`, `scene.rs`, the example `online_picture`) | the real online menu (step 4 of `ONLINE-IN-GAME.md`, look A): `ui.json` read and drawn, the pad, the asks in `ask.txt`, the search on the game's own character select with the MATCH FOUND box, back to the menu from a search and after `park`, the kept state `online`, the after-match `ask` answered by itself, the screens for no launcher and a silent one, `OPFG_ONLINE_OPEN`, and the test channels `keys.txt` and `OPFG_TEST_INPUT`. `docs\RUNTIME.md`, round 14 |
| `0029-OPFG-the-online-menu-s-letters-are-the-game-s-own-re…` | runtime | the app (`font.rs` new, `online.rs`, `lib.rs`, the examples `font_table` new and `online_picture`) | the menu's letters are the game's own layout font, read from the player's game at run time; launcher words cut to their box by the width drawn. Format and reference reader: the formats session's `docs\formats\FONT.md` and `tools\formats\fontref.py` |
| `0030-OPFG-the-online-menu-two-lines-that-did-not-fit-in-t…` | runtime | the app (`online.rs`) | the note on LOBBIES shortened, no dots beside the line that calls for a pick |
| `0031-OPFG-a-run-w-o-settings-is-never-the-bottom-screen-u…` | runtime | the app (`settings.rs`, `lib.rs`) | the default arrangement is `follow` (Zakuro's own is `stacked`, the bottom screen under the top one): a run without a settings file, and a file without the line or with a value that is none, never stacks the screens. One line of the log at start, `settings: <file> layout=<x> wide=<y> scale=<n>` (with `(not there: the defaults)` after the file's name when there was none), which the tests read. `docs\RUNTIME.md`, round 14, "The test windows" |
| `0032-OPFG-the-after-match-menu-in-the-game-the-game-s-own…` | runtime | the app (`online.rs`, `link.rs`, `lib.rs`, the example `online_picture`) | step 6 of `ONLINE-IN-GAME.md`: after a result the game keeps its own result screen for six seconds, then draws the after-match menu (REMATCH, CHARACTER SELECT, LEAVE, the score, the next match, the other player's choice, the time left) from the launcher's `ask` line and answers on its status line; `start … again=1` plays the last team again straight from there. A press on one of our menus asks the library for the game's own menu sound through the byte `0x00526A03` (played by the override of `0x001F70C8` in `overrides\op-jp\opfg_online.c`). A test's key script knows `CARD2` and `CARD3` (asked for by the rollback session). `online_picture` draws the after-match menu (`after=`) and reads the letters from the game's image (`game=`). `docs\RUNTIME.md`, round 15 |
| `0033-OPFG-one-character-select-the-pick-s-clock-the-prepa…` | runtime | the app (`link.rs`, `online.rs`, `lib.rs`, the example `online_picture`) | round 16, the owner's three quirks. **One select**: the byte `*0x005269C8 + 0x25A` is written 1 in the first frame of the closing after the Yes, so VS Battle's select does not go round again for the CPU's team (the engine-map session's variant B; no library change). **The pick's clock**: `start … pick=<secs>` (60 without the key), the seconds drawn in the select's line; when they run out a confirmed team waits for the stage select, a half-built team is read from the slots (`+0x250`), only empty slots give the first fighter alone; the side that is ready first shows `<NAME> IS PICKING` from the launcher's `pick` object and does not time out while the other picks. **The preparation**: a cover with one line and no sound while a script of the link runs the game or a game waits for states. **Kept states**: `OPFG_NETPLAY_DIR`, the game file in the key, the kept save's sum, the 3D slider 0 for a launcher's game (the rollback session's two asks). `docs\RUNTIME.md`, round 16 part 1 |
| `0034-OPFG-lobbies-in-the-game-the-list-create-a-private-o…` | runtime | the app (`online.rs`, `link.rs`, `lib.rs`, the example `online_picture`) | step 7 of `ONLINE-IN-GAME.md`: the LOBBIES row opens the list, CREATE LOBBY with the launcher's option rows, a private lobby's four digits picked on the pad, JOIN, the room (members, the `actions` rows), READY to the character select and back, the lobby's after-match menu (BACK TO ROOM). The waiting side's log says once that the other still picks. `online_picture` draws the lobby pages (`page=lobbies|create|password|join|room`). `docs\RUNTIME.md`, round 16 part 2 |
| `0035-OPFG-the-fight-s-record-in-a-session-s-log-a-fight-b…` | rollback (`6c9343a`) | the core (`rollback.rs`, `rollback\net.rs`, `rollback\regions.rs`) | a fight being taken down is not compared: ranges that hang off the same pointer count together, so the object manager freed a frame later on one console no longer ends a fight in `desync` in place of its result; a desync names the ranges (`# DESYNC:` lines, `name=address:length:hash`); the fight's record line `f 1 build=… start=… stage=…` in the session's log. `docs\ROLLBACK.md`, round 8 |
| `0036-OPFG-the-second-card-s-button-on-a-team-of-two-is-th…` | runtime | the app (`cards.rs`) | round 17, `STATUS.md` decision 84: a card's button means that card's fighter, and when that fighter is the one in play it means the first card (touch action 1). On a team of two the one button goes there and back; on a team of three the two buttons are always the two fighters not in play. In the recogniser, before the input word is made, so both sides of a session see the same word. The log says `the switch to its fighter` or `its fighter is in play, the switch to the first fighter` |
| `0037-OPFG-the-game-opened-alone-starts-the-online-client-…` | runtime | the app (`alone.rs` new, `lib.rs`, `link.rs`, `online.rs`) | round 17, `LAUNCHER.md` 4.8: the game opened without a launcher reads `client.txt`, starts `OPFGOnline.exe --attach` on Grand Online, shows the cover while it comes up and is its game from `ready` on; B gives the player's own game back (a state kept in memory); no client installed: NEEDS THE LAUNCHER as before. `OPFG_CLIENT_FILE` for tests |
| `0038-OPFG-a-fight-played-from-a-feed-of-both-players-word…` | rollback (`82b0f81`) | the core (`rollback.rs`, `rollback\net.rs`, `rollback\feed.rs` new, `lib.rs`) and the harness | round 18: watching and replays (`System::watch_start`), a session's log ends with an `e` line, the greeting and the record line say what the start state is made of (`mods=`, `3d=`), so two games with other mods folders end with a sentence that says so. `docs\ROLLBACK.md`, round 9 |
| `0039-Harness-a-replay-counts-frames-from-its-run-s-first-…` | rollback (`41e82ae`) | the harness (`examples\boot.rs`) | a replay started from a state asks its recording for the right frames. Nothing of the app |
| `0040-Rollback-the-team-rule-takes-the-library-s-own-ids-o…` | rollback (`76adc7b`) | the core | the team rule reads the library's `opfg_ids`; One Piece's ids are the default. Needed for a Dragon Ball session |
| `0041-rollback-the-team-rule-takes-several-ranges-of-ids-t…` | rollback (`4d3dc15`) | the core | `opfg_ids` may name several ranges a kind. Needed for the Dragon Ball library with the link |
| `0042-OPFG-the-character-select-and-the-stage-select-w-the…` | runtime | the app (`select.rs`, `names.rs` new; `scene.rs`, `lib.rs`, `online.rs`), `zakuro-gpu` (`ScreenLayout::TopBeside`), the picture example (`list=`) | with `layout = "follow"` the character select and the stage select show the top screen with the bottom screen's list drawn by the app beside it; the bottom screen is not shown. Names from the game's message table at run time. `Y` is the key for the game's Crew button |
| `0043-OPFG-the-game-says-what-the-launcher-pairs-on-state-a…` | runtime | the app (`link.rs`) | every `ready…` and `away` line of `status.txt` ends with ` state=<16 hex> mods=<16 hex or none>` (`docs\LAUNCHER.md` 4.4): the start state's hash of the session's greeting, kept as `start-<key>.token` beside the states, and the mods folder's hash |
| `0044-OPFG-two-hooks-for-a-test-of-the-game-opened-alone.patch` | runtime | the app (`alone.rs`, `lib.rs`) | tests only: `OPFG_CLIENT_ARGS` gives the online client the game starts more arguments (an account for a test's server), `OPFG_TEST_INPUT_ONCE` stops the by-frame presses when the game becomes the client's game |
| `0045-OPFG-a-lobby-s-fight-watched-from-the-game-and-no-bot…` | runtime | the app (`link.rs`, `online.rs`, `lib.rs`) | `start … watch=1 feed=<file>` plays a lobby's fight through `System::watch_start` once the feed has begun; JOIN TO WATCH on the list of lobbies, the watchers in the room; with `layout = follow` no bottom screen from an online session's start to the park or hold after its result |
| `0046-OPFG-the-offline-menus-and-the-pause-menu-w-o-the-bo…` | runtime | the app (`scene.rs`, `select.rs`, `names.rs`, `lib.rs`) | With `layout = "follow"` no menu shows the bottom screen: the game draws its bottom layouts on the top screen (a word of each layout object, written by the app), the game's message box and the fight's pause menu are drawn by the app, the result of a fight is the top screen alone. `docs\RUNTIME.md`, round 19 |
| `0047-rollback-other-mods-are-refused-also-when-the-start-…` | rollback (`opfg-rollback` `27962b9`, picked) | the core (`rollback/net.rs`) | The greeting refuses a session of which one side alone has a mods folder also when the two start states are equal; a watcher refuses such a record the same way |
| `0048-OPFG-Dragon-Ball-offline-w-o-the-bottom-screen.patch` | runtime (round 19) | `scene.rs`, `select.rs`, `lib.rs`; the harness `examples\boot.rs` | Dragon Ball Z: Extreme Butoden (Japan) 1.6.0 as a second game: its menus' bottom layouts drawn on the top screen, its fight the top screen alone, its pause menu a list of ours, its message box drawn by the app, a line of ours on its title. The harness: `ZAKURO_BOTTOM_ON_TOP=manager,screen,flags[,from]` does the same move, for pictures |
| `0049-OPFG-the-game-s-saving-message-is-no-box.patch` | runtime (round 19) | `select.rs` | The game's message that it is saving (`MSG_AutoSave`, no button, ten frames) is not drawn as a box of ours: it flashed with Yes and No at the boot and at each save since patch `0046` |
| `0050-OPFG-Dragon-Ball-s-menus-as-lists-of-ours.patch` | runtime (round 20) | `scene.rs`, `select.rs`, `lib.rs` | Dragon Ball's main menu, versus menu, character select and stage select are `Showing::Listed`: their rows are read out of the game's objects (`select::Rows`) and drawn beside the top screen; their bottom layouts are no longer moved onto the top picture. Names are the game's (`Chara_Name<code>`, `Stage_Name<nn>`); the two menus' rows are words of ours |
| `0051-OPFG-Dragon-Ball-online-its-row-its-select-its-state.patch` | runtime (round 20) | `link.rs`, `online.rs`, `scene.rs`, `lib.rs`, `alone.rs`, `select.rs` | The link code has a table of what is one game's (`Game`: the scripts for the netplay save and the states, the select's step and team byte, where the team and the stage are read). Dragon Ball's values: the row's count in `0x0051912A`, one select by the team byte `+0x3B4` in step 4, the team read from the setup's second team, the stage byte `+0x245`. Our online menu over Dragon Ball's main menu; a game opened alone says `--play dbz`. Needs the library with `overrides\dbz-jp\opfg_online.c` |
| `0052-OPFG-a-test-s-pictures-of-the-window-s-own-frame-the.patch` | runtime (round 21) | new `shots.rs`, `lib.rs`, `present.rs`, `zakuro-gpu` `backend\mod.rs`, `vulkan.rs` | `OPFG_SHOT_DIR` (a test's switch): the presenter reads the window's finished frame back before it is presented and the app writes it as a PNG at the frames `OPFG_SHOT_AT` names or on a `take.txt`. And the fix its first picture asked for: the presenter is told of the top screen alone from the first frame (both screens showed from the boot to the first character select) |
| `0053-OPFG-the-OpenGL-presenter-reads-a-test-s-picture-bac.patch` | runtime (round 21) | `zakuro-gpu` `backend\gl.rs`, `present.rs` | the same read-back for the OpenGL presenter (Dragon Ball's play build) |
| `0054-OPFG-a-cross-battle-s-six-stages.patch` | runtime (round 21) | `zakuro-core` `rollback\net.rs`, `link.rs`, `select.rs`, `names.rs`, `lib.rs` | the core refuses a cross battle on a stage above One Piece's sixth, in words, on both sides (`Ids::cross_stages`); with `OPFG_CROSS=1` the app's stage select offers six. A rows list's foot says its count |
| `0055-rollback-OPFG_TEST_POKE-writes-words-before-a-frame-.patch` | rollback (round 13, core 6; `opfg-rollback` `c73afbf`) | `zakuro-core` `rollback\net.rs` | harness only: `OPFG_TEST_POKE=frame:addr:value;...` writes a word before a fight frame every time it runs |
| `0056-OPFG-the-gallery-s-characters-and-the-item-shop-as-r.patch` | runtime (round 21) | `select.rs`, `scene.rs`, `lib.rs` | One Piece's gallery characters and item shop as rows of ours beside the top screen (the game's panel no longer covers what the row is about); Dragon Ball's online menu is headed ONLINE |
| `0057-OPFG-Dragon-Ball-s-netplay-save-has-every-fighter-an.patch` | runtime (round 21) | `link.rs` | Dragon Ball's netplay save: the three profiles get every fighter's and assist's unlock bit (the player's own save is another folder); the states are made anew on it |
| `0058-OPFG-Dragon-Ball-s-pick-clock-takes-the-half-built-t.patch` | runtime (round 21) | `link.rs` | Dragon Ball's pick clock takes the team in the select's five slots, not fighter 0 |
| `0059-OPFG-our-fight-HUD-and-the-cards-buttons-in-Dragon-B.patch` | runtime (round 21) | `hud.rs`, `lib.rs` | our fight HUD and the cards' buttons in Dragon Ball's fight: its object manager and setup read as One Piece's words |
| `0060-OPFG-Dragon-Ball-s-saga-and-scenario-rows-in-the-mes.patch` | runtime (round 21) | `names.rs`, `lib.rs` | Dragon Ball's 18 saga and scenario pointers moved to the message table's strings, once a game (no text in the app) |
| `0061-OPFG-Dragon-Ball-s-fighters-in-One-Piece-s-select-of.patch` | runtime (round 21) | `link.rs`, `faces.rs` | with `OPFG_CROSS=1`: One Piece's select of a session lists Dragon Ball's 25 fighters (the rows, the byte the library's cost override reads, the pick as a guest's id); needs the overrides of `overrides\op-jp\opfg_menu.c` (library `00d1bb2384edce6c`) |
| `0062-OPFG-One-Piece-s-main-menu-as-a-list-of-ours-beside-.patch` | runtime (round 22) | `select.rs`, `scene.rs`, `lib.rs` | One Piece's main menu is a listed scene: its eight entries as rows of ours beside the top picture (our own words: the game's names are pictures), Grand Online grey while locked, the game's sentence about the entry under the rows; `Showing::MainMenu` is gone |
| `0063-OPFG-Dragon-Ball-s-fight-wide-w-faces-no-wait-on-its.patch` | runtime (round 22) | `faces.rs`, `hud.rs`, `lib.rs`, `link.rs`, `names.rs`, `select.rs` | Dragon Ball's fight: wide by the fight's word `0x00672980`, faces in the HUD's boxes (fighters `ETC/DBZ_FaceIcon`, assists the head of `Bottom/char/ch_A_<code>.hip`), no six seconds on a result screen that Dragon Ball does not have in a network fight, a card press logs what the game had for it. One Piece's select of a cross session: Dragon Ball's fighters are rows 200 + n (Goku pickable, whole Dragon Ball teams), every fighter 99 and no GP on the row, the cross stages' own names, a Dragon Ball fighter's card on its plate |
| `0064-OPFG-a-Dragon-Ball-card-fills-its-plate-the-bands-ab.patch` | runtime (round 22) | `select.rs` | The card on a Dragon Ball fighter's plate fills the plate (100 x 160 of the file). The bands above and below the picture beside our lists: the panel's dark red into the ground, a thin line along the picture's edge. The fighters' list is off from the step the select closes at |
| `0065-OPFG-the-online-menu-greys-a-lobby-w-no-place-to-wat.patch` | runtime (round 22) | `online.rs` | Launcher 13: a lobby that can only be watched and has `watchers` 0 is grey (`NO PLACE TO WATCH`, A asks nothing; a row without the field as before). `account.error` is shown under the account's box while nobody is signed in (`THE SERVER SAID NO`, up to four lines) |
| `0066-OPFG-the-fighters-list-stays-off-after-the-last-team.patch` | runtime (round 22) | `select.rs` | After the last team's select has closed the fighters' list is drawn only in the steps a player acts in (it flashed up for two frames before the stage select) |
| `0067-OPFG-four-tabs-in-One-Piece-s-select-of-a-cross-sess.patch` | runtime (round 22) | `link.rs`, `select.rs`, `faces.rs` | One Piece's select of a cross session has four tabs (each game's fighters and assists) in place of one long list. A Dragon Ball assist is a row 1000 + id, which the game's own code picks as an assist; the session carries its own id. Two pages for its 122 assists, the assist's face on its plate | `link_test.py --only cross` (a picture of each tab), `--only mixed` |
| `0068-OPFG-the-cross-select-s-Dragon-Ball-rows-come-from-t.patch` | runtime (round 23) | `link.rs`, `select.rs`, `faces.rs` | The cross select's Dragon Ball rows are written by the library's override of the game's own list call; the app changes the side and asks the game for its rebuild. Dragon Ball's 122 assists are one list with the cost's filter and Dragon Ball's own costs, read from the files (`make_play.py` lays the table over One Piece's) | `link_test.py --only cross` |
| `0069-OPFG-Dragon-Ball-s-HUD-the-second-side-s-faces-mirro.patch` | runtime (round 23) | `lib.rs`, `select.rs` | In Dragon Ball's HUD the second side's small faces are the first side's pictures mirrored; our list's panel has no frame while there is no list | `online_test.py --game dbz-jp --kinds casual --shots`, `link_test.py --only cross --shots` |
| `0070-OPFG-the-cross-select-keeps-X-and-Y-from-the-game-on.patch` | runtime (round 24) | `link.rs`, `select.rs` | On Dragon Ball's tabs of the cross select X and Y are kept from the game (it has no member's page and no crew for the other game's rows: X opened an empty page, and B after it left the select); the launcher's `hold` and `start` may carry `roster=op\|cross\|mixed`, which sets the cross switch for that select (without the key `OPFG_CROSS` stands) | `link_test.py --only rows --shots`; `roster=` is read, not run with a launcher |
| `0071-OPFG-the-roster-of-an-online-match-the-menu-s-choice.patch` | runtime (round 25) | `online.rs`, `link.rs`, `select.rs`, `lib.rs`, `examples\online_picture.rs` | The roster of an online match: on CASUAL the stick's sides step through the rosters the launcher's `ui.json` offers (`roster.values`), the ask carries `roster=<key>`; a CREATE LOBBY row may mark values `off`; the select's roster comes from the menu, the room at READY, or the launcher's `hold`/`start`; the status says `ready at=select roster=<r>` and every hold line ends with `cross=1` when the game has Dragon Ball's cost table and cards; with the roster `cross` a team of both games is refused at START with a sentence | unit test `casual_carries_the_roster_the_launcher_offers`; `link_test.py --only roster --shots`; `online_picture ui=<made-up> page=top\|create` |
| `0072-OPFG-the-menu-and-the-link-are-tested-against-contra.patch` | runtime (round 26) | `contract.rs` (new, tests only), `online.rs`, `link.rs`, `lib.rs` | The menu's side of `contract\link.json`, the one description of the launcher and the game's link: the menu is drawn on its sample states and played by its presses, and a key the code reads that the file has not fails a test. The file is read from `..\..\contract` of this repository, so these tests run only with Zakuro under `external\`. A join refused for the mods, the game files, the roster or an old launcher says so | `cargo test --release --locked -p zakuro contract` |
| `0073-OPFG-the-result-screen-has-the-player-s-own-first-fi.patch` | runtime (round 26) | `lib.rs`, `faces.rs`, `select.rs`, `online.rs` | The result screen's poster online: the library (`overrides\op-jp\opfg_net.c`) sets the player's own first fighter in place of the save's captain, and hides the poster for a fighter of the other game, whose card the app draws there. The room's line YOU ARE WATCHING is made to fit its box | `try_online.py --test rosters --shots`: Zoro, Goku's card, the watcher's Luffy |
| `0074-OPFG-the-greeting-compares-the-app-itself-and-says-w.patch` | runtime (round 26) | `link.rs`, `zakuro-core\src\rollback\net.rs` | The app's own file is hashed and compared in the session's greeting beside the mods and the start state: two players with other apps are refused with "the other player has another version of OPFG Online: both need the same one" | `link_test.py --only versions` |
| `0075-OPFG-a-game-without-its-update-says-so.patch` | runtime (round 27) | `lib.rs`, `link.rs` | One Piece or Dragon Ball started on recompiled code without its update beside it is refused with a sentence, in the window when opened by hand and as `error <words>` in the status for the launcher. Before, the first boot crashed |
| `0076-OPFG-the-app-s-own-version-in-the-pairing-line-and-t.patch` | runtime (round 27) | `link.rs`, `lib.rs`, `contract.rs` | The hold lines end with `app=<hash of the app>` beside `state=` and `mods=`, so the server pairs the same apps only. The main menu ends a select the launcher had opened: the status goes back to `away` or `ready` after B |
| `0077-OPFG-a-cross-battle-takes-any-team-and-an-unknown-ro.patch` | runtime (round 28) | `online.rs`, `link.rs`, `contract.rs`, tests | The rosters are `op` and `cross`; a cross battle takes any team, whole or mixed, and an unknown roster word is refused |
| `0078-OPFG-a-search-s-player-trains-first-and-the-match-is.patch` | runtime (round 28) | `link.rs`, `scene.rs`, `select.rs`, `online.rs`, `lib.rs`, `contract.rs` | CASUAL and RANKED lead through the game's own training (both games), the search goes out once it runs, the box of a match takes A or B after all buttons were up, one select with the training's team after ACCEPT; photos on Dragon Ball's select; the stage's name on its picture; the window is called Ohera Online (`OPFG_DEV_TITLE=1` adds the numbers) |
| `0079-OPFG-players-with-and-without-Dragon-Ball-s-files-me.patch` | runtime (round 28) | `zakuro-fs` `cross.rs`, `layered.rs`; `zakuro-core` `rollback\net.rs`; `faces.rs`, `select.rs` | The files only a cross battle reads are out of `mods=` and compared by a session of a cross battle alone; One Piece's RomFS tables name them for everybody, so the start state is the same with and without them |
| `0080-OPFG-the-product-is-called-Ohera-Online-in-what-the-.patch` | runtime (round 28) | `alone.rs`, `online.rs`, `lib.rs`, `rollback\net.rs` | The product's name, Ohera Online, in what the game says to a player |
| `0081-OPFG-Dragon-Ball-s-story-can-be-read-and-the-dark-un.patch` | runtime (round 28) | `scene.rs`, `lib.rs`, `online.rs`, `select.rs` | Dragon Ball's story talk without the bottom screen's two buttons over its words (START and A press them); the dark under a box covers the whole wide picture |
| `0082-OPFG-cross-battle-training-from-the-main-menu.patch` | runtime (round 29) | `lib.rs`, `link.rs`, `select.rs` | On One Piece's main menu Left and Right switch TRAINING to CROSS BATTLE TRAINING: the game's own training with the cross select's four tabs on both selects, a cross battle's stages and rules, in the player's own game without a launcher (`GameLink::offline`); grey without Dragon Ball's files |
| `0083-OPFG-a-player-s-game-opens-full-screen.patch` | runtime (round 30) | `cli.rs`, `lib.rs` | A game a player starts opens full screen (`opens_full_screen`): the launcher's `OPFG_DISPLAY=windowed` and `--windowed` open a window, F11 switches during a run. A run a script drives keeps its window: one with `OPFG_TEST_...`, `OPFG_SHOT_DIR`, `OPFG_KIT_TEST` or `OPFG_DEV_PASSWORD` in its environment |
| `0084-OPFG-CONTROLS-in-the-main-menu-a-screen-for-the-butt.patch` | runtime (round 30) | `controls.rs` (new), `lib.rs`, `select.rs` | CONTROLS, a ninth row of ours under One Piece's main menu (Down from RECORDS; the game's cursor stops at its ends) and the screen it opens: the fight's buttons by what they do, a column for the controller and one for the keyboard, A on a row and then the button or key for it; a button another row had swaps with it; the last row puts a column back to the default. It changes the app's `settings.toml` (`[pad]`, `[keys]`, the two cards' `touch_buttons`) and saves at once, so the stick and two buttons are enough and the choice holds in every mode. `OPFG_TEST_PAD=<frame>:<gilrs button>` is a test's controller press |
| `0085-OPFG-the-fight-s-HUD-reaches-the-ends-of-the-wide-sc.patch` | runtime (round 30) | `zakuro-gpu/src/raster.rs`, `hud.rs`, `lib.rs` | In the wide view the fight's own HUD strips (top: faces, life bars, gauges, timer; bottom: the team gauges) are not squeezed with the scene (`hud_strip`: a flat sprite at the top strip's depth wholly in the upper 27 % of the screen, or at the bottom strip's depth wholly in the lowest 15 %), so they reach from end to end as on the console, 6.7 % wider than the game draws them; our team cards stand at each side's end (`hud::place_side`). Nothing changes with `wide = false` |
| `0086-OPFG-a-cross-battle-is-played-on-every-stage-of-the-.patch` | runtime (round 30) | `zakuro-core/src/rollback/net.rs`, `zakuro-fs/src/cross.rs`, `layered.rs`, `link.rs`, `select.rs`, `names.rs`, `lib.rs` | A cross battle's stage select is a list of ours with every stage of the two games: the game's six, One Piece's other twelve, and Dragon Ball's other thirteen when the player's own files of them are in the mods folder (`cross_cards.py`; their thirteen names stand in One Piece's file tables for everybody). Our cursor, and a byte of ours for the library (`overrides\op-jp\opfg_stages.c`, which loads the stage's file by it: `docs\engine\CROSS.md`, "The stages of a cross battle"). The library says `cross_stages=31;guest_stages=13`; a side says a hash `stages` of the thirteen files, and a match on one of them is played there only when both sides say the same one, else on one of the three both have (`Ids::stage_played`); a watcher without them is refused in words |
| `0087-OPFG-every-row-of-a-cross-battle-s-stage-list-shows-.patch` | runtime (round 31) | `stage_art.rs` (new), `select.rs`, `link.rs`, `lib.rs`, `examples/online_picture.rs` | The picture of the stage under the cursor of a cross battle's stage list is drawn by the app on every row, out of the files, where the game draws its own: One Piece's fifteen (`OPMenu/stageselect_top_LZ.bin`), Dragon Ball's three that One Piece has (`OPMenu/stageselect_texpac_LZ.bin`), the mods folder's copy first, and Dragon Ball's other thirteen from `cross-stage-pictures\<stage>.bflim` beside the mods folder's `romfs`, which `cross_cards.py` lays from the player's own Dragon Ball (LZ11, SARC and BFLIM read in the app; nothing of the pictures in it). A row without its picture keeps the plain plate. The game's own cursor stays where it is, and every move of ours asks for the game's cursor sound by the byte the library's main loop takes (`0x00526A03`). App only: the library, `state=` and `mods=` are as in 0.1.5 (`docs\RUNTIME.md`, round 31) |
| `0088-OPFG-ARCADE-and-UNLIMITED-fight-after-fight-against-.patch` | runtime (round 33) | `arcade.rs` (new), `lib.rs`, `scene.rs`, `select.rs`, `link.rs` | ARCADE, a row of ours in One Piece's main menu (the player's own game alone), and its screen with four modes: One Piece or cross battle, Arcade (8 fights) or Unlimited. A mode is the game's own VS Battle driven by the app: one character select (the game's, or the cross select), then fight after fight with the CPU's team (random, legal by the game's Grand Power table, mixed of both games in a cross battle), its level (the game's word `0x005213BC`, 1 to 3, by the table `RAMP`) and the stage (random) written at the stage select; after a loss a menu of ours (REMATCH, NEW CHARACTERS, QUIT); the records in the app's own `arcade.toml`. The level word is 0 whenever no run is on. A test's switch by the environment (`OPFG_TEST_ARCADE`). App only: the library, `state=` and `mods=` are as in 0.1.6 (`docs\RUNTIME.md`, round 33) |

How the two sessions' work comes together: the rollback session commits on its branch `opfg-rollback`
(worktree `external\zakuro-rollback`); when the coordinator asks, the runtime session picks those commits
onto `opfg` (`git cherry-pick`, a straight line, because a patch series cannot hold a merge), exports the
series, rebuilds and runs the checks; the rollback session then starts its next round with
`git rebase opfg` in its worktree, which drops its commits that are already in. The series is exported with
one neutral author (`opfg <opfg@localhost>`): no person's name or address goes into this repository's
files that way.

Checked in round 6 (2026-12-02: `opfg` at `23efdab`, tree `b9efe56a`, fifteen patches; `opfg` holds the rollback
session's final `8d8ed57`, `f58ad9d`, `015e36f` as `25f9608`, `f1938d2`, `ed55c04`, the same changes by
`git patch-id`; the shared library rebuilt from `overrides\op-jp` of `main` at `6bf4b75`, build id
`a6159980de9dbe91`, verify 0 mismatched):

- on `ed55c04` with the harness: `python -I netplay\tools\net.py pair --lag 30:10:20` passes (`OPFG_ZAKURO=external\zakuro`,
  `OPFG_RECOMP=build\op-jp\recomp`: 3,717 words and 124 state hashes equal on both sides, winner side 0 on
  both), and `… pair --lag 30:10:20 --teams "500+501+502/523+524;503/530+531+532" --break team` passes: both
  sides end `Refused("player 1's team is not one the game allows: 3 fighters leave room for 0 assists, 2
  picked (…)")` before any frame;
- on `23efdab` with the app: the series of fifteen applies to the pin and gives that tree; all 67 unit tests
  of the app pass; `python -I tools\build\link_test.py --only match,desync,gone,refuse` passes, and `--cmd
  --only match` (through `dist\Play One Piece.cmd`) passes: no `the sound ran dry` warning in either game's log
  (six in a match run of round 5). `net.py pair` was not run again on `23efdab`: patches 0014 and 0015 change
  the app only, the harness is the same code.

Checked after bringing them together in round 5 (2026-12-02: `opfg` at `ed55c04`, tree `069998c1`: `ed9f652`
and the rollback session's `8d8ed57`, `f58ad9d` and `015e36f` picked on top, which change the core only; the
shared library as before, `f349c6181f58d961`, since `overrides\op-jp` did not change): the series of thirteen
applies to the pin and gives that tree; the app's four unit tests pass; `python -I tools\build\link_test.py`
(parts `match`, `desync`, `gone`) passes with the same status lines as in "The launcher's game" above. In the
kept logs of one more `match` run: no `access to unmapped guest address` warning at the rematch any more
(patch 0012), the core's log has the judge's line of the fight's last frame (0011) and counts the sound
(0013: 18 and 22 corrected frames that sounded different in two matches, 15 and 17 seams). Not run here on
this tip: `net.py pair`, `net.py sound`, a team the core must refuse.

The second time in round 4 (2026-12-02: `opfg` at `360b534`, tree
`52470916`, the same tree as `opfg-rollback` at `470c709`; the shared library built with `overrides\op-jp` of
`main` at `acaffb0`, build id `f349c6181f58d961`, verify 0 mismatched): the series of eight applies to the pin
and gives that tree, and `python -I netplay\tools\net.py pair --lag 30:10:20 --role own` passes with
`OPFG_ZAKURO=external\zakuro` (two instances, each with its own role: 3,716 words and 124 state hashes equal
on both sides, winner side 0 on both, both ended `Left`, both greeting with that build id).

The first time (2026-12-02, round 4: `opfg` at `2cb2aa1`, tree `4ba01d62`, and the shared
library built with `overrides\op-jp`, build id `f72933f7c5522fcb`): the series applies to the pin and gives that
same tree; with `OPFG_ZAKURO=external\zakuro`, `python -I netplay\tools\synctest.py m1` passes (4,744 frames,
0 different, every per-frame hash of all memory equal to the straight run's, which was recorded on the library
without overrides) and `python -I netplay\tools\net.py pair --lag 30:10:20` passes (two instances over UDP:
2,871 words and 96 state hashes equal on both sides, both greeting with that build id). In round 3 (`78d9803`)
the play build's start and the unit tests of both parts were checked as well.

The idea of both parts is ExtremeFighters' (its `Overlay` arrangement and its triggers that tap a fighter's
card, in `zakuro-dbz.patch`); the code is written anew against v0.2.33, where the settings, the input and the
arrangement code differ from the v0.2.32 it patches.

Changes are kept as `patches\zakuro\NNNN-*.patch` and `patches\3dsrecomp\NNNN-*.patch`, made with
`git format-patch` from the local branch `opfg` in `external\<name>` and applied by the `tools` step with
`git am --3way` on the pin (`patches\.gitattributes` keeps them byte for byte, Zakuro's files have CRLF line
ends). The rollback session's core changes live in its own tree (`external\zakuro-rollback`, branch
`opfg-rollback`) until they are exported here; only the runtime session writes `patches\`.

**Zakuro's series is written by `python -I tools\build\export_patches.py`** (round 20), not by hand: it refuses
a series in which a commit of `opfg` has another author or committer than `opfg <opfg@localhost>`, or in
which a patch holds this PC's git name or address anywhere, or another address than ours (and the
assistant's, in Co-Authored-By lines) in a header or trailer line. It says which commit or file and never
prints what it found; on a fault `patches\zakuro` stays as it was. `--check` only looks. A commit picked
from another branch keeps its author: re-author it first (`git -c user.name=opfg -c
user.email=opfg@localhost commit --amend --no-edit --reset-author`, or a rebase with that as `--exec`).
Why a patch series and not a tracked fork:

- this repository stays small and ours only; `external\` stays something a script can rebuild from two facts
  (pin + patches);
- upstream moves fast (Zakuro v0.2.33 is from 2026-11-24, and 3dsrecomp's head was already past the commit
  Zakuro locks), and moving the pin is then "re-apply the series and read the conflicts";
- a fork would have to live somewhere, and nothing of this project is pushed anywhere yet.

Worth looking at again when the series grows past a few dozen patches or starts to touch the same files as
upstream every week: then a fork with a rebase habit is less work than a series.

## Credits

- **fearkov**: 3dsrecomp and Zakuro (MIT). Everything that runs here is their work; this repository only
  drives it.
- **kensaiken, ExtremeFighters**: the proof that this engine runs recompiled on Zakuro, and the recipe
  (pin Zakuro and the 3dsrecomp commit it locks; `3dsrecomp build` then Zakuro with the library). Its
  `zakuro-dbz.patch` touches only Zakuro's front end and its online code (gamepad, GUI, menus, settings, lobby,
  the GPU backend's module file), nothing in the emulation core: which told us early that the core needs no
  game-specific fixes for this engine. Borrowed from it as ideas, with the code written anew: the bottom
  screen as a small inset over the top one that a key hides, controller buttons that tap a fighter's card,
  and a play build that keeps its data beside itself by pointing `APPDATA` at its own folder.

Round 18 added to the tools: `link_test.py --only watching` (a third game follows two games' feed),
`online_test.py --kinds watch` (three clients, the third joins the lobby to watch) and `--alone` (player A's game
opened without a client), `try_online.py --alone` and `--watch` (each with `--test alone` / `--test watch`), and
two more files from `make_play.py`: `dist\Try Online Menu (game opened alone).cmd` and
`dist\Try Watching A Lobby.cmd`. `docs\RUNTIME.md`, round 18, says what each checks.

# Ohera Online: launcher, server and the game link

Maintainer: the launcher session (`launcher\`, `server\`, this file). Checked 2026-12-02 on this PC against the stand-in
game; the real game does not speak the game link yet (see "What is stubbed").

## 1. Where it comes from

Forked from **MK3D Online** (`mk3d-rollback`, committed state `95f4a84`, 2.0.0, taken with `git archive`): the
newest and most complete of the owner's launchers.

| Repo | Last launcher commit | Launcher commits | Notes |
|---|---|---|---|
| `mk3d-rollback` | 2026-12-02 (2.0.0) | 106 | **the base**: home carousel and panels of rows (MK Arcade Online's look), controller and keyboard navigation, on-screen keyboard, overlay popups; Ranked, Casual with rematch, lobbies, spectators, King of the Hill, online training; relay and tunnel, UPnP, self-update, crash/desync reports; stand-in game, test switches |
| `sc5-rollback` | 2026-11-26 (0.1.8) | 28 | the classic tabbed look (MK3D keeps it for the first run), the same server design, older |
| `mk9-rollback` | 2026-11-12 | 20 | older still |
| `mk-arcade-rollback` | 2026-11-24 | — | no Qt launcher or server of its own (app + local test server); its look lives on in MK3D's home |

**Left behind** (they belonged to MK on the Xbox): the jukebox (music bank swapping), XISO disc reading, the
disc's logo (`TitleImage`), the MK rosters, the MK rank badges, the MK side modes (Chess, Puzzle, Motor Kombat),
the second product (MK Arcade) on the server. **Kept, dormant**: `MenuBridge`, the link for a game that has its own
online menu (MK3D's PROTOCOL.md 3.6); no OPFG game has one yet, so the online screens are on the launcher's home
(the ONLINE pill, shown by default here). How the online screens move into the game (decision 23): `docs\ONLINE-IN-GAME.md`.

**Changed**: one product name constant (`OPFG_PRODUCT_NAME` in `launcher\CMakeLists.txt`, `PRODUCT_NAME` in
`server\protocol.py`; the name since 2026-12-15); environment prefix `OPFG_`; four games behind one launcher
(`launcher\data\<id>.json`); modes `battle` (was `kombat`) and `training` (was `sparring`); Build game for 3DS
dumps; the game build id in matchmaking (decision 5); a stand-in logo (`launcher\tools\make_logo.py`).

| Game id | What | Playable now | Plays on |
|---|---|---|---|
| `op` | One Piece: Great Pirate Colosseum (Japan 1.1.0) | yes | its own build (`build\op-jp`) |
| `dbz` | Dragon Ball Z: Extreme Butoden (Japan 1.6.0) | no (Phase 3) | its own build (`dbz-jp`, not in build.py yet) |
| `cross` | cross battle, a team of one series against the other | no (Phase 3) | the One Piece build |

The server takes all four ids (`server\protocol.py` `GAMES`); the launcher shows the last three as NOT SET UP
until their phase flips `available` in their JSON.

## 2. Commands (from a clean checkout)

Needs: Python 3.11+ (server: standard library; tests: `pytest`, `pytest-asyncio`; certificate: `cryptography` or
`openssl`), Qt 6.12 for MSVC (taken from `external\qt` or the MK3D checkout's `external\qt`, or `QT_DIR`), the
VS 2026 Build Tools (or `VSVARS` = another `vcvars64.bat`), CMake and Ninja from them. SDL 3.4.16's source (controllers) is taken
from `SDL_DIR`, else from `mk-arcade-rollback\external\SDL3` beside this repository; `build.cmd` fetches it from GitHub
only with `SDL_FETCH=1` (until round 27 every build in a new folder fetched it).

```
launcher\build.cmd                                   rem -> build\launcher\"Ohera Online.exe" (OUT=<folder> for another)
python -m pytest server\tests -q                     rem 138 tests, about 2 minutes
python -m server.makecert --out-dir work\server      rem a throw-away certificate; prints its fingerprint
python -m server --host 127.0.0.1 --port 7777 --udp-port 7778 --db work\server\opfg.sqlite
python launcher\tools\e2e.py --launcher build\launcher --snaps
```

The server runs **on this PC only** for now (`--host 127.0.0.1`); nothing is deployed, no router port is opened
(do not pass `--upnp`), deployment waits for the owner. The launcher's server address is `127.0.0.1:7777` unless
OPTIONS > Server says otherwise; the fingerprint pins the certificate.

`e2e.py` (its header has the details) starts its own server on port 7877 and two or three launchers (offscreen,
own settings files, test accounts) with the stand-in game as One Piece:

| Scenario | Passes when |
|---|---|
| `casual` | A and B search Casual, accept, play to a result, both choose rematch, play again: 2 `RESULT` lines |
| `lobby` | A hosts, B joins and plays, C joins as a spectator: a result, and C is attached to the match's feed |
| `koth` | A hosts King of the Hill, B and C join: two matches, a king named after each, the line moves |
| `desync` | both stand-in games report `desync frame=600`: a `NO_CONTEST` and a `DESYNC_REPORT` with the game's log lines |
| `crash` | A's stand-in game crashes in the match (exit `C0000005` and a `crash:` line): `ABANDONED` and a `CRASH` report |
| `build` | two launchers with different build ids search for 15 s and are never paired |
| `menus` | the game's own online menu (4.5): A and B start their player's game (`--play op`, `OPFG_MENUS=1`) and the stand-in games drive everything by asks (`OPFG_FAKE_ASKS`): Casual, accept, a result, REMATCH, a result, LEAVE; then A creates a lobby, B joins it by its code, both Ready (each game to its select), a result, both leave: 3 `RESULT` lines and both leave asks |
| `pages` | (pictures only) each page signed in: home, online, casual, ranked, lobby, build, settings, leaderboard |

**Seen to pass 2026-12-02** (`python launcher\tools\e2e.py --launcher work\opfg-launcher\build --snaps`): all seven;
the pictures were looked at. **2026-12-03 (round 7)**, the six stand-in scenarios and `--real casual,lobby` pass after the library split;
the six and `menus` pass again with the trimmed `ui.json` (the real game was not run on that build: nothing outside
the in-game menu changed). Build game was also run on the owner's dumps: the right pair passes the check
(`the game … as docs\TARGETS.md names it`, then the build begins), the DLC given as the update is refused with
"The update file is not One Piece's update 1.1.0 (or it is still encrypted)…". The full build itself was not run from
the launcher (it is `tools\build\build.py`, the runtime session's, checked there).

**With the real game** (`e2e.py --real "dist\Play One Piece.cmd" --only casual,lobby`): each launcher starts the
play build through `cmd /c` with `OPFG_PLAY_ARGS=--mute --data <its own folder>` (so `dist\` is untouched and the
two games keep their own save and kept states) and a 10-unit clock (`online/match_time=10`). **Seen to pass
2026-12-02**: Casual to a result, then a rematch from the character select (`hold`), and a lobby match; each match
is a draw on the clock, as nobody presses anything. The real game does not watch yet, so the lobby scenario has
no spectator with `--real`. The two game windows come up for about two minutes.

Test switches the launcher keeps from MK3D (`"Ohera Online.exe" --help`): `--config`, `--user`/`--register`
(password from `OPFG_DEV_PASSWORD`), `--queue casual|ranked`, `--auto-accept N`, `--rematches N`,
`--lobby host|join|watch`, `--koth`, `--rate N`, `--page <name>`, `--snap-dir` with `OPFG_SNAP_EVERY`/`OPFG_SNAP_SIZE`,
`--build-base <file> --build-update <file>` (Build game at once). `OPFG_BUILD_ID` overrides the build id (tests).

## 3. Build game

OPTIONS > Set up games (or BUILD GAME on the first run). For One Piece the player gives two files, under any
names: the cart image (`.3ds`/`.cci`/`.cia`, decrypted) and the update 1.1.0 package (`.cia`, decrypted). CHECK AND
BUILD runs, in the project folder (the repository the launcher finds above itself, or OPTIONS > Game folders):

1. `python -I tools\build\build.py --game op-jp --base <cart> --update <update> --step images --force`: carves the
   images again from the files given and checks each by **title id and SHA-1 of the decompressed program**
   (`docs\TARGETS.md`), not by the file's hash. A failure is put in words the player can act on (wrong title or
   still encrypted, missing file, no clang, no Rust, no Git, full disk).
2. `python -I tools\build\build.py --game op-jp --base … --update …`: the whole build; the bar follows its
   `== tools | images | recomp | verify` lines, the log shows every line.
3. `python -I tools\build\make_play.py`: makes `dist\Play One Piece.cmd`, which PLAY starts.

The game counts as ready when its build has a recompiled library (`build\op-jp\recomp\*.dll`) and PLAY's command
exists. Its build id is the `"id"` of `build\op-jp\recomp\<title id>.buildid`.

## 4. The game link (the contract for the game side)

The shape is MK3D Online's (its `docs/PROTOCOL.md` section 3, at `95f4a84`). **The names in this section are
the launcher's** (decision 19): the game follows them, and questions go in the shared notes. The game side is
written (`docs\BUILD.md` "The launcher's game", patch 0009) and was played against this launcher on 2026-12-02.

### 4.1 How the game is started

The launcher starts the game's command (`dist\Play One Piece.cmd` through `cmd /c`, or the stand-in
`launcher\tools\fake_game.py` through Python) with the working folder of that file and these variables:

| Variable | Value |
|---|---|
| `OPFG_NET` | `1`: launcher-controlled; boot to the hold point and follow `cmd.txt` (absent: an offline game, PLAY) |
| `OPFG_GAME` | `op` (later `dbz`, `cross`) |
| `OPFG_SESSION_DIR` | the session folder, one per game process (`sessions\<game>-<time>-<instance>` beside the launcher's settings) |
| `OPFG_CMD`, `OPFG_STATUS` | `<session>\cmd.txt`, `<session>\status.txt` |
| `OPFG_LOG` | `<session>\game.log`: the game's log goes there (the launcher reads it for crash and desync reports) |
| `OPFG_INSTANCE` | `1`; `1` and `2` for the two games of a one-PC test |
| `OP_NET_LOG` (`<GAME>_NET_LOG`) | `<session>\net-{match}.log`: every online match's frames, both inputs, the checks |
| `OPFG_DISPLAY`, `OPFG_RESOLUTION`, `OPFG_VSYNC`, `OPFG_ADAPTIVE_SYNC`, `OPFG_STRETCH_4X3`, `OPFG_BRIGHTNESS`, `OPFG_FRAMEDATA`, `OPFG_VOLUME_<NAME>` | the launcher's Display and Sound settings; `OPFG_DISPLAY_FILE` names a file with the same as `key=value` lines, rewritten when they change. **Zakuro reads none of them** (MK3D's; decision 69): its window, screens, volume and controls are its own settings window's, saved in `%APPDATA%\zakuro\settings.toml` (the play build's, as `Play One Piece.cmd` sets `APPDATA`). Since round 9 the launcher's pages no longer offer them (no CONTROLS pill, no Display or Sound in OPTIONS, which says "Esc, then Settings" in the game); the variables are still sent |
| `OPFG_CONTROLS` | the launcher's controls file (MK3D's Controls page, not offered since round 9; Zakuro does not read it) |
| `OPFG_TRAINING` | `1`: plain offline training |

The launcher puts the game in a job object: it ends when the launcher does.

### 4.2 File rules

ASCII lines ending in `\n` (`\r\n` accepted), no BOM. A line is a verb or state, then `key=value` tokens
(no spaces), unknown keys ignored. A value keeps `A-Z a-z 0-9 _ . : - / \ ~` as they are and writes every other
byte of its UTF-8 as `%XX` (a space is `%20`); the reader decodes `%XX` in every value. Both sides **replace a file atomically**: write
`<file>.tmp`, then `MoveFileExW(tmp, file, MOVEFILE_REPLACE_EXISTING | MOVEFILE_WRITE_THROUGH)`, retried every 5 ms
for up to 1 s; readers open with read, write and delete sharing.

### 4.3 `cmd.txt` (launcher → game)

The game looks at least every 100 ms and **claims** a command by renaming `cmd.txt` to `cmd.txt.taken`, then reads
it. The launcher writes the next one once the last was taken (or after 2 s; the newest wins).

| Command | Meaning |
|---|---|
| `start game=op mode=battle side=1 local_port=7001 remote=1.2.3.4:7002 delay=2 seed=123456 rounds=3 ranked=0 match=<id> p1_name=<n> p2_name=<n> p1_rank=<r> p2_rank=<r> [time=<n>] [build=<id>] [save=<folder>] [feed=127.0.0.1:<port>]` | an online match, from the character select of a `hold` (the player's pick) or from the hold point. Host and guest differ only in `side`, `local_port`, `remote`, `feed` |
| `start game=op mode=battle watch=1 feed=127.0.0.1:<port> seed=… match=<id>` | watch a lobby's match (a spectator). **Not in the game yet** (it answers `error bad command`) |
| `start game=op mode=practice side=1` | offline training |
| `start game=op mode=training …` | online training with a friend (as `battle`: no result, `training_over` ends it). Not in the game yet |
| `park` | leave the match or training, back to the hold point (after a result: once its end has played) |
| `hold` | go to VS Battle's character select (from the hold point, or after a result) and wait there for the next `start`; answer `ready at=select`. Sent when a search begins (decision 18: the player picks while it runs) and after a result the server says to hold (a series, a lobby; draws too) |
| `rematch [seed=N] [match=<id>]` | the same peer and settings again, without the select screen (the core makes the next seeds itself; `seed` is not used) |
| `ask id=<series>/<n> select=0\|1 secs=<n> …` | the after-match menu drawn by the game, with `OPFG_MENUS=1` only (4.5, "The match and after it") |
| `quit` | exit cleanly |

**What the launcher sends** (decisions 18, 21, 22): `side` 1 (the host: the core's side 0) or 2; `local_port` the
UDP port to bind; `remote` the peer; `delay` input delay in frames; `seed` 32 bits, the same on both sides (the
host's is used); `rounds` the series' rounds setting, **carried and ignored** (versus is one round, decision 21);
`time` the round clock as a count of 120 frames (0 = 99), sent only when the launcher's `online/match_time` is set,
the host's is used; `ranked` 0/1; `match` echoed in every status; `p1_name`/`p2_name`/`p1_rank`/`p2_rank` for the
names; `build` the build id the two players were paired on (the server pairs only equal ids; the games compare it
again in the greeting); `save` the fixed netplay save folder (decision 9), sent when `build\<game>\netplay-save\`
exists or the setting `games/<id>/netplay_save` names one; `feed` a local TCP port for the spectator feed; `again=1`
(a series' next match, round 9; a lobby's after REMATCH from both, round 10): this player keeps the last match's team
and fights with it at once, no pick (4.5); `pick=<secs>` (round 10) on every start without `again=1`: the seconds
left of the 60-second pick clock, counted from the server's `match_go` (both launchers get it at once, so both games
count the same seconds; 4.5's `pick` in `ui.json` shows it to both players).

**What the launcher leaves to the games** (decision 18): the teams (fighters, colours, assists: picked by each
player on their own game's character select, exchanged in the greeting), **the stage** (the host's game picks it:
its player's choice on the stage select, or a `stage=<n>` test key), the start state (each PC makes it for itself
from the save, a fixed clock and scripted presses, and the greeting compares its hash), the seeds of later matches,
and every menu. The launcher sends no picks: `p1=`, `p2=` and MK's `traps=` are gone (the game still reads
`p1`/`p2` as a test key for a fixed team).

**A start before the player picked**: the game stays `starting match=<id> picking=1` until the player picks or the
`pick=` seconds run out. What it takes then is the game's rule (round 10, from the owner's video): a team being built
or confirmed is never replaced; only a player with nothing picked gets the default team. A game that is done (or got
`again=1`) waits for the other's pick: its connect timeout must allow the whole pick clock and the loading. The
server waits far longer (once a match is let go, its limit is an hour), the launcher 5 minutes for a picking start.

### 4.4 `status.txt` (game → launcher)

The launcher reads the first line every 100 ms and acts on each change; further `key=value` lines are shown only.

| First line | Meaning |
|---|---|
| `booting` | started, loading |
| `ready` / `ready at=select [picked=1]` | at the hold point (main menu) / on the character select of a `hold`, a `start` can be taken; `picked=1` once the player has picked (asked of the game, not there yet) |
| `starting match=<id> [picking=1]` | took a `start`: the player still picking, then connecting and loading (the core's `Connecting`, `Loading`) |
| `in_match match=<id>` | the fight is on (`match=practice` for training) |
| `result winner=1\|2\|0 p1_rounds=… p2_rounds=… [p1_char=… p2_char=…] match=<id>` | ended normally; `winner=0` is a draw (one round on the clock: the server counts nothing and both games are held for the next match); stay on the result screen until `park`, `rematch`, `hold` or `quit` |
| `training_over match=<id>` | online training ended (a player went back to the select screen or left) |
| `desync frame=N match=<id>` | the two simulations differ from frame N; the match is aborted. The game's log should carry the lines leading to it (the launcher sends its last 40 lines with the report) |
| `disconnected match=<id>` | the other side is gone: it stopped answering or left during the match (one state, decision 21) |
| `error <text>` | e.g. `error no connection` (nobody answered a `start` for 20 s), `error not at the hold point`, `error bad command`, or the core's reason (another build, another start state, the fight did not load) |

**`state=<hex>`** on any status line (round 12): the start state's hash, the session greeting's (rollback
round 9: the same for every start on the same build, mods and files). With it the launcher's key is
`<build id>:state-<hex>[:mods-<hex>][:app-<hex>]`: **two players are paired exactly when the whole key is equal**. Its
parts name the reason when they are not. `app=<hex>` (round 27) is the app's own hash: another version of it is never
paired in a search, and a lobby refuses it with `app_mismatch` (`lobbies.join` `why` `update`). A lobby join refused for it says which:
`build_mismatch`, `mods_mismatch` (other mods), `state_mismatch` (same mods, other game files, save or app version:
`lobbies.join` `why` `state`). Watchers need the same key (they play the fight on their own console).

**`mods=<hex>`** on any status line (round 11): a short hash (up to 16 hex digits) of the game's mods folder, every
file's path and bytes, as the game's own key has them; `none` (or never said) for an empty folder. The files that only a cross battle reads
(Dragon Ball's cards and its cost table) are left out since round 28: the game's status line says `cross=1` with them. The launcher adds
it to the build id it sends the server (`<build id>:mods-<hex>`), so only players with the same mods folder meet:
different folders give different start states (rollback round 8). A Ranked or Casual search simply never pairs them;
a lobby join is refused with `mods_mismatch` (`lobbies.join` `why` `mods`, and `message` "This lobby's host has other
files in the game's mods folder: both need the same mods to play together."). Say it once the folder is read, before
the online menu is first `ready`.

A **crash** is the process ending with an exception code (`0xC…`/`0x8…`), or any failing exit whose `game.log` ends
with a line containing `crash: <code> at <module>+<offset> …` (write it from the crash handler). The launcher reports
`result`, `desync`, `disconnected` and crashes to the server, and sends `park` once the server has answered.

Typical: `booting` → `ready` → (`hold`, a search begins) → `ready at=select` → (`start`) → `starting` →
`in_match` → `result` → (`hold` / `park`) → `ready at=select` / `ready`. Seen with the real game on 2026-12-02
(`e2e.py --real`, section 2), except the pick before the start.

### 4.5 The game's own online menu (`OPFG_MENUS=1`, decision 23)

The player does everything online from the game's **Grand Online** entry; the launcher stays in the background as
the online side (server connection, account, matchmaking, lobbies, the match's network setup) and the game is what
the player sees and drives with the controller. Shape and rules are SCV Online's and MK3D Online's
(`docs\ONLINE-IN-GAME.md` section 1); this section is the whole contract for the OPFG game. Launcher side:
`launcher\src\MenuBridge` on top of `MatchController`. Stand-in: `launcher\tools\fake_game.py` (`OPFG_FAKE_ASKS`).
Check: `e2e.py --only menus`.

**One game for everything.** The launcher's PLAY (`--play op` in tests, `MatchController::startPlayerGame`) starts
ONE game process with everything of 4.1 plus `OPFG_MENUS=1`; single player, training and every online match happen
in it. The launcher never closes it and never starts a second game beside it; when the player closes it, the search,
the series and the lobby are left. `OPFG_ONLINE_OPEN=1` (tests, a game started again): open the online menu by
itself once the main menu is up. Without `OPFG_MENUS` nothing of this section applies (the hold point is the main
menu, as in 4.3 and 4.4).

#### Where the game is, in `status.txt` (additions to 4.4)

| First line | Meaning |
|---|---|
| `away` | the game runs and the player is elsewhere in it (main menu, training, single player, options). The first status after `booting`. A `start` sent now is answered `away` again and not taken; the game is never parked or held from here |
| `ready` | **only while the online menu is up** (the game at its main menu behind it). A `start` may be taken |
| `ready at=select [picked=1]` | on a select **for online** or in the training before a match (round 28): after CASUAL or RANKED was taken in the menu the player picks a team and a stage for training, and trains; no `queue` ask is out before the training runs. Also after a lobby's `ready` and after `hold`. A `start` is taken here, also out of the training: the game goes to one select with the training's team on it. `picked=1` once the player picked |
| `ready … choice=rematch\|select\|leave` | the answer on the game's after-match menu (below), on any `ready` line |

All other lines are as in 4.4 (`starting`, `in_match`, `result`, `desync`, `disconnected`, `error`).
**`ready` → `away`** (the player closed the online menu, or went back from the online select): the launcher cancels
a running search, calls off a match found, accepted or connecting, and takes back a lobby Ready; `message` says so.
A match found while `away` is called off the same way; a series' next match waits until the game is `ready` again.

#### `ui.json` (launcher → game)

`<OPFG_SESSION_DIR>\ui.json`, UTF-8 JSON, one object, **replaced whole** (4.2's atomic replace) within 50 ms of any
change and at least once a second with a new `t`. **Every field is always there**; lists may be empty; unknown
fields are ignored (more may come). Text is printable ASCII only (the launcher writes `?` for anything else), ready to
draw; a row holds about 24 characters, a sentence about 60 (the game cuts or wraps). Read it at most every 200 ms.

**The one description is `contract\link.json`** (round 26): every key of `ui.json`, sample states, the menu presses
with what they ask for, and the verbs and keys of `ask.txt`, `cmd.txt` and `status.txt`. The tests of both sides read
it: `launcher\tools\e2e.py` and `try_online.py` check everything the launcher and the game really wrote
(`contract\check.py`), and `cargo test -p zakuro contract` runs the game's menu on its states. A new or renamed key goes
there first; a key that one side alone renames fails a test. The tables here explain; where they differ, the file holds.

| Field | Type | What it is | Changes when |
|---|---|---|---|
| `v` | int | `1`, the contract's version | never in this version |
| `t` | int | ms since 1970, when written | every write (at least once a second) |
| `game` | string | `op` | never |
| `account.state` | string | `signed_out`, `connecting`, `signed_in`, `offline` (no server) | the connection |
| `account.name` | string | the player's name ("" unless signed in) | sign-in |
| `account.rank` | string | the rank title in the chosen mode, ranked modes only ("" otherwise) | a ranked result |
| `account.badge` | string | a key for a rank picture; may be "" (the game draws `rank` as text) | as `rank` |
| `account.elo` | int | the rating (0 when not ranked) | a ranked result |
| `account.wins`, `account.losses` | int | the record in the chosen mode (ranked sets in a ranked mode) | a result |
| `account.error` | string | why not signed in ("" otherwise): the connection's trouble, or since round 13 the server's refusal of a sign-in or a new account in its own words (also shown as `message`), e.g. a name with a space: "An account name is 3 to 16 letters (A-Z, no accents), digits, '_' or '-': no spaces or other signs." | the connection, a refusal |
| `server.online` | int | players online (0 when offline) | every ~30 s |
| `server.in_matches` | int | matches being played in this game | every ~30 s |
| `server.notice` | string | the server's notice or message of the day, for two minutes ("" otherwise) | a notice |
| `modes` | array of `{id, name, ranked}` | what can be searched: `{"battle", "Team Battle", true}` | never in this version |
| `mode` | string | the chosen mode, `battle` | a `mode` ask |
| `settings` | array of `{key, name, value, values}` | the rows of ONLINE SETTINGS, in order (table below); `value` is one of `values` | a `set` ask |
| `lobby_options` | array of `{key, name, value, values[, off, why]}` | the rows of CREATE LOBBY: `private` (Off, On), `watchers` (round 12) and, in One Piece, `roster` (4.9): `off` holds the values that cannot be taken, `why` says why | the game's `cross=` |
| `roster` | `{value, values: [{key, name, grey, why}]}` | the rosters of a Casual search (4.9); `values` is empty in Dragon Ball's game | the game's `cross=` |
| `queue.state` | string | `idle`, `searching`, `found` (answer with accept/decline), `accepted` (waiting for the other), `connecting`, `starting` | the search |
| `queue.kind` | string | `ranked`, `casual`, or "" when idle | the search |
| `queue.mode` | string | the searched mode, "" when idle | the search |
| `queue.secs` | int | seconds searched so far | every second while searching |
| `queue.accept_left` | int | seconds left to accept (state `found`), else 0 | every second while found |
| `queue.opponent`, `queue.opponent_rank` | string | who was found ("" before) | found |
| `queue.ping` | int | the measured ping to them in ms, 0 before | found, connecting |
| `queue.text` | string | one ready sentence for the state ("Searching for a Casual match.") | the state |
| `series.kind` | string | `ranked` (a set), `casual` (rematches), or "" when none | a match from the queue |
| `series.opponent` | string | | |
| `series.mine`, `series.theirs` | int | matches won so far | a result |
| `series.to` | int | wins that take a ranked set, 0 in Casual | |
| `series.state` | string | `playing`, `choosing` (the after-match menu is open), `waiting` (this player chose, the other has not), `over` (shown 30 s), "" | the series |
| `series.text` | string | one ready sentence ("You 1, Zoro 0. Rematch? (12 s)") | every second while choosing |
| `series.secs` | int | seconds left on the after-match menu while `choosing` or `waiting` (the `ask`'s count), else 0 | every second while choosing |
| `series.match` | int | the number of the match being played, or of the next one while choosing (the last one when `over`) | a result |
| `series.them_choice` | string | the other player's answer so far, `rematch` or `select`; "" before (and always for a ranked winner) | their answer |
| `series.outcome` | string | with `state` `over`, from this player's side: `won`, `lost` (a ranked set), `left` (this player left), `they_left`, `timeout` (no rematch in time), `void` (nothing counted), `disconnected`; "" otherwise | the end |
| `series.elo`, `series.elo_delta`, `series.rank` | int, int, string | a ranked set's end: the rating after it, its change, the rank title after it (0, 0, "" otherwise) | the end |
| `pick` | object | the pick clock of the match being set up (below) | every second while it runs |
| `lobbies.at` | int | ms of the last list | a `lobbies` ask, then every 4 s for a minute |
| `lobbies.list` | array of `{code, name, host, players, max, state, locked, watchers, watchers_max, text}` | the game's lobbies, not this player's own: `code` 5 characters, `name` "Zoro's lobby", `players` 1 or 2, `max` 2, `state` `open` (one player: JOIN), `full` (two), `playing` (a match is on), `locked` a password, `text` ready ("1/2 LOCKED", "2/2 PLAYING"). Offer JOIN on `open` ones only. `watchers` (round 13): the places left to watch in the room, 0 when it takes no watchers or they are all taken; `watchers_max` how many it takes (0: none, 6 for Watchers On). Offer JOIN TO WATCH where `watchers` > 0; a row without the field (an older launcher) is as before | as `at` |
| `lobbies.join` | `{code, state, why, n, at}` | the last `lobby_join`: `state` `joining`, then "" once in (`lobby` appears) or `refused` with `why` `password` (wrong or missing: ask for the digits again), `full`, `gone`, `build` (another game build), `mods` (another mods folder, 4.4), `state` (the same mods, another start state, 4.4), `roster` (a cross or mixed room, a game without them, 4.9), `update` (an older launcher), `other` (`message` says why). `n` counts the `lobby_join` asks (one more each: a second refusal of the same code is a new one), `at` is the ms of the last change. Cleared by the next `lobbies` | the join |
| `lobby` | `null` or object | the room this player is in (below) | anything in the room |
| `leaderboard` | `{at, mode, rows: [{place, name, rank, elo, wins, losses, me}]}` | the ranked ladder, after a `leaderboard` ask (optional for the game: the launcher shows it too) | that ask |
| `message` | `{id, kind, text}` | `kind` `info` or `error`; show each new `id` once, for about 6 s. Every refused ask comes back here | a message |
| `update` | `{version, text}` | a release the server offers ("" when none). Updating is done in the launcher | sign-in |

`pick` (round 10), from the server's `match_go` until the game says `in_match`; the same seconds on both PCs:

| Field | Type | What it is |
|---|---|---|
| `state` | string | "" (no pick going on, or both done), `picking` (this player still picks), `waiting` (this player is done or kept their team with `again=1`, the other still picks) |
| `secs` | int | seconds left of the 60 (the `start`'s `pick=` counts the same); 0 when `state` is "" |
| `opponent` | string | whose pick it is about: the other player |
| `me_picked`, `them_picked` | bool | each side's pick done; theirs comes from their launcher through the server (it reads their `status.txt`: `picked=1` on the select, or `starting` without `picking=1`) |
| `text` | string | one ready sentence: "Pick your team: 42 s.", "Zoro has picked: 42 s.", "Waiting for Zoro to pick: 42 s." |

`lobby`, when not null (round 10: one mode, `battle`; no King of the Hill, Online Training or watching in the game's
rooms, which are two players):

| Field | Type | What it is |
|---|---|---|
| `code`, `name`, `host` | string | the 5-character code, "Zoro's lobby", the host's name (when the host leaves, the other is host and the name follows) |
| `state` | string | from this player's side: `waiting` (alone in it), `open` (two, not both ready), `starting` (both ready, the match starts in `starts_in` s), `match` (being set up or played), `after` (this player's after-match menu is up) |
| `starts_in` | int | seconds to the start while `starting`, else 0 |
| `turn` | string | whom the room waits for: the one not ready yet (`open`, one ready), the one still picking (`match`); "" for nobody |
| `text` | string | one ready sentence for this player ("Zoro is here: Ready, and the match starts.", "Waiting for a player. Share the code 7KX2Q.") |
| `lines` | array of string | the room's last 4 events, the newest last ("Zoro joined.", "Zoro won. You 1, Zoro 2.", "You are the host now.") |
| `locked`, `password` | bool, string | a password is set; the 4 digits, for the host only ("" otherwise) |
| `members` | array of `{name, me, host, ready, wins, text}` | the one or two players; `wins` their wins in this room against this opponent (0 again with a new opponent); `text` ready ("Host, Ready", "Not ready") |
| `actions` | array of `{key, name[, enabled]}` | what this player may do now, in order: `ready` or `unready` (greyed, `enabled: false`, while a match is on or the after-match menu is up), then always `leave` |

ONLINE SETTINGS (`settings`), each changed with LEFT/RIGHT through `set key=<key> value=<one of values>`; the
launcher saves it as its own setting and echoes the new `value`:

| `key` | `name` | `values` |
|---|---|---|
| `region` | Region | North America, South America, Europe, Middle East, Africa, Asia, Oceania |
| `max_ping` | Max ping | 60 ms, 100 ms, 150 ms, 200 ms, Any |
| `strict` | Strict ranked search | On, Off |
| `search_again` | Search again | On, Off (after a series, search again by itself) |
| `delay` | Input delay | 0 frames … 4 frames |
| `auto_delay` | Auto delay for ping | On, Off |
| `match_sound` | Match found sound | On, Off (the launcher plays the chime) |

CREATE LOBBY (`lobby_options`): `private` (Off, On). With On the game asks the host for **4 digits on the pad** and
sends them as `lobby_create private=On password=<4 digits>` (without `password=` the launcher makes 4 up); the host
sees them in the room as `lobby.password`, and a player who joins enters them the same way. The lobby's name is the
player's. One mode, `battle`; no rounds (decision 21). The game's rooms take no spectators.

#### `ask.txt` (game → launcher)

`<OPFG_SESSION_DIR>\ask.txt`, one line, `ask n=<count> <verb> key=value ...`: `n` counts the game's asks from 1
(for the logs), values percent-encoded as in 4.2. Written with 4.2's atomic replace; **write the next ask only once
the last is gone**: the launcher claims it by renaming it to `ask.txt.taken` (it looks every 100 ms), reads
`status.txt` first (a status written before the ask is acted on first), then does it. **There is no reply**: the
effect shows in `ui.json`; a refused ask sets `message` (kind `error`, with the reason).

| Ask | What the launcher does | The game then |
|---|---|---|
| `queue kind=casual\|ranked [mode=battle]` | starts a search with the saved settings (region, max ping, strict for ranked, delay; ranked at least 1 frame) | asks this only once its training runs (round 28), so nobody is offered a match on a select; the search's state is drawn over the training. `cancel` when the player leaves the training or goes back from its select |
| `cancel` | stops the search (declines first when a match is found or accepted) | back to the online menu (`ready`) |
| `accept` / `decline` | answers a match found; `decline` also calls off an accepted match until it starts; the search goes on after a decline | — |
| `leave` | leaves the series or set (a ranked set counted already is lost) | back to the online menu after the `park` |
| `mode value=<id>` | keeps the chosen mode | — |
| `set key=<key> value=<value>` | one ONLINE SETTINGS row | — |
| `lobbies` | asks the server for the list, again every 4 s for a minute | — |
| `lobby_create private=On\|Off [password=<4 digits>]` | creates the room (a search running is cancelled first; `mode=` and `koth=` are not read) | shows the room when `lobby` appears |
| `lobby_join code=<code> [password=<4 digits>]` | joins to play (never to watch: a full lobby is refused); `lobbies.join` says how it went | the room, or the digits again on `refused` `password` |
| `lobby_act what=ready\|unready\|leave` | one of `lobby.actions` | on `ready`: to the select by itself (`ready at=select`) to pick, the countdown starts once both are ready and the `start` (with `pick=`) comes there; on `unready`: back to the room; on `leave`: the online menu without the room |
| `leaderboard [mode=battle]` | asks for the ranked ladder (`leaderboard` in `ui.json`) | — |
| `quit [then=picker]` | nothing more than noting it; the game closes itself after writing it (`then=picker`: the launcher comes to the front) | exits |

An ask the launcher does not know is refused with "update Ohera Online" in `message`.

#### The match and after it

The match is 4.3 and 4.4 unchanged: `start` (taken at `ready` or `ready at=select`), `starting`, `in_match`,
`result`. After a result in a series (a queue match, Casual or Ranked), about a second after the game's `result`
(the server has both reports), the launcher sends **`hold`** (to the select, for the next match) and then the
after-match menu as 4.3's `ask` line:

`ask id=<series>/<n> secs=<n> select=0|1 opponent=<name> ranked=0|1 [waits=1|them=rematch|select] me=<name> wins=<mine>-<theirs> need=<n> match=<next> default=rematch|leave [choose=0] [test=<choice>]`

| Key | Meaning |
|---|---|
| `id` | the series and the matches played of it; the same `id` again is the same menu with something changed (update it, do not open it again); a new `id` is a new menu |
| `secs` | the seconds left **when the line was written**; count down from when it arrives (also while the result screen still plays), each line resets the count |
| `select` | `1`: CHARACTER SELECT may be taken by this player (Casual: both; Ranked: the last match's loser only); `0`: greyed |
| `choose` | `0`: this player has no say (Ranked: the last match's winner): REMATCH and CHARACTER SELECT greyed, LEAVE only; the other chooses |
| `waits` | `1`: the other player has no say and waits for this one (Ranked: this player lost the last match) |
| `them` | what the other player took so far (Casual). Never `leave`: a player who leaves ends the series at once (`park`) |
| `opponent`, `me`, `wins` | the names and the score in matches won, this player's first |
| `need` | Ranked: the wins that take the set (the server's `set_wins`, 3); 0 in Casual |
| `match` | the number of the next match (2 after the first) |
| `default` | what happens if `secs` runs out with no answer: Casual `leave` (the server's 60 s run out: the series ends), Ranked `rematch` (the launcher answers REMATCH for the player after 20 s; the server's limit for a set's next match is 90 s, after which the one not ready forfeits). The game need not answer when the count ends |
| `test` | tests only (`OPFG_TEST_GAME_CHOICE` in the launcher's environment): take this choice by itself |

The game draws **REMATCH, CHARACTER SELECT, LEAVE** with the score and the count. A set decided by this result gets
no `ask`: `park` and `series.state` `over` with `series.outcome`. The answer goes on the next `ready` line as
`choice=rematch`, `choice=select` or `choice=leave` (`ready at=select choice=…`, the game being at the select of the
`hold`). Then, from the launcher:

- **the next match:** `start`, taken at the select. **`again=1`** on it: this player keeps the last match's team and
  fights at once with it (no pick); without it the player picks (`starting … picking=1` until they do). The server's
  rule: REMATCH from both, both keep; CHARACTER SELECT from anyone in Casual, both pick; in a ranked set the winner
  keeps whatever the loser took (the loser picks after CHARACTER SELECT). The stage is the host's game's, as always.
- **the series' end:** **`park`: back to the online menu (`ready`)**, where `series.state` `over` (30 s),
  `series.outcome` and `message` say how it ended; with Search again on, `queue.state` is `searching` again.

**The result screen:** the game keeps its own result screen until its ending has played and decides how long that is
(keep it under about 6 s: the choice's time runs from the result). It claims every command at once (an unclaimed
`cmd.txt` is replaced after 2 s, and `ask` comes right after `hold`) and acts on `hold`, `park` and the `ask` once its
result screen is over.

**After a lobby match** (round 10): the same menu. The launcher sends `hold` (both games, to the select) and then

`ask id=lobby-<code>/<n> secs=60 select=1 opponent=<name> ranked=0 [them=rematch|select] me=<name> wins=<mine>-<theirs> need=0 match=<n+1> default=leave lobby=1`

- With **`lobby=1`** the third row reads **BACK TO ROOM** (the answer is still `choice=leave`); `wins` is the room's
  score between the two.
- `rematch`: ready for the next match, the same team; `select`: ready, picking again; `leave`: back to the room, not
  ready (`park`). Casual's rule for the teams: REMATCH from both, `start … again=1` for both; CHARACTER SELECT from
  either (or a Ready from the room), both pick (`pick=`).
- When the other player goes back to the room or leaves the lobby, or the 60 s run out, the launcher sends **`park`**
  (the game shows the room: the online menu with `lobby`) and `message` says why. The menu closes by itself when the
  next match starts (its `start` comes to the select).
- Why the menu and not straight back to the room: the game's rooms have two players and nobody watching, so every
  room is the "room of two"; the owner called Casual's menu "perfect"; REMATCH keeps the teams, which a Ready in the
  room cannot; BACK TO ROOM is one press away.

**Leaving** (LEAVE or `ask leave`; closing the game between matches leaves a Casual series, and in a set is taken as REMATCH): a Casual series just ends; a ranked set with
a match counted is **lost by the one who leaves, whatever the score** (1-0 up and leaving still loses; ratings change
as for a set played out); a set where nothing counted yet ends without a rating change.

#### Watching (round 12: server and client built, the game's side waits on the runtime)

A lobby's fight can be watched by others in the room: two play, the rest watch. The watcher's game plays the fight
on its own console from the players' words (rollback round 9, `rollback-watch.md`), so it needs the players' build
key (4.4: build id and start state).

- **The feed** is the players' session log: its lines that begin `f `, `m `, `w `, `h `, `e ` (the record, a match's
  seeds, each frame's two words, a state hash now and then, the end), about 1 KiB a second.
- **A player's launcher** reads on in `<session>\net-<match>.log` every 0.5 s and sends its whole lines of those
  kinds to the server (`feed {match, format: "lines", data}`). The server keeps the first sender's and drops the
  other player's (the same lines).
- **The server** keeps the match's lines from the start (up to 8 MB) and hands each watcher everything so far, then
  each new piece. A watcher who joins late gets the whole feed from the `f` line: the game runs every frame from 0.
- **A watcher's launcher** appends the bytes as they come to `<session>\watch-<match>.feed` (exactly the players'
  lines; a piece may end inside a line) and sends its game
  `start game=op mode=battle watch=1 feed=<that file> ranked=0 match=<id> p1_name=<…> p2_name=<…> seed=<…> rounds=1`.
  The game follows that file (`watch_start { feed, follow: true, behind: 30 }`) and says `starting`, `in_match`,
  `result` (after the feed's `e`) or `error <text>` / `disconnected` as for a match; the launcher then sends `park`.
  A watcher's result is never reported.
- **`ui.json`**: `lobby_options` has a second row `watchers` (Watchers, Off / On: up to 6 watchers);
  `lobby.watchers` `[{name, me}]` lists them apart from `members` (the two players); `lobby.watching` is true for a
  watcher, whose `actions` is only `leave`; `watch {state: "" | "watching", text}` says when this game plays a fight
  from a feed.
- **Asks**: `lobby_create … watchers=On`; `lobby_join code=<5> [password=…] watch=1` joins to watch (a full room
  too; refused as a player's join when the build key differs).
- **Checked with the stand-in game** (e2e `watch`): A and B play a lobby match of 12 s, C joins to watch 4 s in; C's
  feed file equals the players' lines byte for byte (8,906 bytes, 720 frames). Not checked: a real game (it cannot
  watch from a feed yet), a network other than this PC's loopback.

**Rooms of more than two (later).** MK3D's King of the Hill: up to 8 in a lobby, two play, the rest stand in a line
and watch; the winner stays ("king", with a streak), the loser goes to the back of the line, the next in line plays;
one who leaves the line is skipped. The server still has it (`koth`). For OPFG I would keep **winner stays, loser to
the back of the line, the rest watch** as the one rotation (a `rotation` row later if the owner wants "Loser stays"
or "Take turns"), the line shown in `lobby.watchers` in its order, and the pick clock for the one coming in.

#### When the launcher is not there

- **The game was started without it** (`Play One Piece.cmd` by hand, no `OPFG_NET` or no `OPFG_MENUS`): Grand
  Online opens a screen that says online needs the launcher ("Start Ohera Online and choose PLAY"), with BACK only.
  Write nothing.
- **The launcher stops writing** (`t` older than 5 s, or `ui.json` missing): show "The launcher is not answering",
  stop offering online choices (BACK only) and write no asks; carry on as soon as a fresh `t` comes. A match in
  progress goes on (the core's session does not need the launcher); its result waits in `status.txt`.
- The launcher puts the game in a job object, so a launcher that exits takes the game with it.

**Not in the game's menu**: sign-in and new accounts (the launcher's first run; the game shows `account.state` and,
signed out, "Sign in in the launcher"), Build game, updates, controls and display settings, text chat, King of the
Hill and Online Training. Watching, left out in round 10, is "Watching" above since round 12 (the core plays a fight
from a feed since rollback round 9).

### 4.6 One-PC test without a server

`"Ohera Online.exe" --local-test` starts two games; once both say `ready`, game 1 gets `side=1 local_port=<a>
remote=127.0.0.1:<b>` and game 2 the mirror, same seed and match id.

### 4.7 The online client with no window (`OPFGOnline.exe`, for the game's tests)

`OPFGOnline.exe` is built beside the launcher (`launcher\build.cmd`) from the same library, `opfg_online` (Qt Core
and Network only, no window). It does what the launcher does after PLAY and nothing else: it connects, signs in,
starts the player's game with `OPFG_MENUS=1` and serves its online menu through `ui.json` and `ask.txt` (4.5). The
game cannot tell it from the launcher. It is not in the player package yet.

    OPFGOnline.exe --config <folder>\opfg-launcher.ini [--server 127.0.0.1:7877 --fingerprint <hex>]
                   [--game-exe "dist\Play One Piece.cmd"] [--user <name> [--password-env VAR] [--register]]
                   [--play op] [--test-keys]

- **Settings**: the launcher's own file. Without `--config`, the one beside the exe, as the launcher. One client per
  settings file: it will not start beside a launcher on the same file (both would write the same `ui.json`).
- **Sign-in**: `--user` with the password in an environment variable (default `OPFG_DEV_PASSWORD`). Without
  `--user`, it uses the token the launcher saved (`account/token`).
- **The game's menu**: always the game's. `dev/online_pages` is ignored and the settings file is not changed.
- **When it ends**: when the game closes. The game is in its job object, so it closes with the client.
- **Output**: what it does, one line at a time on stdout, including `session <folder>`.
- **`--test-keys`**: each stdin line that starts with `keys ` goes to the game's `cmd.txt` through the client's own
  queue. With `OPFG_TEST_KEYS=1`, this lets a test press the game's buttons without racing the client for the file.

**For tests, `launcher\tools\online_rig.py`** runs a local server and two clients with the real game:

    python launcher\tools\online_rig.py --build <folder of OPFGOnline.exe> [--game "dist\Play One Piece.cmd"]
                                        [--players 2] [--work work\opfg-launcher\rig] [--seconds 0] [--keep]

- **The server**: on 127.0.0.1:7877, nothing else.
- **Each player (`a`, `b`)** has a folder `<work>\rig\<who>\` with its own settings, account, game data
  (`gamedata`: the play build's settings with the sound off, and its mods), `client.log` and `keys.in`.
- **`<work>\rig\rig.json`** gives each game's session folder once it exists. The folder holds `cmd.txt`,
  `status.txt`, `ui.json`, `ask.txt` and `game.log`.
- **Pressing buttons**: append a line such as `keys seq=10:DOWN,40:A` to `<who>\keys.in`. The rig hands it to that
  client, which writes it to `cmd.txt` in its own queue.
- **When it ends**: after `--seconds`, when the games close, or on Ctrl+C. It then deletes `<work>\rig` unless
  `--keep` is given.
- **`--stand-in`**: runs `fake_game.py` in place of the real game.
- **Scripted presses**: `--script-a` and `--script-b` take steps `<condition>[+<seconds>]:keys seq=...`. The
  conditions are `status=<start of the status line>`, `queue=`, `series=`, `select`, `picked`, `picking`,
  `signed_in` and `results=<n>`; the
  script's docstring has the details.
- **`--check casual`** is step 5's check of `ONLINE-IN-GAME.md`. It passes once both games have reported a result
  the server has, and both are back on their online menu (`ready`). By default it presses through the planned
  screens; replace the presses with `--script-a`/`--script-b` when the screens differ. With stand-in games it
  passed on 2026-12-03 (`--stand-in`, the asks in `OPFG_FAKE_ASKS`, no presses). **With the real game (Zakuro
  `a4f17fb`, library `5903883352fa9b67`) `--check casual` and `--check ranked` passed on 2026-12-04**, each with
  its pick. The presses were: main menu `DOWN,A`; the row; the match found box `A`; then the pick (the box takes
  the pad, so the accept comes first). Both games ran with the play build's `layout=follow wide=true`. (Then the
  game answered the after-match menu with `leave` by itself; since its round-15 exe it waits for the player, so
  `--check casual` alone ends when the server's 60 s run out.)
- **`--check casual-series` and `--check ranked-set`** are step 6's (round 9). Casual: three matches, REMATCH from
  both (the second `start` must carry `again=1`), CHARACTER SELECT from `a` (the third must not), then `a` leaves;
  it passes when the server closed the series as left after three matches, both games are on their online menu and
  `ui.json` says `left` for `a`, `they_left` for `b`. Ranked: a set to its end (first to 3), the loser taking
  REMATCH; it passes when the server has the set won and `ui.json` says `won` and `lost`. `--choice test` (the
  default while the game does not draw its menu): the games answer the menu by themselves from the `ask`'s `test=`
  (`OPFG_TEST_GAME_CHOICE`), and every later pick is pressed when a game waits for it (`picking=1`; steps that start
  with `*` repeat each time their condition comes true anew). With stand-ins (the asks made for them) both passed on
  2026-12-04. **With the real game on 2026-12-04 (the runtime's exe with the menu, built 11:57 from its round-15
  work), both passed with `--choice keys`, every choice pressed on the game's own menu** (REMATCH `70:A`,
  CHARACTER SELECT `70:DOWN,90:A`, LEAVE `70:DOWN,90:DOWN,110:A`, once the status is `ready at=select` and
  `series.state` `choosing`): the Casual series with `OPFGOnline.exe` and again with the launcher itself
  (`--client launcher`: `"Ohera Online.exe" --play op` with no window, presses through the game's `keys.txt`, as
  `e2e.py --real`), the Ranked set 3-0 (`a` mashes A through each fight, so the set has winners; a match nobody wins
  counts for nothing). Both games on `layout=follow wide=true`.
- **`--check lobby`** is step 7's (round 10), real game only (the stand-ins' lobby is `e2e.py --only menus`). `a`
  hosts a private lobby (password 4321); `b` lists it, joins with a wrong password (refused: `lobbies.join` `why`
  `password`), then the right one; both Ready; a match (both pick: the start carries `pick=`); the after-match menu,
  REMATCH from both; a second match (`again=1`, no `pick=`); `a` takes BACK TO ROOM, both are back in the room; `b`
  leaves, `a` leaves. Then `b` hosts a public lobby, `a` finds it in the list and joins, `b` (the host) leaves and
  `a` is the host ("You are the host now." in `lobby.lines`), and leaves. It passes when every step was done, both
  games are on their online menu with no lobby, each reported two results, and the starts were `pick=` then
  `again=1`. **Since round 11 every lobby step is pressed on the game's own LOBBIES pages** (runtime round 16:
LOBBIES is the online menu's third row; CREATE LOBBY the list's first, Private a step to the right, four digits on
the pad; READY takes the game to its select; B then A leaves the room); `{join}` in a step is the presses to the other
player's lobby in this list. `b` picks 20 s after its start, and the check needs `a` to have seen `ui.json` `pick`
`waiting` meanwhile. The pick is the runtime's whole pick by rule (`10:A,70:START,130:A,460:A`: fighter, START, Yes,
the stage select's first stage). **With the real game on 2026-12-04 (a copy of the runtime's exe built 17:37,
library `2ee85c9538cc1488`) it passed with `--choice keys`**: `a` saw "Waiting for <b> to pick: 51 s.", both
games on `layout=follow wide=true`.
- **The screens check**: `--check` and `e2e.py --real` fail when a game's `settings:` line (Zakuro patch 0031)
  does not have the play build's `layout` and `wide`.

### 4.8 The player opens the game alone (round 11: the client's side built, the game's to do)

The game started without the launcher (`dist\Play One Piece.cmd` double-clicked, no `OPFG_NET`) starts
`OPFGOnline.exe` itself when the player takes Grand Online (way 3 of round 9's choice: no launcher window). From then
on its online menu works exactly as under the launcher (4.3 to 4.5).

**Where the client is: `client.txt`.** The launcher writes, each time it starts, `<Local AppData>\OPFG\client.txt`:

    online=<folder>\OPFGOnline.exe
    launcher=<folder>\Ohera Online.exe
    config=<the settings file>
    sessions=<the sessions folder>
    version=<the launcher's version>

- `<Local AppData>` is the known folder (`SHGetKnownFolderPath(FOLDERID_LocalAppData)`), not the `LOCALAPPDATA`
  variable, which `Play One Piece.cmd` sets to the play build's own folder. `key=value` lines, plain paths, unknown
  keys ignored, replaced atomically.
- The client is installed beside the launcher (the same folder and Qt DLLs). A launcher started with `--config`
  (tests, another profile) does not write the file; `OPFG_CLIENT_FILE=<file>` names another file, for the launcher
  and the game alike (tests).
- No file, or no `online=` exe on disk: the game keeps the screen of 4.5 "When the launcher is not there".

**What the game does on Grand Online:**
1. It makes a session folder `<sessions>\op-<yyyyMMdd-hhmmss>-alone` (`-2`, `-3` … if it exists).
2. It starts, with no console window and its own environment, `"<online>" --attach "<session>" --pid <its own pid>
   --play op --config "<config>"`, not in a job object.
3. From then on it is a game with `OPFG_NET=1 OPFG_MENUS=1`, `OPFG_CMD=<session>\cmd.txt`,
   `OPFG_STATUS=<session>\status.txt` (and `OPFG_LOG`, `OP_NET_LOG` in that folder if it likes). The client never
   sends `quit`: the game is the player's.

**The cover while it comes up: `<session>\online.txt`**, one line, replaced atomically by the client:
- `starting` at once: the game shows a cover (CONNECTING TO OHERA ONLINE).
- `ready` once its first `ui.json` is out: from then on `ui.json` says the rest (`t`, `account`, `server`, as 4.5).
  Signed out (no saved sign-in, or it expired), `account.state` is `signed_out`: "Sign in once in Ohera Online".
- `error <why> text=<%-encoded sentence>`: `busy` (the launcher or another client runs on those settings),
  `settings`, `game` (no such pid): the sentence and BACK.
- No `online.txt` 10 s after the start (the exe did not run): "The online client did not start."

**How it ends.** The client watches `--pid` and exits within a second of that process ending (a search, a match
found, a lobby are left as when the launcher's game closes). Leaving Grand Online does not end it (`away`); the game
starts a new client only when `ui.json`'s `t` is older than 5 s and `online.txt` is not `starting`.

**A launcher already open (0.1.3, found by the owner on 0.1.2).** The home's PLAY starts the game as single player
(`startSolo`: the player's own save, no `OPFG_NET`), so Grand Online in it starts the client as above, and the client
cannot take the lock the launcher holds. Up to 0.1.2 it said `error busy` ("Ohera Online is open: close this game and
choose PLAY there.") and online could not be reached from a game PLAY started. Since 0.1.3 the client hands the game to
the launcher instead (`AttachLink`): over the local socket `OheraOnline-attach-<SHA-1 of the settings file's path>`,
one line `attach <game> <pid> <session folder, %-encoded>`, answered `ok` or `no <sentence, %-encoded>`. The launcher
takes it with `MatchController::adoptPlayerGame`: single player's game (the play file's `cmd.exe`, the game its child)
is let go, not closed, and the game becomes the player's game through the folder it made (`attachPlayerGame`), as an
OPFGOnline `--attach` would serve it; the launcher writes `online.txt` `ready` once its first `ui.json` is out. A game
the player opened alone while the launcher is open is taken the same way. Refused, with the launcher's sentence in
`online.txt`: another game open in the launcher, a search or match under way, a test. A launcher too old to answer
leaves the old `error busy`. The player's own save is the single player's; the game switches to the netplay save for
online by itself, as when opened alone, and back on B.
Checked: `launcher\tools\attach_test.py` (a stand-in whose child process plays the game; `--real <Play One Piece.cmd>`,
the real game on a new data folder with its presses by frame, to its online menu: `status.txt` `ready`).

**The server** is the settings' `server/address` (127.0.0.1:7877 on this PC today; nothing is deployed).

**Checked (round 11, the client's side only):** a stand-in process as the game, `OPFGOnline --attach`: `online.txt`
`starting` then `ready` in 0.4 s, `ui.json` signed in and fresh; a second client on the same settings: `error busy`,
exit 2; a dead pid: `error game`; the game's end: the client gone 0.6 s later; the launcher wrote `client.txt`. The
game's side is the runtime's (shared note `launcher-client-alone.md`).

### 4.9 Cross battle (round 14; one roster for every mix since round 28)

Rollback round 10, runtime round 24: both play in sessions inside the One Piece program, with Dragon Ball's
fighters in One Piece's mods folder. Those files are not in `mods=` (round 28): players with and without them meet in
One Piece's roster, and `cross` is grey with a reason for who lacks them. The session itself compares them when the
teams make it a cross battle.

- **A team choice inside `battle`, not a mode of its own**: the roster, `op` (One Piece's fighters, the default),
  or `cross` (both games' fighters and assists in any mix). The fight, the pick clock, the after-match menu and the
  lobbies are the same. Until round 28 there was a third, `mixed`, and `cross` took whole teams only: the owner wants
  one (decision 125). **Any other word is refused, not guessed**: by the server (`bad_request`), the launcher (a
  refused ask) and the game (`error unknown roster <word>`).
- **Casual and lobbies only.** Ranked is One Piece's ladder alone (the server refuses a ranked search with another
  roster, `bad_mode`); a ladder of their own per roster may come later, never mixed into One Piece's.
- **Which game can**: a game says `cross=1` in a status line (its `ready` line; runtime: not built yet). The
  launcher keeps it until the game says `cross=0` or a game boots anew. Until the game says it, nothing but `op` is
  offered; the test switch is the setting `dev/cross=true` or the variable `OPFG_LAUNCHER_CROSS` (the launcher's,
  not the game's).

**What the game's menu reads (`ui.json`)**

| Field | What |
|---|---|
| `roster` | `{value: "op", values: [{key, name, grey, why}, …]}` with `op` "One Piece", `cross` "Cross battle". Until the game said `cross=1` the second is `grey: true` and `why` says "Needs Dragon Ball's files."; the menu shows them grey with that sentence |
| `lobby_options` | a third row `{key: "roster", name: "Roster", value: "One Piece", values: ["One Piece", "Cross battle"], off: [], why: ""}`; without `cross=1` the second is in `off` and `why` is that sentence |
| `lobbies.list[].roster` | each room's roster (`op` for an older server's rows); `text` gains " CROSS" |
| `lobby.roster` | the room's roster, the same for its host, its joiner and its watchers |
| `lobbies.join.why` | two more refusals: `roster` (a cross room, and this game has no `cross=1`) and `update` (a launcher from before round 14). The game has a sentence for each |

Until round 26 the launcher wrote `rosters: ["op", …]` and the game read `roster`: a Casual search could only be One
Piece's, though both sides had passed their own tests.

**What the game's menu sends (`ask`)**

- `queue kind=casual mode=battle roster=cross` (no `roster` = `op`). Refused with a message when the
  game cannot (grey in `roster`) or with `kind=ranked`.
- `lobby_create private=Off watchers=Off roster=cross` (the id or the row's words, "Cross battle").
- `lobby_join` as before: the room's roster comes with it, the joiner does not choose.

**What the launcher sends the game**

- `hold roster=<r>` when a search begins (the player picks while it runs) and after a match of a series or a room
  (`hold` on the result). `start ... roster=<r>` on every start, a watcher's too (`watch=1`). The key goes only to a
  game that said `cross=1`, or when the roster is not `op`: a game from before round 24 never sees it. The app
  (patch 0070): `op` turns the cross select off, `cross` on; no key leaves `OPFG_CROSS` as it is.
- A room's `hold` when it is entered is not sent: in a room the select comes after the start, and `hold` would take
  the game off its LOBBY page. The `start`'s `roster=` sets it.

**The server**

- `queue_join` and `lobby_create` take `roster` (absent: `op`). Only equal rosters meet (`QueueEntry.key`); a lobby
  keeps its host's; `match_found`, `spectate` and the lobby's state and list row carry `roster`. A series keeps its
  first match's roster.
- `lobby_join` to a room whose roster is not `op` needs the hello feature `roster` (else `update_needed`) and the
  roster in the join's `rosters` (the launcher sends the game's; absent: all), else `roster_mismatch`.
- Not built: the game
  echoing `roster=` in `ready at=select`.

## 5. The server

`server\` is MK3D's server as this project's own instance: TLS/TCP NDJSON for sessions (accounts with scrypt
passwords and login tokens, Casual and Ranked queues, accept/decline, Ranked sets, Casual series with rematch,
lobbies with spectators and King of the Hill, leaderboards by Elo and by Respect, crash and desync reports, notices,
update offers) and a UDP rendezvous (hole punching, relay for players who hide their address or cannot reach each
other). Its wire protocol is MK3D's `docs/PROTOCOL.md` sections 1 and 2 at `95f4a84`, with these differences:

- game ids `op`, `dbz`, `cross`; modes `battle` (queued, ranked) and `training` (lobby only, never ranked);
- `queue_join`, `lobby_create` and `lobby_join` carry `"build": "<id>"` (up to 96 of `A-Za-z0-9_.:-`, `""` for an
  unstamped build). Searches meet only the same build (it is part of the queue key); a `lobby_join` with another
  build than the host's gets the error `build_mismatch` (spectators too: they replay the players' inputs);
- one product, `opfg`;
- round 10, for the game's menus (4.5): `match_state` (a launcher's word for its game in the match) is passed on to
  the other player as `peer_state {match, state}` when it changes (`picking`, `picked`, `in_match`: the pick
  clock); `lobby_ready` takes `choice` (`rematch`, `select`, `room`: the after-match menu's answer, shown as each
  member's `choice` in the lobby state and cleared when a match starts or a new player joins); a lobby's
  `match_found` carries `again` (true when both took REMATCH: both keep their teams); `lobby_create` takes
  `spectators` (at most the server's own limit; 0 for the game's rooms).
- round 13: **account names** are 3 to 16 characters of `A-Z a-z 0-9 _ -` (no spaces, accents or other signs;
  unique whatever their case); a name that is not is refused with `bad_name` and that rule as its message, which
  the launcher shows (its first run checks the same before sending) and puts in `ui.json` `account.error` and
  `message`. Passwords are 6 characters or more.
- round 11: a `lobby_join` whose build differs from the lobby's only after `:mods-` (the same game build, another
  mods folder, 4.4) is refused with `mods_mismatch` and a plain sentence; any other difference stays
  `build_mismatch`. Searches pair equal build strings as before, so different mods never meet there either.

State in SQLite (`--db`); queues, lobbies and matches in memory. `python -m server --help` lists the options.

## 6. What is stubbed or missing

- The pick before the start (decision 18): the launcher sends `hold` when a search begins, but a match found at
  once can start before the player picked; the game then takes the first fighter (section 4.3, asked of the game).
- The fixed netplay save: `save=` is sent only when `build\<game>\netplay-save\` exists; nothing makes it yet.
- The spectator feed: the launcher opens the feed port and the server relays it, but the stand-in game writes no
  feed (the `lobby` scenario's feed was 0 bytes); what a spectator sees is the game side's.
- Ranks: neutral stand-in names (Beginner … Champion, Hero, Legend, Mythic, Titan, Immortal, Grand Champion,
  Supreme, Apex) until the owner chooses; **the one table is `server\elo.py` `RANKS`** (title and the Elo it starts
  at; `WINS_TITLES` names the two shown by wins before a player has Elo). The launcher and the games take the names
  from the server; no rank badges are drawn (the MK art was removed, `launcher\data\ranks` is empty).
- No game art: the home's cards show the game's short id until a game has been played (the launcher then takes
  pictures of the running game's window, as in MK3D).
- Rosters are empty: teams and stages are picked in the game. A launcher-side pick needs the roster ids.
- Self-update: off until a release feed is set up. `server\protocol.py` `RELEASES_PAGE` is `""` (it named MK3D's
  GitHub releases), so a too-old launcher is told only to update; the server offers a release only when started
  with `--update-file`. The tests use `releases.example.invalid` addresses.
- Support page: the fork's YouTube and Twitch links (MK3D's channels) were taken out; it says no channels are set
  up yet. The owner adds this product's in `launcher\src\SupportPage.cpp`, one row each.
- No address of another project remains in `launcher\` or `server\` (the only outside addresses are SDL's source
  in `launcher\CMakeLists.txt`, the licences' and Qt's pages, and the UPnP schema names).

## 7. What the other sessions need to do

**Runtime (game side)**, in the shared notes (`launcher-real-game.md`): a `start` taken before the player picked
waits for the pick (`starting picking=1`, 30 s); `ready at=select picked=1`; decode `%XX` in values; spectators
(`watch=1`, `feed=`) and online training; run `desync`, `disconnected` and the errors against the launcher.
**Engine map / runtime**: the netplay save folder at `build\<game>\netplay-save\` (or say where it will be).
A way to build `dbz-jp` (Phase 3).

## 8. Choices for the owner

- **The name** (one constant in each of `launcher\CMakeLists.txt` and `server\protocol.py`; the logo is a stand-in
  drawn from the letters, `launcher\tools\make_logo.py`).
- **The look**: MK3D's dark-and-gold home was kept as it is. A One Piece look (colours in `launcher\src\Theme.h`)
  and art the owner may use are open.
- **Rank names** for the ladder: one table, `server\elo.py` `RANKS` (stand-in names now).
- **Support links**: this product's channels, if any (`launcher\src\SupportPage.cpp`).

## 9. The player package

**Ohera Online, round 15 (2026-12-15): the name, the licences, the export, the zip.** The product is called **Ohera
Online**. Players see it in the launcher's title, pages and messages, in the server's sentences and certificate, in the
package folder `Ohera Online` and in the launcher's file `Ohera Online.exe`. Internal names stay (`OPFG_*` variables,
`OPFGOnline.exe`, `opfg-launcher.ini`, `client.txt` under `Local AppData\OPFG`, the module and folder names the tools use).
**The settings folder's name changes** with the product's name: the launcher's settings folder is
`Local AppData\OPFG\Ohera Online` now (it was `OPFG\OPFG Online`); only this PC's has settings, so nothing is lost for anyone else.
The game's own sentences (patch `0080`) and `tools\build\make_play.py`'s say Ohera Online too since runtime round 28.

- **Licences**: `tools\publish\licenses.py` makes `licenses\` (one text per part, 269 Rust crates in one file with their
  texts) and `NOTICE.txt`; `make_package.py` calls it. It copies every text that is on this PC and stops with the exact
  source for one that is not; two things it cannot show are said in `NOTICE.txt`: Microsoft's redistributable terms for
  the Visual C++ runtime DLLs, and the copyright holder of 3dsrecomp (its `Cargo.toml` says MIT, its repository has no
  licence file).
- **The export**: `tools\publish\export.py --out <folder>` makes the sources for publishing, from the committed files
  only, with no history; `--selftest` shows each kind of failure once. Our notes (`STATUS.md`, `PLAN.md`, `RUNTIME.md`,
  `docs\state\`, `AGENTS.md`) stay out, so do `tools\sig\sigs.json` (the game's code bytes, made from a dump), and a
  tracked document on neither list stops it. Private paths are made general in the copy, not in ours.
- **The zip**: `make_package.py --out <folder> --zip <file.zip>` from a checkout whose changes are all committed: the folder
  `Ohera Online` in one zip, with `<file>.sha256`; `VERSION.txt`'s first line is `Ohera-Online 0.1.0, packaged <date>`.
  `package_test.py` follows the new names and looks for the licences, `NOTICE.txt`, the README and the version.

**Made and tried on this PC since round 27** (`tools\build\make_package.py`, `package_test.py`; results in `RUNTIME.md`,
"Round 27"). Nothing is published. What differs from the plan below: the launcher finds a package by its `package.json`;
Python is a trimmed copy of the one that runs the script (22.8 MB), not the embeddable zip; the programs are in `app\`;
the C++ runtime is four DLLs beside them; the compiler folder is 226 MB; the whole is 327 MB.

Written by the launcher session, round 6, 2026-12-03. The sizes were measured on this PC: the play build of
library `60dc872eac335f25` and the launcher build of round 4. **Nothing of the game ships.** The game's program,
pictures, text and the recompiled code are made on the player's PC from the player's own dumps. They are never in
the package, on the server or in git.

### What the player brings

- **One Piece: Great Pirate Colosseum** (JP), the cartridge dump (`.3ds`/`.cci`/`.cia`), decrypted.
- **Its 1.1.0 update** (`.cia`), decrypted. Both are known by what is inside them, not by the file's hash
  (`docs\BUILD.md` "What it needs").
- *Optional:* **DRAGON BALL Z Extreme Butoden** (USA). It gives the official English of the shared menus and the
  missing Latin glyphs (`tools\formats\build_english.py`). Without it, the English is ours where we have it and
  Japanese elsewhere.
  Later, Dragon Ball (JP 1.6.0) for cross battle (Phase 3).
- A 64-bit Windows 10 or 11 PC with a GPU (Zakuro draws with Vulkan or OpenGL) and about **1.5 GB free** (below).

### What the package holds

| Part | Size | What it is | Licence | What the licence asks of us |
|---|---|---|---|---|
| The launcher (`Ohera Online.exe`, SDL3 linked in) | 3.9 MB | Build game, updates, first-time settings, sign-in; the online client until decision 23 is done | ours (MIT, `LICENSE`); SDL3 zlib | SDL: nothing (attribution optional) |
| Qt 6.12 (Core, Gui, Widgets, Network, Svg, platform/style/tls/image plug-ins) | 31 MB | the launcher's windows, TLS through Windows' own Schannel | LGPL-3.0 (`launcher\licenses`) | ship the LGPL and GPL texts and Qt's notice (done: `launcher\licenses`); keep Qt as replaceable DLLs (it is); say where Qt 6.12.0's source is, or ship it on request |
| The app, `zakuro.exe`, built with our patches (`patches\zakuro`) | 22.4 MB | the 3DS runtime and our rollback core | MIT (fearkov/zakuro), plus about 480 Rust crates (mostly MIT/Apache-2.0) | ship Zakuro's MIT notice and a generated third-party notice for its crates (`cargo about` or similar; not made yet). Our patches are MIT: publish them as source with the package |
| `3dsrecomp.exe`, built at the pin `730fbac` | 1.3 MB | the recompiler (ARM to C) | MIT plus its crates | as for Zakuro |
| **The compiler** (below) | 200 to 300 MB | turns 3dsrecomp's C into the library | Apache-2.0 with LLVM exception (LLVM); mingw-w64's files are ZPL / public domain | ship the LLVM licence; mingw-w64's notices |
| The build tools (`tools\build`, `tools\formats`, `text\en`, `overrides\op-jp`) | about 1 MB | carving, the build id, the English text and pictures, our hand-written functions | ours (MIT) | nothing |
| Python, the Windows embeddable zip, pinned | about 20 MB unpacked | runs the tools above (standard library only) | PSF licence | ship its licence (it is in the zip) |
| VC++ runtime (`vc_redist.x64.exe`, or its DLLs beside the programs) | 18 MB | `zakuro.exe` and `3dsrecomp.exe` import `VCRUNTIME140.dll` | Microsoft's redistributable terms | allowed as it is; or build both with the static runtime (`+crt-static`) and drop it |
| Licences and notices | < 1 MB | all of the above, in one `licenses\` folder | | |

Download: about **300 to 400 MB**, and about 150 MB zipped. Most of it is the compiler. The launcher, the app and
the tools alone come to about 80 MB.

**What a player's PC holds after Build game** (made there, from the player's dumps; measured here):
- `game\op-jp-base.cxi`, 230 MB: what the app runs.
- The update beside it, 80 MB. A hard link or the carved program alone would do.
- `code\op-jp-1.1.0.cxi`, 78 MB: what 3dsrecomp reads. It can be deleted after the build.
- The C and objects, 310 MB: deleted after the build.
- **The library, 86 MB.**
- The English files, 11 MB.
- The netplay save and start states: a few MB, made by the app on its first run (`docs\BUILD.md`).
- Peak about 0.9 GB; kept about 0.45 GB.

### The one compiler, or a prebuilt library

The build id (decision 15) holds the compiler's version, so every player must use the one compiler the package
ships. Shipping the library ready-made would avoid the compiler, but **the library is the game's code, recompiled.
It cannot ship** (decision: nothing of the game ships). The compiler therefore ships, and every PC makes the same
library from its own dump.

**What the build uses today:** LLVM's `clang.exe` (23.1.4, from `mk9-rollback\external\llvm`, 4 GB as a whole).
Its target is `x86_64-pc-windows-msvc`. The linker is already LLVM's own `lld-link` (`clang -###` says so; round 14
wrote Visual Studio's `link.exe` here, which was wrong). What does come from Visual Studio and the Windows SDK are
their headers and the static runtime `libcmt` with the SDK's import libraries. A player has neither, and they
cannot be shipped.

**Choice 2 works, measured in round 26 (2026-12-15), without a download.** `tools\build\toolchain.py` makes a
folder with `clang.exe`, `lld-link.exe`, `llvm-ar.exe`, clang's own headers, two small headers of ours and the few C
functions of `tools\build\toolchain\opfg_rt.c`. The generated code calls no function of a C runtime, so nothing
else is needed: no mingw, no `kernel32.lib`, and no change in 3dsrecomp. Checked:

| What | Result |
|---|---|
| One Piece's whole library, built in an environment without Visual Studio or the SDK in it (112 s on this PC, as with them) | works; build id `6680db5b8f3ed30d`, the normal one `987b63613652e8b4` |
| Two builds in two folders | the same SHA-256, byte for byte (`-brepro`) |
| Against the normal build's 181 objects | every section of every object is the same: only the linked runtime differs |
| The library's size | 89,208,320 bytes (normal: 89,308,160); it imports nothing (normal: `KERNEL32.dll`, all of it for `libcmt`) |
| The compiler folder | 226.2 MB; 78.6 MB as a zip, 55.4 MB as a `.tar.xz` |
| `link_test.py --only versions,match --recomp2 <its folder>` (one game with each library, real games) | without the test's switch both refuse in words; let through, a match and a rematch with the same results on both |

**Recommendation: choice 2, not llvm-mingw.** It is here and proven, is the very compiler every check so far was
made with, and needs no download. llvm-mingw would be another compiler build with a runtime the library does not
use. It is the normal compiler since round 27 (decision 123): One Piece `6680db5b8f3ed30d`, Dragon Ball `d9c4ad1ebb31f602`.

The choices as they stood before that:
1. **A pinned llvm-mingw release** (clang, lld, mingw-w64 headers and libraries, x86_64 only), all
   redistributable. It is self-contained with no Visual Studio. The build id changes once, for everyone. Size: not
   measured, because no download was made this round.
   *Check:* the gate fight of `docs\RUNTIME.md` gives the same memory as the MSVC-linked library, and
   `link_test.py --only match` passes between one library of each kind built from one dump. That second check is
   only a test: in play both sides must have the same id.
2. **clang and lld-link from the LLVM release, trimmed** (`clang.exe` 109 MB, `lld-link.exe` 73 MB, clang's
   headers 16 MB). The link is done with `-fuse-ld=lld -nostdlib` and a `kernel32.lib` made by `llvm-dlltool`
   from a `.def`. The library then needs its few C runtime functions (`memcpy`, `memset` and the like) written by
   us. This means a change in 3dsrecomp's link options (a patch) and a list of what the C calls.
3. Ask the player to install Visual Studio Build Tools (6 GB or more, its own licence). Not recommended.

### Where one player's build can differ from another's, and how the package prevents it

| What could differ | Today | In the package |
|---|---|---|
| The dump (region, revision, a bad dump) | the `images` step checks the title id and the SHA-1 of both programs (`TARGETS.md`) | the same check, by the launcher's Build game |
| The recompiler | its git tree hash is in the build id | a player has no git tree. The package carries 3dsrecomp's tree hash as a file, or the build id counts the SHA-256 of `3dsrecomp.exe` instead (a change to `build.py`, the runtime session's) |
| The compiler's version | `clang --version` in the id | the one shipped compiler |
| **The linker and runtime libraries** | in the id since round 26: the linker's version, and Visual Studio's and the SDK's versions or the SHA-256 of the toolchain folder's own files | the shipped linker (choice 2) |
| Our hand-written functions | each override's SHA-256 in the id | shipped with the package |
| The CPU | `-O2` with no `-march`, `-ffp-contract=off` (no fused multiply-add), so the same instructions on every x86-64 | unchanged |
| The app (`zakuro.exe`, the rollback core) | compared in the greeting since round 26: a hash of the program's own file. Two apps refuse each other: "the other player has another version of Ohera Online: both need the same one". Since round 27 the app's hash is in the pairing key too, so the server never pairs two apps | unchanged |
| The netplay save and start states | made by the app the same way on every PC (decision 25), hash compared in the greeting | unchanged |
| A stale library | the `recomp` step rebuilds when the id does not match | unchanged |

**A stronger check, cheap to add:** link with `/Brepro` (lld: a reproducible build with no timestamp) and have the
package carry the **expected SHA-256 of the library** for each build id, as we made it on our PC from the
reference dump. The launcher compares after Build game: equal, ready for online; different, offline only, with the
reason in the log. A hash of the library is not the game's code. *Check:* two builds in two folders (seen, round 26,
choice 2), and one on a second PC (not yet), give the same SHA-256.

### First run

1. Unzip anywhere. Start `Ohera Online.exe`. If the VC++ runtime is missing, it is installed first, or its DLLs
   are already beside the programs.
2. **Build game**: the launcher asks for the two dumps (and optionally the DBZ USA one), then runs the tools with the
   shipped Python and compiler:
   - carve the dumps and check them;
   - recompile (about 70 s here, longer on a slower PC);
   - build the English;
   - check the library (id, and the SHA-256 when the stronger check exists).

   The progress shows in the launcher. Nothing leaves the PC.
3. The game's first run makes the netplay save and the start states (seconds).
4. First-time settings: controls, a sign-in or a new account (name and password; a token is kept after that).
5. Play. Today that is through the launcher's ONLINE; after decision 23, the game's own Grand Online.

### What an update replaces

- **Always:** the launcher (and Qt when its version moves), `zakuro.exe`, the tools and overrides, and the
  expected hashes. The server turns away an outdated launcher, so everyone moves together.
- **When the overrides, 3dsrecomp or the compiler change:** the build id changes, so the launcher rebuilds the
  library from the carved program it kept. That is about 70 s with no dump needed, if `code\` was kept; otherwise
  the player points at the dump again. The old library is deleted once the new one checks out. The netplay states
  are made again on the next run (their key holds the library's).
- **Rarely:** 3dsrecomp (a new pin) or the compiler (a new pin, the big download). Ship them as their own download,
  fetched only when the pin moves, so an ordinary update stays small (about 60 MB, less without Qt).
- **Never touched:** the player's dumps, the carved game (`game\`), their settings, controls, account token and
  records, and the English files (rebuilt only when `text\en` or the tools that make them change).

### The home shows one game (round 17, 2026-12-21)

The owner's word: the base is One Piece, Dragon Ball is added to it. The home has ONE tile, ONE PIECE (`"listed": true`
in `data\op.json`; `dbz.json` and `cross.json` are still loaded, the cross battle and its matches need them, but they are
not listed: no tile, no PLAY or VERSUS for them, no game button, no PREV GAME / NEXT GAME hints; a saved `ui/game` that
is not listed becomes `op`). Dragon Ball's files are an add-on of One Piece's own build: OPTIONS, SET UP GAMES, the
section DRAGON BALL'S FILES (the optional dumps that were always on One Piece's page), and the page says
`Cross battle: ready.` or `Cross battle: needs Dragon Ball's files. Choose them below and press CHECK AND BUILD.`
(`cfg::crossReady()`: Dragon Ball's bottom-screen cards are in `build\op-jp\english`).

**The box picture is One Piece's title screen**, made on the player's PC and never shipped: `tools\build\title_picture.py`
runs the built game without a window (`drive.py`, Zakuro's `boot`) from a copy of the player's own save to about frame
6000, keeps the top screen alone (400 x 240, no bottom screen, no dialog, no prompt) as `dist\title-op.png` beside the
build, and the launcher (`TitlePictureMaker`, `GameArt.cpp`) starts it in the background 8 s after it opens when the file is
missing and the game is built, or when a build finishes (about 40 s, below-normal priority, once per run). Until it is
there the tile shows the name. The tile is the picture's shape (5:3), nothing cut, no shade over it. The frames of a
running game's window are no longer kept for the home. `OPFG_NO_TITLE_PICTURE=1` switches it off (tests). The package
carries `title_picture.py` (`make_package.py` SCRIPTS), so a package made from this version on has it; the posted 0.1.3
package does not.

### A library from an older package (round 31, 2026-12-22)

A player who takes an update keeps the library they built on the old one, and an update can change the game's
hand-written functions (`overrides\op-jp`) or the recompiler. `cfg::libraryStale(game)` (AppPaths.cpp) compares the
`override <name> <sha256>` lines of `build\op-jp\recomp\<title id>.buildid` (`made_of`) with the package's own
`overrides\op-jp\*.c|*.h` (hashed with line ends made `\n`, as build.py's `lf()`) and its `3dsrecomp` line from
`package.json`. Any difference makes the game **not ready**: the launcher goes to SET UP GAMES, which says "This update
changed the game. Press CHECK AND BUILD once (about 4 minutes)." Nothing is built without the press. Not checked: a
checkout (no `package.json`), and a library with no stamp. The compiler, linker and runtime lines are not compared
(they come with the package's toolchain; an exact check would need build.py to print the id it would make). The
launcher logs `games: op built B, library from an older package S, ready R` at start; `launcher\tools\stale_test.py`
runs six cases on a fake package.

Round 32 adds `cfg::crossPicturesMissing("op")`: in a package, with `cfg::crossReady()` (Dragon Ball's files given) but without
the folder `dist\op-jp\appdata\zakuro\mods\000400000018EA00\cross-stage-pictures`, the game is not ready either, and
SET UP GAMES says "This update adds the pictures of Dragon Ball's stages. Press CHECK AND BUILD once (about 2 minutes)." The
folder is asked for, not its thirteen files (the coordinator, 2026-12-22): Build game makes it whatever the dump holds, and
`build.py`'s English step runs again when it is missing, so the press always ends the state. The
stale library's sentence wins when both hold. No Dragon Ball files, or a checkout: untouched.

### Offering a later release (round 16, 2026-12-18)

**Tried on this PC with the real 0.1.1 and 0.1.2 packages** (`launcher\tools\update_test.py`, a server and a download
port of its own on 127.0.0.1, `--auto-update`): a shipped 0.1.1 is offered 0.1.2, downloads it, checks size and SHA-256
and, when the zip's folder is `Ohera-Online`, unpacks, installs (936 files), starts as 0.1.2 and deletes what it set
aside; `dist\`, `opfg-launcher.ini` and a build's `package.json` in the old folder were byte for byte the same after. A
wrong SHA-256 is refused ("The download is not the release the server named... Nothing was changed.") and the old
folder stays whole. A 0.1.2 launcher offered 0.1.2 gets no offer.

**The posted `Ohera-Online-0.1.2.zip` cannot be installed by a shipped launcher**: its folder is `Ohera Online` (with a
space, from `make_package.py --zip`) and `Updater.cpp` looks for `Ohera-Online`. Seen: it is offered, downloaded and
checked, then "unpacking failed" and nothing changes. So an update is a **second zip** with the same files under
`Ohera-Online\`, which `tools\publish\update_zip.py` makes (and the update file for it). The package zip a new player
downloads stays as it is.

**On since 2026-12-18**: the 0.1.2 update zip (`Ohera-Online-0.1.2-update.zip`, SHA-256 `03d22ba6...850e`) is a second
asset of `v0.1.2`, and `/var/lib/opfg/update.json` on the Oracle machine names it (owner `opfg`, mode 644; there was no
update file before, so nothing was kept). The deployed server reads it again by itself ("update file: launchers older
than 0.1.2 are offered it" in `journalctl -u opfg-server`); no restart was needed and the other three servers were not
touched. A real 0.1.1 with its shipped `defaults.ini` was offered 0.1.2 by the live server, downloaded it from GitHub
(redirect included), installed and started as 0.1.2 (`update_test.py --live --update-json <file> --case ok`).
**Switch the offer off** (one command; running launchers keep what they were offered, new connections get nothing):
`ssh <the server> "sudo rm /var/lib/opfg/update.json"`.

To tell the server about a release (the server reads its update file again whenever the file changes; no restart, and
nothing of the other servers on that machine is touched):
1. Make the package zip as before (`make_package.py --out <folder> --zip <file>`), post it as usual.
2. `python -I tools\publish\update_zip.py <that zip> --url https://github.com/<owner>/<repo>/releases/download/<tag>/<name>-update.zip
   --notes "what is new"` writes `<name>-update.zip` and `<name>-update.json`.
3. Post `<name>-update.zip` as a second asset of the release (GitHub's own https link; the launcher follows its redirect).
4. Check the posted asset's SHA-256 against the `.json` (`gh release download`, then `certutil -hashfile <file> SHA256`).
5. Copy `<name>-update.json` to the server as its update file (`/var/lib/opfg/update.json` by default beside the
   database, or the `--update-file` the service names). Do not change `--min-client`: a launcher older than that is told
   to update and may not play, a launcher only older than the release is offered it.
6. Try it before telling anyone: an unzipped previous release against `update_test.py --case reroot` first, then one
   launcher with the live server's `defaults.ini`.

**What a player sees**: the window's footer button and the home page news say `UPDATE TO <version>`; the first time in a
run (and always when the server says it is needed to play online) a dialog offers it. UPDATE downloads with a progress
bar, then waits until no match, search, Build game or single-player game is under way, installs, and the new launcher
opens with a notice "now <version>, from <old>". LATER leaves the button. Their dumps, built game, settings and
account stay. A folder the launcher cannot write to is told so, in words, before anything is downloaded. A source build
never updates (it says so).

The posting of an update is the coordinator's and the owner's; until an update zip with the folder `Ohera-Online` is posted and named in the live server's update file, self-update stays off in effect (`server\protocol.py` `RELEASES_PAGE`, section 6).

**Open for the owner:** where the package is published, and whether the Qt source offer is a link or a copy kept
with each release.

# Rollback

What the rollback session built, what it measured and what is not proven yet. Phase 2 of `docs\PLAN.md`.

Rounds 1 and 2 (steps 1 to 3 below): the fight is deterministic, checkpoints, the sync test. Round 3: the game's
network-versus fight fed by the host, the session layer, rematch and leaving, two instances over UDP. Round 4:
the call the app starts a session with, the start of an online match from a state each PC makes for itself,
each side with its own role, and how a session ends. Round 5: where the winner comes from, the game's team rule
checked when the picks meet, and the sound of a session measured against the same match played straight.
Round 6: assists by motion, the wide view and sound in a session. Round 7: everything open on the netplay
save, the app's recogniser in a session, a session's log played again. Round 8: the app's kept states, every
shape of team, the fight's record in the log. Round 9: a fight played from a feed of both players' words
(watching and replays), and a greeting that says what differs. Round 10: Dragon Ball fighters in the One Piece
program, in a session (Phase 3's ground).

Everything here is about One Piece: Great Pirate Colosseum, JP 1.1.0 (`op-jp`), on one PC.

## Tools

The rollback session works in its own Zakuro tree, `external\zakuro-rollback` (branch `opfg-rollback`, from Zakuro
`14e5786`), and changes the core only. Its test harness is the tree's `boot` example
(`crates\zakuro-core\examples\boot.rs`), run without a window:

    cd external\zakuro-rollback
    cargo build --release --locked -p zakuro-core --example boot

| Tool | What it does |
|---|---|
| `netplay\tools\rb.py` | Runs the harness on `build\op-jp\`. Each run writes into `work\opfg-rollback\<run>\`. This is the driver the rollback session uses, because it gives every run its own save folder and passes any harness switch. `tools\build\drive.py --zakuro external\zakuro-rollback` is only used when a picture sheet is needed. |
| `netplay\tools\match.py` | Step 1 for one match: play, replay from boot, replay from a state at fight start, compare. |
| `netplay\tools\hashcmp.py` | Compares per-frame hash files column by column. |
| `netplay\tools\synctest.py` | Step 3: the sync test over a recorded match, without a window. |
| `netplay\tools\synctest_window.py` | Step 3: the sync test in the app's window. Needs the app built in the rollback tree (`cargo build --release --locked -p zakuro`). |
| `netplay\tools\kept.py` | Round 8: the real app makes its netplay states on data folders of its own under changed settings and mods; the states compared part by part; sessions of two apps on two such folders. |
| `netplay\tools\teams.py` | Round 8: every shape of team a pick can end with, in pairs of the harness (`unlocks.py`'s pair runner with another plan). |
| `netplay\tools\cross.py` | Round 10: a fight with Dragon Ball fighters (200 + n) in the One Piece program, the session's type byte poked to 5 during the loading: `probe` (straight, the type byte and the cross-battle flag after every frame), `pair` (`net.py pair` with the pokes, `--role same` by default). |
| `netplay\tools\watch.py` | Round 9: records a pair, then plays side 0's log as a feed in watchers of the harness (whole file, a late join with pieces and stalls, a cut feed, a record of another start state); `names`: two sides whose start states differ. |

Harness switches added for this work (all read by `boot.rs`):

| Switch | Meaning |
|---|---|
| `ZAKURO_RECORD=file` | Write every frame's input to a file that `ZAKURO_REPLAY` plays back. |
| `ZAKURO_PLAY=seed:from[:until]` | A made-up player from frame `from` on: directions held 2 to 29 frames, attack buttons tapped, a touch on one of the five zones of the bottom screen about every 150 frames. The same inputs for the same seed. |
| `ZAKURO_HASH=file` | One line per frame: the frame, a hash of all writable guest memory except video memory, a hash per region, the watched words. |
| `ZAKURO_HASH_FROM=frame` | First frame to hash. |
| `ZAKURO_HASH_REGIONS=name=addr:len;...` | Regions to hash. `addr` is a number or a pointer chain: `a>b>c` means `read32(read32(a)+b)+c`. |
| `ZAKURO_WATCH=name=addr;...` | 32-bit words to print on each line (same chains). |
| `ZAKURO_POKE=frame:addr:value[:bytes];...` | Write a value into guest memory at a frame. |
| `ZAKURO_MAPS=1` | Print the memory map at the end. |

Read by the core itself, so they also work in the app:

| Switch | Meaning |
|---|---|
| `OPFG_SYNCTEST=N` | The sync test: before every frame go back N frames and run them again (step 3). |
| `OPFG_SYNCTEST_FROM=frame` | First frame it does that. |
| `OPFG_ROLLBACK_LOG=file` | Where the findings and a report every 600 checked frames go. |
| `OPFG_QUIET=addr:value` | A word of the game set to a value while a frame runs again. An experiment (step 2); not used. |

A "frame" in this document is a Zakuro frame: one vertical blank of the console (4,481,136 CPU cycles). The game's own
frame is one or two of these.

## Step 1: the fight is deterministic over whole matches

**Passed for One Piece fighters. No match with a Dragon Ball fighter yet** (see "Open" at the end).

Each match is played from a new save folder: a menu script up to the fight, then the made-up player. The inputs are
recorded. Then the match is replayed twice: from boot, and from a save state taken one frame before the fight starts.
All three runs write a hash line per frame, and the lines must be equal.

What is hashed every frame: every writable mapping of the game except video memory (data, bss, heap, stacks, thread
storage, the linear heap, the sound processor's memory: 60 MB), and on its own the fight's object manager, the
characters block, the objects block, both random number states, data and bss.

| Match | Teams | Frames compared, from boot | Frames compared, from the state | Fight (phase 3) | Result |
|---|---|---|---|---|---|
| `m1` | Luffy against the CPU's Zoro, first stage | 6,001 (3000..9000) | 4,744 (4257..9000) | 4257..6723 | same on every frame |
| `m1` by hand, longer | same | 10,401 (3600..14000) | 9,765 (4236..14000) | 4257..6724 | same on every frame |
| `m2` | Luffy, Zoro, Bartolomeo against the CPU's Zoro and Law, second stage; fighters switched by touch | 13,001 (3000..16000) | 11,729 (4272..16000) | 4272..11928 | same on every frame |
| `m3` | Luffy and Law with two assists against the CPU's Zoro and Bartolomeo with one assist, third stage | 13,001 (3000..16000) | 11,356 (4645..16000) | starts 4645 | same on every frame |

Each match runs to the end of the fight, through the result screen and back to the menus, all compared. Run them
again with `python -I netplay\tools\match.py m1` (or `m2`, `m3`); each takes about two minutes.

A new save has four fighters and no assist unlocked. `m3` therefore writes its teams into the fight setup
(`g_battle_setup`, `docs\engine\MAP.md` section 6) while the stage select is up. Fighter ids found this way: 500
Luffy, 501 Zoro, 510 Bartolomeo, 515 Law; assists start at 523.

What step 1 found:

- **The save file is an input of the simulation.** The game saves after a fight and reads the save back. A run
  resumed from a state with an empty save folder left the from-boot run at frame 7111. With the save folder as it was
  when the state was taken, the runs are equal. For netplay both players need the same save data during a match (or
  a fixed one made for netplay).
- **All of guest memory matches, not only the fight's blocks**, as long as both runs draw the same way. So in step 1
  no smaller set had to be chosen. Which memory still matches when one side skips drawing is measured in step 2.
- The harness needs about 3 ms per frame to hash 60 MB. That is test cost only.

## Step 2: checkpoints, going back, frames run again without output

A Zakuro save state takes about 50 ms to write and 90 ms to load (12 MB, all memory compressed). That is far too
slow, so the core got its own checkpoints (`crates\zakuro-core\src\rollback\checkpoint.rs`):

- **Memory.** The three memories a title's state lives in (FCRAM 128 MB, the sound processor's memory, AXI WRAM
  with the kernel's shared page) are allocated with `VirtualAlloc(MEM_WRITE_WATCH)`. Windows then notes every
  page that is written, by whatever code: the interpreter, the recompiled library (which writes through raw
  pointers), services, the GPU. `GetWriteWatch` lists the pages. A shadow copy holds memory as of the newest
  checkpoint. A checkpoint copies, for each page written since the last one, the shadow's old content into the
  previous checkpoint's undo record, and the new content into the shadow. Going back copies undo records in again,
  each page once.
- **Everything else** (CPU, kernel objects, services, open files, GPU registers and shader units, the frame
  counters) is about 100 KB and is written whole with postcard, the way a save state does it.
- **The memory map** changes almost never. Checkpoints share one copy until a version counter says it changed.
  Going back across a change takes the slow way of a save state (seen only in menus and loading).
- **Video memory is left out.** It is not saved, not put back and not compared. Only pictures live there (the
  game's render targets and both screens' framebuffers).
- **A frame run again** runs the whole console frame, but the GPU only moves its registers and shader state on:
  no draw, no fill, no display transfer, nothing presented. The sound processor still mixes (its state is game
  state), but the samples are taken away again and compared with what the frame played the first time.
- After going back, the pages put back are reported to the GPU's texture cache like any other write, so decoded
  textures stay right. What the host GPU drew stays as it is: the next shown frame draws everything again.

The API for the session layer (step 5): `System::rollback_start(depth)`, `rollback_checkpoint()`,
`rollback_rewind(frames)`, `run_frame_silent()`, `rollback_stats()`. It needs Windows (other systems: `rollback_start`
returns false).

### What it costs

Measured inside the real frame loop by the sync test (next section), which takes a checkpoint, goes back 8 frames
and runs 8 frames again before every frame. Match `m2`, three fighters against two, hardware drawing (Vulkan),
no window, this PC, at a quiet moment:

| What | Median | 99% | Notes |
|---|---|---|---|
| A checkpoint | 0.16 ms | 0.30 ms | 285 written pages per frame on average (1.1 MB), 376 at most in the fight; the other state is 101 KB |
| of it: finding and copying the written pages | 0.11 ms | 0.21 ms | |
| of it: writing the other state | 0.05 ms | 0.09 ms | |
| Going back 8 frames | 0.36 ms | 0.56 ms | 430 pages put back on average |
| A frame run again, without output | 0.61 ms | 1.0 ms | |
| All the sync test adds to a frame | 7.0 ms | 8.8 ms | 1 checkpoint, going back 8, 8 frames each with a checkpoint, 0.13 ms of comparing |
| A straight frame with drawing, for comparison | 1.7 ms | 4.1 ms | |

The same test while other sessions were running game tests on the PC measured 0.29 ms, 0.57 ms, 0.84 ms and
10.3 ms. Loading screens write far more pages (31,814 in the worst frame of a boot, a 36 ms checkpoint); that is
outside fights.

**The budget (a checkpoint every frame and 8 frames run again in under about 4 ms) is not met: it is about
6.7 ms.** It is met for going back up to 4 frames. Where the time goes: a frame run again is
0.61 ms, and of that only 0.12 ms is the GPU's command lists and 0.01 ms the sound; the rest is the game's
own code, which still builds its whole draw list. A straight frame with drawing is about 1.7 ms here.

The second level the plan asks for, the game's own frame without drawing (`battle_frame(scene, 0)`), is **not
done**. What was tried: setting the game's frame-skip counter (`g_frame_skip`, `0x00520DC8`) to 2 during frames
run again, with `OPFG_QUIET=0x520DC8:2`. The counter stays 1 through a whole fight, and with 2 the game does not
only skip drawing: the state leaves the straight run in the first frame (heap, linear heap, 30 pages). So the
counter is not a pure "do not draw" switch. Calling `battle_frame(scene, 0)` needs the call in
`battle_scene_run` (`0x001DD92C`) changed in the recompiled library, because recompiled functions call each other
directly and no hook of the core sees the call. That is a request to the runtime and engine-map sessions (see
"Open"). It would also answer which memory still has to match when the game skips its drawing; today all of it
matches, because frames run again still build the draw lists.

## Step 3: the sync test

`OPFG_SYNCTEST=N` (read by the core, so it works in the harness and in the app) does this before every frame:

1. take a checkpoint;
2. go back N frames;
3. run those N frames again without output, with the inputs they had, taking a checkpoint after each (exactly what a
   rollback in a netplay session does);
4. compare: every page written in those frames, the first time or when run again, byte for byte; CPU, kernel,
   services, open files, GPU registers and the console's counters, each written out with hash maps sorted
   (`rollback\canon.rs`) and compared byte for byte; the sound samples of each frame;
5. run the frame itself, with drawing and sound.

A difference is written out (frame, page, address, first bytes) and then repaired, so one difference does not show
again in every later frame. `OPFG_SYNCTEST_FROM=frame` starts later; `OPFG_ROLLBACK_LOG=file` writes the findings
and a report every 600 frames to a file (for the app, which has no console).

`python -I netplay\tools\synctest.py <match> [--back N] [--boot]` runs it over a recorded match and then compares
the run's per-frame hash of all memory with the straight run's from step 1. That second comparison does not depend
on the write tracking, so it would show a page the tracking missed.

**Passed: the gate.** All runs go back before every frame, from the first frame of the run to the last, with
hardware drawing. "Differences" counts frames in which any page, any part of the other state or any frame's sound
came out different. Every run's per-frame hash of all memory also equals the straight run's.

| Run | Back | Frames checked | Differences | Speed |
|---|---|---|---|---|
| `synctest.py m1` (fight start to the menus after the result) | 8 | 4,736 | 0 | no window |
| `synctest.py m2` | 8 | 11,721 | 0 | no window |
| `synctest.py m3` (teams with assists) | 8 | 11,347 | 0 | no window |
| `synctest.py m1 --boot` (boot, menus, loading, fight, result; the memory map changes 20 times) | 8 | 8,992 | 0 | no window |
| `synctest.py m1 --back 1` | 1 | 4,743 | 0 | no window |
| `synctest.py m3 --back 2 --frames 9000` | 2 | 4,353 | 0 | no window |
| `synctest.py m2 --back 4 --frames 9000` | 4 | 4,725 | 0 | no window |
| `synctest_window.py m1 --seconds 60`: the app's window, the fight played by keys held in the window, to the K.O. | 8 | 2,400 at the last report (about 2,510 when closed) | 0 | **59.9 frames a second** |
| `synctest_window.py m2 --seconds 100`: the app's window, three fighters against two | 8 | 3,600 at the last report (about 4,040 when closed) | 0 | **59.9 frames a second** |

In the window the sync test adds 7.6 ms (`m1`) to 9.1 ms (`m2`) to a frame at the median and 15 to 17 ms in the
worst frame, and the game still holds its 59.8 frames a second. The pictures taken of the window during the test
show the fight as it should look, up to the K.O. (they are game output and were not kept). The windows were
400x480 and muted; the sound the frames produce is compared either way. The app is closed from outside, so its
last report is the one at a multiple of 600 checked frames; differences are written at once, and there were none
up to the close.

One thing the sync test found, now fixed: a game can use the GPU's memory fill on ordinary memory. In boot frame
21 this game clears a piece of its linear heap that way. Frames run again skipped every fill, so eight frames
showed one differing page. Now frames run again skip fills and display transfers only when they go to video
memory.

The unit tests of the new code: `cargo test --release --locked -p zakuro-core --lib rollback` (3 tests).

## Round 3: the network-versus fight fed by the host, and the session layer

The fight is the game's own local-wireless versus (mode 5, `STATUS.md` decision 8) with its transport cut out:
hand-written C functions in `overrides\op-jp\` replace the game's network calls, and the host hands the fight one
16-bit word per side per frame. On top of that sits the session layer, `netplay\session\`, which guesses the other
side's words, goes back when a guess was wrong, and compares state hashes.

### Tools and switches

The rollback session builds its own recompiled library (never into `build\op-jp\recomp`), from the main checkout:

    python -I tools\build\build.py --step recomp --out work/opfg-rollback/recomp --overrides <worktree>\overrides\op-jp

`netplay\tools\rb.py` takes the library from `--recomp DIR`, `OPFG_RECOMP`, or `work\opfg-rollback\recomp` when one
is there, else from `build\op-jp\recomp`. Build ids of the libraries used: round 3 `f72933f7c5522fcb`, round 4
`f349c6181f58d961`, round 5 `a6159980de9dbe91`, round 6 `5903883352fa9b67` (with `opfg_menu.c` and `opfg_online.c`, the same id as the shared build's). The build fails with "permission denied" while any run has the library open.

The tools were moved to round 4's start state (the stage select on the netplay save, "How an online match
starts"); round 3's numbers below were taken from round 3's start state (the battle scene's wait on a first
boot's save) and are kept as they were measured.

| Tool | What it does |
|---|---|
| `netplay\tools\net.py start` | A first boot (1,500 frames, its four dialogs), the fixed netplay save from its save file (`tools\save\mksave.py`), then the menus on that save up to versus CPU's stage select. Saves the state `n2.state` (frame 3400) and the save folder `n2.data0`. Everything else starts from these two. |
| `net.py straight` | Two made-up players played straight: the reference `n2a.hash`. |
| `net.py sync [--back 8] [--quiet link]` | The sync test on that fight. |
| `net.py ghost --lag D:J:L [--delay 2] [--window 8] [--side 0] [--quiet link]` | A session against a made-up player on a line with D ms delay, J ms jitter and L datagrams in a thousand lost; then the confirmed words played straight; the state hash before every frame of the two compared. |
| `net.py rematch --lag D:J:L` | A session of two matches (both say "again", then "leave"), each compared with its words played straight, then A through the result screen. Picture sheet `n2x\sheet.png`. |
| `net.py pair --lag D:J:L [--port 7411] [--role own\|same] [--after again,leave] [--break ...]` | Two instances of the harness, one a side, each started with `System::session_start` on its own copy of the start state, over UDP on this PC at 60 ticks a second. Words and state hashes of the two compared match by match, and how each side ended. `--break build`, `desync:FRAME`, `gone:FRAME`, `quit:FRAME` make side 1 greet with another build id, compute something else from that frame on, die at that frame of its run, or end the session there. |
| `net.py sound --lag D:J:L [--quiet link] [--plain]` | Round 5: a session as `ghost` with every run of every frame's samples written out, then its words played straight: what was heard against what the fight played. `--plain`: without the smoothing after a correction. |
| `net.py flicker --lag D:J:L [--quiet link] [--show skip] [--plain] [--dump FRAMES --keep]` | The flicker count: a session as `ghost` with the harness writing a small picture of the top screen after every tick (`ZAKURO_SCREEN_LOG`), then its words played straight. Counts the pictures that are black between pictures that are not, out of the row, or an earlier picture again, and splits them by how many frames the tick ran again. `--show skip` (`OPFG_TEST_SHOW=skip`): every frame run again skips the game's draw, as before the fix. See "The flicker after a correction". |
| `net.py assists --lag D:J:L [--teams "A;B"] [--time 30]` | Round 6: a pair in which both sides play what the app's card buttons come to (a quarter circle's directions, then the card's touch), other buttons changing in between: the members that came onto the field as each side saw them, the corrections during the motions, words and the state hash before every frame. `pair` also takes `--inputs "S0;S1"`, `--wide 0\|1`, `--screens`, `--watch`. |
| `net.py replay --lag D:J:L [--teams "A;B"] [--after again,leave]` | Round 7: a pair, then each side's log played again straight, the fight (teams, stage, clock, seeds) read from the log alone: the state hash before every frame of every match against the pair's. |
| `netplay\tools\unlocks.py check [SAVE]`, `lists`, `play` | Round 7: is everything open on the netplay save. `check`: the save's fighter and assist bits and its SHA-256 (exit code 1 when something is locked). `lists`: a run on the save, the game's tables against the character select's lists, A on every entry, the stage select walked. `play`: 15 pairs, every fighter, assist and stage in a session once. |
| `netplay\tools\cards_app.py run [--lag D:J:L] [--teams "A;B"] [--stage N] [--keep]`, `read`, `field` | Round 7: two real apps (the shared `zakuro.exe`, started as `link_test.py` starts them, in `work\opfg-rollback\cards-app`) in a session, each fed a key script of quarter circles and `CARD2` / `CARD3`: both logs' words and hashes, the recogniser's lines against the touches in the words, then the words played straight in the harness from the apps' start state with the field bytes watched. Opens two small windows for about four minutes. |
| `net.py probe --input SCRIPT` | Nobody plays: logs the word the game makes of the buttons held, beside the word the host makes of them. |
| `netplay\tools\sheet.py <run> [--bottom]` | A picture sheet from a run's screen dumps (`ZAKURO_DUMP_AT`, numbered by frames run). |
| `netplay\session\` | The session crate (`opfg-session`, Rust, no dependencies), 12 tests: `cargo test` in that folder. |

The fight of every `net.py` command: `--teams "A;B"` (each `fighter+fighter+fighter/assist+assist+assist+assist`
by id; without it what the menus of the start state chose, Luffy against Zoro), `--stage N`, `--time COUNT`.
`pair` gives each side its own team of the two, as two players would. Round 5: `--seeds idle,idle` are players
who hold nothing, `--break team` expects both sides to refuse the teams given, `--tag WORD` with another `--port`
lets pairs run side by side.

The core's test switches (`zakuro-core\src\rollback\net.rs`). **Since round 4 they begin with `OPFG_TEST_`**:
`OPFG_NET` and the other names of `LAUNCHER.md` section 4 belong to the launcher's contract (decision 19) and the
core reads none of them. The app uses none of these switches either: it starts a session with calls ("The call
for the front end").

| Switch | Meaning |
|---|---|
| `OPFG_TEST_NET=side` | The fight the game starts next is a network fight (mode 5) fed by the host; the local player's side. |
| `OPFG_TEST_PRESS=1` | The driver presses A itself until the battle scene waits (for a state saved at the stage select). |
| `OPFG_TEST_HOLD=1` | The battle scene stays in its wait. |
| `OPFG_TEST_SEEDS=a,b,c,d` | The seeds of the two round records. |
| `OPFG_TEST_TEAMS=A;B`, `OPFG_TEST_STAGE`, `OPFG_TEST_TIME` | Both teams, the stage, the clock's count, in place of what the menus chose. |
| `OPFG_TEST_ROLE=own` or `same` | Each console with its own role, or both as side 0. Default: `own` in a session started with the call, side 0 in the others. |
| `OPFG_TEST_WORDS=file`, `OPFG_TEST_MASH=a,b` | Straight play: the `w` lines of a log, or two made-up players. |
| `OPFG_TEST_SESSION=ghost:delay:jitter:loss[:seed]` | A session against a made-up player in the same process, over a line with that lag. Time is counted in ticks, so the run is the same every time. |
| `OPFG_TEST_START=side,port,peer,delay,seed,stage,rounds,time` | Harness only: starts a session with `System::session_start`. With `OPFG_TEST_TEAM` (the own team), `OPFG_TEST_STATE` (this side's start state), `OPFG_TEST_CHOOSE=again,leave` (what it says after each match with `session_choose`), `OPFG_TEST_END_AT=frame` (`session_end` there), `OPFG_TEST_DIE_AT=frame` (the process ends there). |
| `OPFG_TEST_LAG=delay:jitter:loss` | Lag added to what a session started with the call sends. |
| `OPFG_TEST_LOCAL=hid` or `mash:seed` | Where the local words come from in a session. |
| `OPFG_TEST_DELAY`, `OPFG_TEST_WINDOW`, `OPFG_TEST_HASH` | Input delay in frames (2; a ghost session), most frames run on guesses (8), a state hash every so many frames (30; 0 = none). |
| `OPFG_TEST_AFTER=again,leave` | What the local player says after each match, in turn, without the call. |
| `OPFG_TEST_PACE=1` | 60 ticks a second (the harness does not pace by itself; the app does). |
| `OPFG_TEST_BUILD=text`, `OPFG_TEST_DESYNC=frame` | Faults: another build id in the greeting; a bit of the fight's random state flipped every time that frame runs. |
| `OPFG_SIM=regions` | What the state hash covers. Without it: the library's own list in a session started with the call, all writable memory in the others. |
| `OPFG_TEST_SOUND=file`, `OPFG_TEST_SEAM=0` | Round 5: every run of every frame with its samples (frame, first run or again, count, samples); no smoothing where the corrected sound takes over. |
| `OPFG_TEST_LOG=file` | `m` a match and its seeds, `w` confirmed words, `h` final state hashes, `#` notes and counts. |
| `OPFG_QUIET=link` | Frames run again call `battle_frame(scene, 0)` (step 2 below). A session started with the call draws in frames run again unless this is set (see "The flicker after a correction"); with it the last frame of a correction is drawn all the same. `link2`: every drawing module skips; not safe. |

### The link between the host and the library

One struct, `opfg_link` (`overrides\op-jp\opfg_link.h`, version 4 since round 4; `GameLink` in `rollback\link.rs`
is its mirror), exported by the library and found by the core with `GetProcAddress`. The host writes `net`, `side`
(the role), `seed`, `round_time`, `teams` with `team[2]` and `stage`, `ready`, `hold`, `quiet`, `input[2]`; the
library counts `started`, `waiting`, `sends`, `gets`, `results`, `exits`, `at_stage`, `skipped`, `kept16`,
`event16` and reports `sent`, `winner`, `pick` (the team chosen on the character select) and `problem`. The
library also exports the string `opfg_sim`: the memory two consoles have to agree on (see "The role"). The struct
is host memory: not in a save state or a checkpoint, and its counters also count frames that were taken back. With
everything at 0 and the game outside modes 4 and 5, every override calls the original. A library built without
the overrides has no such struct and the core runs as before.

Rule for `overrides\`: an override is a leaf (reads and writes memory, returns) or ends in a tail call of the
original. None calls into the game and goes on afterwards.

| Override | What it does in modes 4 / 5 (outside them: the original) |
|---|---|
| `0x0023EA08` stage select init | In any mode: notes the first team of the battle setup in `pick` (what the player chose on the character select) and counts `at_stage`; then the original. |
| `0x0023EB3C` stage select exit | In any mode: when `net` is set and the player did not back out, fills the session header (stage, seeds, both teams: the host's `team[2]` and `stage` when `teams` is set, else what the menus chose), sets the role and mode 5; the original then goes through `net_sync_done`. |
| `0x00216C10`, `0x00216654`, `0x002D9920`, `0x00214A2C` | The four questions of the battle scene's wait (`0x001DE3E4`, not replaced). The first answers `ready` and, when it says yes, writes the seeds into the header and into both round records. The others say yes. |
| `0x00215BD0` `net_frame` | The waiting flag `net+0x14` = `hold`. |
| `0x00213A64` `net_send_input` | Sends nothing; notes the local word in `sent`. |
| `0x002143A8` `net_get_input` | Returns `input[side] & 0x3FFF`. Notes `winner` from the object manager (`+0x56DC8`: -1 during the fight, then the side), because the object manager is gone when the result screen comes up. |
| `0x0021421C` `net_advance`, `0x002CDF48` `net_sync_check`, `0x0023F0F8`, `0x002CD950` | Nothing; "sent". |
| `0x0023D910` result screen init | Counts `results`, then the original. |
| `0x0023E5A8` | Nothing: the player's wireless win/loss record is not touched. |
| `0x002F810C` save by itself | Nothing: the save stays as it is (see "The save"). |
| `0x0023DBA0` result screen exit | Counts `exits`, clears the role pointer and the "session in use" word, puts the game back into mode 3 (versus CPU); the original then adds the character select. |
| `0x0030D74C` `frame_skip_test` | In any mode: answers "skip" when `quiet` is set and the caller is the battle scene (`lr == 0x001DD990`), or any caller with `quiet` = 2. Before it says "skip" to the battle scene it counts up the stage models' animation frames, which only the draw does (round 4, "The two fix-ups"; the second one is gone since round 5). |
| `0x0043B1E8` `obj_script_event` | Counts script event `0x16` raised on an object that has a native hook or a handler for it (`event16`); then the original. |

### Step 1: a fight between two input sources through mode 5: done and seen

`NETSTART.md`'s recipe worked as written, with one change of route: instead of building the scenes ourselves, the
versus CPU menus are used up to the stage select, and its exit is where the mode is switched. The game's own code
then does the rest (`net_sync_done`, VERSUS screen, battle scene, the wait). `started: 1`, `problem: 0`, mode 5,
the battle scene in its wait from frame 3639.

With two made-up players the fight ran to the knock-out and the result screen (`2P WIN`; rules state 2, 3, 4, 5;
`gets: [2577, 2577]`, one call a side a frame). Seen on a picture sheet: Luffy on side 0 and Zoro on side 1 both
act, the clock counts down, the bottom screen shows the local side's card.

What a run corrected or added to `NETSTART.md`:

- `net_send_input` is called **for both team pads every pass**, each with the word made from that pad's own
  buttons; the game's own function drops the call that is not for the local side. An override has to do the same.
- The match was **one round** (`replay+0x218` left as versus CPU's value).
- The sent word is `0x0000` while the pause menu is open (START opens it in mode 5 too). In a session the game's
  own buttons are held neutral, so it cannot open.
- The seeds can be written as late as the wait's last pass (header and round records): the first round takes them
  after that. Other seeds give another random stream from the first frame; the same seeds give the same fight.
- The result screen in modes 4 / 5 starts with **a save** (`0x002F810C`, when a byte of the save block says
  so), then waits for the result display; **A ends it**, and with no input it stayed as long as it was watched (300 frames). Its
  exit sends a goodbye through `0x002CD950` when the role pointer is set (read in the code, not run: the override
  clears the pointer first).
- `0x0050404C` **is the character select** (seen: after the exit in mode 3 the 1P character select comes up).
- No call to a network service the runtime lacks showed in any run's log. Whether the game made `nwm::UDS` calls
  the runtime does implement was not traced.
- Not met: stale setup from versus CPU, `scene+0x44 & 0x10000`, the session object not constructed (its guard bit
  is set by stage select time).

The words (default key settings, measured with `net.py probe`): low nibble = direction as on a numpad (5 neutral;
d-pad and circle pad the same), Y `0x10`, X `0x20`, A `0x40`, B `0x80`, L `0x1000`, R `0x2000`, ZL and ZR nothing,
the five touch zones of the bottom screen = actions 1 to 5 in bits 8 to 10 (`0x100`..`0x500`). Zones in bottom
screen pixels: (6,30)-(110,190), (110,30)-(214,110), (110,110)-(214,190), (214,30)-(318,110), (214,110)-(318,190).
In a session the host makes the word itself with this table (`rollback::encode`) and feeds the game's own buttons
neutral: both sides then run the same console bit for bit, whatever each player holds, and whole-memory hashes can
be compared. Key settings changed in the game's options are therefore not used in a session.

The sync test on this fight (8 frames back before every frame, 2,872 frames): 0 pages, 0 parts, 0 frames of sound
different; every hash column equal to the straight run.

### Step 2: `battle_frame(scene, 0)` for frames run again

Done through the override of `frame_skip_test`: for a frame run again the battle scene is told "the game is late",
and it calls `battle_frame(scene, 0)` itself.

| Per frame, median | Host does not draw | And the game does not draw (`OPFG_QUIET=link`) |
|---|---|---|
| A frame run again | 0.624 ms | 0.329 ms (mean 0.348) |
| of it the GPU command lists | 0.112 ms | 0.025 ms |
| A checkpoint | 0.144 ms | 0.144 ms |
| Going back | 0.344 ms | 0.344 ms |
| 8 frames back and again | 6.5 ms | **4.1 ms** |

The 4 ms aim is met up to 7 frames and missed by a tenth at 8 (taken while other sessions loaded the PC).

Which memory still matches: with the frames run again left as they came out (nothing put back, the fight goes on
from them like after a real correction), the simulation's blocks (object manager, characters, objects, both random
states, camera, the block beside it) were equal to the straight run on all 2,882 frames. 137 pages a frame differ
elsewhere, 519 distinct pages: data `0x00520000`, `0x00533000`; bss `0x00551000`-`0x00560000`, `0x00684000`,
`0x006DA000`; heap `0x08026000`-`0x0804D000`, `0x089E4000`-`0x089FA000`; linear heap `0x30030000`-`0x300BD000`,
`0x30270000`-`0x302FD000`, `0x307E0000`, `0x309E8000`, `0x31818000` and up (draw lists and what the drawing keeps).
So with `OPFG_QUIET=link` the state hash has to be the simulation's blocks (`OPFG_SIM`), not all memory.
`STATE.md`'s verdict holds for the battle scene's own test only: with **every** caller of `frame_skip_test` told to
skip (`link2`), the characters block differed on 296 frames and the objects block on 685 of 2,882. Some HUD or
effect module that asks the same question writes into those blocks.

Not looked at yet: the picture after such frames in a window (the drawing's memory is a frame or more behind
after a correction; it should catch up with the next drawn frame).

### Step 3: the session layer

`netplay\session\` (crate `opfg-session`): no game, no emulator, no clock in it. The host gives it a `Game`
(checkpoint, go back, run a frame with two words, hash) and a `Transport` (send and receive datagrams).

- **Input lines**: per side the known words by frame; a missing word is guessed as the last known one.
- **Input delay** (2 frames): the local word of tick t is for frame t + delay.
- **A tick**: hear the other side, send, then run one frame unless the frame would be more than `window` (8)
  frames past the other side's last known word, or this side is ahead. A tick that waits runs **no** emulation,
  so the console's own timeline is the same on both sides.
- **Going back**: when a word arrives that differs from its guess, back to that frame and again up to the current
  one with the words now known. Frames run again are silent (`run_frame_silent`).
- **Confirmed frame**: every frame below it has both real words; nothing below it is run again.
- **State hash** every 30 frames, taken before the frame, final once the frame is confirmed, sent along with the
  inputs and compared with the other side's: a difference stops the session with `DESYNC` and the frame.
- **Time**: each side tells how far it is ahead of what it heard; the lead is averaged over 40 ticks and the side
  ahead lets single ticks pass.
- **Datagrams**: every one carries all local words the other side has not acknowledged (at most 64), the last
  hashes, the frame and the lead. Loss needs no resend logic. A greeting first: build id of the library, a token
  (hash of the start state and the seeds), the side; a different build or state is refused with the reason.
- **After a match**: a choice per side (again / leave), sent until the next match starts.

The driver in the core (`rollback\net.rs`) is the `Game`: checkpoints by write watch (round 2), the words into
`opfg_link.input`, neutral buttons. Session frame 0 is the first frame after the battle scene's wait.

Results. "Equal" = the state hash before **every** confirmed frame equals the same words played straight from
the same state (all writable memory; the simulation's blocks with `--quiet link`):

| Line (ms delay : ms jitter : lost per 1000) | Settings | Confirmed | Went back | Frames again (most) | Ticks waited | |
|---|---|---|---|---|---|---|
| 60:20:50 | delay 2, window 8 | 2,877 | 884 | 1,950 (7) | 2 | equal |
| 60:20:50 | `--quiet link` | 2,877 | 884 | 1,950 (7) | 2 | equal |
| 120:40:150 | | 2,812 | 795 | 4,524 (8) | 61 | equal |
| 30:10:20 | `--side 1`, delay 1 | 2,877 | 890 | 2,099 (4) | 0 | equal |
| 200:80:300 | window 12, `--quiet link` | 2,623 | 620 | 5,660 (12) | 252 | equal |
| 16:4:0 | delay 3 | 2,881 | 0 | 0 | 0 | equal |
| 60:20:50, two matches | `net.py rematch` | 3,721 + 3,720 | 2,294 | 5,227 (7) | 3 | equal, both matches |

Two instances of the harness over UDP on this PC (`net.py pair`), 60 ticks a second, each side a made-up player,
a state hash every 30 frames compared by each side with the other's during the run, and the two logs compared
afterwards:

| Line added to each direction | Settings | Frames | Went back (side 0 / 1) | Hashes compared on the way | Words and hashes of the two logs |
|---|---|---|---|---|---|
| 30:10:20 | | 1,794 | 346 / 355 | 60 each, no difference | all equal |
| 80:30:80 | | 2,387 | 715 / 705 | 80 each, no difference | all equal |
| 50:15:50 | `--quiet link`, simulation hash | 1,792 | 559 / 555 | 60 each, no difference | all equal |

This is Phase 2 step 3 without the windows: two separate processes, each with its own console, save folder copy
and socket; the greeting (build id, start state, side) passed on both.

#### After a match: again, leave, the save

- The end of a match is the frame whose last run brought the result screen up, once that frame is confirmed. The
  result screen then runs on inside the session (it gets no buttons).
- Each side then says what it wants: the app with `session_choose` (round 4; the core reads no buttons for it any
  more), a test with `OPFG_TEST_AFTER` 90 ticks later. The choice travels with the inputs.
- **Again from both**: each side loads the state the first match started from (kept in memory at the start),
  takes the next seeds (a fixed function of the last ones) and starts the session's next match at frame 0. The
  VERSUS screen is not shown again. Seen in round 3: result screen of match 1, then READY and FIGHT of match 2;
  match 2 equals the same words played straight with its seeds.
- **Leave from one** (round 4: one is enough, the other is not waited for), or the result screen ending by itself:
  the session ends, the game gets its buttons back, A ends the result screen and the library puts the game into
  versus CPU's character select. Seen on round 3's sheet.
- **The other side gone**, a refusal or a desync: "How a session ends" in round 4.

**The save** (decision 9). In a network mode the game does not save (override `0x002F810C`) and does not count the
match in the wireless record (`0x0023E5A8`), so a session never changes the save, and a frame taken back can never
have written a file. Both sides have to **start** from the same save: the greeting's token covers it (the save
block is in memory, memory is in the hash), and a different save is refused before the first frame. Since round 4
the save is the fixed netplay save with everything unlocked, made on each PC by `tools\save\mksave.py`
(engine-map) from a first boot's save; the save file is game data and is not kept in git.

## Round 4: the call for the front end, how an online match starts, the role, the endings

### The call for the front end

The app starts, watches and ends a session with calls on `zakuro_core::System` (types in `zakuro_core::rollback`,
code in `rollback\net.rs`). It keeps calling `set_input()` and `run_frame()` as it does offline: with a session
on, `run_frame()` is one tick of the session (it runs no frame, one frame, or goes back and runs several) and the
buttons set with `set_input()` are the local player's. The app paces the ticks at 60 a second as it paces frames;
a tick that ran no frame returns `Completed` too.

```rust
pub struct Team {                 // ids as the game's own network header carries them, 0xFFFF = none
    pub fighters: [u16; 3],       // 500..522: this game's fighters; 200 + n: fighter n of the other game
    pub colours: [u8; 3],
    pub assists: [u16; 4],        // 523..624
    pub assist_values: [u8; 4],
}

pub struct SessionSetup {
    pub side: u8,                 // 0 or 1: the local player's side
    pub port: u16,                // own UDP port
    pub peer: std::net::SocketAddr,
    pub delay: u32,               // input delay in frames
    pub seed: u32,                // side 0's is the match's, like stage and time
    pub stage: u16,               // index in the stage select's list
    pub rounds: u8,               // carried to the other side and not used: a versus match is one round
    pub time: u8,                 // the round clock's count, 0 = 99
    pub team: Team,               // the local player's own team
    pub start_state: PathBuf,     // this PC's start state
    pub log: Option<PathBuf>,     // matches, confirmed words, state hashes, counts
}

pub enum Choice { Again, Leave }

pub enum SessionState {
    None,
    Connecting,                             // nothing agreed with the other side yet; no frame runs
    Loading,                                // both greetings in: the fight loads
    InMatch { number: u32, frame: u32 },
    Result { number: u32, winner: Option<u8>, mine: Option<Choice>, theirs: Option<Choice> },
    Ended(End),                             // stays so until session_end()
}

pub enum End {
    Left,                                   // after a result: one side chose Leave, or the result screen ran out
    Gone,                                   // in a match: the other side ended the session, or 5 s of silence
    Refused(String),                        // another build, another start state, the same side, a team the game
                                            // does not allow (round 5), another fight loaded
    Desync { frame: u32 },                  // the first frame whose state hash was not the same on both
    Failed(String),                         // this side: the fight did not load, no checkpoints
}

impl System {
    pub fn session_start(&mut self, setup: SessionSetup) -> Result<(), String>;
    pub fn session_state(&self) -> SessionState;
    pub fn session_choose(&mut self, choice: Choice);
    pub fn session_end(&mut self);
    pub fn session_pick(&self) -> Option<(u32, Team)>;
    pub fn session_report(&self) -> Option<String>;
}
```

| Launcher (`LAUNCHER.md` 4.3, 4.4) | Core |
|---|---|
| `start ... side local_port remote delay seed` | `session_start` |
| `starting` | `Connecting`, `Loading` |
| `in_match` | `InMatch` |
| `result winner=` | `Result { winner }`: the side, `None` a draw |
| `rematch`, the menu after a match | `session_choose(Again)`, `session_choose(Leave)` |
| `desync frame=N` | `Ended(Desync { frame })` |
| `disconnected` | `Ended(Gone)` |
| `error <text>` | `Ended(Refused(text))`, `Ended(Failed(text))`, the `Err` of `session_start` |
| `park`, `quit` | `session_end()`; the app then puts the game where it wants it |

What the calls do:

- `session_start` loads the start state at once (what the console was doing is gone), opens the socket and
  starts greeting. `Err` when the library has no hand-written functions (the core found no `opfg_link`: it looks
  where a recompiled library is opened, `loader.rs`; code linked into the program is not looked at), when the
  state does not load, or when the port cannot be bound.
- `session_pick` is for the step before: the team the local player picked on the game's own character select,
  noted when the game comes to its stage select, and how many stage selects came up so far (the app sees a new
  pick when the count rises). Works in any mode, without a session.
- `session_choose` counts once the state is `Result`. Both `Again`: the next match starts (`InMatch` with the
  next number). One `Leave`: `Ended(Left)` on both sides, without waiting for the other's choice.
- `session_end` at any time: tells the other side (which ends with `Gone` in a match, `Left` after a result) and
  drops the session. After `Ended(..)` the game goes on with the local player alone until `session_end`, and for
  two seconds the session keeps telling the other side why it ended.

Not in the call: the window, the buttons' meaning after a match, and where the game stands after `session_end`
(the app loads its own state or lets the player walk out through the result screen, as round 3's sheet showed).

### How an online match starts (decision 18)

**The start state.** Each PC makes it for itself and keeps it on its own disk: the game at versus CPU's stage
select, on the fixed netplay save. `net.py start` makes it with the harness, with the fixed clock of `rb.py`:

1. A first boot on an empty data folder, 1,500 frames, presses `400:A,520:A,640:UP,700:A`: the game writes its
   first save.
2. `tools\save\mksave.py` (engine-map, `docs\engine\SAVE.md`) makes the netplay save from it: all 23 fighters and
   102 assists unlocked, no first-boot dialogs. It said "the fixed netplay save" (SHA-256 `9b8eaed0…9b42`).
3. A boot on that save with `1560:START,1800:START,2040:DOWN,2060:DOWN,2100:A,2280:A,2460:A,2520:START,2640:A,`
   `2880:DOWN,2920:A,2980:START,3070:A`: the stage select is up from frame 3260 (seen; the game says so at frame
   3229). The state is saved at frame 3400. **VS Battle is Down twice** since the main menu is one list with
   Grand Online open in it (library `5903883352fa9b67`, `opfg_menu.c` and `opfg_online.c`); on libraries before
   that it was Down once.
   The save file is byte for byte as the tool wrote it after these menus.

The app has to do the same once per build (in-process with scripted presses, or by running the harness) and keep
the file. A PC whose start state differs is refused in the greeting. That two different PCs get the same bytes
from this recipe is not tested (one PC here).

**The greeting** (`netplay\session`, `Message::Hello`): the library's build id, a hash of all writable memory
after loading the start state, the side, and 29 bytes about the match: the own team (21 bytes), seed, stage,
rounds, time. Side 0's seed, stage and time are the match's; each side's team is its own. The four seeds of the
two round records are a fixed function of the one seed.

**Loading.** With both greetings in, each side tells the library both teams, the stage, the seeds and its role
(`opfg_link`), and the driver presses A (four frames down, four up) until the battle scene is in its wait: the
first press ends the stage select, where the library writes the session header and switches to mode 5; a later
one ends the VERSUS screen, which otherwise waits about 25 seconds for a button. No frame of the fight runs.
Loading took 222 frames for one fighter each and 279 / 271 frames (role 0 / role 1) for the larger fight below.
Each side then sends a hash of the loaded simulation and the seeds; equal on both, session frame 0 follows. A
side that does not reach the wait in 3,600 frames ends with `Failed`.

**What was run** (`net.py pair`, two processes, each with `session_start`, its own copy of the start state and of
the save folder, its own role, UDP on this PC with 30 ms delay, 10 ms jitter and 2 % loss added each way):

| Fight | Result |
|---|---|
| Luffy (500) against Zoro (501), first stage | 3,716 frames: all words and 124 state hashes equal; winner side 0 on both; both `Ended(Left)`. |
| 500+501+502 with assists 523+524 against 503 with assists 530+531+532, stage 3, clock 60, two matches (`--after again,leave`) | Match 1: 5,940 frames, 199 hashes; match 2: 5,937 frames, 198 hashes; all equal; winner side 0 on both sides in both; both `Ended(Left)`. Side 0 went back 3,689 times (5,025 frames again, 8 at most), side 1 1,152 times. |
| 510+515 with assists 540+541 against 505+506 with assist 550, stage 5, two matches, 80 ms delay, 30 ms jitter, 8 % loss | Match 1: 8,638 frames, 288 hashes; match 2: 9,292 frames, 310 hashes; all equal; winner side 1 on both sides in both; both `Ended(Left)`. Each side went back about 5,390 times (about 19,900 frames again, 8 at most). |

Seen on side 1's pictures of the second fight (`work\opfg-rollback\pair-own-role-sheet.png`): the fourth stage of
the list, the clock starting at 60, Luffy and Zoro of the three-fighter team in turn, assists on the top screen,
side 1's own cards on the bottom screen (its fighter and its three assists), K.O.

**What does not work, and what is not a setting:**

- **More than one round: the game has none in versus.** `rules[1]` (rounds to win) is read from `replay+0x218` in
  modes 4 and 5, and a write there arrives (seen: `rules[1]` = 2), but the match is decided at the first round's
  end all the same: the round-end code sets "match decided" (rules flag `0x40`) unless rules flag `2` is set, and
  the rules set-up (`0x001F2358`) sets that flag only in modes 10, 0xB, 0xC and 0x10, never in a versus mode.
  A fight with `rounds` 0, 2 and 3 ended at the same frame (2,500). The game's options have a time limit and no
  rounds either. `rounds` is still carried in the greeting for the launcher's contract, and the library ignores
  it.
- **The clock is a count of 120 frames**, not of seconds (`rules[6] = rules[5] * 120 - 1`, one off per frame).
  `time` 10 ended the Luffy against Zoro fight at frame 1,880 instead of 2,581.
- **Large fights do not load.** 3 fighters + 2 assists against 1 + 3, 3 against 3, and 1 + 4 against 1 + 4 load.
  3 + 2 against 1 + 4 and 3 + 2 against 3 + 2 stay on "Now Loading" (3,600 frames waited; the session then ends
  with `Failed`). Answered by the engine-map session (`engine\TEAMS.md`): 3 + 2 is not a team of this game, and
  such a fight hangs in plain versus CPU too. Since round 5 such a team is refused before any frame ("The team
  rule").
- **The winner** is read from the object manager (`+0x56DC8`) during the fight. Checked on one picture: winner 1,
  "2P WIN" on the screen. More in round 5, "The winner".

### The role (item 4)

Each side runs with **its own role**: the library writes the local player's side as the game's `net_role`, so the
HUD's local team, the bottom screen's cards and the result screen ("WIN" / "LOSE") are the local player's.
`OPFG_TEST_ROLE=same` gives both consoles role 0 as in round 3.

With own roles the two consoles are not the same memory, and the comparison found exactly what differs in the
simulation's blocks:

| Where | What | When |
|---|---|---|
| Object manager `+0x2A4`…`+0x5B08` | A work area at its start: addresses in the heaps and data left from loading. Each role loads its own team's cards, so the heaps are laid out differently (role 0 took 8 frames longer to load the larger fight). | From the wait on, in a fight whose two teams differ in size. Equal by chance in Luffy against Zoro. |
| Object manager `+0x56DF8` (`rules+0x68`) | "The local team kept at least half its life" (`engine\STATE.md` section 6; round 4 took it for "the local player won"): written when the round is judged, for the role's team. | From the knock-out on. |

Everything else in the object manager, the characters, the objects, both random states, the camera and the block
beside it was equal between role 0 and role 1 on every frame of the larger fight (the same words played straight
in each role, 5,620 frames up to the result screen, hash columns compared frame by frame). So the library's list
`opfg_sim` leaves those two parts out, and the session hashes that list:

    objmgr=0x52419C>0x6000:0x50DF8;rules=0x52419C>0x56DFC:0x13C8;chars=...;objs=...;rng=...;camera=...;misc=...

**Decision taken: own role, with the simulation hash.** The runs in the table above are with own roles. Before
the two parts were left out, the larger fight was refused ("the two sides loaded different fights") and, with
only the first part left out, reported a desync at frame 5,400 after 180 equal hashes: both false alarms, both
ended cleanly on both sides.

What this does not show: other fighters, a draw, a time-over, and whether some other field becomes
role-dependent in a situation these two fights did not have. A false desync would be the symptom, and
`OPFG_TEST_ROLE=same` with the same list is the fallback.

### The two fix-ups for frames run without the draw (item 2)

Both are in the override of `frame_skip_test`, as leaf code before it answers "skip" to the battle scene:

- **Stage models' animation frame**: the list at `0x0068A9E8` is walked and `entry+0x1C` counts up where
  `entry+0x44` is set, as the draw does. (The draw also calls two functions per entry that are not replicated.)
- **Script event `0x16`**: when any object of the draw list with its draw flag set has a handler for event
  `0x16` (`obj + 0x120C + 0x16 * 0x18`), the pass is drawn after all (`kept16`). A handler created during that
  same pass is not seen.

The comparison again (sync test, 8 frames back before every frame, frames run again without the game's draw,
nothing put back):

| Fight | Frames | Simulation blocks | Pages a frame that differ elsewhere | A frame run again |
|---|---|---|---|---|
| Luffy against Zoro, without the fix-ups (a library built for the comparison) | 3,248 | equal | 93.9 (527 distinct) | 0.389 ms |
| The same with the fix-ups | 3,248 | equal | 93.1 (526 distinct) | 0.331 ms |
| 3 + 2 against 1 + 3, stage 3, with the fix-ups | 3,511 | equal | 94.0 (475 distinct) | 0.343 ms |

So the stage counters are about one page a frame, and the simulation's blocks were equal with and without.
**No handler of event `0x16` ran in any of these fights**, drawn or not (`event16` 0 over about 7,000 drawn
frames, four fighters and five assists), so `kept16` stayed 0 and that fix-up is untested against a real case:
its counter has never been seen to count. 8 frames back and again cost 4.7 ms (median) in this run.

With the game's draw off, 6 of the 3,248 frames run again played other samples than their first run (2 of 3,511
in the larger fight); with the draw on, none. Something in the draw half starts or changes a sound: for step 4.

### How a session ends (item 6)

Every ending goes through one place (`Net::finish`): checkpoints stop, the library is told the network fight is
off, the reason is kept for `session_state()`, and the game goes on with the local player alone. Each was run
with `net.py pair --break`, side 1 at fault:

| Fault | Side 0 | Side 1 |
|---|---|---|
| Another build id in the greeting (`build`) | `Ended(Refused("the other player's game is another build (another-build???, this one is f349c6181f58d961): both need the same version of OPFG Online"))` (the words since round 26) 8 ticks in, no frame run | the same with the ids swapped |
| A bit of the random state flipped every time frame 600 runs (`desync:600`) | `Ended(Desync { frame: 630 })` at tick 634 | `Ended(Desync { frame: 630 })`: the next hash, taken every 30 frames |
| The process dies at frame 900 of its run, in a match (`gone:900`) | `Ended(Gone)` 300 ticks later (5 s of silence) | — |
| `session_end()` at frame 900, in a match (`quit:900`) | `Ended(Gone)` 5 ticks later | drops the session |
| The fight does not load (3 + 2 against 1 + 4) | `Ended(Failed("the fight did not load in 3600 frames"))` | the same |
| The two sides load different fights (own roles before the hash left the role's parts out) | `Ended(Refused("the two sides loaded different fights"))` | the same |

Up to the fault the two logs were equal in each run (657, 661 and 634 frames). A side that ends keeps saying so
for 120 ticks, because its last datagrams can be lost: without that, the side that decided first stopped
sending, and the other never heard its choice and ended with `Gone` (seen once, then fixed).

### The earlier runs on the new start state

Round 2's and round 3's tests, run again on round 4's library (`f349c6181f58d961`) and core, from the new start
state (`n2.state`, Luffy against Zoro unless said):

| Test | Result |
|---|---|
| `net.py straight` | Loaded at console frame 3,622; the result screen after frame 2,581; winner side 1. |
| `net.py sync` (8 frames back before every frame, drawn) | 3,248 frames, 0 different: every column equal. A frame run again 0.56 ms (median); the test adds 6.8 ms a frame. |
| `net.py sync --quiet link` | 3,248 frames: the simulation's columns equal; 93.1 pages a frame differ elsewhere. A frame run again 0.30 ms; 8 back and again 4.35 ms (median). |
| `net.py ghost --lag 60:20:50` | 3,253 confirmed frames; went back 1,001 times, 2,198 frames again (7 at most), waited 2 ticks; 3,254 state hashes equal to the same words played straight. |
| `net.py ghost --lag 120:40:150 --quiet link` | 3,186 confirmed; went back 900 times, 5,124 frames again (8 at most), waited 68; all hashes equal. |
| `net.py ghost --lag 200:80:300 --window 12 --quiet link` | 2,960 confirmed; went back 696 times, 6,379 frames again (12 at most), waited 286; all hashes equal. |
| `net.py rematch --lag 60:20:50` | Two matches, 3,721 and 3,714 frames; went back 2,292 times, 5,223 frames again (7 at most); 3,722 and 3,714 hashes equal to the same words played straight. PASSED. |
| `net.py pair --lag 80:30:80 --role same` | 3,717 frames: all words and 124 hashes equal on the two sides (went back 1,117 / 1,106 times, 8 / 7 at most). |

The second match of `rematch` is compared from frame 1: it starts from the kept state of the first match, which
still has the first match's seeds until frame 0 writes the new ones, so the hash before frame 0 is not that of a
straight run, which got its seeds while loading. Both sides of a session do the same, so they agree.

Times differ from run to run on this PC (other sessions run at the same time): 0.30 to 0.39 ms for a frame run
again without the game's draw.


## Round 5: the winner, the team rule, sound through corrections

Core `opfg-rollback` at `opfg` `6644cca` plus three commits. Items 1 to 4 were run on round 4's library
(`f349c6181f58d961`); item 5 changed the override, and the library is now **`a6159980de9dbe91`** (link struct
still version 4).

### The winner (item 1)

`Result { winner }` comes from the judge's own word, **`objmgr+0x56DC8`**: `0xFFFFFFFF` during the fight, then
the winning side. The library reads it in every call of `net_get_input` (`opfg_link.winner`), the core takes it
in the frame whose last run brings the result screen up, and the match is over once that frame is confirmed.
0 or 1 is the side; anything else is a draw (`None`; the launcher's `winner=0`). `objmgr+0x56DF8` ("the local
team kept at least half its life") is not read for it and is not in the compared state.

The log now has a line with what the fight's last frame held: the judge's word, `+0x56DF8`, and life / full life
of each team's fighters (`char+0x904`, `+0x908`). Pairs with own roles, `net.py pair --lag 30:10:20`:

| Match | Life at the end (team 0; team 1) | `+0x56DF8` side 0 / side 1 | `winner` side 0 / side 1 |
|---|---|---|---|
| Knock-out, **the winner below half** (`--seeds 7,8`) | 0 of 10,000; 5,120 of 11,000 | 0 / 0 | `Some(1)` / `Some(1)` |
| Knock-out, winner below half, 2 + 2 against 2 + 2 | 0, 0; 3,375 of 9,500 and 0 of 9,300 | 0 / 0 | `Some(1)` / `Some(1)` |
| Knock-out, winner above half, 3 + 0 against 1 + 4 | 7,301 of 10,000 and 1,940 of 11,000 (third not out); 0 | 1 / 0 | `Some(0)` / `Some(0)` |
| **Lost on time** (`--time 10`) | 6,450 of 10,000; 6,140 of 11,000 | 1 / 1 | `Some(0)` / `Some(0)` |
| **A draw**: nobody presses anything, `--time 10` | 10,000 of 10,000; 11,000 of 11,000 | 1 / 1 | `None` / `None` |

Words and state hashes were equal on the two sides in each (3,009 / 9,135 / 5,937 / 1,894 / 2,336 frames). In
the draw the judge's word stays `0xFFFFFFFF` to the fight's last frame, so a draw is "the result screen came up
and the word is not a side". Not run: a draw by a double knock-out.

### The team rule (item 2, decision 24)

`Team::check()` (`rollback\net.rs`) is the columns rule of `engine\TEAMS.md`: one to three fighters without a gap,
ids 500 to 522 (or 200 to 299, a guest of the other game), assists 523 to 624, nobody twice, and at most
`(3 - fighters) * 2` assists. Both sides check **both** teams when both greetings are in, before the fight
loads, so both end with the same words:

    Ended(Refused("player 1's team is not one the game allows: 3 fighters leave room for 0 assists, 2 picked
    (a team is three columns, each one fighter or two assists)"))

Run (`--break team`, 500+501+502 with assists 523+524 against 503 with three assists): both sides `Refused` with
that text 6 and 15 ticks in, no frame run, no match in either log.

**Grand Power is not checked.** The assists' costs come from a table of the character select
(`charsel_cost`), and the character select's object is gone at the stage select, where the start state stands
(`*0x00527D84` is 0 there; looked at). The core has no costs without game data. Each player's own character
select keeps the rule for their own team; a team that comes from anywhere else is checked for columns only. The
fight itself does not know Grand Power (`TEAMS.md` section 2).

The large fights again, as legal teams, own roles, one match each:

| Fight | Line | Result |
|---|---|---|
| 500+501+502 against 503 with assists 530+531+532+533, stage 3 | 30:10:20 | Loaded at console frame 3,669 / 3,677; 5,937 frames, 198 hashes, all equal; winner side 0 on both. |
| 510+515 with 540+541 against 505+506 with 550+551, stage 5 | 80:30:80 | Loaded at 3,676 on both; 9,135 frames, 305 hashes, all equal; winner side 1 on both. |

### Sound through real corrections (item 3)

**What the core does.** The DSP's state is part of a checkpoint. A frame's first run is what the player hears.
A frame run again plays nothing: its samples are dropped, and after it the mixer is where the corrected fight
has it. New in round 5: where the corrected fight's sound takes over from the sound heard so far, the step
between the last sample heard and the corrected sound at that moment is taken back over the next 128 samples
(4 ms), on the host's side only, so the seam is no click. `session_report()` counts the frames run again that
played something else than was heard, the seams and the largest step.

**How it was measured.** `net.py sound`: a session against a made-up player on a line with lag, each run of
each frame written out with its samples (`OPFG_TEST_SOUND`), then the confirmed words played straight. Luffy
against Zoro, 54 s, frames run again without the game's draw as in every session started with the call. Full
scale is 32,768; the straight run's level is 4,700 rms, and its step from one sample to the next is 709
(median), 3,556 (99 %), 18,574 (largest).

What was heard against what the fight played in the end (the last run of each frame):

| Line | Went back | Frames heard wrong | In places | Samples | A place lasts | The difference there | Louder / quieter / as loud |
|---|---|---|---|---|---|---|---|
| 60:20:50 | 1,001 times | 6 of 3,256 | 2 | 2,509 (0.14 %, 77 ms) | 5 frames | 1,068 rms at most | 0 / 0 / 2 |
| 120:40:150 | 900 | 70 of 3,190 | 18 | 28,174 (1.61 %, 861 ms) | 4 frames (median), 9 at most | 327 rms (median), 5,108 (largest) | 4 / 0 / 14 |
| 200:80:300, window 12 | 696 | 143 of 2,972 | 34 | 58,570 (3.60 %, 1,790 ms) | 4 frames (median), 11 at most | 977 rms (median), 5,703 (largest) | 11 / 2 / 21 |

"Louder" is a place where what was heard had a tenth more level than what was right (a sound that was not to
be), "quieter" the other way round (a sound missed). Every frame heard wrong was a frame later run again.

The seam, on the 120:40:150 line (18 places):

| | Step from the last sample heard wrong to the next sample | Over 3,500 |
|---|---|---|
| Without smoothing (`--plain`) | 1,064 (median), 8,704 (largest) | 4 |
| With it | 785 (median), 3,179 (largest) | 0 |

So without it four corrections of that match would have put a step into the sound that only one sample in a
hundred of the game's own sound has; with it the steps are those of the game's own sound.

**Frames run again without the game's draw move sounds by a few milliseconds.** The last run of each frame is
not the straight run's sound: 508 to 538 of about 3,200 frames differ (16 %), in about 21 stretches of up to 71
frames, on every line. In 11 or 12 of the 17 or 18 longer stretches the difference is the same sound moved by 1,
2 or 6 DSP frames of 160 samples (5, 10 or 29 ms), in the others by another distance; no stretch without that
sign, and the level is the same. With the draw on in frames run again (`net.py sound` without `--quiet`) the
last runs are the straight run's sound sample for sample (0 frames differ at 60:20:50; at 120:40:150 only
the 128 smoothed samples of 3 frames). So a frame that skips the draw gets its sound commands to the DSP at
another moment, and a sound that starts in such a frame starts a DSP frame or a few off and stays so until it
ends. The simulation is not touched (the compared blocks are equal), and sound is not in the compared state.
The two players hear some effects 5 to 29 ms apart from each other.

**What a player hears.**

- A sound that began in a wrongly guessed frame (a hit or a voice for something that did not happen) is heard
  for as long as the correction is deep: 4 frames in the middle (67 ms), never more than the window (8 frames,
  133 ms), then it stops without a click.
- A sound the wrong guess missed comes in that much late, from where it is by then: its first 67 ms or so are
  not heard.
- Most places are neither: the sound is the right one and differs for a few frames (14 of 18, 21 of 34).
- How often: on a 60 ms line twice in a 54 s match; on 120 ms with 40 ms jitter and 15 % loss 18 times (0.9 s
  in all); on 200 ms with 80 ms jitter and 30 % loss 34 times (1.8 s).
- A tick that waits for the other side runs no frame and so gives no samples (2, 68 and 286 ticks in these
  three runs): the app's sound queue has to cover 17 ms each time. The harness has no queue; not measured.

**Decided:** cut at the correction, with the seam smoothed; nothing else. Not done, and why:

- *Start a missed sound again from its beginning*: it would run behind the picture by the depth of the
  correction, and the DSP would hold a state no straight run has, in every later checkpoint.
- *Hold all sound back by the window* so that only confirmed frames are heard: 133 ms of delay on every sound
  to mend 0.1 to 3.6 % of the samples.
- *Run the frames again with the draw on* to keep the DSP timing: it costs twice the time per frame run again
  (0.56 against 0.30 ms) for a shift nobody hears.

Nobody has listened to any of this; these are counts.

### The warnings at a rematch (item 4)

Confirmed, and stopped. The session takes a state hash every 30 frames through the result screen too (the log
has `h` lines after the frame the match ended with), and there the game's pointer to the object manager is 0, so
three of the hashed ranges were read at addresses 0x6000 and up, 0x56DFC and up, and 0 and up: unmapped pages,
one warning each, once. A range whose pointer chain meets 0 is now an empty range at 0 (`rollback\regions.rs`):
nothing is read, and both sides still hash the same (the random states, the camera and the block beside it go
on being compared). A pair of two matches after the change: 0 such warnings on both sides, hashes equal.

### Script event `0x16` (item 5): the fix-up is dropped

Round 4's override drew a pass after all when an object of the draw list had a script handler for event `0x16`.
No script of the game has one (`engine\STATE.md` section 6: 638 packs searched), and the check never fired in
any run, so **it is gone from the override** (`kept16` stays in the link struct and stays 0). The stage models'
animation counters are still counted up in passes run without the draw.

What is left of the question is the third way an event reaches an object, its native hook (`obj+0x74` not 0: a
function of the object's class gets the event). The override of `obj_script_event` now counts event `0x16`
raised on an object that has one (`event16`), and **that happens all the time**: 46,377 times in the drawn sync
test (about 1.6 a drawn frame), 7,258 in a pair's match. So every pass run without the draw skips about two
such calls. They have not changed the simulation in any comparison: the sync test with the draw off (Luffy
against Zoro, 3,248 frames, each run again eight times: all simulation columns equal, again on the new
library), round 4's larger fight, and every pair (the two sides skip different frames and their hashes agree:
eight fighters, ten assists). What those class functions do with event `0x16` has not been read (see "Open").

On the new library: `net.py sync` 0 different in 3,248 frames; `sync --quiet link` simulation columns equal,
93.1 pages a frame differ elsewhere, 6 frames of sound; `pair --lag 30:10:20` 3,716 words and 124 hashes equal.

## The flicker after a correction (after round 5)

The owner watched a session in a window and saw heavy flickering. The plain game does not flicker (the owner
played it offline for a long while). It was the session's frames run again, and it is fixed in the core; the
app's presenting needs no change.

### The count

`net.py flicker` runs a session against a made-up player (as `ghost`) with the harness writing what the top
screen shows after every tick (`ZAKURO_SCREEN_LOG`: the picture's hash and the picture as 40 x 24 grey), then
plays the session's confirmed words straight the same way. The harness reads the screen where the app does
(after `run_frame`), so the row of pictures is what a window presents. A picture is **bad** when it is

- black between pictures that are not,
- out of the row: far from the picture before and the one after while those two are close (two pictures taking
  turns, an empty buffer), or
- an old buffer: the very picture of 2 to 12 ticks before, and not the one before it.

The straight run's own bad pictures (the game's flashes, cuts and its flicker when the fight opens: 8 in the
first 54 s of this fight) are not counted against the session at the same frames. Pictures that only differ from the straight
run's are counted apart: a wrong guess is shown until its correction, which is what rollback looks like.

### The cause

**The game makes a frame's picture out of what the frame before it prepared in its draw half.** A session ran
every frame of a correction again with the game's draw skipped (decision 13, `battle_frame(scene, 0)`), so the
first frame shown after a correction came out black with only the effect sprites on it: no stage, no fighters,
no HUD (`work\opfg-rollback\flicker-before-sheet.png`, twelve consecutive frames). One tick each time, after
every correction; with made-up players on a line with lag that is every third tick.

Luffy against Zoro, 3,253 pictures (54 s), frames run again skip the draw as they did (`--quiet link --show skip`):

| Line | Corrections | Bad pictures | Of them black |
|---|---|---|---|
| Played straight, no session | | 0 | 0 |
| Perfect line, delay 4 (nothing to correct) | 0 | 0, and every picture is the straight run's | 0 |
| 30:10:20 | 1,009 | 1,164 | 779 |
| 120:40:150 | 900 | 919 | 552 |

What it is not:

- **Not the two frame buffers taking turns.** The black picture is the one of the tick after the correction, at
  every depth, odd and even: on 30:10:20 after a correction of 1 frame 675 of 693 such ticks are bad, after 2
  frames 283 of 285; on 120:40:150 after 4 frames 92 of 119, 5: 194 of 229, 6: 207 of 226, 7: 134 of 135,
  8: 53 of 55. The rest of the bad pictures are in the correction's own tick (an older picture).
- **Not the sound's cross-over**: the same counts without it (`--plain`).
- **Not the bottom screen**: it is the straight run's in the twelve frames compared.
- **Not the app**: it presents the core's screen after `run_frame`, the same thing the count reads.

### The fix

Two steps, both in the core (`rollback\net.rs`, `rollback\checkpoint.rs`):

1. **The last frame a correction runs again keeps the game's draw** (`System::run_frame_again(true)`: the host
   GPU and the sound stay silent, the game builds its draw lists). That ends the black picture: 0 bad pictures on
   30:10:20. On 120:40:150 it left pictures that are an exact earlier picture again (64 of 3,795, see the proof),
   where little moves: the stage's clouds and water are animated in the draw half, so with the draws of a deep
   correction skipped they step back a few frames (on 30:10:20 5.7 % of the picture's pixels differ from the
   straight run's, in the sky and along the water line).
2. **A session runs every frame again with the game's draw on.** `session_start` no longer asks for the skipped
   draw. With that every picture shown after a correction is the straight run's of that frame, the clouds do not
   step back, and the sounds a frame starts come at their own moment (round 5's shift of 5 to 29 ms was the
   skipped draw's). `OPFG_QUIET=link` in the environment still skips the draw in frames run again, all but the
   last one (step 1), for a PC that needs the time.

**This changes decision 13**: `battle_frame(scene, 0)` for frames run again is an option now, off unless
`OPFG_QUIET=link` is set. What it costs, on this PC, 120:40:150 (5,124 frames run again in 900 corrections, 8 at
most): a frame run again 0.79 ms drawn against 0.46 ms with the skip (median; 0.82 against 0.48 on average), so a
correction of 8 frames about 6.8 ms against 4.1 ms with going back. The simulation's blocks are equal either way
(round 4 and 5's comparisons, and the pairs below).

### The proof

The whole fight (3,717 frames, 62 s; the straight run has 11 bad pictures of its own), final core:

| Line | Frames run again | Corrections (frames again, most at once) | Pictures | Bad | Black | Not the straight run's |
|---|---|---|---|---|---|---|
| 30:10:20 | drawn (a session's way now) | 1,150 (1,510, 4) | 3,712 | **0** | 0 | 14 |
| 120:40:150 | drawn | 1,052 (5,994, 8), 79 ticks waited | 3,795 | **0** | 0 | 364 |
| 30:10:20 | `OPFG_QUIET=link`: skipped, the last one drawn | 1,150 | 3,712 | 0 | 0 | 3,613 |
| 120:40:150 | `OPFG_QUIET=link` | 1,052 | 3,795 | 64 | 0 | 3,688 |

- "Not the straight run's": with the draw on these are the wrongly guessed frames shown until their correction
  (7 of the 364 look more like an older frame than their own: the guess held a button the player had let go).
  With the skip nearly every picture differs a little, the clouds and the water being at another place.
- The 64 on 120:40:150 with the skip are exact earlier pictures again, where little moves: in the fight's
  opening (fight frames 126 to 170), around the knock-out and the win pose (3,305 to 3,589), two elsewhere.
- In a tick that waits (79 on 120:40:150) no frame runs and the picture stays.
- Frames 4000 to 4011 of the 30:10:20 run, top and bottom screen at full size: all 24 pictures are the straight
  run's byte for byte (on the sheet from before the fix 5 of the 12 are black).
- From one picture to the next the session changes as much as the straight run: 3.7 grey levels in the middle,
  18.2 at 99 %, on both lines (before the fix 124.9 in the middle on 30:10:20).
- Two pairs through `System::session_start` on the final core (the library counted no skipped draw): 30:10:20
  3,716 words and 124 state hashes equal on both sides, 120:40:150 3,714 words and 124 hashes. A ghost session
  on 120:40:150 with `OPFG_QUIET=link`: 3,187 state hashes equal to the straight run's.

Picture sheets of the same twelve consecutive frames (frames 4000 to 4011 of the run, 30:10:20):
`work\opfg-rollback\flicker-before-sheet.png` and `flicker-after-sheet.png`.

Not done: no window was opened by this session (the runtime session's `link_test.py --shots` does that on the
new core); the bottom screen was compared in twelve frames only; one fight (Luffy against Zoro, one stage).

## Round 6: the new library, assists by motion, the wide view and sound in a session

All runs of this round use the **shared build of Zakuro** (`external\zakuro`, branch `opfg` at `7af7311`, the
runtime session's; `OPFG_ZAKURO` points `rb.py` at it) and nothing in it was changed. The library is
**`5903883352fa9b67`**, built here from `overrides\op-jp` with `opfg_menu.c` and `opfg_online.c` in it: the same
id as the shared build's. The start state was made anew on it (`net.py start`: VS Battle is Down twice now), and
`net.py pair --lag 30:10:20` passes (3,717 words and 124 hashes equal).

### Assists by motion in a session (patch 0021)

The app's `cards.rs` turns a card's button into a touch before `set_input`: after a quarter circle forward the
upper half of the card, after a quarter circle back the lower half, alone the card itself when it holds a
fighter. The core only sees the directions and the touch, and `encode` puts a touch inside a zone into bits 8 to
10 of the word. `net.py assists` plays exactly that into a pair of harness instances (`System::session_start`,
UDP on this PC, 30:10:20, the clock at 30): each side every 60 frames down, down + forward, forward (3 frames
each) and then the touch on the card for 6 frames (the next time back and the lower half; on a team of two
fighters every fourth time the second card's touch alone), and between the motions another button or direction
every 6 frames, so that both sides are being corrected all the time. Both sides write the characters' field
byte (`char + 0x18`, 8 while off the field) after every tick.

| Teams | Frames | Words and state hashes before every frame, both sides | Went back (frames again, most at once) | Went back during a motion | Came onto the field |
|---|---|---|---|---|---|
| 2 + 2: 500 + 501 / 523 + 524 against 502 + 503 / 530 + 531 | 4,668 | all equal (4,668; 4,669) | side 0: 762 (1,052, 3); side 1: 256 (261, 2) | 55 of 64; 31 of 64 | team 0: 10 assists, 1 switch; team 1: 9 assists, 1 switch |
| 1 + 4: 500 / 523 + 524 + 530 + 531 against 501 / 532 + 533 + 540 + 541 | 3,876 | all equal (3,876; 3,877) | side 0: 666 (888, 4); side 1: 229 (232, 2) | 60 of 85; 38 of 85 | team 0: 15 assists; team 1: 13 assists; all four members of each |

- **Every member that came onto the field was seen by both sides**, in the same frame of the fight or, on the
  side that learns of the call by a correction, at most 1 frame (2 + 2) and 2 frames (1 + 4) later. The state
  hash before every frame covers the whole characters block, so the confirmed fight has the member on the field
  from the same frame on both sides.
- About one touch in five calls somebody: the game refuses a call while the fighter is hit or down, while the
  member waits, and when the team gauge is short.
- The two sides do not go back equally often: the side whose fight began a few ticks later gets most of the
  other side's words in time.

**Not in this test:** the recogniser itself (`cards.rs`). The harness has no card buttons, so it was fed what
the recogniser gives the core. The facing it reads (`char + 0x19C8`) comes from a state a correction may still
change; whichever half it then touches goes into the word, so both sides do the same either way. A session in
the real app with LT and RT needs a `CARD2` / `CARD3` name in the app's key script (the runtime session's file).
Done in round 7 ("The app's recogniser in a session").

**Found on the way, open:** a pair's confirmed words played straight (`OPFG_TEST_WORDS`, the same teams, seeds
and memory list) do not give the pair's hashes: the fight's state at loading already differs (the "loaded state"
in the two logs). The two sides of a pair agree with each other, and a `ghost` session agrees with its straight
run, so this is about how `session_start` and the straight test driver begin a fight, not about a session. Not
looked into; it matters for replaying a recorded online match.

### Wide on one side only (patches 0023 to 0026)

`net.py pair --lag 30:10:20 --wide 0 --after again,leave --hash 1`: side 0 draws the wider view
(`ZAKURO_WIDE=426.67`, seen in its picture: the scene squeezed, the bars away from the sides), side 1 does not;
made-up players, Luffy against Zoro, a match and a rematch.

| Match | Frames | Words, both sides | State hashes before every frame, both sides |
|---|---|---|---|
| 1 | 3,720 | all equal | 3,721, all equal |
| 2 (rematch) | 3,716 | all equal | 3,717, all equal |

Side 0 went back 1,645 times (2,470 frames again, 8 at most), side 1 1,366 times (1,996, 8 at most); both saw
the same winner twice and both left. The harness draws wide all the time; the app only while the fight's
objects exist, which is less. What is compared is the simulation's blocks (the library's list): the two sides
of a pair differ elsewhere by their role anyway. That no byte at all changes was the runtime session's
comparison of one fight with it off and on.

### Sound in a session: yes

**The sound is right through corrections with frames run again drawn (the flicker's fix).** Measured in
samples with `net.py sound` on the shared build, not heard:

| Line | Frames | Corrections | The last run of each frame against the straight run | Heard against what the fight played in the end |
|---|---|---|---|---|
| 30:10:20 | 3,258 (54.5 s) | 1,009 | 0 frames differ | 0 frames differ |
| 120:40:150 | 3,190 (53.3 s) | 900 (8 frames at most) | 0 frames differ (3 more only in the 128 samples smoothed after a correction) | 69 frames in 17 places, 852 ms in all (1.6 %); a place lasts 4 frames, 9 at most |

- After every correction the fight's sound is the straight fight's, sample for sample. Round 5's shift of 5 to
  29 ms is gone: it came from frames run again without the draw.
- What a player hears differs only where a wrongly guessed frame had already started a sound, or missed one,
  before its correction: nowhere on 30:10:20, 17 short places on 120:40:150. The corrected sound takes over
  without a click (the largest step there is 3,179; the straight run's own steps reach 3,562 at 99 %).
- Not measured: the app's sound queue in a tick that waits. Nobody has said how a session sounds.

## Round 7: everything open on the netplay save, the recogniser, a match played again

Shared build of Zakuro (`opfg`, unchanged by this session), library `5903883352fa9b67`, `main` `8a79283`
merged. Item 2 ran on the shared `zakuro.exe` and the shared library as the runtime session built them during
the round (library `2ee85c9538cc1488`).

### Is anything locked online? No (item 1)

The owner's rule: everyone and everything is unlocked online. Online games play on the netplay save
(`tools\save\mksave.py`; the app's `link.rs` makes the same bytes), and the team is picked on VS Battle's
character select of a game running on that save; the host's game picks the stage on its stage select.
`netplay\tools\unlocks.py` counts what that game offers against the game's own tables:

| What | Open of total | Where the total comes from | How it was counted (`unlocks.py lists`) |
|---|---|---|---|
| Fighters | **23 of 23** | the count byte of the character table `roster_list` (`0x003013E8`) loops over (`*(charsel + 0x28C) + 4`); the name table `0x005239F8` holds 23 names | the list the select built (`plates + 0x20`) holds ids 500 to 522; A on each entry put its id on a plate, A again took it off |
| Assists | **102 of 102** | the same table's next byte; the name table `0x00523DF4` holds 102 names | the Assist tab's list, Grand Power filter off, holds ids 523 to 624; with the first fighter on its plate, A on each entry put its id on an assist plate |
| Stages | **15 of 15** | the stage table `0x00522B7C` has 18 files: 15 stages and the floor models of three of them (`shabondy_floor`, `skypia_floor`, `impeldown_floor`) | the stage select's own count (`+0x23F`) is 15; the cursor (`+0x240` row, `+0x241` scroll) went through positions 0 to 14 and back to 0 |

- `roster_list` lists an id when its save bit is set or its bit in a table of the fight setup (`setup+0x56C`,
  all 0 in these runs) is: with bits 0 to 124 set in the save every id of the table is listed, whatever else the
  save holds. Both peers play on the same bytes (SHA-256 `9b8eaed0…9b42`; `link_test.py` compares the app's
  kept save with it), so both see the same lists.
- **Costs** as the select shows them: fighters 5 to 9, assists 1 to 7. They come from the character table, not
  from the save.

**In a session** (`unlocks.py play`): 15 pairs through `System::session_start` over a 30:10:20 line on clock 30.
Thirteen are 1 + 4 against 1 + 4, so that every fighter is in a team at least once and every assist once (523
and 524 twice), each pair on another stage (0 to 12); then 520 + 521 + 522 against 503 + 504 + 505 on stage 13
and 500 + 501 + 502 against the same three on stage 14. In every pair both sides had the stage and the ids
asked for in their fight setup (read back while the fight ran), the confirmed words and the state hash before
every frame were equal on both sides, and both saw the same winner:

| | In a session, loaded on both sides and played to the result |
|---|---|
| Fighters | **23 of 23** |
| Assists | **102 of 102** |
| Stages | **15 of 15** |
| Frames, all hashes equal | 61,681 |
| The sides went back | 32,989 times (44,912 frames again), 8 frames at most |

Eleven pairs passed at once. Four (pairs 3, 6, 8, 9) had not come to their result when the run's frames were
used up, with all their words and hashes equal up to there; they passed with a longer run, which is the tool's
length now. The count of going back is over all 19 runs.

**What else a lock could hide in a match:**

- **Colours:** the versus select has no colour step and writes no colour (`engine\TEAMS.md`). The same three
  fighters on both sides is one of the pairs above.
- **The team rule** (three columns, Grand Power) is code and the character table.
- **The stage select** has no reference into the save block and calls none of the save's accessors itself
  (the engine-map session's export of calls and data references; what its callees read was not followed).
- **The item shop** sets fighter and assist bits and adds items. Items belong to crews, and VS Battle uses no
  crews. The save's second bit table is read by a keyword list of the menus.
- **Five assists have a second way in** (554, 556, 557, 572, 612): `0x001EBAF0` takes them off a saved team
  unless their save bit or their bit in the setup table is set ((I) add-on content). With the save bit they are
  listed, picked and played like the rest (see the pairs).
- **Saved teams** (the select's Crew button, three slots in the save) are empty on the netplay save. Not a
  lock, but a player's own saved teams are not there online.

**The check:** `unlocks.py check [SAVE]` fails (exit code 1, the locked ids named) when a fighter or assist bit
is clear, when the file is not a save of this game, or when the bytes are not the fixed netplay save's. Tried
on a copy with assist 540 locked. `net.py start` runs it on the save it makes and makes no start state when it
fails. Shared note: `rollback-unlocks.md`.

The engine-map session read the same from the code (`engine-unlock-bits.md` in the shared notes): the 125 bits
are all a lock can hide in a plain match; the second way in is the add-on table (three `dlc_*.dat` files), whose
five assists have their files in the base game. It adds two things that are not locks but live in the save and
are the same on both sides only because both play on the netplay save: **the key configuration, which the fight
reads**, and the language word. And one switch to keep away from: a session of battle type `0x0B` (crew battle)
makes the select list the save's crews and sends items in the header.

### The app's recogniser in a session (item 2): two real apps, done

The app's key script had no name for the card buttons when the round began. Asked in the shared notes
(`rollback-for-runtime.md`); the runtime session added `CARD2` / `CARD3` to `keys seq=` (fed into `cards.frame`
beside the keyboard's and the pads' bits) and built the shared `zakuro.exe` with them at 12:33
(`runtime-round15-build.md`; with it the shared library became `2ee85c9538cc1488`, one override more that plays
a menu sound, nothing of the fight). The test ran on that exe and that library, nothing of mine in between.

`netplay\tools\cards_app.py run` starts two `zakuro.exe` the way the runtime's `link_test.py` does (imported,
not changed) in a folder of its own with its own app data, the apps make the netplay save and their states
there, `OPFG_TEST_LAG=30:10:20`, `OPFG_TEST_LOCAL=hid`, the teams named in the start. Once both say `in_match`
each game gets a key script: every 60 frames a call (down, down + way, way, then `CARD2` or `CARD3`; the way
changes from call to call; some calls are the button alone; on a team of two fighters every fourth is the
second card's button, the switch), and other buttons changing every 6 frames in between. So the buttons go
through `Cards::frame` in each app, which reads the facing from the running fight and touches a half of a card,
and the core's `encode` puts that touch into the frame's word.

Three sessions, clock 30, each to its result:

| | 2 + 2 against 1 + 4 | 1 + 4 against 2 + 2 | 2 + 2 against 1 + 4 again |
|---|---|---|---|
| Teams, stage | `500+501/523+524;503/530+531+532+533`, 1 | `502/540+541+542+543;504+505/550+551`, 3 | as the first |
| Confirmed words on both sides | 4,725 frames, 0 differ | 5,004, 0 differ | 4,725, 0 differ |
| State hashes compared by the two apps (every 30th frame) | 158, all equal | 167, all equal | 158, all equal |
| Winner | side 1 on both | side 1 on both | side 1 on both |
| Went back (frames again, most at once), side 1 / side 2 | 604 (799, 3) / 194 (200, 2) | 183 (189, 2) / 593 (792, 3) | 604 (787, 4) / 192 (195, 2) |
| Presses the recogniser took, side 1 / side 2 | 66 / 66 | 66 / 66 | 66 / 66 |
| ... an assist after a quarter circle (upper + lower) | 18 + 20 / 25 + 27 | 26 + 27 / 22 + 18 | 18 + 20 / 25 + 27 |
| ... the switch to the card's fighter | 15 / - | - / 16 | 15 / - |
| ... alone on a card of assists: nothing | 7 / 9 | 9 / 7 | 7 / 9 |
| ... a plain touch (no fight being played: the opening, the end) | 6 / 5 | 4 / 3 | 6 / 5 |
| Touches on a card that begin in the side's confirmed words | 59 / 57 | 57 / 59 | 59 / 57 |
| ... the same halves in the recogniser's order | yes / yes | yes / yes | yes / yes |
| ... in the same frames in the other app's log | yes / yes | yes / yes | yes / yes |

Every press the recogniser turned into a touch is in that side's confirmed words, the same half in the same
order, and a press it turned into nothing is not; the other app has the same words. The recogniser's own line
names the facing it read (`facing left` after the fighters crossed): the same scripted motion then calls the
other half, and that half is what the word carries, so both games do the same.

**Did the member come onto the field?** The apps cannot be asked (no memory watch in the app), so the session's
confirmed words were played straight in the harness, on the apps' library, **from the apps' own kept start
state** on the apps' kept save (`cards_app.py field`): the state hash before every frame the apps compared came
out the same (158, 167, 158 of them, all equal), so that run is the fight both apps had. In it the characters'
field bytes (`char + 0x18`: 8 off the field, 1 on it) say:

| | Assists that came onto the field | Each in the frame after a touch of its half in the words |
|---|---|---|
| First session | 523 and 524 four times each; 530 three times, 531 to 533 four times each (23) | 23 of 23 |
| Second | 540 three, 541 two, 542 three, 543 four; 550 three, 551 one (16) | 16 of 16 |
| Third | as the first (23) | 23 of 23 |

A call that is in the words and brought nobody was refused by the game on its own rules (the assist was out a
moment ago: the comings of one assist lie 700 frames and more apart; or the fighter is being hit), the same in
both games since the state is the same.

Seen on the way:

- **The switch came once a session.** The second card's button alone on a team of two fighters is in the words
  15 or 16 times; the second fighter came onto the field at the first or second of them (fight frame 773, 2,490,
  772) and the first one never came back with the later ones. It is the same on both sides and in the replay, so
  it is the game's answer to the touch, not the session's. Whether the game lets a player switch back (and
  when) was not looked into: the task was the assists. For the engine-map session if the owner misses it.
- **Two numberings.** Bits 8 to 10 of a word hold the core's zone number (1 the first card, 2 and 3 the second
  card's upper and lower half, 4 and 5 the third's), not the game's touch action (2 and 4, 3 and 5). Only
  whoever reads a log has to know.
- **An app's start state loads in the harness** when the harness's data folder holds the app's `mods` folder
  (the state has files of that layer open; without it: "an open file of the state reads from no image of the
  game's"). It stands at the same frame as the harness's own (3,400). Played from the harness's own start state
  instead, the same words end the fight with the same lives on all six fighters, but every state hash differs
  (the memory to begin with is another): a replay has to start from the session's own start state, as item 3
  says, and that includes the mods folder it was made with.
- The first calls of a script fell into the fight's opening and the last after its end: there the button is a
  plain touch on the card's spot, which is in the words too (and does nothing).

### A pair's confirmed words played again straight (item 3): they give the pair's hashes

Round 6 found a pair's words, played straight, starting from another loaded state than the pair. **That was
the replay's start, not the session.** Played again with the fight the pair's log names, the words give the
pair's state hash before every frame:

| Pair (30:10:20, clock 30) | Log of | Frames | State hashes against the words played straight |
|---|---|---|---|
| 500 against 501 | side 0 | 3,716 | 3,718 compared, all equal |
| 500 + 501 / 523 + 524 against 502 + 503 / 530 + 531, round 6's scripted motions and card touches | side 0; side 1 | 4,696 | 4,697 each, all equal |
| 510 + 511 / 540 + 541 against 512 / 550 + 551 + 552 + 553, stage 5, a match and a rematch (`net.py replay`) | side 0; side 1 | 4,582 and 4,579 | match 1: 4,587 and 4,583, all equal; match 2: 4,580 and 4,579 (from frame 1 on), all equal |

What the start of a replay must be, found by changing one thing at a time on the second pair (4,697 hashes):

| Changed in the replay's start | Loaded state | Hashes that differ |
|---|---|---|
| nothing | the pair's | 0 |
| the round seeds left out (the test driver's own) | another | 4,695 |
| the clock 0 or 60 instead of 30 | another | all |
| the stage 1 instead of 0 | another | 4,604 |
| two assists of a team in the other order | another | all |
| all writable memory hashed instead of the library's list | another | all |
| the rounds number 3 instead of 0 | the pair's | 0 |
| played as side 1, with role 0 or role 1 | the pair's | 0 |
| side 1's log instead of side 0's | the pair's | 0 |

- **A replay (and a spectator) needs:** the library's build id; the start state (its hash is in the log); both
  teams, **ids in the game's order**; the stage; the clock; each match's four seed words; then the two words of
  every frame. To compare hashes it must hash the library's own memory list (`opfg_sim`).
- **It does not need:** the side, the role, the rounds number (carried, not used), which side's log it is.
- **A session's log already holds all of it**: `# session:` (build, start state), `# agreed:` (teams, stage,
  seeds, rounds, clock), an `m` line with the seeds for every match, `w` and `h` lines. `net.py replay` reads
  the fight from the log alone and plays every match of it again. A match after the first gets its seeds in
  frame 0, so its hash before frame 0 is not compared (as in `rematch`).
- **What round 6 did wrong:** the round 6 session's loaded state (`aee4220e66963159`) is today's straight run
  with the pair's seeds, those teams and clock 0. So that session ran on clock 0 and its replay was started
  with something else from the table; which one cannot be told any more, the replay's code was dropped then.
- The `# agreed:` line is a line for people (Rust's debug print). Since round 8 the log carries the fight as
  a record of its own (the `f` line, see round 8).

## Round 8: kept states, every shape of team, the fight's record

`main` `4d62b9e` merged. The owner played a Casual series by hand and saw the game "choosing the characters"
before the menu: the app making its netplay states. The runtime session wants to keep them between starts.

### Kept states (item 1): a state kept is the state made again

Measured with the real app (a copy of the shared `zakuro.exe` of 12:33 and of the library `2ee85c9538cc1488`,
so the runtime session could build meanwhile), each run with the launcher's link on a data folder of its own:
`netplay\tools\kept.py`. Written for the runtime session in the shared note `rollback-kept-states.md`.

**Kept against newly made.** The app made its four states (`hold`, `online`, `select`, `start`) on four new
data folders, minutes apart: byte for byte the same files each time, the netplay save `9b8eaed0…9b42` each
time. Started again on kept states (three times) the app is `ready` after 0.5 s in place of 6 to 7 s, makes
nothing again and does not write the files. A session with kept states on one side and states made in that
start on the other, over a 30:10:20 line: the greetings name the same start state, 3,104 confirmed frames with
no word different, 104 state hashes equal, the same winner.

**What is in a state.** A state file is a header and five parts: everything but memory (CPU, kernel, services,
open files, GPU registers), FCRAM, VRAM, the DSP's memory, AXI WRAM. The greeting compares the build id and one
hash of all writable memory of the loaded start state, VRAM left out. Each row is a new data folder with one
thing changed against the play build's settings:

| Changed | Parts of the states that differ | A session against the unchanged game |
|---|---|---|
| `wide`, `layout`, `scale`, `filter`, `integer_scale`, sound on, `renderer`, `texture_packs`, `frame_interpolation`, `language`, `nickname`, `console_id` (one row each) | none | plays (one game with nine of them and the resolution changed at once: 3,105 frames, 104 hashes equal) |
| `resolution = 1` | VRAM only | plays (the row above) |
| `hardware_rasterizer = false` | VRAM only | plays: 3,101 frames, 104 hashes equal |
| `stereo = "side_by_side"`, `depth_3d = 80` | all but VRAM and the DSP's: 380 bytes of FCRAM (the two eyes' projections), the 3D slider in the shared page | **refused** |
| no mods folder | all five | not tried |
| the mods folder with one more file, which the game never opens | all but VRAM and the DSP's: 5 million bytes of FCRAM (the heap lies `0x54` further on) | **refused** |

- **The app's key** (the two scripts, the library's build id, the exe's size and time, every mods file's path
  and bytes) covers what it must, with one gap: **the 3D setting is in the state and not in the key.** States
  kept with 3D off and then run with `stereo` on are taken as they are, and a session against a game with the
  same settings and new states is refused, because that game made its states with the slider up. The same kept
  game against one with 3D off plays (3,106 frames, all hashes equal): the slider changes drawing data only,
  but that is memory, and the greeting hashes memory. Asked of the runtime session: the link sets the slider
  to 0 as it sets the clock, the name and the console id; then no state depends on it.
- **Different mods folders give different start states** (round 7's open point), also when the file that
  differs is never opened: two players meet only with the same mods folder.
- Resolution and rasterizer need not be in the key: the VRAM part is not hashed and not read by the game. A
  state kept at resolution 3 and loaded at resolution 1 played a session (3,106 frames, equal).
- Not in the key and not tried: the game's own files (the base image, the update). The kept save could be
  checked against its SHA-256 before the states are taken; it was the same in every make.

**When the start states differ**, both sides end at tick 0 before any frame with `Refused("the other side
starts from another state or other settings")`, both status files say `error` with that text, both games stay
up, the kept states are not touched. Seen three times (3D on one side; one more mods file on one side; kept
states under a changed 3D setting against new ones). The text cannot say what differs: the greeting carries
the build id and one hash.

### Every shape of team (item 2), and a desync at the fight's end that was none

The pick rule becomes "when the pick clock runs out, what is in the slots is the team". The select keeps the
columns and Grand Power on every press (engine-map: what is on the plates is always a legal team, or no team),
so a team can be 1, 2 or 3 fighters with 0 to `(3 - fighters) * 2` assists: nine shapes, six of them with a
column empty or half filled. `netplay\tools\teams.py play` runs each shape against a full team (1 + 4, 2 + 2 or
3 + 0 in turn), once on each side, and the smallest team against itself: 19 pairs of the harness through
`System::session_start`, the header and `net.py pair` as they are, over a 30:10:20 line, clock 30, a state hash
before every frame.

| Shape | Against | On side 0 | On side 1 |
|---|---|---|---|
| 1 + 0 | 1 + 4 | passed | passed |
| 1 + 1 | 2 + 2 | passed | passed (after the fix below) |
| 1 + 2 | 3 + 0 | passed | passed |
| 1 + 3 | 1 + 4 | passed | passed |
| 1 + 4 | 2 + 2 | passed | passed |
| 2 + 0 | 3 + 0 | passed (after the fix below) | passed |
| 2 + 1 | 1 + 4 | passed | passed |
| 2 + 2 | 2 + 2 | passed | passed |
| 3 + 0 | 3 + 0 | passed | passed |
| 1 + 0 | 1 + 0 | passed | |

All 19 on the core as it is now: 82,937 frames with every hash equal, the same winner on both sides each
time; the sides went back 34,481 times (50,721 frames run again, 8 at most).

A pair passes when both sides loaded the teams asked for with `0xFFFF` in every slot past them, the confirmed
words and every state hash are equal, and both saw the same winner. **No fighter at all is not a team**: the
session refuses it on both sides (`no fighter`, round 5). What the clock does with empty slots is for the
runtime session and the owner to say.

**Two of the 19 pairs ended with a desync on the first run, and nothing was different.** 2 + 2 against 1 + 1
(stage 3) and 2 + 0 against 3 + 0 (stage 10): `Desync` for the state before the frame before the result
screen, every word equal, every other hash equal, the hashes after it equal again. Both do it every time (the
same frame, the same two hashes). The core now writes the hash range by range at a desync, and that showed
it: at the fight's end the game takes the fight's blocks down over two frames, characters and objects first,
the object manager itself last, **and on one console the manager is still there a frame longer than on the
other** (in both fights the console whose own team had won; the other 17 pairs took it down in the same frame
on both). The ranges at fixed places (random numbers, camera) were equal. What is left of a fight being taken
down is not the simulation any more, so the core no longer compares it: **ranges that hang off the same
pointer count together, and when one of them is gone they all count as gone** (`regions.rs`). Both pairs pass
on it, and a bit flipped on one side is still found (`pair --break desync:1500`: `Desync { frame: 1530 }` on
both sides, the report names `rng`).

- In the app this was a small chance until the runtime session takes the commit: the app compares every 30th
  frame, so such a fight ends with `desync` in place of its result when that one frame is a 30th.
- Why one console is a frame later is not known (listed for the engine-map session). The result screen came
  with the same frame on both sides in both fights.

### The fight's record in the session's log (item 3)

A session's log now has the fight in one line, written when the greetings are in:

    f 1 build=5903883352fa9b67 start=55421d8821f21615 stage=2 rounds=0 time=30 p1=500+501/523+524 p2=503/530+531+532+533 x1=00000000000000 x2=00000000000000

`f` and the record's version; the library's build id; the start state's hash as the greeting compared it;
the stage; the rounds (carried, not used); the clock's count (0: 99); both teams' ids in the game's order, in
the form `Team::parse` and the app's `p1=` / `p2=` take; each team's three colours and four assist values as
seven bytes in hex. With the `m` lines (a match's four seed words) and the `w` lines (a frame's two words) it
is all a replay needs, and nothing has to be read from the lines written for people. `Record::line()` writes
it and `Record::parse()` reads it (`zakuro_core::rollback::Record`, two tests).

A play without a greeting (a log's words played again) writes `# plays from: build=… start=…` when it begins,
so a replayer can hold its own library and start state against the record before it runs a frame.
`net.py replay` does: it reads the fight from the `f` line alone, checks build and start state, and plays each
side's words straight. A pair over 30:10:20 (2 + 2 against 1 + 4): the replay plays from the record's build
and start state, 4,295 and 4,294 state hashes against the pair's, all equal, from either side's log.

Not in the record: the match seeds (each match's `m` line has them), the side and the role (not needed), the
mods folder (it is in the start state's hash: a replayer with other mods plays from another start state and
sees it in `start=`).

### The standing checks on the runtime session's new exe (item 4)

The runtime session's round 16 exe (built 15:39: one character select, the pick's clock, the cover over the
preparation, the 3D slider at 0 for a launcher's game; library unchanged, `2ee85c9538cc1488`; its core does
not have this round's commit yet). Two real apps over a 30:10:20 line, each run on a copy of the exe:

- **Three fighters a side, a series of two matches** (`kept.py pair new1 new2 --matches 2 --teams
  "500+501+502;503+504+505" --hash 1`, both data folders new, so both made their states with the new exe):
  8,985 confirmed frames in both logs with no word different, 8,987 state hashes (one before every frame), all
  equal; the same winner in both matches. The start state the new exe makes is the same file as the old one's
  (`d64311ce…`, greeting `94a6399cce168a67`).
- **Assists by motion** (`cards_app.py run`, 2 + 2 against 1 + 4): 4,698 confirmed frames, no word different,
  157 hashes equal; each side's recogniser took 66 presses and every touch it made is in the words in its
  order (59 and 57); the words played straight in the harness from the apps' start state give the apps'
  hashes; the assists came onto the field 23 times, each in the frame after its touch.

Not run by this session: the pick through the one select and the clock's rule in a window (the runtime
session's `link_test.py --only match` and `--only clock` do that).

## Round 9: a fight played from a feed (watching, replays), and a greeting that says what differs

`main` `74255f9` merged. The launcher session left watching out of its lobbies because the game could not play
a match from both players' inputs. Now the core can. Zakuro `opfg-rollback` `82b0f81` (core only).

### The feed is the session's log

A session's log already had, since round 8, everything a replay needs. Round 9 makes that a format with a
reader (`rollback\feed.rs`) and adds its last line. A reader takes five kinds of lines and passes over every
other (`#` lines are for people):

| Line | What | When |
|---|---|---|
| `f 1 build=… start=… stage=… rounds=… time=… p1=… p2=… x1=… x2=… mods=… 3d=…` | the fight (round 8's record); new at its end: what the start state was made of, by name | once, first |
| `m <number> <four seed words>` | a match begins | each match |
| `w <frame> <word0> <word1>` | both players' words of a frame, the frames in order | every confirmed frame |
| `h <frame> <hash>` | the state before that frame (the library's memory list) | every 30th frame in the app |
| `e <why>` | the session is over: `left`, `gone`, `refused`, `desync <frame>`, `failed` | once, last (new) |

On disk a replay is the log file. On the wire it is the same lines in any pieces; a piece may end in the middle
of a line. **Size:** 17.6 bytes a frame with a hash every 30th frame, 1.0 KiB a second; a match of 4,630 frames
(77 s with the opening and the result screen) is 81 KB, deflated 17 KB (3.7 bytes a frame). It stays text
because it is the log and deflates to less than a packed form would be raw.

### What the core does with it (`System::watch_start`)

`WatchSetup { start_state, feed, follow, behind, view, log }`: the start state a session would start from; the
feed as a file that is read on while it grows, or none and the app hands bytes over with `watch_feed`; whether
more may still come; how many frames to stay behind the feed's newest; whose view the game shows. Then
`run_frame` is a tick of it and `session_state()` says where it is, as in a session:

- **Connecting** until the `f` line and a match line came. The record's build and start state are held against
  this PC's own: another one is `Refused` before a frame runs, with what differs (below).
- **Loading** as a session loads: the record's teams and stage, the match line's seeds.
- **Match:** a frame a tick while the feed has its words. The watcher takes its own state hash before every
  frame and holds every `h` line of the feed against it (a hash that comes after its frame was played is held
  against the kept one; 1,024 are kept): one that differs ends it with `Desync { frame }`.
- **A feed that comes in pieces:** when it runs dry no frame runs and the picture stands; it goes on once
  `behind` frames are there again. More than `behind` + 30 there (joined late, or the line stalled): frames run
  without being shown or heard (the game draws, the host shows nothing), up to 12 ms of them a tick, until it
  is `behind` frames from the newest. `watching()` says which of the two it is doing.
- **A series:** the next `m` line loads the state kept at the first match's start and sets the new seeds, as
  the players' session does, so also the hash before the next match's frame 0 is the players'.
- **The end:** `Left` at the feed's `e left` once all its words were played; `Gone` when the players' session
  ended another way, a file that is not followed ends without an `e`, the app says nothing more comes
  (`watch_close`), or a followed feed brings nothing for 10 s; `Failed` for a line that cannot be read or a
  frame out of its order.
- `watch_seek(frame)`: the frames up to it run without being shown (a replay's skip forward).

A watcher who comes late needs the `f` line, the match line of the match being played and that match's lines
from frame 0: every frame has to be run. When the first match line it gets is not match 1's, the hash before a
match's frame 0 is not compared (it holds the first match's seeds, which this watcher never had).

### Checked (`watch.py`, harness, the app's calls)

The feed: side 0's log of a pair over a 30:10:20 line, **three fighters a side, two matches**
(500+501+502 against 503+504+505, stage 5, clock 30; a state hash before every frame): 9,260 frames, 375 KB as
it is. Each check is a harness run of its own that gets the feed's file and the start state and nothing else:

| Check | Result |
|---|---|
| the whole file, not followed | ends `Left`; 4,632 + 4,628 frames played with the feed's words, **9,260 state hashes, all equal** (every hash of the feed but each match's last, which is the state before a frame the feed has no words for); the same winner shown after both matches |
| the same, the first 2,000 frames not shown (`watch_seek`) | the same 9,260 hashes equal; 1,819 frames run without being shown |
| **a late join and a feed in bursts**: 1,500 frames there at the start, then 332 pieces of 5 to 90 frames over 134 s, 111 of them cut in the middle of a line, two stalls of 3 s; the watcher at 60 ticks a second, `behind` 30 | ends `Left`; all 9,260 hashes equal; it went to waiting 28 times (2,610 ticks without a frame) and to catching up 26 times (3,886 frames run without being shown) |
| **cut in the middle** of a line of match 2, not followed | ends `Gone` after the last whole line: 4,632 + 923 frames, 5,555 hashes equal |
| the same file followed, nothing more comes | waits at frame 923 of match 2, ends `Gone` after 10 s; the same 5,555 hashes |
| the record names other mods and another start state | `Refused("the fight was played with other mods (the files in the mods folder)")`, no frame run |
| the record names another start state and the same mods and 3D setting | `Refused("the fight was played with another start state, with the same mods, 3D setting: the game's files, the save or the app differ")` |
| a record without names (a core before them), another build | `Refused("the fight was played from another start state or with other settings")`; `Refused("the fight was played on build …, this is …")` |

**With assists** (three fighters leave no room for one: a team is three columns): 2 + 2 against 1 + 4 with
round 6's scripts of motions and touches on the cards, one match of 4,693 frames. The whole file: 4,693 hashes
equal. Late and in bursts (140 pieces over 55 s, one stall): 4,693 hashes equal, 8 waits, 7 times catching up.

Not checked: a watcher in the app's window (what catching up looks and sounds like; the app has no page for it
yet); a feed over a real network; a watcher on another PC.

### The greeting says what differs (item 2)

Round 8: two sides whose start states differ stop with one sentence that cannot tell mods from settings. Now
each side's greeting carries, after the team, what its start state is made of, by name and hash:

| Name | What | Who names it |
|---|---|---|
| `mods` | every file of the title's mods folder that is laid over the game (`romfs`, `romfs_ext`, `exefs`, `code.*`, `exheader.bin`), by path and bytes; 0 without any. The texture pack is not in it (it is in no state, round 8) | the core |
| `3d` | the 3D slider (in the state, round 8; the app sets it to 0 for a launcher's game since) | the core |
| anything else, up to four more (`game`, `save`, `app` are the names the message knows) | a hash the app has | the app: `System::session_name(name, hash)` before `session_start` |

The names are not compared when the start states are equal. When they differ, both sides end with
`Refused` and the names whose hashes differ: `the other side has other mods (the files in the mods folder)`,
`the other side has another save`, two joined by "and". When no name differs: `the other side has another start
state, with the same mods, 3D setting: the game's files, the save or the app differ` (what is left of the three
that nobody named). Against a core from before the names the old sentence stays. The record line carries the
host's names, so a replay or a watcher gets the same answer (table above).

Checked in the harness (`watch.py names`: side 1's start state is the start state run two frames further):
a file more in side 1's mods folder, the app naming another save, nothing named differing: the three sentences
above, the same on both sides, no frame run. **Not run in the app:** the runtime's exe does not have this
commit yet, and `kept.py pair … --expect refused` on two mods folders is the run to do when it has.

The session crate changed by one line (`Peer` keeps what the other side said of itself when it refuses its
start state); the core builds with the crate as it was and then gives the old sentence.

**For the launcher (who is paired):** the value that says whether two games can play each other is the pair
`build` and the start state's hash, the two things the greeting compares; the hash of the mods folder alone
lets through two players whose game files, save or app differ. Shared note `rollback-for-launcher.md`.

### The standing checks on the exe with round 8's commit (item 3)

The runtime session picked `6c9343a` onto `opfg` as `81badb0` (17:36) and the play build's exe was built from
it at 17:37 (`dist\Play One Piece.cmd` and `Try Online Menu.cmd` both start
`external\zakuro\target\release\zakuro.exe`; library unchanged, `2ee85c9538cc1488`). Its note for the round
had not come when these ran; the exe also holds work of that round that was not committed yet (the card
buttons, below). Two real apps over a 30:10:20 line, each run on a copy of the exe, both data folders new
(the start state is still `94a6399cce168a67`), a state hash before every frame:

| Session | Result |
|---|---|
| three fighters a side, a series of two (`kept.py pair … --matches 2 --teams "500+501+502;503+504+505" --hash 1`) | 8,982 confirmed frames with no word different, 8,984 hashes all equal, the same winner in both matches |
| **2 + 2 against 1 + 1 on stage 3** (`520+521/594+595;509/544`, the teams of round 8's first false desync) | the 2 + 2 team won, as then; **the session ended with its result**: 3,843 frames, 3,844 hashes all equal |
| **2 + 0 against 3 + 0 on stage 10** (`507+508;518+519+520`, round 8's second) | the 3 + 0 team won, as then; ended with its result: 4,658 frames, 4,659 hashes all equal |
| assists by motion (`cards_app.py run`, 2 + 2 against 1 + 4) | 4,672 confirmed frames with no word different, 156 hashes equal (the app's own every 30th); each side's recogniser took 66 presses and its 59 and 57 touches are in the words in its order; the words played straight in the harness from the apps' start state give the apps' hashes; the assists came onto the field 20 times, each in the frame after its touch |

**The record line is in both games' logs** in every one of them, the same line on both sides, for example
`f 1 build=2ee85c9538cc1488 start=94a6399cce168a67 stage=3 rounds=3 time=30 p1=520+521/594+595 p2=509/544
x1=00000000000000 x2=00000000000000`.

The two fights with teams of different sizes are not the harness's fights frame for frame (other players'
buttons, another seed), so they do not prove that these very sessions would have ended in a false desync on
the old exe; they are the same teams, stages and winners, compared before every frame, and round 8's harness
pairs 3 and 10 (which did, every time) pass on this core.

The card buttons of this exe are newer than round 8's: a press of the second card while that card's fighter
is in play is now a touch on the first card ("the switch to the first fighter" in the recogniser's lines; 8
of side 1's 66 presses). In this session both fighters of the team of two came onto the field twice each: the
switch back that never happened in round 7's and 8's sessions (engine-map's open point 6) happens with it.
`cards_app.py` knows the new line.

## Round 10: Dragon Ball fighters in the One Piece program, in a session

`main` `230ce88` merged. Phase 3's ground (`docs\engine\CROSS.md`, round 12): with both updates each program
holds all 48 fighters, the files are the same bytes, and "both players in one program" is the fight the
rollback already runs. Tool `netplay\tools\cross.py`; library `5903883352fa9b67` and core `82b0f81` as in
round 9, harness only.

### How the fight is set up

- **A Dragon Ball fighter n is 200 + n in the session's teams**, as on the developers' wire:
  `setup_from_session` makes it fighter n with the EX-form flag and colour 7. The core's team rule already
  allowed 200..299 (round 4).
- **The cross-battle way is the session's type byte**, `session + 0x28A` (`0x00666FFA`) = 5. The library does
  not write it; `cross.py` pokes it (`ZAKURO_POKE`) before every frame of the first 1,500 of a run, the same on
  both sides. Once set it stays 5 through the fight. With it `battle_scene_alloc` sets the cross-battle flag
  (`setup + 0x2A0C`, 1 from the fight's load on) and the fight loads.
- **Without it** (straight run, `cross.py probe --type 0`): the run ends in the VERSUS screen's crash
  (`0x003383C8` / `0x00100DCC`), as `CROSS.md` describes.
- **Roles:** `--role same`, both consoles as side 0, so on both the local team is the One Piece team (the
  developers' cross battle as the One Piece player sees it). The last row below is the other way.

### Runs (pairs of the harness over 30:10:20, clock 30, a state hash before every frame)

| Teams (player 1; player 2) | Stage (cross table) | Result |
|---|---|---|
| 500+501+502; **200+201+202** | 4 `cellgame` | to the result (player 2 won), **4,487 frames, 4,488 hashes all equal**, the same winner on both |
| 500+501/523+524; **203+204** | 5 `kouya` | to the result (player 1), 4,516 frames, 4,517 hashes all equal |
| **mixed**: 503+504+505; **200+510+201** (two Dragon Ball fighters and a One Piece one on one side) | 3 `heichi` | **loads and plays** to the result (player 2), 4,613 frames, 4,614 hashes all equal |
| the same mixed team as the local team of its own console (`--role own`) | 3 | **does not load** on that console: it stays in `Loading` (3,300 frames in 0.3 s: the main thread waits on a file); the other side ends `Gone` after 5 s |

So **the game's team rule does not stand in the way of a mixed team** (the session's rule, three columns,
lets 200 + n stand beside 500 + n, and the game loads it). **What stands in the way is the local team's
bottom-screen cards**: `Bottom/char/ch_P_<code>_EX.hip` for a Dragon Ball fighter, which the One Piece program
does not have (`CROSS.md`: the loader asks for it every half second for ever). It is the same wall for a plain
cross battle: **with each player on their own role, the Dragon Ball player's console hangs**; only with the One
Piece team local on both consoles does the fight load.

Not seen in these runs (no window, nobody listened): **sound** (the DSP ran as in every session; the `ExVs`
music is in the update), **the cards** (only the One Piece team's, which loaded), **the HUD** (the
`Cockpit_dynamicimgExVs` pack, chosen by the flag).

### Not done this round

Determinism on the Dragon Ball program (`build\dbz-jp`, item 3): not started. It needs `rb.py` taught another
program (game files, library, a start state of its own) and the three assumed lengths of its `opfg_sim`
measured; the round was kept small for the shared 5-hour window. Done in round 11.

## Round 11: the library writes the cross-battle byte; Dragon Ball's own program in the harness

`main` `ca123c1` merged. Harness only (the runtime session was held until the weekly limit's reset).

### Item 1: the type byte from the library

`start_net_fight` (`overrides\op-jp\opfg_net.c`) writes `session + 0x28A` = 5 when either team of the
session's header holds an id from 200 to 224, before it writes the stage: both sides fill the header from the
same two teams, so both write it. `cross.py` pokes nothing any more (`--type` is 0 unless asked).
**New build id `d781b526bf3332e3`** (round 10's was `5903883352fa9b67`; the `opfg_online.c` of `main` is in it
too).

| Run (the new library) | Result |
|---|---|
| `cross.py probe` (500+501+502 against 200+201+202, no poke) | the byte turns 5 in the frame the stage select's exit runs (3444), the cross-battle flag 1 from the fight's load (3564) |
| the same with 500+501+502 against 503+504+505 | the byte stays 0 |
| **`net.py straight` (the plain One Piece reference)** against round 7's run of it on `5903883352fa9b67` | **3,480 frames, every column equal on every frame, all memory included**; the same loaded state hash `0693985e1ab71826` and the same fight (winner 1, the same lives). The plain sessions are byte for byte what they were |
| `net.py pair --lag 30:10:20 --time 30 --after again,leave`, 3 against 3 | a series of two to its results, 4,631 + 4,628 hashes all equal, the same winners |
| `net.py assists --lag 30:10:20` (2 + 2 against 2 + 2, cards by motion) | 4,614 hashes equal, 19 members onto the field, each seen on the other side within its corrections |
| `cross.py pair` (round 10's first cross battle, now without pokes) | to the result (player 2 won on both), 4,487 hashes all equal |

### Item 2: the Dragon Ball player's own console

The wall of round 10 was the VERSUS screen's card load (`bottom_cards_load`, `0x0024B818`): for each fighter
and assist of the local team it asks for a card, for an id below 500 one under `rom:/data_n3ds/Bottom/char/`
that the One Piece program does not have, and waits on the main thread for ever (engine-map's
`engine-cross-cards.md`, `CROSS.md`). **`overrides\op-jp\opfg_cards.c`** takes engine-map's least change: in
step 2 it steps over the entries below 500, so their slots stay empty, and returns "done" when nothing is
left. The fight's own load already builds no card for those ids. Library **`3f50c8dced23c0e8`** (item 1's and
this). The plain One Piece reference on it: again every column equal on all 3,480 frames to round 7's run.

| Run (pairs over 30:10:20, clock 30, `--role own`: each console on its own team) | Result |
|---|---|
| 500+501+502; **200+201+202**, stage 4 | to the result (player 2 won on both), **4,487 hashes all equal** |
| **mixed**: 503+504+505; **200+510+201**, stage 3 | to the result (player 2 on both), **4,613 hashes all equal** |

Pictures of the Dragon Ball side (not kept): the VERSUS screen and the fight load, its own fighter is in play,
the bottom screen shows the team's three cards with the two Dragon Ball ones as empty card frames and the One
Piece member's card as always. Nothing else on it changed. A fight of One Piece fighters only never meets the
override (no id below 500).

**What both players must have for the start states to be equal:** with this override, nothing beyond what a
session already checks: the same library (build id in the greeting) and the same start state; no mods
folder. If the real card pictures are wanted instead, laid under `rom:` by a mods folder (formats-text's
`cross_cards.py` makes the 50 files from the Dragon Ball dump): **both players need that same mods folder**,
and the kept start state has to be made with it, on both sides, because a state holds open files of the mods
layer (round 7) and the greeting compares the mods folder's hash by name (`mods`, round 9): a player
without it is refused with "the other side has other mods". The two ways do not mix: the override steps over
every id below 500, so with it such files are never asked for; to show the real cards, the override would
have to step over only the cards whose file is missing.

**The real cards from a mods folder (after round 11).** formats-text's `cross_cards.py` made the 50 files into
`work\opfg-rollback\cards`; `net.py pair --mods DIR [--mods-sides 0,1]` lays them in the sides' data folders;
the library was the one without `opfg_cards.c` (`d781b526bf3332e3`). The mods layer loads ("50 added"), but
**the Dragon Ball side still does not load** (cross battle and mixed team: `the fight did not load`). My
reading: the start state `n2.state` was made without that folder, and what the game read at its boot does not
list the added files; a start state made with the cards on both sides is the next test. Also seen: a pair with
the folder on one side only was **not refused** by the harness's greeting (its `mods` name is the app's; the
harness sends none). So today the override is the way that works.

**The real cards, shown (after the evening round).** Two things were missing, both now done:

1. **The start state has to be made with the folder.** The game opens files by name each time, but the
   `rom:` archive keeps the RomFS file table in game memory from its mount (engine-map, `DBZ-NET.md`
   section 7), so a state made without the folder cannot see the added files. `net.py start --mods
   work\opfg-rollback\cards --state n2m.state` plays the menus again on the netplay save with the folder in the
   data folder (start state `efccb918d0bfc75e`); `net.py pair --state n2m.state --mods ...` plays from it. With
   it the VERSUS screen finds `ch_P_<code>[_EX].hip` and the fight loads.
2. **The fight's own card slots.** With the files found, the bottom screen still showed empty "wanted" frames:
   the fight's file list (`0x001FB960`, the slots `0x11A + i` the bottom screen draws) builds a card name for
   an id below 500 only when the read-only byte `0x004C0974` ("this program is One Piece") is 0, and for an id
   from 500 up only when it is 1: the Dragon Ball names are in the One Piece program, switched off. The byte
   is read in that function's card part only (two `ldrb`, `0x001FC2E0` and `0x001FC334`). The override
   `overrides\op-jp\real-cards\opfg_cards.c` runs the function twice when a team holds an id below 500: first
   with the byte at 0 (the Dragon Ball cards), returning into the override (a mark on the stack), then with it
   at 1 (the One Piece cards and the rest again, the same paths into the same slots; it returns 0x26 either
   way). It does not step over the VERSUS screen's cards. It is a **variant, not built by default**: put it
   in place of `overrides\op-jp\opfg_cards.c` in a copy of the folder (library `7c30ae29da44b698`).

Pairs over 30:10:20, each console on its own team (`--role own`), a hash before every frame, from `n2m.state`
with the folder on both sides:

| Teams (side 0; side 1) | Stage | Library | Words / hashes | Winner | Side 1's bottom screen |
|---|---|---|---|---|---|
| 500+501+502; 200+201+202 (cross battle) | 4 | `d781b526bf3332e3` (no card override) | 4,487 / 4,487 equal | 1 on both | not looked at |
| 503+504+505; 218+510+201 (mixed team) | 3 | `d781b526bf3332e3` | 4,292 / 4,293 equal | 0 on both | Dragon Ball cards empty frames, the One Piece card shown |
| 503+504+505; 218+510+201 (mixed team) | 3 | `7c30ae29da44b698` (real cards) | 4,291 / 4,292 equal | 0 on both | **all three real cards** (Buu, Bartolomeo, Krillin) |
| 500+501+502; 200+201+202 (cross battle) | 4 | `7c30ae29da44b698` | 4,486 / 4,487 equal | 1 on both | **all three real cards** (Goku, Krillin, Gohan) |
| 500+501+502; 503+504+505 (One Piece only) | 2 | `7c30ae29da44b698` | 4,628 / 4,628 equal | 0 on both | (plain: the override is not entered) |

**What both players must have, the real cards' way:** the same library with the real-cards override, the same
cards folder (the 50 files of `cross_cards.py`, made from the Dragon Ball dump: under `<data>\mods\
000400000018EA00\romfs\data_n3ds\Bottom\char\`), and the same start state made with that folder. Without the
folder that library hangs where round 10's did. The two libraries are two builds (two build ids): a session
pairs only players of the same one, so they do not meet by mistake. Not covered: **Dragon Ball assists** in
the One Piece program (the VERSUS screen asks for `ch_A_<code>.hip`, which the folder does not have:
formats-text's tool would have to make them; ids `0x19..0x9A` were not played in One Piece here). The
pictures were looked at and deleted (game output).

### Item 3: Dragon Ball's own program

`rb.py --game dbz-jp` runs the Dragon Ball program: its game files under `build\dbz-jp\game`, its library from a
copy in `work\opfg-rollback\dbz\recomp` (build id `f17a0737b31428ed`, never `build\dbz-jp` itself). Start
state: the runtime session's `versus.state` (frame 13100, before Z Story's first fight, Goku and Piccolo
against Raditz), copied. Made-up player from 13400 (`ZAKURO_PLAY=7:13400`), the fight to 16000.

- **Played twice: the same hash** on all 2,900 frames, all memory and every `opfg_sim` range.
- **Its recording played again: the same hash** on all 2,900 frames. The first try did not: the harness's
  replay asked the recording for the console's frame (13100 on) while the recording counts from its run's
  first frame, so all its input came at once. Fixed in `examples\boot.rs` (Zakuro `opfg-rollback`): the
  replay is asked for the frames the run has played. One Piece's replays started at frame 0 and never met it.
- **The three assumed lengths, measured** (`netplay\tools\span.py`: the range and what lies around it hashed
  in pieces of 0x40 or 4 bytes after every frame of the replayed fight):

  | Range | Assumed | Written in the fight | Past the end |
  |---|---|---|---|
  | `rules` `0x51670C>0x56DFC` | 0x1388 | to its last piece (0x1380) | written only while the fight is built (frames 13144 and 13171, the manager's pointer turning up and its init), never in the fight |
  | `camera` `0x684F84` | 0xA40 | the first 0x580 | nothing |
  | `misc` `0x684F60` | 0x24 | to 0x20 | `camera` (it starts at `misc + 0x24`, as in One Piece) |

  So the string of `engine-dbz-first.md` stands as it is. (One Piece's own string has `rules` 0x13C8 long;
  in Dragon Ball the bytes from 0x1388 to 0x13C8 are written only while the fight is built, frames 13144 to
  13229 in 4-byte pieces, so either length gives the same comparisons in a fight.)
- **The every-frame take-back** (`OPFG_SYNCTEST=8` from 13400, as One Piece's Phase 2 step 2): 2,592 frames
  checked, **0 came out different** (no page, no part, no sound), and the hashes equal to the straight run.
  Going back 8 frames costs 0.45 ms, a frame run again 0.74 ms (One Piece: about the same); 257 pages
  written a frame.

## Dragon Ball's own netplay in the harness (after round 11)

Two processes of the Dragon Ball program over a line with lag, as One Piece's Phase 2 step 3.

- **`overrides\dbz-jp\opfg_net.c`**: `opfg_net.c` ported to engine-map's `docs\engine\DBZ-NET.md`. The session
  header is laid out as One Piece's (read in Dragon Ball's `replay_init_rounds`, `0x00256FD8`: stage `+2`/`+4`,
  seeds `+8`/`+0x10`, team t at `t * 0xA6`, ids `+0x1C`, colours `+0x22`, assists `+0x26`, values `+0x2E`),
  so `start_net_fight` writes the same bytes; the stage select's "confirmed" byte is `+0x24E` (0: backed
  out). `opfg_sim` is the measured string; **`opfg_ids`** = `fighters=0..25;assists=25..155;guests=0..0`.
  Library **`2ccf03bf4d511a61`** in `work\opfg-rollback\dbz\recomp-net`.
- **Core** (Zakuro `opfg-rollback` `76adc7b`): the team rule takes the library's `opfg_ids`; One Piece's ids
  are the default for a library without it (a unit test for both).
- **Start state** `work\opfg-rollback\dbz\d2.state`: Dragon Ball's Free Battle stage select (mode 3), frame
  12000, from the runtime's `main.state` with `10200:DOWN,10300:DOWN,10400:DOWN,10500:DOWN,10620:A,10760:A,
  11000:A,11150:START,11250:A,11400:A,11550:START,11650:A` (Free Battle, free, a fighter and START and OK for
  the player and the same for the CPU); its save `dbz\d2.data0` (the runtime's `dbz-data`, unchanged by the
  menus).
- **Tool**: `net.py pair --game dbz-jp` (and `replay`): the same pair as One Piece's on those files.

| Pair (`--game dbz-jp`, clock 30, a state hash before every frame) | Result |
|---|---|
| 0+1+2; 3+4+5, stage 1, over 30:10:20 | **to the result** (player 1 won on both), 1,393 take-backs, **4,556 state hashes all equal**, 4,555 words equal |
| the same with `--after again,leave` | the first match as above (4,555 hashes equal); **no second match**: both sides end `Left` after the first result |
| 6+7; 8/30+31, stage 2, over 60:20:50, a bit flipped on side 1 before frame 1500 | `Desync { frame: 1501 }` on both sides: the comparison sees it in the next frame |

**The second match** (`af586b2`, library `23dcf852556fff26`): in a network mode Dragon Ball's result screen
has no menu (its init makes the screen object in mode 4 only); it saved and left by itself 18 frames after the
result, before anyone chose, and the session took that for leaving. Its run (`0x0024E800`) now waits while the
host's session lives (`net`, said before every frame), and its save request (`0x002F67FC`) is skipped in a
network mode. A series of two over 30:10:20: 4,632 + 4,629 hashes equal, the same winners.

**Every team shape and worse lines** (`netplay\tools\dbzteams.py`, as One Piece's `teams.py`): 3 against 3
over **60:20:50, 120:40:150 and 200:80:300**: to the result, 4,629 / 4,626 / 4,598 hashes all equal. The
nine shapes against full teams, both sides, and 1 + 0 against itself: **16 of 19 to the result with every
hash equal**; three never loaded (pairs 7, 14, 15).

**The three that never loaded: empty assist ids.** Engine-map named the 8 empty places of the assist code
table `0x00515B2C`: **49, 50, 104, 110, 122, 123, 126, 134** (`DBZ-NET.md` section 7; the loader waits for
ever on the files of an empty code). The three pairs held 126 (pair 7, `124..127`), 123 (pair 14) and 50
(pair 15, on the full team `50+51`; not 130 as I guessed). Now:

- the core's team rule takes **several ranges to a name** (`assists=25..49,51..104,...`, up to eight; Zakuro
  `opfg-rollback`, `Ranges` in `rollback\net.rs`), and Dragon Ball's `opfg_ids` leaves the 8 out (library
  `59f8a30402ace85f`). A team with one of them is refused on both sides before a frame runs: `0/50` against
  `1+2`: `Refused("player 1's team is not one the game allows: 50 is not an assist")` on both.
- `dbzteams.py` steps over them to the next id (teams without one are as before). Pairs 7, 14, 15 again:
  `7/124+125+127+128` against `21/74+75+76`, `17+18/124+125` against `3+4/43+44`, `6+7/51+52` against
  `20+21/130+131`: **all three to the result, 3,324 / 4,783 / 3,815 hashes equal**. So all 19 shapes.

Not done: the win count the result screen adds in memory (no function to skip; it never reaches the file);
the stage the player chose (the host names it); a One Piece fighter as a guest of this program; the main
menu's online entry (`opfg_online.c`, `opfg_menu.c` have no Dragon Ball counterpart, `DBZ-NET.md` section 4);
nothing of it in the app.

## Round 12 (2026-12-05 night and 2026-12-09): the real cards over bad lines, watched

### Cross battles and mixed teams with the real cards, over worse lines and in a series of two

`python -I netplay\tools\cross.py real [--only N,...]`: `net.py pair` with each console on its own team
(`--role own`), the cards folder on both sides, the start state made with it (`n2m.state`) and the real-cards
library (`recomp-real`, `7c30ae29da44b698`); a state hash before every frame. Three teams: cross battle
`500+501+502` against `200+201+202` (stage 4), mixed team `503+504+505` against `218+510+201` (stage 3), and
both mixed `205+504+206` against `218+510+201` (stage 5).

| Line | Cross battle | Mixed team | Both mixed |
|---|---|---|---|
| 60:20:50 | 4,488 hashes equal, winner 1 on both | 4,293 equal, 0 | 4,512 equal, 0 |
| 120:40:150 | 4,488 equal, 1 | 4,291 equal, 0 | 4,510 equal, 0 |
| 200:80:300 | 4,461 equal, 1 | 4,267 equal, 0 | 4,481 equal, 0 |
| 30:10:20, a series of two | 4,491 + 4,487 equal, 1 and 1 | 4,297 + 4,292 equal, 0 and 0 | 4,515 + 4,513 equal, 0 and 0 |

Every pair ends `Left` on both sides with the same winners.

**Why the three over 200:80:300 stopped near frame 3,770 the first time:** the run's tick budget, not a
stalled session. A pair's run has `--frames` + 2,100 ticks (600 for loading, 1,500 to spare). Over that line
both sides wait about a third of the time: about 400 ticks for the greeting and 1,720 to 1,830 with the window full
(8 frames not confirmed), so a fight of about 4,450 frames needs 6,500 to 6,900 ticks. With `--frames 3600`
(5,700 ticks) all three ended `None` at 3,762, 3,791 and 3,769 hashes, all of them equal; none had desynced.
With 5,200 (7,300 ticks) one passed in the same batch, and a kept pair alone passed using 6,799 ticks, but two
stopped again (3,759 and 2,561 hashes, equal; the ticks were not recorded then): too close to the edge. With
`--frames 8000` (10,100 ticks) all three passed using 6,798, 6,526 and 6,868 ticks; `cross.py real` now gives
that line 8,000 and prints each side's ticks run and waited. Dragon Ball's 3 against 3 fitted in its 7,300 ticks
(4,598 hashes) in its one run over that line: the same edge. Not settled: why the two runs at 7,300 ticks waited so much more; my guess is load on this
PC (other sessions' runs; with `OPFG_TEST_PACE=1` a side that cannot keep 60 frames a second makes both wait).
An app has no tick budget: it plays on.

**What both players must have laid in for equal start states** (the greeting compares the start state's hash;
`efccb918d0bfc75e` here): the same game files (base, update; the One Piece program), the same library (build
id in the greeting: the real-cards one, `7c30ae29da44b698`, is another build than the default), the same
netplay save (`n2.data0`, the fixed one of round 7), the same mods folder (the 50 files of formats-text's
`cross_cards.py` under `mods\000400000018EA00\romfs\data_n3ds\Bottom\char\`, nothing else in it), the 3D
slider at 0, and a start state made **with that folder** by the same menus (`net.py start --mods`). The texture
pack, the resolution and the rasterizer do not matter (round 8). With the default library (cards stepped over)
no mods folder is needed and the folder must not be there, or the start states differ.

### Watching a cross battle (`watch_start`)

`watch.py` takes `--game`, `--state` and `--mods` now: the pair is played from that start state with that
folder, and each watcher lays the same folder in. `watch.py play --teams "503+504+505;218+510+201" --stage 3
--state n2m.state --mods work\opfg-rollback\cards` with the real-cards library: a series of two (4,296 + 4,293
hashes equal) as the feed, the record line naming the real-cards build, start state `efccb918d0bfc75e` and
`mods=4a36067f8e6b5324`. Every check passed:

| Check | Result |
|---|---|
| replay, the whole file | `Left`; 8,588 hashes held against the feed's, all equal; both results `Some(0)` |
| seek, the first 2,000 frames not shown | the same; 1,899 frames run without being shown |
| late, the file growing at 60 ticks a second (299 pieces over 122 s, 100 cut in a line, 2 stalls of 3 s) | `Left`, all 8,588 equal; waited 25 times (2,517 ticks), caught up 22 times |
| cut in the middle of a line | `Gone` after 4,295 + 857 frames, all 5,152 equal |
| stall: the file followed, nothing more | `Gone` after 11 s, the same 5,152 |
| other: the record names other mods / the same names / no names / another build | `Refused` each with its sentence, no match begun |

The feed: 8,588 frames in 347,962 bytes as written; with a hash every 30th frame 1.03 KiB a second, deflated
3.72 bytes a frame.

**A Dragon Ball program series watched** (`watch.py play --game dbz-jp --teams "0+1+2;3+4+5" --stage 1
--frames 10000`, Dragon Ball library `59f8a30402ace85f`): the feed a series of two (4,633 + 4,629 hashes
equal, 9,260 frames, 1.03 KiB a second with a hash every 30th frame, deflated 3.75 bytes a frame). Every check
passed as above: replay and seek `Left` with all 9,260 hashes equal (seek ran 1,848 frames without showing
them); late in 332 pieces over 134 s, waited 25 times and caught up 21 times, all equal; cut and stall `Gone`
after 5,557 equal hashes (the stall after 11 s); the four other records refused.

### Clean-up of `work\opfg-rollback` (item 2)

Deleted (504 MB to 308 MB; nothing running used them, no links in them): the stopped run's `n2uk0` / `n2uk1`;
`recomp-cards` (the One Piece library without any card override, replaced by the real-cards one); the six
picture sheets of rounds 2 to 6; Dragon Ball's `dbz\recomp` (an old copy of the runtime's library),
`dbz\states` (its two states) and `dbz\z1.*` (round 11's recording; the determinism runs are done). `rb.py
--game dbz-jp` now takes `dbz\recomp-net` by default (its network overrides act only in a session).

Kept, each for the work that follows: `recomp` (the default One Piece library), `recomp-real` (the real-cards
one), `n2.state` + `n2.data0` (the start state and the netplay save), `n2a*` (the plain reference `net.py
straight` compares with), `n2m.state` + `cards` (the start state made with the cards folder, and the folder),
`dbz\recomp-net`, `dbz\d2.state`, `dbz\d2.data0` (Dragon Ball's library, start state and save).

### Other mods on one side, the same start state (item 3)

The harness did send the `mods` name: the core makes it from the data folder in every greeting, the app's and
the harness's alike. What let the pair through was the comparison: the names were read only when the two
start states' hashes differed, and a start state loaded from a file is the same memory with or without the
folder. The files the folder adds are read later (a card at the VERSUS screen), on one side only. Zakuro
`opfg-rollback` `27962b9`: both sides refuse when both named a mods folder and the two differ, also with equal
start states, before a frame runs; a watcher refuses a record with other mods the same way. A side from before
the names names none and is not compared. Unit test in `net.rs`; a pair from `n2.state` with the cards folder
on side 1 only (`net.py pair --mods work\opfg-rollback\cards --mods-sides 1`): **`Refused("the other side has
other mods (the files in the mods folder)")` on both sides at tick 0**, start state `55421d8821f21615` the
same on both.

### Dragon Ball assists in the One Piece program (item 4, begun)

Both programs number Dragon Ball's assists alike (0x19..0x9A, `CROSS.md`), and they travel by their own ids.
`overrides\op-jp\opfg_net.c` now exports `opfg_ids` (`fighters=500..523;assists=523..625` plus Dragon Ball's
assists without the 8 empty ids; `guests=200..225`; needs core `4d3dc15`) and writes the cross-battle type
byte also for a team with a Dragon Ball assist (an id below 500). Default library `419008578374e4d3` (cards
stepped over), from `n2.state`, each console on its own team, 30:10:20, a hash before every frame:

| Teams (side 0; side 1) | Stage | Hashes | Winner |
|---|---|---|---|
| `500+501/523+524`; `200+201/25+26` | 4 | 4,578 equal | 1 on both |
| `503+504/530+531`; `218+510/40+523` (a Dragon Ball and a One Piece assist) | 3 | 4,311 equal | 1 on both |

**Called by the card buttons** (`net.py assists --teams "500+501/523+524;200+201/25+26" --stage 4`, 30:10:20):
4,645 hashes equal, winner 0 on both. The Dragon Ball team (two Dragon Ball fighters, assists 25 and 26) had
members 1, 2 and 3 come onto the field 9 times (8 assists, both Dragon Ball assists among them, 1 switch), the
One Piece team 11 times (10 assists, 1 switch); each call seen by the other side in the same fight frame or
within its corrections (2 frames apart at most).

**With the real cards** (formats-text's `cross_cards.py`, 172 files with the `ch_A_` ones; `n2m.state` made
with that folder; real-cards library `a90ffbee4ea779f1`, both sides with the folder):

| Teams (side 0; side 1) | Stage | Line | Hashes | Bottom screen |
|---|---|---|---|---|
| `500+501/25+26`; `218+510/40+523` | 3 | 60:20:50 | 4,540 equal, winner 0 on both | side 0: the two Dragon Ball assists' own cards beside Luffy's and Zoro's |
| `503+504/530+531`; `218+510/40+523` | 5 | 120:40:150 | 4,354 equal, winner 1 on both | side 1: Buu's EX card, Bartolomeo's, a Dragon Ball and a One Piece assist |

Item 4 is done.

### One Piece fighters as guests in the Dragon Ball program (item 5)

`overrides\dbz-jp\opfg_net.c` (`bc1198d`): `opfg_ids` takes One Piece's fighters as guests (500..522) and its
assists (523..624) by their own ids, both programs number them alike; either makes the session a cross battle
(type byte 5). New `overrides\dbz-jp\opfg_cards.c`: the VERSUS screen's card loader (`0x00252588`, One Piece's
`0x0024B818`) steps over ids from 500 (the Dragon Ball program has no `op_char` cards: its size query would
wait for ever), so a console whose own team holds a One Piece member shows those cards empty. Library
`aa816127655169cb`, from `d2.state`, each console its own team (`net.py pair --game dbz-jp --role own`):

| Teams (side 0; side 1) | Stage | Line | Hashes | Winner |
|---|---|---|---|---|
| `0+1+2`; `500+501+502` | 1 | 30:10:20 | 4,420 equal | 0 on both |
| `0+500/523+524`; `501/25+26+530+531` (mixed: a One Piece fighter and assists on each side) | 2 | 60:20:50 | 3,856 equal | 0 on both |
| `0+505+3`; `501+1+502` | 1 | 120:40:150 | 4,341 equal | 1 on both |
| `0+500/523+524`; `501/25+26+530+531` | 3 | 200:80:300 (8,000 frames) | 3,827 equal | 0 on both |

The picture of side 1 in the first: Sanji and Zoro fighting Goku on the Dragon Ball program's stage, the
bottom screen's three cards empty. A pair that names 200 (the One Piece program's way to send a Dragon Ball
fighter) is refused by both sides ("200 is not a fighter"): the Dragon Ball program takes its own as 0..24.
Real `op_char` cards in the Dragon Ball program (formats-text's `--op`, a mods folder for title
`0004000000163C00`) are not tried.

### What a cross battle changes in the fight (item 8)

Read with `netplay\tools\crossrules.py`: one fight played straight from `n2.state` by two made up players
(the same buttons each run), the One Piece program, default library `419008578374e4d3`, 30 s. After every tick
it writes the cross word, the six per-team values, the gauges, the waits, the ten characters' life and the
setup's member records. Every cross rule of `DBZ-RULES.md` hangs on `setup_is_cross` (`g_battle_setup +
0x2A10` = `0x00684DC8`, returned only while `+0x2A0C` is 0); `ZAKURO_POKE` sets it from the fight's tick 4,000.

**In our cross battles the cross rules are off.** With a Dragon Ball team (`500+501/523+524;200+201/25+26`) the
game leaves `+0x2A10` at 0 and sets `+0x2A0C` to 1, so `setup_is_cross` is 0; in a plain One Piece fight both
are 0. Poking the word to 0 in the cross fight changes nothing: all 1,693 fight ticks equal (life, gauges,
waits, six values). (Who sets `+0x2A0C` was not looked for.)

**(a) The six values at `om + 0x57EE4 + t * 0x1C`**: the same in every run, rules on or off, One Piece or
Dragon Ball team (0 tick differ in each pair of runs). They come from the member records, and **the member
records are empty in our sessions** (every byte `0xFF`, both teams, all five): `start_net_fight` copies the
start state's records, and the versus-CPU setup on the netplay save has none. So no team carries crew
bonuses.

**(b) The "script flags" `0x1023`, `0x1024`, `0x1025`, `0x1030`, `0x1031`** are not the fighters': the test
(`0x002E469C`) reads the two ability ids of the member's record in the setup (record `+0x18` and `+0x1A`), so
they are One Piece's crew abilities. `0x2E` (`0x002E4514`) looks for `J` / `K` in the record's name bytes. With
the records empty, **no fighter carries any of them**, One Piece or Dragon Ball. The waits seen are the
members' own: a fighter switched out 600 (length 600), assists 400, 900, 1000 (their own lengths), the same
with the rules on (the plain fight: 600 / 900 / 400 without, 600 / 600 / 900 with; no 75 % or 90 %).

**With the rules on** (word 1 and `+0x2A0C` 0 poked, the same inputs: words equal on all 5,474 fight frames):

| Fight | First difference | Damage of the hits before it |
|---|---|---|
| plain One Piece (`500+501/523+524;502+503/530+531`) | the fourth hit lands one tick earlier (4,046 against 4,047), the fight goes apart from there | 500, 450, 450, 620: the same |
| cross (`...;200+201/25+26`) | the fifth hit lands one tick earlier (4,064 against 4,065) | 700, 600, 420, 120, 1,150: the same |

So the rules change no hit's damage seen, and a timing by a tick (I: the cross-battle state the rules put on
each character's script every frame). The gauges and the waits differ only after the fights went apart.

**(c) The EX form of a Dragon Ball fighter** (`200+201`, the setup's EX flags `0x0101`, colour 7, against `0+1`:
flags 0, colour 0; both with assists 25, 26): the whole memory differs from tick 3,444 (the flag, the colour,
what is loaded), but the random state, every hit (the first ten: 700, 600, 420, 120, 1,150, 120, 650, 650,
400, 650 on the same ticks), life, gauges and waits are equal on all 1,693 fight ticks. In this fight the EX
form changes nothing measurable; a move the made up players did not use could still differ.

### Dragon Ball's stage select and result screen (item 6)

**The stage byte**: the stage select's object (`[0x005191C0]`) keeps its cursor in byte `+0x245` (again in
`+0x246`) and the list it points into at `+0x254` (s16, `+0x252` of them; in versus CPU the list is 0..15 in
order), found by pressing Down 0 to 3 times from `d2.state` with the object watched. `start_net_fight` now
writes `list[cursor]` into the header's stage (`+2`, `+4`), as One Piece's reads `screen + 0x251`; the host's
stage still takes its place when it names the teams. Library `4e983535f5efacd0`: from `d2.state`, Down 0, 3
and 5 times then A, the header's stage 0, 3, 5, and the fight played on the rocky area (0) and the city (3).

**The "win count"** of the result screen (`0x0024E570`) is a points count of the save slot: `+3` for a win,
`+1` else, to 99,999 at most, at `0x0065AC24 + [0x006623B0] * 0x2B80`. With the save request skipped it stays
in memory until the game is closed and never reaches the file; it is outside every region compared, so the
two consoles do not need it equal. Since round 13 (item 3) the library keeps the word before step 2
(`0x0024E570`) and writes it back in step 3 (`0x0024E800`) and in the exit: library `f7ca11bad6c1c731`
(`work\opfg-rollback\dbz\recomp-net`, with the runtime's `opfg_online.c`). A pair `0;1` over 30:10:20,
the word watched on both sides (profile 0): side 0 (the winner) 0 → 3 at tick 3127, back to 0 at 3128;
side 1 0 → 1 at 3129, back to 0 at 3130; 3,025 hashes equal, both saw side 0 win.

## Round 13 (2026-12-09)

### The cross flag's damage rules, measured (item 1)

`netplay\tools\crossrules.py` (library `419008578374e4d3`), one fight straight from `n2.state`, the same made
up players (seeds 7, 11), clock 30. New: `--flag 0|1` pokes the cross flag `+0x2A0C` from tick 4000 on
(every 50 ticks; with 0 also the crew word `+0x2A10` to 0), `hits A B` pairs the two runs' hits by tick and
character and gives B's damage against A's. Two different team shapes play two different fights, so each
shape is measured against itself with the flag changed; until the first scaled hit the fights are the same.
`docs\engine\CROSS.md` ("What the cross flag changes") has the code; these are the numbers.

**(a) One Piece, plain (`+0x2A0C` 0), against the same fight with the flag on:**

| Teams (counts word `om+0x57DF0`) | Hits on the smaller team, flag off / on | Hits on the team of three, flag off / on |
|---|---|---|
| `500` against `501+502+503` (1) | 127 / 170, 135 / 180, 157 / 210, 600 / 800: **75 %** | 562 / 450: **125 %** |
| `500+504` against `501+502+503` (2) | 153 / 170, 189 / 210, 675 / 750: **90 %** | 495 / 450, 44 / 40, 715 / 650, 110 / 100: **110 %** |
| `500+504+505` against `501+502+503` (3) | all 72 hits equal: no scaling | |

So in a plain fight a smaller team takes 75 % (one fighter short by two) or 90 % (short by one) and gives
125 % or 110 %, rounded down.

**(b) The same teams in a cross session.** Team 0 `500/25` (one Dragon Ball assist, so the library writes the
session type 5) against `501+502+503`: `+0x2A0C` is 1 from the fight's first tick and the lone fighter's hits
taken are the full 170, 180, 210, 220, 240, 800: no scaling. Poking it to 0 from tick 4000 brings 75 % / 125 %
back (127, 135, 157, 165, 180, 600; 562 / 450).

**(c) A Dragon Ball team against a One Piece team with the flag poked to 0** (two against two, so the counts
give nothing). The cost byte `char + 0x1A79` of each: `200`, `201`, `203`, `207` 7; `500` 9, `501` 7; `503`,
`504` 6. Only the hits **on the Dragon Ball fighters** change; hits on the One Piece fighters stay equal (400,
500, 550, 1150 …):

| Teams | Hits on the Dragon Ball side, flag off / on | Cost difference (attacker − Dragon Ball fighter) |
|---|---|---|
| `200+201` against `500+501` | 495 / 450, 715 / 650: **+10 %** | 9 − 7 = 2 (table: 10 %) |
| `203+207` against `503+504` | 380 / 400, 190 / 200, 522 / 550, 570 / 600, 446 / 470: **−5 %** | 6 − 7 = −1 (table: 5 %) |

So the cost rule is: a Dragon Ball fighter hit by a dearer fighter takes the table's percentage more, by a
cheaper one that much less. Three Dragon Ball fighters against three One Piece fighters straight from
`n2.state` (`0+1+2;500+501+502`) did not load in 3,600 frames in this harness; two a side did.

### Draws: a time-out and a double knock-out, both programs (item 4)

Pairs of `net.py pair` over 30:10:20, one fighter a side (`500;501`, Dragon Ball `0;1`), clock 30, both
players idle (`--seeds idle,idle`: nobody presses anything). Dragon Ball with library `f7ca11bad6c1c731`.

- **Time-out:** the clock runs out with both at full life. One Piece: both sides say a draw (winner None, the
  winner word `om+0x56DC8` `ffffffff`), life 10,000 / 10,000 and 11,000 / 11,000, 4,738 hashes equal.
  Dragon Ball: both say a draw, 4,703 hashes equal.
- **Double knock-out:** both fighters' life (`char+0x904` of characters 0 and 5) written to 0 before fight
  frame 2,500 on both sides. `ZAKURO_POKE` could not do it: it counts console frames, which fall on
  different fight frames on the two sides (desync at frame 2,763). New in the core (Zakuro `c73afbf`):
  **`OPFG_TEST_POKE=frame:addr:value;...`**, a word written before a fight frame every time that frame
  runs, as `OPFG_TEST_DESYNC`. One Piece: both sides say a draw, life 0 / 10,000 and 0 / 11,000, winner word
  `ffffffff`, 2,893 hashes equal. Dragon Ball: both say a draw, 2,893 hashes equal; the points word goes
  +1 on each side for one tick and back (item 3).

No result screen choice was made in these (the session ends `Left` once the result is in, as before).

### Every fighter and assist of the other game in a session (item 2)

`netplay\tools\sweep.py play op|dbz`: pairs of `net.py pair` over 30:10:20, clock 30, a state hash before
every frame, made up players; each team one fighter and four assists of the other game, cycling through the
ids so each is in a team at least once.

- **One Piece program** (real-cards library `a90ffbee4ea779f1` with formats-text's cards as a mods folder on
  both sides and `n2m.state`; without them no fight loads): Dragon Ball's 25 fighters as guests (`200..224`)
  and its 122 assists (`25..154` less the 8 empty ids), 16 pairs. **14 passed** to a result, hashes equal
  (2,611 to 4,455 a pair), the same winner on both sides. **Pairs 6 and 13 never loaded: both were on stage
  6.** The same teams pass on stages 2 and 5 (3,168 and 3,378 hashes equal). `500/25;501` (a cross session by
  one Dragon Ball assist) on stage 6 does not load either, and `500;501` (plain) on stage 6 passes: **a cross
  battle has six stages (0..5, the table at `0x00522BC4`, `docs\engine\CROSS.md`), and a host that names
  stage 6 or above hangs both sides at the load.** The app's stage select in a cross battle should offer
  only those six; the core or the library could refuse a higher one (round 14: the core refuses). So every id loaded and
  played; none hung, crashed or desynced by itself.
- **Dragon Ball program** (library `4e983535f5efacd0`): One Piece's 23 fighters (`500..522`) and 102 assists
  (`523..624`), 13 pairs: **all 13 passed** to a result, hashes equal (2,869 to 4,891 a pair), the same winner.

## Round 14 (2026-12-09)

### The cores level

The runtime's round 21 made the core refuse a cross battle above the sixth stage (`opfg` `60f1f8c`, patch
`0054`, `Ids::cross_stages`) and took core 6 (`OPFG_TEST_POKE`, patch `0055`). `opfg` at `4ea1c88` (patches
up to `0058`) is merged into `opfg-rollback`: merge `42a47eb`, its tree equal to `opfg` `4ea1c88` (the one
conflict, `rollback\net.rs`, is the same `OPFG_TEST_POKE` taken twice; `opfg`'s file has all of ours). The
pairs again on that core:

- `cross.py real` (the real-cards library `a90ffbee4ea779f1`): 12 of 12 passed (three teams over 30:10:20 as a
  series of two, 60:20:50, 120:40:150, 200:80:300; 4,263 to 4,516 hashes equal a match, the same winner).
- `sweep.py play dbz` (library `f7ca11bad6c1c731`): 13 of 13 passed (2,869 to 4,890 hashes equal).
- `sweep.py play op`: 14 of 16 passed (2,612 to 4,455). **Pairs 6 and 13 (stage 6) are now refused at tick 0
  on both sides** with `a cross battle is played on the first 6 stages only, and the host chose stage 7`
  (round 13: both sides hung at the load). The sweep counts them as failed; that is the refusal it should give.

### The runtime's two Dragon Ball changes, from our side

- **The netplay save with every fighter and assist (patch `0057`).** The save is in the start state's memory,
  so a side on it and a side on the old save have different start states: different `state=` in the pairing
  line (the launcher does not pair them), and if they meet anyway the greeting refuses before any frame. Seen:
  a Dragon Ball pair whose side 1 starts from `dbz\d2.state` with a word of the save block changed (profile 0's
  points, `0x0065AC24`): both sides `Refused("the other side has another start state, with the same mods, 3D
  setting: the game's files, the save or the app differ")` at tick 0, no frame run, so no desync. The app could
  name the save (`System::named`, a `save` hash) so the message says "another save"; not needed for safety.
  The risk left is the app's own: the `start-<key>.token` beside the states must change with the save (the
  runtime's key takes the save's making in).
- **The pick clock's half-built team (patch `0058`).** The team the clock takes goes into the session's start
  record like any other, so both sides fight what the host's record says; the core's team rule takes a team of
  one or two fighters without assists. Seen to a result over 30:10:20, clock 30: `1;2+3` (4,383 hashes equal,
  winner side 0 on both) and `0;1+2` (fighter 0 alone, 4,608 equal, winner side 0 on both). The risk left is the
  app's: that the half-built team it reads from the select's slots is the one it sends (a picking side's own
  screen is not compared); the runtime's `online_test.py --half-pick` covers that.

## Round 15 (2026-12-10)

### The desync at a mixed fight's end (item 1): found and fixed

The runtime's round 22: `200/523+524` v `501` (a Dragon Ball fighter with two One Piece assists against a One
Piece fighter, One Piece program) desyncs 0.4 s after the fight's end, only `objmgr` differing.

**Reproduced in the harness** with the runtime's own numbers: the session seed `123456`, made up players
`mash:11` / `mash:22` (`link_test.py`'s), clock 25, stage 0. `net.py pair --teams "200/523+524;501" --time 25
--seed 123456 --seeds 11,22` desyncs at fight frame 2833 on the runtime's library (`21bb2a7a840a0789`), on ours,
and **with no lag at all** (`--lag 0:0:0`: nothing run again). So it is not a rollback: the two consoles run the
same words and differ. Nine other runs of the same teams (other mash seeds, idle, four lags) all passed, which is
why the sweeps never saw it: it needs a fight that ends in a particular way.

**What differs.** The object manager's range dumped on both sides at the desync: **one word**, `om + 0x56DD8`,
`0x59` on side 0 and `0x60` on side 1 (`0x42` on both for the whole fight before). That is `rules + 0x48`
(`rules` = `om + 0x56D90`): in the winner's scene (phase 5, `engine-fight-end` note) the game shows a HUD layout
and keeps its handle there, then waits until that entry has left the HUD's list at `0x00697058`. The handle is
numbered in that list, and the list holds the local team's own layouts too (the HUD is drawn for the local
player), so the number depends on which team is local. **It is the same kind of word as `+0x56DF8`**, which the
library already left out of the hash: presentation that differs by role, not the fight. The fight itself agreed:
phase, step and the scene's counters (all in the hash) stayed equal.

**The fix** (ours, `overrides\op-jp\opfg_net.c`, `opfg_sim`): the `objmgr` range stops at `+0x56DD8`, and the
`0x1C` bytes after the word are a range of their own (`result`). Library `fed40030b588620a` (with item 2's
change). The same fight then: no lag, both sides over at frame 3298, winner side 1 on both, 3,390 hashes equal,
both `Left`; over 120:40:150, 3,386 hashes equal and each side's words played straight give its hashes. The
runtime's library needs the same line (one string; nothing in the app).

**The floor.** A plain One Piece fight and a whole team against a whole team can have the same word differ: any
fight whose two HUDs hold a different number of layouts before the winner's scene. It did not show in the
earlier sweeps (thousands of fights to a result, all equal), but nothing guarantees it, so the fix is for every
fight, not only mixed teams. The Dragon Ball program's `opfg_sim` has the same `objmgr` range; whether its
`+0x56DD8` is the same handle is not checked (its sweeps to a result all passed).

### The select's ids mapped back in our file (item 2): done

Engine-map's round 21 (`docs\engine\TEAMS.md` section 7): One Piece's select of a cross session lists Dragon
Ball's fighters as 200 + n and its assists as **1000 + n**, and the game commits those ids into the fight's setup
as they are. `overrides\op-jp\opfg_net.c` now maps them back where a team leaves the select, in both places that
read the setup: the pick at the stage select's start (`0x0023EA08` → `opfg_link.pick`) and `start_net_fight`'s
copy into the header when the host sent no teams. `wire_assist`: 1000 + 0x19 .. 1000 + 0x9A → n. `wire_fighter`:
an id of 200..224 is kept as it is (it is the wire's id already; before, an EX flag on it as well would have
made it 400 + n), any other gets + 200 with the EX flag, as before. So a select id never reaches the wire, the
team rule's ranges, or the `< 500` test that makes the session a cross battle. Ids of One Piece's own (500..624)
and the old way (n with the EX flag) come out as before.

Reached only through the game's own select, which the harness's start state is already past (it stands on the
stage select, after `0x0023EA08` ran) and where the host's teams take the header's place; so it is read, not
run here. The runtime's runs through the select (`link_test.py`, "Through the select") reach it with the app's
`pick`, which already maps the same way. Library `fed40030b588620a` (with item 1).

### Mixed teams from the netcode's side (item 3): 32 of 32 passed

`netplay\tools\sweep.py play mixed` (new): the One Piece program, the real-cards library with item 1 and 2
(`fed40030b588620a`, `n2m.state`, formats-text's cards on both sides), 32 pairs drawn from a fixed seed: 1 to 3
fighters a team, One Piece's (500..522) and Dragon Ball's (200..224) mixed on most teams, assists of either game in
the columns left (a team is three columns, one fighter or two assists each: the core refuses more, which the
first draw of the planner broke and was fixed). Clock 30, made up players (mash, a seed each), so fights with
tag-ins, knock-outs and the next fighter coming in; four lags in turn, 30:10:20 to 200:80:300 (the deep ones run
hundreds of frames again). A pair passes when both sides end `Left`, name the same winner and every state hash
before a frame is equal.

**All 32 passed** (2,579 to 5,014 hashes a pair). Nothing hung, crashed or desynced, so there is no first
differing region to give. Pair 0 is a plain One Piece fight; the rest hold both games, 13 of them a team with
fighters of both. With the old hash string a pair could still have stopped at its end on item 1's HUD word (it
is the fight's end that differs, not the shape); since that word is not the fight, the sweep ran on the fixed
library. For the owner: on the netcode's side mixed teams can stay. What is left is the runtime's (the select
picking them, the HUD drawing them), not the session's.

| # | Teams | Shape (fighters, assists; game) | Stage | Lag | Hashes equal | Winner |
|---|---|---|---|---|---|---|
| 0 | `516;500` | 1 (OP) v 1 (OP) | 0 | 30:10:20 | 4,283 | side 0 |
| 1 | `503+210+515;206+511/562` | 3 (DB+OP) v 2 (DB+OP), 1 assists (OP) | 1 | 60:20:50 | 4,478 | side 0 |
| 2 | `213+515+202;220+214+212` | 3 (DB+OP) v 3 (DB) | 2 | 120:40:150 | 4,515 | side 1 |
| 3 | `505+219/559+44;512` | 2 (DB+OP), 2 assists (DB+OP) v 1 (OP) | 3 | 200:80:300 | 4,415 | side 1 |
| 4 | `223/78+545+35+563;512+215/132` | 1 (DB), 4 assists (DB+OP) v 2 (DB+OP), 1 assists (DB) | 4 | 30:10:20 | 4,352 | side 0 |
| 5 | `215/609;208+502/528` | 1 (DB), 1 assists (OP) v 2 (DB+OP), 1 assists (OP) | 5 | 60:20:50 | 3,889 | side 1 |
| 6 | `505+215/144+30;518+214+507` | 2 (DB+OP), 2 assists (DB) v 3 (DB+OP) | 0 | 120:40:150 | 4,521 | side 1 |
| 7 | `201+510+521;219+522/66` | 3 (DB+OP) v 2 (DB+OP), 1 assists (DB) | 1 | 200:80:300 | 4,652 | side 0 |
| 8 | `500+221+211;507+516+216` | 3 (DB+OP) v 3 (DB+OP) | 2 | 30:10:20 | 5,014 | side 0 |
| 9 | `515+210;201+505+221` | 2 (DB+OP) v 3 (DB+OP) | 3 | 60:20:50 | 4,600 | side 1 |
| 10 | `210+203+510;212+518` | 3 (DB+OP) v 2 (DB+OP) | 4 | 120:40:150 | 4,911 | side 0 |
| 11 | `522/606+597+74;514+519` | 1 (OP), 3 assists (DB+OP) v 2 (OP) | 5 | 200:80:300 | 4,507 | side 1 |
| 12 | `210+204+508;514/535+606+53+617` | 3 (DB+OP) v 1 (OP), 4 assists (DB+OP) | 0 | 30:10:20 | 4,399 | side 0 |
| 13 | `519+201/55;518+204/584+150` | 2 (DB+OP), 1 assists (DB) v 2 (DB+OP), 2 assists (DB+OP) | 1 | 60:20:50 | 4,784 | side 0 |
| 14 | `213+502/151;512+220` | 2 (DB+OP), 1 assists (DB) v 2 (DB+OP) | 2 | 120:40:150 | 4,711 | side 1 |
| 15 | `519/28+85+106;212+223/544+84` | 1 (OP), 3 assists (DB) v 2 (DB), 2 assists (DB+OP) | 3 | 200:80:300 | 2,767 | side 1 |
| 16 | `206+507;221+510+210` | 2 (DB+OP) v 3 (DB+OP) | 4 | 30:10:20 | 4,609 | side 1 |
| 17 | `513+203/557;209/113` | 2 (DB+OP), 1 assists (OP) v 1 (DB), 1 assists (DB) | 5 | 60:20:50 | 4,654 | side 1 |
| 18 | `516+503+220;213/137` | 3 (DB+OP) v 1 (DB), 1 assists (DB) | 0 | 120:40:150 | 4,647 | side 0 |
| 19 | `215+507/72;203+504/609` | 2 (DB+OP), 1 assists (DB) v 2 (DB+OP), 1 assists (OP) | 1 | 200:80:300 | 4,476 | side 1 |
| 20 | `522+509+208;208/553+152+45` | 3 (DB+OP) v 1 (DB), 3 assists (DB+OP) | 2 | 30:10:20 | 4,576 | side 0 |
| 21 | `519+201+508;511/93+103+68` | 3 (DB+OP) v 1 (OP), 3 assists (DB) | 3 | 60:20:50 | 4,441 | side 0 |
| 22 | `215+518/576+609;204` | 2 (DB+OP), 2 assists (OP) v 1 (DB) | 4 | 120:40:150 | 2,579 | side 0 |
| 23 | `501/72+548+150;501/146+579` | 1 (OP), 3 assists (DB+OP) v 1 (OP), 2 assists (DB+OP) | 5 | 200:80:300 | 3,138 | side 1 |
| 24 | `515+507+222;507+222+514` | 3 (DB+OP) v 3 (DB+OP) | 0 | 30:10:20 | 4,655 | side 1 |
| 25 | `224+517+505;208+204+516` | 3 (DB+OP) v 3 (DB+OP) | 1 | 60:20:50 | 4,921 | side 0 |
| 26 | `214/63;521+223+501` | 1 (DB), 1 assists (DB) v 3 (DB+OP) | 2 | 120:40:150 | 2,843 | side 1 |
| 27 | `206+503+504;518+209/595` | 3 (DB+OP) v 2 (DB+OP), 1 assists (OP) | 3 | 200:80:300 | 4,535 | side 0 |
| 28 | `520+221;215+510/605+132` | 2 (DB+OP) v 2 (DB+OP), 2 assists (DB+OP) | 4 | 30:10:20 | 4,457 | side 0 |
| 29 | `515+221+510;222/101+116` | 3 (DB+OP) v 1 (DB), 2 assists (DB) | 5 | 60:20:50 | 4,451 | side 0 |
| 30 | `204+508/601+535;512/34` | 2 (DB+OP), 2 assists (OP) v 1 (OP), 1 assists (DB) | 0 | 120:40:150 | 4,764 | side 1 |
| 31 | `201+512/577+27;503+516+210` | 2 (DB+OP), 2 assists (DB+OP) v 3 (DB+OP) | 1 | 200:80:300 | 4,530 | side 1 |

## What is not proven

- **The native hook for event `0x16`** runs in every drawn pass and is skipped in passes run without the draw;
  no comparison showed a difference, and nobody has read what it does.
- **No Dragon Ball fighter** has been in any run (see "Open").
- **Every fighter, assist and stage has been in a session** (round 7), but each assist in one team only, and
  none of them called on purpose except in round 6's teams. No draw by a double knock-out.
- **Grand Power** is not checked when the picks meet (the costs are game data the core does not have).
- **One PC, one build.** Two different PCs (other CPU, other GPU, other driver) have not been compared, neither
  for the fight nor for the start state each makes for itself. The compared state does not contain anything the
  GPU drew, which is the part that would differ.
- **Nobody has heard a session.** The sound is measured in samples (round 5), not listened to; what the app's
  sound queue does in a tick that waits is not measured.
- **No session of this session's own has been seen in a window.** What a session shows was counted picture by
  picture in the harness ("The flicker after a correction"). The owner watched two windows of the play build
  after the fix and saw no flashing (decision 52).
- **The app's card buttons in a session** ran through the app's key script (round 7, item 2), which puts the
  buttons in where the keyboard's and the pad's bits go: no real pad, no person's timing. The switch back to the
  first fighter did not happen in those sessions (the game's answer; not looked into).
- **The online select in the app** was not counted in a window: the lists were counted in the harness on the
  same scene and the same save bytes; `link_test.py` picks two fighters through the app.
- **Real players**: the made-up players change their word every few frames, which is harder on the guessing than
  a person, but they never pause and never pick characters.
- **Own roles** were compared over eight sessions (five different fights); a role-dependent field that shows only in another situation
  would end a session with a false desync. Round 8 found one such situation, the fight being taken down a frame
  later on one console, and took it out of the comparison; why that console is later is not known.
- **Kept states** (round 8) were compared on this PC only, minutes apart, with no restart of Windows between.
  A second PC makes its own states: nothing in a state came from the settings tried except the 3D slider, but
  another CPU or GPU has not made one.
- **A watched fight** (round 9) ran in the harness only: every hash equal, but nobody has seen or heard one,
  and the feed came from a file on this PC, not over a network. A watcher needs the players' start state, so
  everything said above of start states on another PC holds for watching too.
- **The greeting's names** (round 9) were refused on in the harness; two real apps with two mods folders have
  not met on a core that has them.
- **Video memory is not compared.** If the game ever read back what the GPU drew, the frames run again would read
  the picture of a later frame. No sign of that in this game: it would have shown as a difference.
- **Cheats and Zakuro's built-in enhancements** are not part of a checkpoint.
- **The link struct is one per process**: two consoles in one process running the same library would share it.
- Windows only.

## What changed in Zakuro

Branch `opfg-rollback` of `external\zakuro-rollback`. Round 2, on Zakuro `14e5786` (merged by the runtime session
into `opfg` as `0a9e9b1` and `78d9803`):

| File | Change |
|---|---|
| `zakuro-core\src\rollback.rs`, `rollback\checkpoint.rs`, `rollback\canon.rs` | New: state hash, checkpoints, going back, frames run again, the sync test, state in sorted bytes for comparing. |
| `zakuro-core\src\memory\physical.rs` | The four memories are a new type `Ram`, allocated with write watch on Windows (a plain allocation elsewhere). A version counter on the page allocator. |
| `zakuro-core\src\memory\mod.rs` | A version counter on the memory map, `Memory::version()`, `Memory::virtual_of()`, `MapState` is `Clone`. |
| `zakuro-core\src\lib.rs` | `System::rollback`; `run_frame` goes through the sync test when it is on (`run_frame_plain` is the old body); a frame run again ends without presenting; two timers. |
| `zakuro-core\src\state\mod.rs` | Loading a save state drops the checkpoints. `images()` is visible in the crate. |
| `zakuro-gpu\src\lib.rs` | `Gpu::silent`: no draw, no command-list look-ahead, no fill or display transfer into video memory. |
| `zakuro-gpu\src\state.rs`, `raster.rs` | `save_registers` / `load_registers`: the GPU part of a checkpoint. Loading keeps what the host GPU drew and decoded. |
| `zakuro-core\examples\boot.rs` | The harness switches listed under "Tools", and the rollback report at the end of a run. |

Round 3, core only:

| File | Change |
|---|---|
| `Cargo.toml`, `Cargo.lock`, `zakuro-core\Cargo.toml` | `zakuro-core` depends on the session crate by path: `../../../opfg-wt/rollback/netplay/session`, which is this PC's worktree layout. On `opfg` the runtime session pointed it at `../../netplay/session` (round 4, `2cb2aa1`). |
| `zakuro-core\src\rollback\link.rs` | New: finds the library's `opfg_link` and build id. |
| `zakuro-core\src\rollback\net.rs` | New: the driver (the switches above), `encode`, the console as the session's `Game`, matches, the choice after a match. |
| `zakuro-core\src\rollback\regions.rs` | New: named memory regions with pointer chains, `System::hash_regions`. |
| `zakuro-core\src\rollback\checkpoint.rs` | A checkpoint carries the two words; `OPFG_QUIET=link`; with it the sync test counts differing pages and goes on from the frames run again; the time of silent frames is counted. |
| `zakuro-core\src\lib.rs`, `loader.rs` | `System::link`, `System::net`; `run_frame` goes to the driver when one is on (round 3: `OPFG_NET` set; round 4: a test switch or `session_start`); the link is looked up where a library is opened. |
| `zakuro-core\examples\boot.rs` | Prints the driver's report and the link at the end. |

Round 4, core only (branch `opfg-rollback`, two commits on top of `opfg` at `2cb2aa1`):

| File | Change |
|---|---|
| `zakuro-core\src\rollback\net.rs` | Rewritten: `Team`, `SessionSetup`, `SessionState`, `End`, `Choice` and `System::session_start`, `session_state`, `session_choose`, `session_end`, `session_pick`, `session_report`; the stages connecting, loading, loaded, match; the greeting's contents; own role; the winner; one place where a session ends; the farewell. The switches begin with `OPFG_TEST_`; the UDP session of round 3's `OPFG_NETPLAY=udp:` is gone (the call replaces it), and the core reads no buttons for the choice after a match. |
| `zakuro-core\src\rollback\link.rs` | The link struct's version 4 (`GameTeam`, teams, stage, winner, pick, the three counters) and the library's `opfg_sim` string. |
| `zakuro-core\src\rollback\checkpoint.rs` | `System::rollback_quiet()`: frames run again skip the game's draw without `OPFG_QUIET` being set. |
| `zakuro-core\src\rollback.rs` | The new types are exported. |
| `zakuro-core\examples\boot.rs` | `OPFG_TEST_START` and its companions: the harness starts, watches and ends a session with the calls and prints each change of `session_state()` and each new `session_pick()`. |

The session crate changed with it (`netplay\session`): the greeting carries bytes about the match
(`Greeting::about`, `Peer::their_about`), a second step before frame 0 (`Peer::loaded`, `Message::Loaded`:
both sides loaded the same fight), `Peer::greet` (hears and sends without running a frame), `Peer::farewell`
and `Peer::their_choice`. 12 tests.

To build this branch against the worktree's copy of the crate (the workspace now says `../../netplay/session`,
the main checkout's copy), an untracked `external\zakuro-rollback\.cargo\config.toml` holds
`paths = ["<your checkout>/netplay/session"]`. Once `rollback` is merged into the
branch the main checkout has, that file is not needed.

Round 5, core only (three commits on top of `opfg` at `6644cca`):

| File | Change |
|---|---|
| `zakuro-core\src\rollback\net.rs` | `Team::check()` and the refusal when the picks meet; the log's line with the judge's word and the fighters' life; `Sound`: what was heard per frame, the count of frames run again that played something else, the smoothed seam after a correction, `OPFG_TEST_SOUND` and `OPFG_TEST_SEAM`. |
| `zakuro-core\src\rollback\regions.rs` | A range whose pointer chain meets 0 is empty and not read. |

After round 5, the flicker (two commits, `6b94f28` and `c990700`, on top of `opfg` at `23efdab`):

| File | Change |
|---|---|
| `zakuro-core\src\rollback\checkpoint.rs` | `System::run_frame_again(drawn)`: a frame run again with the game's own draw left on (the host GPU and the sound stay silent). `run_frame_silent()` is `run_frame_again(false)`. |
| `zakuro-core\src\rollback\net.rs` | The console keeps the newest frame that had its first run and runs that one again with the draw on when `OPFG_QUIET=link` skips it in the others; `session_start` no longer asks for the skip; `OPFG_TEST_SHOW=skip` for the old behaviour; `System::session_frame()`, `session_again()` for the test. |
| `zakuro-core\examples\boot.rs` | `ZAKURO_SCREEN_LOG=file`: after every frame the frame run, the fight's frame, the frames run again so far, a hash of the top screen and the picture as 40 x 24 grey. |

Round 8, core only (one commit, `6c9343a`, on top of `c990700`; it applies on `opfg` as the runtime session
has it, checked without changing that tree):

| File | Change |
|---|---|
| `zakuro-core\src\rollback\net.rs` | `Record` (`line()`, `parse()`), `Team::text()`; a session's log gets the `f 1 …` line when the greetings are in; a play without a greeting writes `# plays from: build=… start=…`; a desync writes the hash range by range for the frame and the one before it. Two tests. |
| `zakuro-core\src\rollback\regions.rs` | Ranges that hang off the same pointer count together (one gone: all gone); `Regions::names()`, `System::hash_parts()`, `fold()`. One test. |
| `zakuro-core\src\rollback.rs` | `Record` is exported. |

Round 9, core only (one commit, `82b0f81`, on top of `6c9343a`; it applies on `opfg` at `81badb0`, checked
without changing that tree):

| File | Change |
|---|---|
| `zakuro-core\src\rollback\feed.rs` | New: the feed's lines and a reader that takes them in any pieces, from a file that grows or from bytes. Two tests. |
| `zakuro-core\src\rollback\net.rs` | `WatchSetup`, `Watching`, `System::watch_start`, `watch_feed`, `watch_close`, `watch_seek`, `watching`; the watcher (its buffer, catching up, the hashes, the series, the ends); a session's log ends with an `e` line; `About` and `Record` carry names, `mods_hash`, `System::session_name`, `session_names`; the refusal that says what differs. `OPFG_TEST_NAMES`, `OPFG_TEST_FAST`. Two tests more, one changed. |
| `zakuro-core\src\lib.rs`, `rollback.rs` | `System::named`; the new types are exported. |
| `zakuro-core\examples\boot.rs` | `OPFG_TEST_WATCH=feed[,follow[,behind[,view]]]` and `OPFG_TEST_SEEK`: the harness starts a watcher with the app's call and prints each change of `watching()`. |

The session crate (`netplay\session`, branch `rollback`): `Peer` keeps `their_about` when it refuses the other
side's start state. 12 tests as before.

## Open

For the engine-map session:

1. **A Dragon Ball fighter in a fight** (from round 2): what loads the object at `*0x00520E3C` in a cross battle.
2. **Where the assists' costs and the fighters' Grand Power are once the character select is gone**: the table
   `charsel_cost` reads hangs off the character select's object, which is 0 at the stage select. A place that
   holds them during the stage select (or a file and its format, read at run time) would let the session check
   Grand Power when the picks meet.
3. **Why frames run without the draw get their sound to the DSP at another moment** (round 5, "Sound"): which
   part of the draw half takes the time or wakes the sound thread. Only worth it if the 5 to 29 ms matter.
4. **What the fighters' class functions do with event `0x16`** (`obj_event_native`, `0x001CBE10`, reached from
   the draw about twice a frame; round 5, "Script event `0x16`"): whether any state's function changes a
   character or an object on it. A pass run without the draw skips it.
5. Which callers of `frame_skip_test` (`0x0030D74C`) write into the characters or objects block when told to
   skip (from round 3).
6. **The switch back** (round 7, item 2): on a team of two fighters a touch on the second card switched once a
   session and never back in 14 more touches over 4,000 frames. What the game wants before it switches again.
   **Answered in round 9's run:** the way back is a touch on the first card; the runtime's card code sends it
   and both fighters came onto the field twice each.
7. **The object manager a frame longer on one console** (round 8, item 2): at the end of two fights (2 + 2
   beats 1 + 1 on stage 3; 3 + 0 beats 2 + 0 on stage 10) the pointer at `0x0052419C` is cleared one frame
   later on the console whose own team won; in 17 other fights in the same frame on both. What in the fight
   scene's exit depends on the local side.

For the runtime session:

00. **Round 10:** a Dragon Ball fighter on the local team needs its card `Bottom/char/ch_P_<code>_EX.hip`
   under `rom:` (from the Dragon Ball update, `CROSS.md`) or the card load made to do without; until then a
   cross battle loads only with the One Piece team local on both consoles. **Round 11:** the library
   writes the session's type byte 5 itself and steps over the missing cards (`opfg_cards.c`), build id
   `3f50c8dced23c0e8`: rebuild `build\op-jp\recomp` from `overrides\op-jp` of `rollback` when you take it.
0. **Round 9:** pick `82b0f81` onto `opfg` (after `main` with this round is merged, for the session crate's
   line). The pages for watching and replays stand on `rollback-watch.md` (shared notes). Say the start state's
   hash and the mods hash where the launcher reads them (`rollback-for-launcher.md`); optional:
   `session_name("game" / "save" / "app", hash)` so that a refusal can name those too.
   Round 8's two asks are done (`81badb0`, the slider at 0).
1. **The app's sound queue in a tick that waits** (no frame, no samples), and after `session_end`.
2. `park` with `OPFG_MENUS=1`: back to the online screen and `ready` (shared note `rollback-park-answer.md`).
3. `nwm::UDS` command `0x001B` is not implemented (from round 2); no session run reached it.

For the launcher session and the coordinator:

1. An illegal team ends the session with `Ended(Refused(text))` on both sides before any frame; the text names
   the player and the rule. The launcher can show it as it is.
2. Grand Power is kept by each player's own character select only (see above).
3. **Round 9:** who can be paired and who can watch: the build and the start state's hash
   (`rollback-for-launcher.md`); how a feed could travel from the players to a watcher (`rollback-watch.md`).

For this session, next:

1. A watcher in the app's window once the runtime session has a page for it: what catching up looks like, the
   sound at the join, a feed through the launcher and the server.
2. `kept.py pair … --expect refused` on two mods folders once the app's core has round 9's commit: the
   sentence in both games' `status.txt`.

## Not started

- **Step 5 with windows, on a line with lag** (round 5's item 6): two instances of the app, a picture sheet of a
  session against the same match played straight, to see what a correction looks like on screen.

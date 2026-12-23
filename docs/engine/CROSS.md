# A Dragon Ball fighter in a One Piece fight

Binary: **`op-jp update`** (One Piece 1.1.0). (C) read in Ghidra, (I) inferred, (R) needs a run,
**(run)** = seen in a headless run on 2026-12-02 (`tools\build\drive.py --zakuro external\zakuro-rollback`,
pictures looked at; run names `em-gA`, `em-gB`, `em-gC`, deleted afterwards, commands below).

## Short answer

- **Goku fights in a versus-CPU match, to the K.O. and back to the menus, with four writes** (run). He has
  to be on **the CPU's team**.
- The crash at `lr 0x00435AB4` is the **VERSUS screen** (`0x00435800` is its update, not the fight's
  bottom screen): for a fighter id below 25 it takes the portrait from a third picture archive, and only
  two are loaded outside a cross battle. Telling the screen to load four fixes it. (C, run)
- **On the local player's team a Dragon Ball fighter hangs the loading** (run): the bottom-screen card
  `rom:/data_n3ds/Bottom/char/ch_P_<code>_EX.hip` is asked for, and One Piece does not have it (the
  Dragon Ball update does, for 20 of the 25). The game's own cross battle never needs it, because there
  the Dragon Ball fighters are always the other player's. **Mixed teams on the local side need those
  files served under `rom:`** (a request to the runtime session) or the path changed.
- Everything else a guest fighter needs is in the One Piece update: scripts, pictures, hit boxes,
  effects, voices and face icons for all 25 (`Char\char_<code>_*.pac`, `ETC\DBZ_FaceIcon\BT_1P_*` and
  `BT_2P_*`). (C from the file list, run for Goku)
- **A correction to `MAP.md`**: the flag at `setup+0x2A10` and `0x002F1F80` are not about cross battle.
  They mark a fight with a **crew made in the crew editor** (VS menu, second entry). The cross-battle
  flag is **`setup+0x2A0C`** (`0x00684DC4`).

## The writes

Fighter ids: One Piece 500..522 (`lufy`, `zoro`, …), **Dragon Ball 0..24**:
0 GKN, 1 CRR, 2 GSN, 3 PIC, 4 RAD, 5 NAP, 6 VGN, 7 GNU, 8 FRZ, 9 GKS, 10 VGS, 11 TRK, 12 JET, 13 GSS,
14 CEL, 15 GHN, 16 GHS, 17 BUZ, 18 BUJ, 19 GTK, 20 GKG, 21 BIL, 22 BDK, 23 BRL, 24 SGS (table `0x0052392C`).

For fighter `i` of team `t` (`T = t * 0x174`), written while the stage select is up:

| Write | Value | Needed |
|---|---|---|
| `0x006825F4 + T + i*4` (`setup+0x23C`) fighter id | 0..24 | yes |
| VERSUS screen object `*0x00526EFC`: `+0x240` (archives to load) | 4 | yes, or it crashes (run). The object exists from the VERSUS scene's first step; the load starts four frames later. In the runs: `3468:0x526EFC>0x240:4` and the same at 3469 and 3470 (the object appeared in frame 3467). |
| `*0x00526EFC + 0x272` (byte) | 1 | written as the game does; not tried without |
| `0x00682630 + T + i` (`setup+0x278`) guest flag, byte | 1 | no: the fight also runs without (run `em-gC`), **but it runs differently** (the two runs part during the fight). The game always sets it for a 200-based id. |
| `0x00682600 + T + i*4` (`setup+0x248`) | 7 | same as the flag; meaning not read |
| `0x00684DC4` (`setup+0x2A0C`) cross-battle flag | 1 | no. With it (run `em-gB`) the fight uses the cross-battle rules and files; without it (run `em-gA`) the normal ones. Both ran to the end. |

The runs, on a new save folder (menu script of `netplay\tools\match.py` `m1`, Luffy against the CPU):

    ZAKURO_POKE=3350:0x682768:0;3350:0x6827A4:1:1;3350:0x682774:7;3468:0x526EFC>0x240:4;3469:0x526EFC>0x240:4;3470:0x526EFC>0x240:4;3468:0x526EFC>0x272:1:1
    ZAKURO_PLAY=5:4850        (the fight starts near frame 4800, later than with Zoro: more to load)

`em-gB` adds `3350:0x684DC4:1`. `em-gC` has only the id and the three `0x240` writes. All three: VERSUS
screen with Goku's portrait as player 2, Goku on the stage, hits, supers, K.O., result, character select.
10,000 frames each, no unmapped access. **Not done: the determinism comparison** (`match.py` with these
pokes), and any Dragon Ball fighter other than Goku.

## What a cross battle is in this game (C)

- It exists only in network play: a session whose type byte `session+0x28A` (`0x00666FFA`) is 5 or `0xF`
  (`0x00300BC8`). Then:
  - `battle_scene_alloc` sets `setup+0x2A0C = 1`;
  - the VERSUS screen loads four archives instead of two (`0x001F7428`: `+0x240 = 4`, `+0x272 = 1`;
    loader `0x00436178`): `battle_versus_top_LZ.bin`, `face_versus_LZ.bin` (`rom:`), and from the update
    `layout/CharIconSmall.arc`, `OPMenu/versus_texpac_LZ.bin`. The Dragon Ball portraits
    (`cha_VS_<code>.bflim`) come from the third;
  - the other player's fighters arrive as ids 200..224, which `setup_from_session` turns into id − 200,
    guest flag 1 and the value 7 (`MAP.md` section 6).
- **In a network-versus start of our own (`NETSTART.md`) the session type byte does all of it**: no
  timed write into the VERSUS screen is needed. (I: not run.)
- With `setup+0x2A0C` set (61 places read it):
  - stages come from another table, `0x00522BC4`: 0 `shabondy`, 1 `skypia`, 2 `zou`, 3 `heichi`,
    4 `cellgame`, 5 `kouya`; 3 to 5 are Dragon Ball stages from the update (`battle_load_fighter_files`);
    plus `cloudFloor.bch`. Without it: `0x00522B7C`, 18 entries.
  - the HUD picture pack is `Cockpit_dynamicimgExVs.pac` (update) instead of `Cockpit_dynamicimg.pac`;
  - the rules set-up `0x001F2358` and about 30 character and object functions take other branches (not
    read one by one then; sorted in "What the cross flag changes" below, round 17). So **the flag is part of the
    simulation** and both sides of a match must agree on it.
- The bottom-screen cards are loaded for the **local** team only (`0x0024B818`, team = role − 1, else
  0): `Bottom/op_char/char_B_<name>.hip` for One Piece fighters, `Bottom/char/ch_P_<code>_EX.hip` for a
  guest (flag 1), `Bottom/char/ch_P_<code>.hip` for an id below 500 without the flag. The function that
  asks for the size (`0x0024D6EC`) tries again every half second for ever when the file is not there:
  that is the hang. (C, run: the main thread sat there asking for `ch_P_GKN_EX.hip`.)

## The crew battle (what `MAP.md` called cross battle)

The VS menu (`0x0018ED88`, exit `0x00225528`) has two entries: versus CPU, and versus CPU with a crew
from the crew editor (`setup+0x2A10 = 1`; run: DOWN then A in the VS menu, the character select then
shows a crew list). `0x002F1F80`, now [`setup_is_crew_battle`], is true when `+0x2A10` is set and
`+0x2A0C` is not; its 39 callers in the fight are crew-battle rules, not cross-battle ones.

## Dragon Ball's side, and what the two games share (round 12)

Binary `dbz-jp update` (1.6.0) beside `op-jp update` (1.1.0). (C) = read in the code, (F) = from the files
(every file of the four packages hashed and compared), (I) = inferred. **Nothing here was run.**

### A correction: the flag is "EX form", not "guest"

- **Both programs use one numbering** (C: Dragon Ball's VERSUS screen and its `setup_from_session`
  `0x00256D54`): 0..24 Dragon Ball fighters, their assists above, 500..522 One Piece fighters, One Piece
  assists from 523. Dragon Ball's code tables: `0x00515A54` (its own fighters), `0x00515B34` (One Piece
  fighters, used for `id - 500 < 23`), `0x00515FA0` (One Piece assists, `id - 523 < 0x66`).
- Dragon Ball's `setup_from_session` has the same lines as One Piece's: an id 200..224 from the other
  console becomes id - 200, flag 1, colour 7. And its VERSUS screen takes `cha_VS_<code>_EX` for a flagged
  Dragon Ball fighter, `cha_VS_<code>` without the flag, `char_VS_<name>` for 500 and up.
- So the byte this file calls the guest flag (`setup + 0x278 + T + i` in One Piece, `setup + 0x25C +
  team*0x68 + i` in Dragon Ball) means **"a Dragon Ball fighter in its cross-battle (EX) form"** in both
  games, and 200..224 on the wire means the same. A One Piece fighter is 500 and up on both sides and has
  no such form. (I) The Dragon Ball console sets the flag for its own team in a cross battle and sends
  200-based ids; who sets it there was not found.
- That is why the fight "runs differently" with and without the flag (the runs above): it is another
  version of the fighter.

### Where each game keeps the other's fighters (F)

With both updates in place **the two games hold the same 48 fighters, and the files are the same bytes**:

| Folder | Same in both | Differ | Only One Piece | Only Dragon Ball |
|---|---|---|---|---|
| `Char\` (scripts, pictures, palettes, hit boxes of a fighter) | **336 of 336** | 0 | 0 | 0 |
| `support\` (assists) | 902 | 2 (one assist's palette and hit boxes) | 0 | 0 |
| `effect\` | 115 | 0 | 0 | 0 |
| `Sound\Voice\` | 209 | 2 | 2 | 6 (all eight are system voice packs, not fighters) |
| `Sound\SE\` | 54 | 1 (`se_bat.pac`) | | |
| `Sound\BGM_ExVs\` | 7 | 0 | | |
| `ETC\DBZ_FaceIcon\`, `ETC\OP_FaceIcon\` | 50, 46 | 0 | | |
| `ETC\` cockpit packs | 3: the three `ExVs` ones (`CockpitExVs`, `Cockpit_imgExVs`, `Cockpit_dynamicimgExVs`) | 3: each game's own (`Cockpit`, `Cockpit_img`, `Cockpit_dynamicimg`) | | |
| `BG\` (stages) | 9: the six cross-battle stages, `cloudFloor`, `SharedData`, `shabon` | 0 | 15 | 21 |
| `Bottom\op_char\` (One Piece's cards) | | | 125 | **0** |
| `Bottom\char\` (Dragon Ball's cards) | | | **0** | 180 (21 of them `ch_P_<code>_EX`, all from the update) |

- One Piece's base has its 23 fighter codes, its update adds the 25 of Dragon Ball; Dragon Ball's base has
  its 25, its update adds One Piece's 23. After that the two `Char\` folders are one set.
- **The bottom-screen cards are the one thing each game has only for itself.** So the hang this file
  describes for a Dragon Ball fighter on One Piece's local team has its mirror: Dragon Ball has no card
  for a One Piece fighter. The developers' cross battle never asks for one, because each console shows
  its own team's cards.

### What Dragon Ball's side of a cross fight needs

- **On disk**: nothing beyond its own base and update (F): the One Piece fighters, assists, effects,
  voices, face icons, the `ExVs` cockpit and music, and the six shared stages are in its update.
- **In the setup** (C):
  - game mode 4 or 5 and the session's type byte `session + 0x28A` 5 or `0xF`: then `battle_scene_alloc`
    (`0x001C3C54`) sets the cross-battle flag, here **`setup + 0x27FC`** (`0x00672914`), the same lines as
    One Piece's. The decompiled text names it 90 times in Dragon Ball (63 in One Piece). `session_is_cross` is `0x002DBA24`
    (the same code as One Piece's `0x00300BC8`);
  - the teams as in `DBZ.md` section 3: ids at team `+0x10`, colour at `+0x1C`, the EX flag at `+0x28`
    (set, with colour 7, for each Dragon Ball fighter), assists at `+0x2C`, counts at `+0x4C` / `+0x4E`;
    a team is `0x68` bytes and has **no member records** (One Piece's five records of `0x1C` bytes a team
    are its items; Dragon Ball has nothing in their place).
- Its VERSUS screen, stage names (`Stage_NameExVs%02d`) and music (`Sound/BGM_ExVs/`) for a cross battle
  are its own code and layouts; not read.

### The two programs: the same fight code, or only alike?

**Only alike** (C, counted by `tools\sig\match.py`; `DBZ.md` section 5):

- Of the 1,415 functions reached by direct calls from a simulation frame's roots, 80 % are the same code
  word for word, 4 % differ only in constants (structure offsets), 6 % are changed and 9 % have no
  counterpart. The changed ones are the big ones: `objmgr_update`, `rules_update` and its phases, long
  character and object functions.
- The data is the same: the fighter files are the same bytes, the character object and the object pool
  are the same size. The object manager's tail, the setup and the replay object are laid out differently.
- (I) The developers meant the two programs to play the same fight from the same inputs, since their
  cross battle sends inputs only (the network layer is the same code in both, `net_sync_check` too). How
  exact that is, is not known: **no cross fight of the two programs has been run here**, and whether
  `net_sync_check` would notice a difference was not read.

What follows for "a Dragon Ball team against a One Piece team online":

1. **Both players in one program** (both run One Piece, or both run Dragon Ball). Each program has all 48
   fighters with the same files, so either can hold the whole fight. This is the fight the rollback
   already runs: one binary, one layout, the state hash as it is. What it needs is in this file: the
   cross-battle flag (or the session type that sets it), the EX flag and colour 7 for the Dragon Ball
   fighters, and **the cards for the local team's fighters of the other game**, which the program does
   not have (above): the other game's card files served under `rom:`, or the card load made to do
   without. The first is (run) for Goku on the CPU's side only.
2. **Each player in their own program**, as the developers did. Then rollback has two things to prove
   that one program gives for free: that the two programs compute the same fight frame for frame (the
   changed 6 % and missing 9 % say this must be measured, not assumed), and a state hash that can be
   compared across them. Today's hash cannot: it covers the object manager, whose tail differs, and the
   characters and objects, which hold addresses of the program's own code and data. A hash across
   programs would have to be made of values only (positions, life, state numbers, the random states).

Which one Phase 3 takes is the plan's choice; the evidence says 1 is built from what works today and 2
needs a cross run of the two programs before anything else.

## A Dragon Ball fighter on the local team: the cards (round 13)

(C) unless marked; not run.

- The hang is in the **VERSUS screen's load**: its step 5 calls `bottom_cards_load` (`0x0024B818`) until it
  returns 1. The loader asks for one card per entry of the local team (team = role - 1 in modes 4 / 5):
  `Bottom/char/ch_P_<CODE>_EX.hip` (EX flag set), `ch_P_<CODE>.hip` (no flag), `ch_A_<CODE>.hip` (a Dragon
  Ball assist), `Bottom/op_char/char_B_` / `char_A_<name>.hip` (One Piece). Before each request it asks the
  file's size through `0x0024D6EC`, which loops on the main thread, half a second a try, while the file is
  missing.
- Dragon Ball's packages hold 21 of the 25 `_EX` cards (update), all 25 plain ones (base), and every assist
  card; One Piece holds none of the three (F). No `_EX` card exists for BUJ, GKG, BIL, SGS (F).
- **The fight's own load (`0x001FB960`) builds a card name only for ids from 500 up**, because of a
  read-only byte, **`0x004C0974` = 1 "this program is One Piece"** (Dragon Ball: `0x004AFAE4` = 0); read in 55
  One Piece functions and 37 Dragon Ball ones. The two games are one source built twice with it.
- Least change: an override of `bottom_cards_load` that, at its step 2, steps over the entries with an id
  below 500 and returns 1 when none is left. The empty card slots (`0x11A + i`) are taken by the fight's
  init (`0x002DAA38` stores a null picture). The code is in the shared note `engine-cross-cards.md`.

## Open

- Which of the three variants (flag and 7, cross-battle flag) Phase 4 wants: a choice of rules, not of
  engine. The cross-battle flag is how the two games were made to meet.
- A Dragon Ball fighter controlled by the local player: needs the cards (above). Not run.
- Assists of the other game (ids `0x19`..`0x9A`): same pattern in the VERSUS screen
  (`cha_VS_<code>`, card `Bottom/char/ch_A_<code>.hip`); not tried.

## What the cross flag changes (round 17)

The owner's question: how much does a cross battle change the game? The sort below covers every function
of `op-jp update` that reads `setup+0x2A0C` (`0x00684DC4`). There are 42 of them, with 61 reads. (C) for
each branch, (I) for what a field means, (R) where only a run can tell. Nothing was run. The crew-battle
rules (`DBZ-RULES.md`) are not here: they test `+0x2A10` and are off in every cross battle (run, rollback).

**In short:** most reads are presentation: HUD, sounds, music, stage, camera. The fight itself changes in
four places, and in all four the cross battle *switches something off*:
1. both games' damage adjustments;
2. the clash pass between attacks;
3. an automatic action on a low team gauge;
4. the pull-down of a character that rises above the upper height.

The fighters' scripts can also read the flag (script variable `0x92`).

### Touches the simulation (C for the branch)

| Function | Plain fight (`+0x2A0C` = 0) | Cross battle |
|---|---|---|
| `0x002DF0F4` (script variable read) | case `0x92` returns the flag | the same: **any fighter's script can branch on it**. Which scripts do is in the script files, not the program (R / F) |
| `0x001C5860` (the damage of a hit: life, `+0x8F4`, `+0x8F6` …) | a One Piece fighter (id 500..999): damage × 90 % / 75 % or × 110 % / 125 % by the difference (1 / 2) between the two teams' fighter counts (`om + 0x57DF0`). A Dragon Ball fighter: damage + a bonus by the difference of the two characters' cost (`char + 0x1A79`, the GP), from a table 0, 5, 10, 15, 25, 35, 50, 75, 80, 85, 95 %, signed by which side costs more | **neither**: no count or cost adjustment for anybody |
| `0x002455D0` (an object-manager pass) | when `om + 0x57DE4` is 0: pairs of live objects whose attack boxes (`+0x5C8`) meet are both flagged `+0xFC \|= 0x200`, with effect `0x62` (I: an attack clash) | the pass is skipped |
| `0x001CA5AC` (a character state, step 3) | with the team's flag `om + 0x57EC6` and its gauge `om + 0x57EBC` below 7,500, among other conditions: action 10 (`0x002E4E50`) (I: an automatic move) | not taken |
| **The upper height:** `0x001C2B98`, `0x001C8440`, `0x001CCF00`, `0x001CF898`, `0x001D2FB4`, `0x001D39E4`, `0x002E0C88`, `0x002E1334`, `0x002E2110`, `0x002E39B8`, `0x00451E4C` [`obj_pre_update`] | a character with flag `char + 0x1DC` bit 29 is brought down. That flag is set when it rises above its height `char + 0x17C` less 200,000 (`0x001C7930`, `0x002E10AC`). Bringing it down means: fall speed `0x2D50`, height − `0x87F`, a knock-down command `0x00525980`, landing at 0 | the same character keeps its height, lands at `char + 0x17C` instead of 0 (`0x002E0C88`), and takes the normal knock-down (I: the stages of a cross battle have an upper floor, `cloudFloor.bch`, and a character may stand on it) |
| `0x001C7480` | a Dragon Ball fighter (id < 500) in some states: `char + 0x298` moves up and down over 60 frames (I: a hover) | not done |

Two sides that disagreed on the flag would go apart through these branches, so both sides of a match must
agree on `+0x2A0C` (as said above). Our cross battles have it at 1 on both sides
(run, rollback).

Rollback's runs of cross fights (`docs\ROLLBACK.md`) had teams of equal size, so the count adjustment never
showed. Whether the cost table would have changed a hit with the flag off is (R): poke `+0x2A0C` to 0 in a
fight between a Dragon Ball team and a One Piece team, and compare the damage of the Dragon Ball side's hits.

### Which scripts read the flag (script variable `0x92`, round 18, F)

Every fighter and assist script (`*_scr.pac`, base and update, both games) was searched: ZCMP, then FPAC,
then the command words. An operand pair `(2, n)` is a read of variable *n* (`0x002DF0F4` takes
`(kind, value)`; kind 0 is a number). As a control, the same search finds variable 0 read about 12,700
times, 7,458 of them by command 4.

- **Variable `0x92` is read 55 times, all but two by command 4, its first operand** (I: command 4 is the
  script's conditional).
- **The readers are the 25 Dragon Ball fighters' scripts:** two reads each, three in GKS, five in BUZ.
  The file `brl` (the stand-in name for id `0x17`) is counted with them. One Dragon Ball assist (AKK) has
  one read.
- **No One Piece fighter or assist script reads it.** The script files are the same in both games' data, so
  a Dragon Ball fighter takes its cross branches in either program.
- What those branches do: next section (round 19). The search script is `engine-script-var.py` in the shared notes
  (`python -I engine-script-var.py 92`).

### What those branches do (round 19, F / C / I)

The script commands were read in the interpreter `0x00278470` (jump table at `0x00278508`, by command id).
Command 4 is `if`, 5 its end, `0x37` `if not`, `0x39` `else`, `0x3A` its end (block skipping in
`bbs_step` `0x00283B9C`). Command 6 *n* is label *n*, and **command 7 *n* is "go to label *n*"**
(`0x00455DD0`: `bbs_find_label`, then the step stops). Command 2 shows a sprite for *n* frames, and command
0 starts a function named by its hash. The function names were found by hashing the strings of both
programs (FPAC's hash, `h*0x89 + byte`). Search script: `engine-script-var.py`, the dump `fdump.py` (shared
notes).

| Fighters | Function | What the cross flag does |
|---|---|---|
| **all 25** | `CmnActAirFWalk`, `CmnActAirBWalk` (moving forward / back in the air) | `if cross: go to label 1`. Label 0 is the fighter's own air-walk animation (sprites of set `56`, e.g. `gkn56_1825`, looped). **Label 1 is the fighter's hover loop instead** (set `02`, e.g. `gkn02_0045..0070`, 7 frames each, looped). So in a cross battle a Dragon Ball fighter moving in the air shows its hover pose, not its flying pose. These functions only choose sprites: speed and distance are set elsewhere (I) |
| BIL, BRL, BUJ, BUZ, CEL, FRZ | `CmnActAirBWalk` | as above, and before the jump: command `0x11D` with a negative number (−5000 for BIL, BUZ, CEL; −7000 FRZ; −10000 BUJ; −11000 BRL), reset to 0 on event 1 (`0xF` 1 … `0x10`). (I) a draw offset that fits the hover sprites to the backward move |
| BUZ (three more) | three energy-ball objects (`vri_EnergyBall`, functions `0x7A08F686`..`88`) | command `0x693` (four calls: two numbers, x and y, `−60000` for y) gets x = −75000 after a test of variable `0x22` in a cross battle, and +75000 otherwise. the ball's effect on the opponent, mirrored or left out (below) |
| GKS (one more) | one move with the `sparking` / `keep` sprites (function `0xCE9D2489`) | `if not cross: command 0x12C7; else: command 0x12C8 60`: the opponent is not sent into `UltimateCounter` (below) |
| assist AKK | – | **not a read**: the hit is in data (command id 23993, no such command) that the search took for a command (I) |

**The two single-move commands (round 20, C; read in One Piece's interpreter `0x00278470`, the program
that runs them in our cross battles).** In a character's script object, `+0x180` is the fighter the
script belongs to. `+0x188` is (I, from how `0x001C9658` uses it) **the other fighter it is acting on**.

- **GKS: `0x12C7` against `0x12C8 60`.**
  - **`0x12C7`** (`0x0044B890`) is the normal path. It sets flag `0x8000` in the other fighter's `+0x1E8` and
    sends that fighter into the state **`UltimateCounter`**, or `UltimateCounterAir` when it is in the air
    (`0x002E63B8`). That state is defined only in the 25 Dragon Ball fighters' scripts: **none of One
    Piece's 23 fighters has it** (F, searched by name hash in every `char_*_scr.pac` of both games).
  - **`0x12C8 n`** (`0x0044FA68`) is the cross path. It only writes *n* = 60 into the fighter's own
    `char + 0x1A7C`, a countdown. The reaction state `0x001C9658` counts it down by 1 each frame. At 0 it
    sends event `0x17` to that fighter, unless the other's flag `0x20` is set.
  - So in a cross battle this move does **not** force the opponent into the Dragon Ball reaction state,
    which a One Piece opponent does not have. It waits 60 frames (one second) and ends through an event
    instead. (I) It is the game's own guard for a One Piece opponent, and the move plays out without the
    opponent's cut-in reaction.
- **BUZ: `0x693`'s x value.**
  - `0x693` (`0x004541D4`) **attaches a particle effect** from the fighter's own effect file (looked up by
    `0x002C64AC` in the graphics object `*0x00520E94`) **to the other fighter** (`+0x188`). It is placed at
    an offset (x, y) from the script. The y is moved by that fighter's size class (`+0x1A95`: 0 → −64000,
    1 → −32000), and the handle is kept in the object's slot `+0x50 + n`.
  - In BUZ's three energy-ball objects the cross path tests a value from variable `0x22` first. It then
    places the effect at **x = −75000** (the other side), or not at all. The plain path always places it at
    **x = +75000**.
  - (I) The ball's visual effect on the opponent is mirrored or skipped in a cross battle. It is drawing
    only: damage and hits come from other commands.

**For the owner:** in the scripts, a cross battle changes how Dragon Ball fighters look while moving in the air
(the hover pose instead of the flying pose, all 25). It also changes two small details of single moves: BUZ's
energy balls and one move of GKS. Nothing in the scripts changes damage or a move being allowed.
One reaction changes: GKS's move no longer sends the opponent into Dragon Ball's own `UltimateCounter` state,
which One Piece's fighters do not have (round 20). What the program itself does with the flag is in the rest of this section.

### Presentation only (C for the branch; that nothing of the fight reads it is (I))

| Function | With the flag |
|---|---|
| `0x001DBAD4` [`battle_scene_alloc`] | **sets** it, from the session type (5 or `0xF`) |
| `0x001F9838` [`battle_load_fighter_files`] | stages from `0x00522BC4` (six, three of them Dragon Ball's), `cloudFloor.bch` |
| `0x001FB960` [`battle_load_voice_files`], `0x001DBE80` [`battle_scene_init`] | `se_exvs.pac` (update) and two other sound packs (`0x00522C24`, `0x00522C20`); its resource `0x122` |
| `0x001DD9D0`, `0x001DD194` [`battle_scene_exit`] | music `Sound/BGM_ExVs/bgm_exvs.awb` instead of `Sound/BGM/bgm.awb` |
| `0x001F2370` [`hud_make_b`] | HUD base `CockpitBaseCrossBattle` instead of `CockpitBaseOP` |
| `0x00179CE4`, `0x0017B608`, `0x0017F2D4`, `0x0017F450`, `0x0017FAB0`, `0x00180498`, `0x00181704`, `0x00182158` | HUD pieces: the timer's digits, `icon_%dp.hip`, gauges. They are called through virtual tables only, and most read the game byte `0x004C0974` beside the flag (I: the cockpit's look per game) |
| `0x002E1B90` | `CockpitInfo1pMessage` / `2p` (HUD) |
| `0x002D5690` | the READY / FIGHT announcer of the intro (`OP_READY_FIGHT`) |
| `0x00246990` [`camera_update`] | a wider framing when a count is above 1 (camera only, (I)) |
| `0x0040407C`, `0x004042E4`, `0x00404558` | the stage's own objects: stage index 0 instead of 4 gets them, plus one more object of `0x174` bytes (I: the cloud floor's drawing) |
| `0x0043C38C`, `0x00440C10`, `0x00445D94`, `0x002E5A0C`, `0x001C85E0` | which sound plays: battle sounds `bat_06` .. `bat_40` from another bank in a cross battle |

**For the owner, in one line:** a cross battle looks and sounds different (HUD, music, stages). In play, it
switches off each game's damage adjustment (team size for One Piece fighters, cost for Dragon Ball ones),
the clash pass and one automatic move, and lets characters stay high on an upper floor. It does not change
life, gauges or the moves themselves, except in the Dragon Ball fighters' scripts, which read the flag (two or three places each, above).

## Assists across the games (round 17)

What an assist of the other game needs, in each program. (C) for the loaders. (F) for the files, checked by
a script against the owner's dumps: each name the tables give, looked up in the program's own base and
update RomFS. Nothing was run.

**Ids:**
- Dragon Ball assists are `0x19`..`0x9A` (130 slots). Eight have no entry in either program's tables, so
  nothing to load: `0x31`, `0x32`, `0x68`, `0x6E`, `0x7A`, `0x7B`, `0x7E`, `0x86`. These are exactly the
  ids that rollback's `opfg_ids` already leaves out.
- One Piece assists are `0x20B`..`0x270` (102), all with entries.
- **So the safe ids are those of `opfg_ids` as it stands:** 122 Dragon Ball and 102 One Piece assists.

### One Piece program, a Dragon Ball assist

| Asked by | Files | In the One Piece data (F) |
|---|---|---|
| `battle_load_fighter_files` `0x001F9838` | `support/` + fixed names from four tables indexed by id: img `0x005222F8`, scr `0x00522500`, pal `0x00522708`, col `0x00522910` (all from the update); the names are `sup_<code>_{img,scr,pal,col}.pac` | all 122 |
| `battle_load_voice_files` `0x001FB960` | `Sound/Voice/vbtl_<code>_0.pac` when `0x00522D8C[id]` is set (name `0x00522DF0[id − 0x19]`), and `Effect/eft_<code>.ptcl` when `0x00523244[id]` is set | all present. 18 assists have neither and 65 have the voice only |
| the same, card part | nothing: an id below 500 is skipped behind `0x004C0974` = 1, **assists as fighters** (asm `0x001FC36C` for fighters, `0x001FC40C` for assists) | — |
| `bottom_cards_load` `0x0024B818` (VERSUS, local team) | `Bottom/char/ch_A_<code>.hip`: not in the program | stepped over by rollback's `overrides\op-jp\opfg_cards.c`, which skips every entry below 500, assists included. A `ch_A_` request means a library without that override, or the entry was not skipped (R) |
| VERSUS portraits `0x00435800` | `cha_VS_<code>.bflim` from `0x00523A54[id − 0x19]` (`GFZ` for `0x7D`), out of `layout/CharIconSmall.arc` (loaded in a cross battle) | all 122 in the update's archive |
| `Sound/SE/` | none for a Dragon Ball assist: only nine One Piece assists have an SE pack | — |

### Dragon Ball program, a One Piece assist

| Asked by | Files | In the Dragon Ball data (F) |
|---|---|---|
| loader `0x001EA13C` (counterpart of `0x001F9838`) | `support/sup_<name>_{img,scr,pal,col}.pac`, name `0x00515774[id]`, from the update | all 102 |
| the same, SE | `Sound/SE/se_<name>.pac` for the nine ids `0x210`, `0x219`, `0x21C`, `0x22A`, `0x233`, `0x234`, `0x251`, `0x253`, `0x269` | all present |
| loader `0x001EC168` (counterpart of `0x001FB960`) | voice when `0x00514848[id]` is set, effect when `0x00514DC8[id]` is set (the same tables give the names) | all present |
| the same, card part | nothing for an id from 500 up: the decompiler drops the branch because `0x004AFAE4` = 0 is read-only, the mirror of One Piece | — |
| the VERSUS screen's card load | `Bottom/op_char/char_A_<name>.hip` | stepped over by rollback's `overrides\dbz-jp\opfg_cards.c` (ids from 500 up, assists included) |
| VERSUS portraits `0x0018E3FC` | `char_VS_<name>.bflim` from `0x00515FA0[id − 0x20B]` | all 102, in `layout/face_versus.arc` |

**Answer:** the fight's card load treats assists as it treats fighters, behind the same byte, in both programs.
Every other file an assist of the other game needs is already in the program's own data. Each program
was made to show the other game's characters in a cross battle; only the bottom cards are missing, and
rollback's two overrides step over them. Not read: the select and pause pictures (`char_A_%s.bflim` in
One Piece `0x00284A48` / `0x00301DB0`, `ch_A_%s.bflim` in Dragon Ball `0x002DC0C8` / `0x002F3E5C`). A
session skips the select; whether the pause menu shows the assists is (R).

## The stages of a cross battle (round 30)

Marks as in the rest of this file: (C) read in the code, (F) seen in the files, (R) seen in a run, (I) inferred.

### Why only six loaded

- `battle_load_fighter_files` (`0x001F9838`) takes the stage's file from one of two tables by the stage number
  `g_battle_setup + 0x50C` (`0x006828C4`) (C):
  - no cross battle: `0x00522B7C`, 18 names: `colosseum`, `gyoncold`, `marineford`, `rocketman`, `shabondy`,
    `punkhazard`, `sandy`, `skypia`, `impeldown`, `thrillerbark`, `casino`, `zou`, `checkpoint_isle`, `climax1`,
    `climax2`, then `shabondy_floor`, `skypia_floor`, `impeldown_floor` (read out of a run's memory, (R)). The
    stage select lists the first 15;
  - cross battle (`+0x2A0C` set): `0x00522BC4`, **six** names: `shabondy`, `skypia`, `zou`, `heichi`,
    `cellgame`, `kouya`. The table ends there: the next words are the HUD's file names (`Cockpit.pac`, ...). A
    stage number of 6 or more asks the loader for `BG/Cockpit.pac`, which is no file, and the loader asks again
    for ever. That is the hang patch 0054 refused.
- The same number is read in four more places (all the direct reads of `0x006828C4`, (C)):
  - `0x0040407C`, `0x004042E4`, `0x00404558`, the stage's own objects: number 0 in a cross battle (4 without)
    gets the bubbles of `shabon.bch`;
  - `0x00435268`, the VERSUS screen's two pictures of the stage: six names on its stack for a cross battle
    (`VS_shabondy%s`, `VS_skypia%s`, `VS_zou%s`, `DBZVS_heiti%s`, `DBZVS_cellgame%s`, `DBZVS_kouya%s`), 15 without.
    A higher number reads past them;
  - `0x001DDBAC` hands it to the stage's task (not read further, (I): nothing else of the task goes by it).
- The music goes by a second number, `+0x510` (`0x006828C8`): `Sound/BGM_ExVs/` and the table `0x00522CB4` in a
  cross battle (C). The stage select's exit (`0x0023EB3C`) and `setup_from_session` set both numbers.
- A stage is one file, `BG/<name>.bch`, plus `SharedData.bch`, which both games have with the same size (F). The
  thirteen stages of Dragon Ball that One Piece's files lack are in Dragon Ball's `BG/` in the same format (F):
  `cellgame.bch` has the same size in One Piece's update and in Dragon Ball's base.

### What we do

The game never sees a stage number above 5. Our number of a cross battle's stage is a byte of ours
(`0x0070AFE8`, in the unused end of the page the BSS ends in: the stage + 1, 0 for none), and the game's own
number is one of its six that stands in (`overrides\op-jp\opfg_stages.h`):

| Our number | The stage | The game's own number (music, VERSUS picture) |
|---|---|---|
| 0 to 5 | the game's six | the same |
| 6 to 17 | One Piece's other twelve, in the order of its own list | 1 or 2 (One Piece's, no objects of their own) |
| 18 to 30 | Dragon Ball's other thirteen, in the order of that game's list (`0x00514BEC` in its 1.6.0) | 3, 4 or 5 |

- `loader_set_path` (`0x002D2C74`) is overridden: for the stage's slot (slot 0, memory tag `0x116`) of a cross
  battle with a stage of ours, the name is the chosen stage's and the file comes from `rom:` (One Piece's own
  table for 6 to 17; the thirteen names of Dragon Ball's files for 18 to 30). Seen in a run: (R), every stage of
  the list in cross battle training (docs\RUNTIME.md round 30).
- The VERSUS screen's function is overridden: for 6 to 17 the object's cross byte (`+0x272`, read by this
  function alone, (C)) is cleared and the number is the stage's place in One Piece's list, so the picture is the
  stage's own; for 18 to 30 the stand-in's picture is shown (One Piece has none of those stages').
- The stage select's exit writes the stand-in's number into the screen (`+0x251`) when the screen is a cross
  battle's (`+0x263`) and our byte names a stage; a match's stage comes from the host by the core, and
  `start_net_fight` writes the stand-in's number into the session's header and our byte.
- Dragon Ball's thirteen files are not shipped. `tools\formats\cross_cards.py` copies them out of the player's
  own Dragon Ball into One Piece's mods folder (`romfs\data_n3ds\BG\`), with their names for our list in
  `cross-stages.txt` beside `romfs`. Zakuro names the thirteen files in One Piece's file tables for everybody
  (as the cards), so the two memories are the same with and without them; they are hashed apart (`stages` in
  what a side says of itself), and a match is played on one of them only when both sides have the same files:
  else both play the stand-in's stage (`Ids::stage_played`).

### The pictures of the stage select (round 31)

The game's cross stage select has six pictures (a third layout) and shows the one of its own cursor's row, a
second after every move. Our list has 31 rows. So the app draws the picture of the row under our cursor itself,
out of the files, where the game draws its own (Zakuro `stage_art.rs`, patch `0087`), and the game's cursor stays
where it is. Where the pictures are (all (R): decoded and looked at, 2026-12-22):

| Stages | File | Pictures |
|---|---|---|
| One Piece's fifteen | `data_n3ds/OPMenu/stageselect_top_LZ.bin` (base; LZ11 around a SARC) | `timg/<stage>_1.bflim` and `_2.bflim`, the left and the right half, 186 x 190 each, ETC1A4, with the silver frame and the scan lines in them |
| Dragon Ball's three that One Piece has | `data_n3ds/OPMenu/stageselect_texpac_LZ.bin` (update) | `timg/DBZ_heiti_01` / `_02`, `DBZ_cellgame_01` / `_02`, `DBZ_kouya_01` / `_02`, the same shape |
| Dragon Ball's sixteen, in that game | `data_n3ds/layout/StageSelect_u.arc` (a plain SARC; the 1.6.0 update's has sixteen, the base's fifteen) | `timg/stageSS<nn>.bflim`, nn the stage's place in Dragon Ball's list from 1, 352 x 184, ETC1, no frame |

- `<stage>` is the name of the stage's file (`colosseum` ... `climax2`). The stage's name is drawn into One
  Piece's pictures; the English build redraws it (`text\en\pictures.txt`), so the app reads the mods folder's
  copy of the archive first, as the game does.
- The layout `blyt/stageselect_top.bflyt` has the two halves side by side in a pane 4 under the screen's middle:
  the whole picture is x 14 to 386, y 29 to 219 of the top screen. Checked against a picture of the window: ours
  lies on the game's own to the pixel.
- BFLIM: the pixels first, then a `FLIM` header and an `imag` section in the last 0x28 bytes (width, height,
  format 10 = ETC1 or 11 = ETC1A4, and a byte 8 = laid on its side: pixel (x, y) is stored at (y, x)); stored
  height x width, each grown to a power of two.
- Dragon Ball's thirteen are not shipped: `tools\formats\cross_cards.py` copies them, as they are, out of the
  player's own Dragon Ball to `cross-stage-pictures\<stage's file>.bflim` beside `romfs` in One Piece's mods
  folder. That folder is outside what the game reads and outside every hash two players compare. The app draws
  one as large as it is in the middle of the frame, cut to the frame's inside, on the plain plate; a row whose
  picture is not there keeps the plate alone.
- The cursor's sound: the game's cursor does not move any more, so the app asks for the game's own cursor sound
  (`sys_001`, the stage select's own) on every move of ours, by the byte `0x00526A03` the library's main loop
  leaf takes (`opfg_online.c`, round 15).

### Not done

- The VERSUS screen and the music of a stage of ours are the stand-in's for Dragon Ball's thirteen, and the
  music is the stand-in's for One Piece's twelve too (a cross battle has six pieces of music).
- (The stage select's pictures of the stages past the six: done in round 31, above.)
- The three `_floor` files of One Piece's table are not offered: the stage select does not list them either.

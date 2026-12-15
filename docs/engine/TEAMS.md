# Teams: what the character select allows, and why large fights never load

Binary: **`op-jp update`** (One Piece 1.1.0). (C) read in Ghidra, (I) inferred, (R) needs a run, **(run)**
= seen in a headless run on 2026-12-02. Names in brackets are in `tools\sig\addresses.tsv`.

## Short answer

- **A team is three columns, and a column is one fighter or two assists.** So the game's own teams are
  3 fighters, 2 fighters + up to 2 assists, or 1 fighter + up to 4 assists. **3 fighters + 2 assists
  cannot be picked in the game**: there is no column left for an assist. (C)
- On top of that comes Grand Power: the assists' costs together may not pass the fighters' values
  together. (C)
- **The "Now Loading" that never ends is not a fault of the session.** 3 + 2 against 3 + 2 does the same
  in plain versus CPU, with no session at all. (run) The fight's start reads through a null pointer and
  then walks off the end of the linear heap. The game never has to load such a fight, so nothing in it is
  sized for one.
- **What to do:** refuse such teams before the match starts. Check both players' picks with the two
  rules below (columns, Grand Power) when the picks are exchanged; do not try to make the loader take
  them.

## 1. The columns (C)

The character select keeps a team as **nine plates**: nine s16 ids at `plates + 0x0C + i*2`, 0 = empty
(`plates` = `*(charsel + 0x240)`).

| Column | Fighter plate | Assist plates |
|---|---|---|
| 0 | 0 | 7, 8 |
| 1 | 1 | 3, 4 |
| 2 | 2 | 5, 6 |

- `0x00302498` [`charsel_free_plate`]`(plates, kind)`: for a fighter (kind 1) the first column whose
  three plates are all empty; for an assist (kind `0x10`) the first empty plate of 7, 8, 3, 4, 5, 6
  whose column's fighter plate is empty. −1 = no room.
- `0x003028F0` [`charsel_plate_of`]`(plates, id)`: the plate that holds an id, or −1.
- `0x0017197C` [`charsel_pick`]: A on a list entry. An id that is on a plate is taken off, any other is
  put on the free plate. Ids below 523 (`0x20B`) are fighters, the others assists.
- `0x001B92D4` [`charsel_pick_update`]: after each change it collects the plates in the order 0..8 into
  **the pick: five s16 at `charsel + 0x250`, `0xFFFF` = empty**. Fighters therefore always come first, in
  column order. Five is all it takes; the columns allow no more.
- `0x001BA42C` [`charsel_commit_team`]`(charsel, team)` writes the pick into the fight setup (section 4).

With one fighter in column 0 the assists go to plates 3, 4, 5, 6; with two fighters to 5, 6. The pictures
of runs `em-u2` and `em-h2` show the same: three columns on the top screen, an assist column holds two
small plates.

## 2. Grand Power (C)

`0x00302A64` [`charsel_cost`]`(table, id)` gives the value of an id: a fighter's Grand Power or an
assist's cost. The select keeps two sums at `*0x00527D84 + 0x252` (the fighters on the plates) and
`+ 0x254` (the assists on the plates). In `charsel_pick`:

| Action | Refused when | Return |
|---|---|---|
| Add an assist | `fighters < assists + cost` | 2 |
| Take off a fighter | it is the only fighter and an assist is on a plate | 4 |
| Take off a fighter | `fighters − its value < assists` | 5 |

Returns 4 and 5 do not end there: the select opens a box (step 7, section 5) that asks whether to clear
everything (4, `CHARSELECT_RESULT_ALLCLEAR`) or the assists (5, `…_SUPPORT_CLEAR`), and on Yes takes them off.
Return 2 opens the `…_GPOVER` box, return 3 (Start with nothing placed) the `…_NOPLAYER` box.

So the one rule is **sum of the assists' costs ≤ sum of the fighters' values**, kept true after every
press. With no fighter the fighters' sum is 0, so a team starts with a fighter. Nothing limits the
fighters' sum itself.

Two exceptions in `charsel_cost`:

- Game mode 4 or 5 with a session whose type byte (`session + 0x22`) is 5 or `0xF`: every fighter counts
  as 99. (I) the game's cross-battle rooms let any assists through.
- Game mode `0x1A` (crew battle): the value comes from the crew record (`0x00302984`).

Neither sum is written into the fight setup. The fight does not know Grand Power (section 4).

## 3. Large fights stay on "Now Loading"

Run `em-L1` / `em-L2`: versus CPU from the netplay save, at the stage select the setup is poked to
team 0 = fighters 500, 501, 502 + assists 523, 524 and team 1 = 503, 504, 505 + 525, 526 (ids and the two
counts per team, nothing else), then the stage is chosen.

- The VERSUS screen comes up with five portraits a team. The bottom screen's cards show three columns
  only. Then "Now Loading" for ever (7,000 frames watched). **Game mode 3, no session.** (run)
- The files are all loaded by then. The fault is in the fight's start, `0x001DBE80`
  [`battle_scene_init`], in the frame where it registers the packs (frame 4481 of the run): one read of
  address `0x00000004`, and from then on a walk upward from `0x32000004`, one new page after the other,
  with about 500 reads of page 0 for each page. `0x32000000` is the end of the linear heap (the last file
  ends at `0x31CEAAF0`). (run) So a loop compares entries of something in the linear heap with a field
  of a null object and never finds its end. (I)
- The main heap is not full at that point: the heap object at `0x08000000` runs to `0x09935000`. (run)
- **Which lookup it is was not found** (R): the runtime's warning names the address, not the code that
  read it, and the main thread's stack did not settle it. It does not matter for the decision.

What the fight's start does with the members, as far as read (C):

- `0x0033636C` [`file_table_get`] returns the table of loaded files `0x00680EA0`: `0x1C2` entries of
  `0xC` bytes (the allocation, the file's address, its size). `0x003002BC` [`file_table_ptr`]`(table, n)`
  = the address of file `n`, 0 when it is not loaded.
- Ten members are the most there is room for: files `0xB4`.. `0xBD`, `0xBE`.., `0xC8`.., `0xD2`.. are
  ten per kind, one per member; the characters block has ten places (`MAP.md`).
- `0x001FB960` [`battle_load_voice_files`] gives each different character with a voice file a slot
  (files `0xDC + slot`) and writes the slot per member to objmgr `+0xC8 + i*4` (team 0) and
  `+0xDC + i*4` (team 1), −1 = none. `0x001F9838` [`battle_load_fighter_files`] does the same for
  files `0xF6 + slot` at `+0x9C` / `+0xB0`.
- `0x002FF740` [`pack_pool_register`]`(id, files, count, keep)` makes a pool for a pack: id 4 the common
  pack (file `0xB3`), `5 + i` and `10 + i` the members' voice packs, `0xF + i` and `0x14 + i` their
  second packs. The registry is `0x005533A8` (array, 32 places, count); 10 were in use when the run
  stopped.

What loads and what does not, from the rollback session's runs and this one:

| Teams | Fighters / assists | Loads |
|---|---|---|
| 3 against 3 | 6 / 0 | yes (legal) |
| 1 + 4 against 1 + 4 | 2 / 8 | yes (legal) |
| 3 + 2 against 1 + 3 | 4 / 5 | yes (not legal) |
| 3 + 2 against 1 + 4 | 4 / 6 | no |
| 3 + 2 against 3 + 2 | 6 / 4 | no |

Count a fighter as two assists (a column holds one or the other): every legal pair is at most 12, the
pair that loads although it is not legal is 13, the two that fail are 14. (I) the room is what 12 need
plus a little by luck; 3 + 2 against 1 + 3 is on the lucky side and is still not a team to allow.

## 4. What the selects write, against `overrides\op-jp\opfg_net.c`

What the game's own selects put into the fight setup `0x006823B8` (`T = team * 0x174`):

| Setup field | Written by | Value |
|---|---|---|
| `+0x23C + T + i*4` fighter ids | `charsel_commit_team` | the pick's ids below 523, in pick order |
| `+0x274 + T` fighter count (s16) | same | |
| `+0x254 + T + i*4` assist ids | same | the pick's other ids, in pick order |
| `+0x276 + T` assist count (s16) | same | |
| `+0x224 + T`, `+0x228 + T` | same | 0 |
| `+0x22C + T` | same | mode 3: team 0 = 1, team 1 = 0; other modes 1 |
| `+0x58C + team*2` crew index | same | `0xFFFF` |
| `+0x27C + T + i*0x1C` five member records | `0x002E9940`, called by the same | cleared (filled in crew battle only) |
| `+0x50C`, `+0x510` stage | the stage select's exit, `0x0023EB3C` [`net_sync_task`] | both = byte `+0x251` of the stage screen object `*0x00526A58` |

(C) for the code. (run) two teams picked by hand (Luffy against Zoro, and Zoro + Sanji + two assists
against Luffy + one assist) leave setups that differ **only in the ids and the two counts per team**; with
those poked from one into the other the two setups are the same byte for byte (runs `em-vD`, `em-vE`).

Against the override (the pick it reads at the stage select's start, `0x0023EA08`, and the header it fills):

| The override carries | Is it something the select chose? |
|---|---|
| fighter ids, assist ids, both counts, in order | yes: this is all of the pick |
| the stage, into header `+2` and `+4` | yes |
| `team + 0x1C + i*4` (setup `+0x248`), named `colours` | **no**: the select does not write it in versus; it was the same in both runs. Carrying it does no harm |
| `team + 0x38 + i*4` (setup `+0x264`), `assist_values` | no, as above |
| `team + 0x4C + i` guest flags, `team + 0x50 + i` | no: 0 from the select; a guest is made by writing the setup (`CROSS.md`) |

**Nothing the selects write is missing from the override.** In particular:

- **Order**: the pick is already in the game's order (fighters by column, then assists by plate), and the
  setup keeps it. Nothing else records an order.
- **Colours**: the character select of versus has no colour step and writes no colour. (run) What
  setup `+0x248` means for a normal fighter was not read (R); it is 7 for a guest (`CROSS.md`).
- **Grand Power**: not in the setup, not in the header, not in the fight. It is a rule of the select
  only. Each player's own select keeps it for their own team, so a team picked in the game is legal; a
  team that comes from anywhere else (a launcher, a test) is not checked by anyone.
- The stage cursor cannot be set ahead of time: a write to the stage object's byte before the exit is
  overwritten; write `+0x50C` / `+0x510` at or after the exit (the override's way through the header is
  right). (run)

Where to read the local pick without waiting for the commit: `charsel + 0x250`, five s16.

A check worth adding where the picks meet: fighters 1..3, and `assists <= (3 − fighters) * 2`. That is
the columns rule, and it is what keeps the loader inside what it was built for.

## 5. The select's steps: one select instead of two, a team taken before the commit (round 11)

For the online pick, which uses VS Battle's select (game mode 3). (C) for the code; (run) runs `em-k1`,
`em-k2`, `em-k3` of 2026-12-04.

**The steps.** `charsel + 0x248` is the step of `0x001BB6E8` [`charsel_update`]:

| Step | What | Next |
|---|---|---|
| 0 | opens a select for team `charsel + 0x25A`: empties the plates and the pick, header text by team and mode, clears `+0x29C`, opening animation | 3 |
| 3 | waits (`0x002F4790` [`screen_wait_tick`]: s16 `+0x236` counts down) | 1 |
| 1 | the picking: [`charsel_pick_update`], the lists, the tabs | Start with a fighter placed: 5; B: 7 or 4; Info: 8 |
| 5 | the confirm box | No: 1. Yes: `charsel_commit_team(charsel, byte +0x25A)`, closing animation, step 6 |
| 6 | 120 frames (`+0x284` up to `0x78`) and the animation | 4 |
| 4 | the decision below | 0 or 2 |
| 2 | frees the plates; the update returns 1 and the scene goes to its exit | |
| 7, 8 | a message box; the Info page | 1 or 4 |

**Step 4 is where VS Battle opens the select a second time.** In game mode 3 or `0x0B`, not left with B
(bit `0x20` of `+0x29C` clear): team byte 0 → `+0x25A = 1`, step 0 (the CPU's select); team byte 1 →
`+0x24E = 1`, step 2. With B in team 1's select it goes back to team 0's (`+0x25A = 0`, step 0, and
`0x002E72E0` [`charsel_plates_restore`] puts the committed team, kept at `charsel + 0x25C + team*0x12`,
back on the plates). In modes 4 and 5 the team byte is the player's own side (`charsel_init`: role − 1) and
step 4 always ends the select.

The scene's exit `0x002381A4` [`charsel_scene_exit`] reads only `+0x24E` and the game mode: set → the stage
select (factory `0x005040E0`), clear in mode 3 → the VS menu (`0x00503EB8`). It does not look at team 1.

**One select (run `em-k1`).** With `charsel + 0x25A` written to 1 after team 0's commit (50 frames after
the Yes, in step 6) the game went step 6 → 4 → 2 with `+0x24E = 1` and the stage select came up; the stage
was taken and the loading started. Nothing between the commit and step 4 reads the byte, and the commit
itself takes the team as its argument, so the write can sit in an override on `charsel_commit_team` that
ends in the original. Team 1's part of the setup is then not written by any select (ids, counts, `+0x224`
to `+0x22C`, crew index, member records): the session has to, or what the last match left stays.

**A team before the commit.**

- The pick `charsel + 0x250` is rebuilt from the plates in the same call that changes a plate, so it is
  the team in the making at every frame; an A press arrives about 12 frames after the press (run). The
  number of plates filled is `plates + 9` (u8). What is on the plates is always legal (sections 1 and 2)
  or empty; the confirm adds only "at least one fighter".
- (run `em-k2`) Two fighters on the plates, no Start: the commit's writes made by hand (section 4's table:
  ids, counts, `+0x224`, `+0x228` = 0, `+0x22C` = 1, team 1's `+0x224` = 0, crew index `0xFFFF`, member
  records cleared = bytes 0 to 5 zero and 6 to `0x1B` `0xFF`), then `charsel + 0x24E = 1` and step = 2. The
  select was gone 5 frames later, the stage select came, and the fight loaded with that team (two
  fighters, the switch works). (run `em-k3`) the same with the member records left at zero.
- `0x002E9940` [`setup_members_clear`] also zeroes a second block of five `0x1C` records at
  `setup + 0x308 + T`. What it holds was not read.
- Step 2 from any step is what the game itself does when its online clock runs out (game mode 4: the top
  of `charsel_update`), there with `+0x24E` left at 0.

## 6. One select with both rosters: what stands in the way (round 13)

(C) unless marked; not run. `0x005239F8` and `0x00523DF4` are code tables (One Piece fighter codes by
`id - 500`, assist codes by `id - 523`), not the lists.

1. `roster_list` (`0x003013E8`) makes every id as `500 + index` (assists `523 + index`) and writes a
   fighter row only for `index < 23`; the count is a byte of the ratio data (`data + 4`, `+ 5`; (I) the file
   `OP_AllCharRatioList_JP.dat`). No id below 500 can be listed.
2. The cost comes from that data by index (`0x00307440`); a cross session sets every fighter to 99. Dragon
   Ball's costs are in its own `DBZ_AllCharRatioList_JP.dat` (F; layout not read).
3. `charsel_commit_team` splits the pick by `id < 523` = fighter, so a Dragon Ball assist (`0x19`..`0x9A`)
   would be committed as a fighter.
4. The plates' pictures (`0x00285664`) are built for `id - 500 < 23` only; Dragon Ball's select pictures
   (`CS_g_<CODE>_EX`, `cha_GC_<CODE>_EX`) are not in One Piece's files (F). The face icons are (F).
5. Unlocks are by index in One Piece's save.
6. The fight takes a mixed team (rollback round 10, run); only the local cards stand in the way (`CROSS.md`).

## 7. Phase 4: the least set of changes that lists the 25 Dragon Ball fighters in One Piece's select (round 14)

A plan, not built, nothing run. Binary `op-jp update`. (C) read in the code, (I) inferred, (R) needs a run.
It builds on section 6 and on the shared notes `engine-select-both-rosters.md` and `engine-cross-cards.md`.
Scope: **fighters only** (Dragon Ball ids 0..24); Dragon Ball assists are a later step (point 6).

**When**: only in a session whose type is cross battle (modes 4 / 5, session type 5 or `0xF`, which our
library writes since rollback round 11). There the game already prices every fighter at 99 (C, `roster_list`),
so nothing of the Grand Power rule is lost by the plan, and the solo modes stay as they are.

| # | Change | Where | Why | Class |
|---|---|---|---|---|
| 1 | **The list**: in a cross session, `roster_list(data, out, filter, 1)` writes the 23 One Piece fighters and then ids 0..24, each row `{u8 cost 99, u8 0, s16 id}`, and returns 48 | override of `roster_list` `0x003013E8`, a leaf for kind 1 in a cross session, the original otherwise | the game makes ids as `500 + index` only and writes rows for `index < 23` only | C |
| 2 | Room for 48 rows | `out` = `plates + 0x20` (`plates = *(g_charsel + 0x240)`) | the same buffer takes the 102 assist rows (kind `0x10`), so 48 fit | C for the caller (`0x002E7974` passes `*(r4 + 0x240) + 0x20`); size (I) |
| 3 | The pick and the commit take the id as it is | `charsel_pick` `0x0017197C`, `charsel_commit_team` `0x001BA42C` | both split fighter / assist by `id < 0x20B`; a Dragon Ball fighter (0..24) falls on the fighter side and is written to the setup's ids (`0x006825F4 + team * 0x174`), as the game writes One Piece fighters | C (no change) |
| 4 | **EX form**: a Dragon Ball fighter goes on the wire as `200 + n` with the EX flag and colour 7 (rollback round 10). The commit does not write the EX flag (`team + 0x4C + i`) in the part read | our `start_net_fight` (stage select exit, `opfg_net.c`): for an id below 500 set the flag (or send `200 + n`) | otherwise the fighter is the plain form, which the other console would also have to load as plain | C for the commit's ids; that it leaves the flag alone (I) |
| 5 | **The local cards**: the VERSUS screen hangs on `Bottom/char/...` for an id below 500 | the override of `engine-cross-cards.md` on `bottom_cards_load` `0x0024B818` (or the runtime's `opfg_cards.c`, merged in `6cdff01`) | already written for the mixed team | C |
| 6 | Pictures: plate (`0x00285664` builds a name only for `id - 500 < 23`), list portrait and name of a row | none at first: empty plates and rows | the files are not in One Piece's packages (`engine-select-both-rosters.md` section 3) | C for the plate; the row's drawing for an id below 500 is (R) |

**The override of point 1** (the shape; `roster_list` writes the count of rows it wrote into `r0`):

    RECOMP_OVERRIDE(0x003013E8) {                    /* roster_list(data, out, filter, kind) */
        if (ctx->r[3] != 1 || !cross_session(ctx))   /* modes 4 / 5 and session type 5 or 0xF */
            TAIL_CALL(RECOMP_ORIGINAL(0x003013E8));
        uint32_t out = ctx->r[1], n = 0, filter = ctx->r[2];
        if (filter == 0 || filter == 99) {
            for (uint32_t id = 500; id < 523; id++, n++) {  /* the netplay save has all 23 open */
                mem_write8(ctx, out + 4 * n, 99); mem_write16(ctx, out + 4 * n + 2, id); }
            for (uint32_t id = 0; id < 25; id++, n++) {
                mem_write8(ctx, out + 4 * n, 99); mem_write16(ctx, out + 4 * n + 2, id); }
        }
        ctx->r[0] = n;
        RETURN_TO(ctx->r[14]);
    }

(The original keeps a row when `filter == 0` or the cost equals the filter; with every cost 99 that is
what the two tests above do.) The original's unlock test (`0x00300BA0` on the save `0x006681C0`, or the
bit of `0x00682924`) is left out: in a session both consoles play on the netplay save, everything open
(`ROLLBACK.md`, decision 9).

**What stays to be run (R), in order**: the list with 48 rows (does the scroll bar and the page count take
it; `plates + 2` is the scroll); A on a Dragon Ball row (the pick's plate picture is empty, the cost sum is
99 per fighter as the game does in a cross session); START and the commit; the fight with the local team
mixed (point 5); the other console sees the same ids.

**Not covered**: Dragon Ball assists (`0x19..0x9A`): the commit takes every id below `0x20B` as a fighter
(section 6), so an assist would need a second test there, an override of `charsel_commit_team` that sorts by
`id < 25 || 500 <= id < 523`; names and portraits from Dragon Ball's own files (a later step with the
formats session's tools, the files read at run time, never in git).

### Round 18: the smallest set of writes, now that the app draws the list

(C) read, (I), (R); nothing built or run. The app draws the select's list beside the picture (runtime round
18), so the game's own row pictures and plates no longer matter (point 6 above falls away). What is left
is what the select **decides**: which rows exist, what a row costs, which plate a pick goes to, and what
the commit and the VERSUS screen do with the ids.

| # | Write | Where | Why (C) |
|---|---|---|---|
| 1 | **Rows**: in a cross session, `roster_list` kind 1 returns the 23 One Piece fighters, then ids 0..24, cost byte 99 | override `0x003013E8` (above) | the list the select and the app read: rows at `plates + 0x20`, count `plates + 0` (run, runtime round 18), scroll `plates + 2`, tab `plates + 7` = 1 |
| 2 | **Cost**: `charsel_cost` `0x00302A64(table, id)` returns **0 for any id below 500** (its first test is `499 < id`), not 99. In a cross session it returns 99 only for 500..522. So a Dragon Ball fighter would add 0 to the fighters' Grand Power (`*0x00527D84 + 0x252`), and `charsel_pick` refuses every assist whose cost would pass that sum (`0x0017197C`: assist sum + cost > fighter sum → refused, return 2). **Override: in a cross session, ids 0..24 → 99.** | override `0x00302A64` (a leaf) | with 99 per fighter the Grand Power check never refuses a legal team (assist costs are small), the same as for One Piece fighters in a cross session today |
| 3 | **Shape**: nothing. One Piece's columns are already Dragon Ball's shapes. Three columns, each holding one fighter or two assists (`0x00302498`), give at most 3 fighters and `(3 − fighters) × 2` assists | – | `charsel_pick` sends an id below `0x20B` to a fighter column, so ids 0..24 take a column as a fighter |
| 4 | **Commit**: nothing. `charsel_commit_team` `0x001BA42C` writes the pick's ids below 523 as fighters into the setup (`+0x23C + T + i*4`), so 0..24 go there as they are | – | the EX form and colour 7 are written on the wire by `start_net_fight` (rollback, point 4 above) |
| 5 | **VERSUS, local team mixed**: the bottom cards are stepped over by `overrides\op-jp\opfg_cards.c` (merged), ids below 500, assists included. The portraits `cha_VS_<code>` come from `layout/CharIconSmall.arc`, which the VERSUS screen loads in a cross session (`0x001F7428`, four archives); all 25 fighters' and 122 assists' portraits are in it (F, `CROSS.md`) | – | the fight's own files for ids 0..24 (Char, voices, effects, face icons) are in One Piece's update and load in our cross battles today (run, rollback) |

**So the smallest set is two leaf overrides, `roster_list` (rows) and `charsel_cost` (99), both only in a
cross session.** Everything else the game does already. The app shows names and portraits for ids 0..24
from Dragon Ball's own files (formats-text's tools, at run time).

**Dragon Ball assists (`0x19`..`0x9A`)** need two more writes, both because the select treats every id below
`0x20B` as a fighter (**corrected in round 21, below**: with select ids 1000 + n none of the three functions
needs a change, and `charsel_free_plate` goes by the tab, not by the id):
- `roster_list` kind `0x10` lists them after the 102 One Piece assists. That makes 224 rows; the buffer
  at `plates + 0x20` is (I) 102 × 4 bytes plus what follows, so check its size first (R).
- `charsel_pick` and `charsel_free_plate` must take them as assists: an override of `0x0017197C`, or of
  the plate choice `0x00302498` with the kind by `id < 25 || 500 <= id < 0x20B`.
- `charsel_commit_team` sorts by `< 0x20B` too, so it needs the same test (section 7 above).
- Their cost under `charsel_cost` is 0, which the Grand Power check allows.

**To run (R), in order:**
1. the list with 48 rows and the app's list beside it;
2. A on a Dragon Ball row: it goes to a fighter column, the GP sum rises by 99, and an assist after it is
   accepted;
3. START and the commit: setup ids 0..24;
4. the VERSUS screen with the local team mixed, and the fight;
5. the other console sees the same ids.

### Round 20, 1: the crash on a Dragon Ball row (C)

**Who calls it.** The list's row drawer is `0x002EF0A0`, the select's list update (21 arguments; it also
calls `roster_list`). For each of the five visible rows `character_%02d` it sets the row's picture, pane
`window_bg`:

1. It builds `char_crew_%s.bflim` with the code from **`*(0x00523228 + id*4)`** for a fighter (`plates + 7`
   = 1), or `*(0x005235C8 + id*4)` for an assist. These are One Piece's fighter and assist name tables
   indexed by the id itself, so they are valid only for 500..522 and 523..624.
   - For ids 0..24 the words at `0x00523228..0x00523288` are **other tables' pointers**: story script
     names (`storyscr_…`) for 0..5, and effect files (`eft_common.ptcl`, `eft_gkn.ptcl`, …) for 6..24.
   - So the name is junk, e.g. `char_crew_eft_gkn.ptcl.bflim`, and no archive has it.
2. It calls the picture method `0x0018A20C` through `*DAT_00527D84 + 0x18` with the archive `param_20`. The
   lookup fails and the method returns 0.
3. **The fallback**: the same pane gets `crewframe_bg01.bflim` from the archive at index `local_48`. That
   index comes from `0x0030D840(…, kind, &index)`: 1, 3 or 5, a *layout* index, used here as an index into
   the *texture archive* list `*(0x00520E3C + 0x1C)`. In the select that entry is empty, so the maker is
   `0 + 8`. The method calls through `*(8) + 0x14`, and the program branches to 0 at `0x0018A228`. This
   matches the registers: r6 = `0x00520E3C`, r11 = `&DAT_00527D84`.
   - **One Piece's own rows never reach the fallback**, because their first lookup always succeeds.
   - The crash comes when the cursor reaches the first Dragon Ball row because the list then scrolls it into
     the five drawn rows.

**What stays unmade behind the runtime's guard** (maker below `0x1000` → 0, the same answer the method gives
for a missing picture):

- the row's portrait and the empty-frame fallback, so the pane keeps the picture it last had. (I) a
  scrolled list can show the One Piece portrait that sat in that row before;
- the row's name: `Chara_Name%s` with `*(0x005231CC + id*4)` gives labels like `Chara_Namese_cel.pac`, which
  the table does not have;
- the row's cost: `charsel_cost` gives 0 below 500.

Nothing else in that path reads the id.

**A clean fix:**

- **Keep the guard.** It is the method's own contract ("no picture" → 0, and every one of its 67 callers
  handles 0), and the only way to reach it is an empty archive slot.
- A record for Dragon Ball ids **cannot** be added. The words under `0x00523228 + id*4` for 0..24 belong
  to the story and effect loaders, and changing them breaks those.
- The other way is a branch like `opfg_cards.c`'s: an override of `0x002EF0A0` that skips the picture for
  an id below 500. That is a large function (21 arguments) for what the guard already does.
- The app draws the rows' faces itself, so the guard plus the app's list is enough. To blank the stale
  picture, hide the row's `window_bg` pane for those rows (bit 0 of pane `+0x44`, as the game does for
  `dummy_luffy`) (R).

### Round 20, 2: Goku (id 0) against "empty" (C)

The select keeps a team in two forms with **two different "empty" values**:

| Place | Empty is | Id 0 (Goku) there |
|---|---|---|
| **The nine plates** `plates + 0x0C + 2i` (s16) | **0** | taken for an empty plate |
| The pick `g_charsel + 0x250`, five s16 | **`0xFFFF`** (set by `charsel_pick_update` `0x001B92D4`) | fine |
| The setup's ids (`0x006825F4 + T*0x174`, assists `0x0068260C`) | none: counts `0x0068262C` / `0x0068262E` say how many | fine |
| `0x00682944 + T` (the crew record's id) | `0xFFFF` | – |

**Where 0 is "empty" (every place found that reads plates):**

1. `charsel_free_plate` `0x00302498`: a column is free when its plates are 0.
2. **`charsel_plate_of` `0x003028F0`(plates, id)**: the first plate equal to the id. For id 0 that is **the
   first empty plate**. So in `charsel_pick` `0x0017197C` (`0x003028F0` at two places) A on Goku is taken
   for "this one is on a plate, take it off". It takes off an empty plate (I: the cost of Goku, 0 in One Piece's
   table, comes off the sum), and **Goku can never be picked**.
3. `charsel_pick_update` `0x001B92D4`: copies the plates into the pick only when `!= 0`.
4. The list update `0x002EF0A0`:
   - marks a row as picked (pane `icon_set`) when `charsel_plate_of` finds its id. While any plate is
     empty, Goku's row shows as picked;
   - its column tests read `plates + 0x0C`, `+0x16`, … `!= 0`.
5. `charsel_commit_team` `0x001BA42C`: keeps a copy of the plates at `g_charsel + 0x25C + T*0x12` (0 stays
   0). `charsel_plates_restore` `0x002E72E0` puts back only the plates `!= 0`, so Goku is lost when the
   select comes back to a team.
6. Ours: the app's `team_of` (`link.rs`) drops 0 as well as `0xFFFF`. `opfg_net.c` uses `0xFFFF` for
   empty (fine).

The commit itself reads the pick (`0xFFFF` empty) and writes the setup with counts, so **from the pick on,
0 is a fighter**. The problem is only the plates, which the select uses for everything before.

**A clean fix:** do not let id 0 reach the plates. In a cross session, **list Dragon Ball fighter *n* in the
select as `200 + n`**, the id it has on the wire already (rollback's point 4 above).

- It is never 0.
- It is below `0x20B`, so the pick, the columns and the commit take it as a fighter.
- It is below 500, so the cost (0, or 99 with the override), the row's junk name and the guard behave as
  for 0..24.
- It is mapped back to *n* (with the EX flag and colour 7) where the team leaves the select: our
  `start_net_fight` and the app's `team_of`, which then needs no 0 test.
- (R) the local fight, if it ever starts from the setup the commit wrote without our net start in between:
  in a session it does not.

Making `0xFFFF` the plates' "empty" instead would mean changing the five functions above and wherever the
plates are cleared. It is not worth it.

### Round 20, 3: the picked plate, its GP, and what the original cross battle allowed (C)

**The plate of a pick** is set by `0x00301E78`(…, plate, id, …), called by `charsel_pick`:

- **Picture:** pane `teamframe_01` of `battle_%02d` gets `char_B_%s.bflim`, again with the code from
  `*(0x00523228 + id*4)`. That is junk for an id below 500 (`eft_*.ptcl` or story script names, item 1), so
  no picture is found. Here the archive is tested for null, so nothing crashes, and **the pane keeps its
  default, the empty WANTED frame**. (Assists use `char_A_%s` from `0x005235C8`.)
- **GP:** pane `gp_<position>`, picture `chargp_%d.bflim` with **`cost % 10`**: one digit, where `cost` =
  `charsel_cost(table, id)`. With the runtime's override (99 while `CROSS_SELECT` is 1) that is
  **99 % 10 = 9**. That is the "GP 9".
- **The game hides that GP in its own cross session.** The pane is shown unless the id is a fighter
  (`< 0x20B`) **and** the session is a cross one (`0x00300BC8`: type byte `0x00666FFA` = 5 or `0xF`). It is
  also hidden in mode `0x1A` or a crew battle.
  - So in a real cross session no fighter's plate shows a GP, which fits every fighter costing 99.
  - The runtime's session sees the GP, so **the game does not take that session for a cross one**. It is the
    same cause as the plain stage select (`MENUS.md` section 4, round 19): the type byte is not 5 / `0xF`.
  - With the type byte right, the select hides the GP, prices One Piece's fighters at 99 by itself, and the
    stage select goes into its cross mode. `CROSS_SELECT` would then be needed only for ids 0..24 (or
    200..224, item 2) in `charsel_cost`.
- **A picture for a Dragon Ball plate:** none in One Piece's select archives. The Dragon Ball portraits One
  Piece has are `cha_VS_<code>.bflim` in `layout/CharIconSmall.arc`, which only the VERSUS screen loads.
  Like the rows, the app has to draw it (I), or leave the WANTED frame.

**What the original cross battle allowed (C):** **whole teams of one game against the other.**

- One Piece's select lists only One Piece's fighters and assists. `roster_list` `0x003013E8` writes rows
  for 500..522 and the assists; in a cross session it prices each fighter at 99 and nothing else changes.
- Dragon Ball's select lists only Dragon Ball's: its list builder `0x002DDBF8` writes 0..24 and
  `0x19..0x9A`, and leaves the EX forms out in a network cross session (`SAVE.md`, round 18).
- Each console picks in its own game. The other side's team arrives through the session: in One Piece as
  ids 200..224, which `setup_from_session` turns into id − 200 with the guest flag and colour 7. Each game
  has the other's fighters' fight files for that, but **no select of either game lists the other game's
  fighters**.
- The local team's bottom cards exist only for its own game's fighters, which is why a Dragon Ball
  fighter on One Piece's local side hangs the loading (`CROSS.md`, short answer).
- The rules of the original, per side:
  - **One Piece side:** up to three fighters in three columns, assists in the free columns (two a column),
    and no Grand Power limit in effect, because every fighter costs 99.
  - **Dragon Ball side:** its own shapes (`DBZ-RULES.md`), no EX forms.

**So what the owner is asked:** a mixed team (a Dragon Ball fighter in One Piece's select) is **new**, not
the original. The original rule is "One Piece team against Dragon Ball team, each picked in its own
game's select". That is what our session can already do with one player in each game. A mixed team needs
the writes of this section and items 1 and 2, plus a rule for its cost: today 99 like every fighter in a
cross battle.

### Round 21, 1: Dragon Ball's assists in One Piece's select (C)

Binary `op-jp update`. (C) read, (F) from the files, (I) inferred, (R) needs a run; nothing built or run. The
names are those of `tools\sig\addresses.tsv`; `plates` = `*(g_charsel + 0x240)`, `data` = `*0x00527D84`
(`g_charsel_data`).

**The plates object and the list's buffer.** `charsel_init` `0x001B86B4` makes it with `heap_new(0x428)` and
keeps the pointer at `g_charsel + 0x240`:

| Offset | What |
|---|---|
| `+0` | rows in the list (u8) |
| `+2` | the first row on the screen (s16, the scroll) |
| `+5`, `+6` | the cost filter of the assists' tab (0 all, 1..7 one cost) and its last value |
| `+7`, `+8` | **the tab: 1 fighters, `0x10` assists**, and its last value (both 1 at the start) |
| `+9` | plates filled (u8) |
| `+0x0C + 2i` | **the nine plates**, s16 ids, 0 = empty (section 1: 0..2 fighters, 3..8 assists) |
| `+0x20` | **the rows: `0x400` bytes = 256 rows** of four bytes `{u8 cost, u8 0, u16 id}` |
| `+0x420`, `+0x422`, `+0x424` | a flag of `charsel_pick_update`, the fighter held for the "clear the assists?" box (return 5), a word |

So **the buffer holds 256 rows**. One Piece's 102 assists or Dragon Ball's 122 fit; both together (224) fit
too, but each tab is a list of its own, so no list needs more than 122.

**An assist plate** is one of plates 3..8, holding the assist's id as it is (s16). Which plate a pick takes
does **not** depend on the id.

**The three "splits", read again.** Every test is `id < 0x20B` → fighter, else assist; there is no other
range test in them. So a Dragon Ball assist needs a **select id of 0x20B or more** that is not one of One
Piece's (523..624). The app already lists them as **1000 + n** (n = Dragon Ball's id, `0x19`..`0x9A`); with that
id each split goes the right way, and **none of the three needs an override**:

| Function | The split | Fighter side | Assist side, where 1000 + n goes |
|---|---|---|---|
| `charsel_pick` `0x0017197C`, A on a row | GP check only for `0x20A < id` | – | refused (return 2, `GPOVER`) when `fighters < assists + cost` |
| same, the plate | **`charsel_free_plate(plates, plates[7])`: the kind is the tab byte** | tab 1: a free column 0..2 | tab `0x10`: plates 7, 8, 3, 4, 5, 6 whose column has no fighter |
| same, the sums | `id < 0x20B` | `data + 0x252` (fighters' Grand Power) | `data + 0x254` (assists' costs) |
| same, taking a fighter off | counts plates by `< 0x20B` (returns 4 and 5, section 2) | – | counted as an assist |
| same, L / R to the assists' tab | refused (return 3) unless a plate holds `id != 0 && id < 0x20B` | 200 + n counts | – |
| `charsel_free_plate` `0x00302498` | **no id test at all**: kind 1 or `0x10` | | |
| `charsel_pick_update` `0x001B92D4` | none: copies plates 0..8 (`!= 0`) into the pick | | |
| `charsel_commit_team` `0x001BA42C` | pick ids `< 0x20B` | setup ids `0x006825F4 + T*0x174` (u32), count `0x0068262C + T*0x174` | **setup assist ids `0x0068260C + T*0x174`** (u32, four), count `0x0068262E + T*0x174` |

A Dragon Ball assist picked on the assists' tab therefore lands on an assist plate, counts as an assist and is
committed as an assist id, **1000 + n**, into the setup (section 4's `+0x254`). It has to become **n** where the
team leaves the select (below).

**What reads the id besides the splits, and what 1000 + n does there:**

| Where | Reads | With 1000 + n |
|---|---|---|
| **`charsel_cost` `0x00302A64`** | `id ≥ 0x20B` → One Piece's ratio data, assists' kind, **index id − 523** with no bound (`0x00307440`) | **index 477 + n, past the 102 entries: a junk byte**. It goes into `data + 0x254`, the plate's GP digit, the row's number and the restore's sums, and can refuse picks with `GPOVER`. **Needs the override (below).** |
| `charsel_plate_set` `0x00301E78` | `char_A_%s` from `*(0x005235C8 + id*4)` **only when `id < 0x271`** | no picture is tried: the plate keeps its frame, `assist_%02d` and `typeA/B` panes as usual, GP digit `cost % 10` |
| the list's row drawer `0x002EF0A0` (tab `0x10`) | `Chara_Name%s` from `*(0x00523430 + id*4)`, `char_crew_%s` from `*(0x005235C8 + id*4)`, no bound | for 1000 + n those words are half 0, half code addresses (F). The runtime reads address 0 as zeros with one warning (C, `zakuro-core` memory `note_fault`), so the names come out empty or junk, the picture is not found, and the fallback reaches the maker-8 crash that **the round 21 guard on `0x0018A20C` already catches** (I; R) |
| `charsel_plates_restore` `0x002E72E0` | the plate set and `charsel_cost` per plate | as above |
| the top screen's detail `0x001B8DB8` | `Chara_Detail%s` only for 500..522 and 523..624 | nothing written (I: the pane keeps its last text) |
| `charsel_plate_clear` `0x003025B0` | no id | – |
| the Info page (step 8; `0x002F60E8`, `0x002F683C`) | name and picture tables by id, no bound | (R) as the row drawer; the same is true of 200 + n today |

No id choice avoids the junk words: every base from 625 to 4000 has null or non-address words in one of the two
tables for some of the 122 ids (F). 1000 + n is as good as any.

**Wire ids, ranges, the 8 empty ids (C, Dragon Ball's program).** Dragon Ball's assists are ids `0x19`..`0x9A`
(25..154). Its assist list `0x002DDBF8` skips the entries whose word in the table `0x005143CC` is 0: **ids 49,
50, 104, 110, 122, 123, 126 and 134**, which leaves 122. Ids 117 (JAK) and 118 (GIN) are listed by the word
`0x00670454` instead of a save bit. That is the range list in `opfg_net.c` (`25..49, 51..104, 105..110,
111..122, 124..126, 127..134, 135..155`, end excluded). The session carries **n**; One Piece's setup holds **n**
after `setup_from_session`, and an assist id below 500 makes the session a cross one (`start_net_fight`).

**The smallest set of overrides:**

1. **`charsel_cost` `0x00302A64`** (the runtime's leaf, extended): while `CROSS_SELECT` is 1, ids 1025..1154 →
   Dragon Ball's cost of assist n. The costs are in Dragon Ball's own `DBZ_AllCharRatioList_JP.dat` (kind 1, one
   byte each, index n − 25; values 0..7, F). They must not go into git, so the app writes them at run time from
   the owner's dump into **130 bytes of the free page end**: the program's BSS ends at **`0x0070AD5C`** (C, the
   exheader: data `0x00519000` + `0x35258` + BSS `0x1BCB04`), so `0x0070AD5C`..`0x0070AFEF` is free below
   `CROSS_SELECT`; for example `0x0070AF60`..`0x0070AFE1`. With every fighter at 99 the cost can never refuse a
   legal team (item 3), so a constant would also work; the table is for the numbers on the screen.

        RECOMP_OVERRIDE(0x00302A64) {                           /* charsel_cost(table, id) */
            uint32_t id = ctx->r[1];
            if (mem_read8(ctx, CROSS_SELECT) == 1) {
                if ((id >= 200 && id < 225) || (id >= 500 && id < 523)) {
                    ctx->r[0] = 99; RETURN_TO(ctx->r[14]); }
                if (id >= 1025 && id < 1155) {                  /* a Dragon Ball assist, 1000 + n */
                    ctx->r[0] = mem_read8(ctx, DBZ_ASSIST_COST + (id - 1025)); RETURN_TO(ctx->r[14]); }
            }
            TAIL_CALL(RECOMP_ORIGINAL(0x00302A64));
        }

2. **The rows** (recommended, instead of the app writing them the frame after): an override of `roster_list`
   `0x003013E8(data, out, filter, kind)`, a leaf, as section 7's point 1. While `CROSS_SELECT` is 1 and the byte
   after it (the app's "Dragon Ball's rows") is 1: kind 1 → 25 rows `{99, 0, 200 + n}`; kind `0x10` → the 122
   rows `{cost, 0, 1000 + n}` whose cost equals `filter` (or all when it is 0); `r0` = the count. Otherwise the
   original. This keeps the game's own rebuilds (tab change, filter change, the select's start) from putting One
   Piece's rows back for a frame, in which an A press would pick a One Piece id.
3. **The guard on `0x0018A20C`** stays (the assists' tab reaches the same fallback).
4. **Mapping back, 1000 + n → n**, where the team leaves the select. The app's `team_of` does it. In
   `opfg_net.c` two places read the setup's assist ids as they are and need the same test: the pick at the stage
   select's start (`0x0023EA08` → `opfg_link.pick.assists`) and `start_net_fight`'s fallback that copies the setup
   into the header when the host sent no teams. Without it 1000 + n goes on the wire, fails the team rule's
   ranges, and does not make the session a cross one (the `< 500` test).

Nothing else: `charsel_pick`, `charsel_free_plate`, `charsel_commit_team` and `charsel_pick_update` stay as they
are.

**The other way: One Piece's assists on a team of Dragon Ball fighters** (200 + n) in One Piece's select needs
nothing more. 200 + n is a fighter in every split and opens the assists' tab; One Piece's assists are the game's
own; each fighter's 99 covers any four of them (item 3). In **Dragon Ball's** select the other way is not
possible without a new list: its rows are one byte each (the id is the byte, or byte + `0x19` on the assists'
tab), so ids 523..624 cannot be listed; its pick calls everything that is not `< 0x19` or 200..224 an assist
(`0x001D329C`). (C)

**To run (R):** the assists' tab with Dragon Ball's rows (the log should show a warning for page 0 and no
crash); A on a row (plate 7, GP digit = its cost, left number of the panel rises); START; the session's header
carries n; the fight loads the assist.

### Round 21, 2: the select's tabs (C)

**The field** is `plates + 7`: **1 = the fighters' list, `0x10` = the assists' list**; `plates + 8` is its last
value. The assists' tab also has a cost filter, `plates + 5` (0 = all, 1..7), with its last value at
`plates + 6`.

**Who changes it:** `charsel_pick` `0x0017197C`, at its end:

- L or R (keys `0xF` / `0x10`): `plates[8] = plates[7]`, the tab flips 1 ↔ `0x10`, `data + 0x282 = 1` (the
  redraw flag). **Going to the assists is refused (return 3) while no plate holds a fighter** (`id != 0 && id <
  0x20B`).
- On the assists' tab, Left / Right (keys 9 / 10, with repeat) move the filter `plates + 5` through 0..7.
- When a removal in its first branch empties the last plate while the assists' tab is up, the tab goes back to
  1 (`plates[8] = 0x10`, `plates[7] = 1`).
- The code at `0x002E7974`, run as the select opens (I), sets both tab bytes to 1 and builds the fighters' list.

**What is rebuilt**, by the list update `0x002EF0A0` (from `charsel_list_update`), only while the redraw flag
`data + 0x282` is set:

- when `plates[7] != plates[8]`: the `tab_gp` pane (shown on the assists' tab), the filter buttons (shown on
  the assists' tab), then `plates[8] = plates[7]`;
- when the tab or (on the assists' tab) the filter changed: **`roster_list(data, plates + 0x20, filter, kind =
  plates[7])`** (the filter is 0 on the fighters' tab), the count into `plates + 0`, the scroll `plates + 2` and
  `plates + 3`, `+4` to 0, the cursor to the first row, the scroll bar's range (`0x0030101C`, count − 5);
- then the five visible rows `character_00..04`: name, number (`charsel_cost`), the "picked" mark
  (`charsel_plate_of`), the picture.

**Our four tabs → the game's two lists.** The tab byte decides the kind of plate a pick takes, so it must match
the kind of rows shown:

| Our tab | Game tab `plates + 7` | Rows |
|---|---|---|
| One Piece's fighters | 1 | the game's own (500..522, cost 99) |
| One Piece's assists | `0x10` | the game's own (523..624) |
| Dragon Ball's fighters | 1 | 200 + n, cost 99 |
| Dragon Ball's assists | `0x10` | 1000 + n, Dragon Ball's cost |

A Dragon Ball fighter's row on the game's assists' tab would go to an assist plate; an assist row on the
fighters' tab to a fighter column. Both assists' tabs need a fighter on a plate first, as the game asks.

**To switch tabs from the app:** write the side byte (`CROSS_SELECT + 1`, for the `roster_list` override of
item 1), write `plates + 7` (1 or `0x10`), write **`plates + 8` = 0** so the game sees a tab change, and set
**`data + 0x282` = 1**. The next list update then rebuilds the list through `roster_list`, shows or hides the
`tab_gp` pane and the filter buttons, resets the scroll and the cursor, and redraws the rows, as for its own L /
R. (I: the same writes `charsel_pick` makes; R)

**Does the game mind a fighters' list that changes its rows?** No, if the count, the scroll and the cursor are
kept consistent:

- the plates hold ids, not rows, so picks already made stay; the "picked" mark is worked out per drawn row;
- the cursor's moves are bounded by the count `plates + 0` at each press (`0x00307608`);
- a pick reads the row at cursor + scroll (`plates + ((cursor − 0x11) + scroll) * 4 + 0x22`): when the list
  gets shorter (25 → 23), set the scroll to 0 and the cursor to `0x11` (the app does), or that row is stale;
- the scroll bar's range is set only by the game's rebuild: with the rebuild above it is right;
- the rows are drawn only while `data + 0x282` is set: rows written without it show on the next redraw.

### Round 21, 3: `GRAND POWER 00/99`, and what the original enforced (C)

**The two numbers** are the select's two sums, each shown as two digits **capped at 0..99**:

- the **left** is the **assists' costs** together, `data + 0x254` (`0x00301ADC`, pictures `number_gp%d`);
- the **right** is the **fighters' Grand Power** together, `data + 0x252` (`0x00301CA8`, pictures
  `number_L_%d`).

Both are redrawn by `charsel_pick` when a sum changes. In a cross session every fighter is 99, so the right
number is 99 from the first fighter on (198 and 297 are shown as 99), and the left is 00 until an assist is
picked. **`00/99` with fighters only is right**: the game's own cross battle shows the same.

**Is there a limit?** One Piece's rule is `assists' costs ≤ fighters' Grand Power`. One Piece's assists cost 1
to 7 (F, `OP_AllCharRatioList_JP.dat`: fighters 5 to 9, assists 1 to 7), and a team has at most four assists, so
at most 28 against at least 99: **in a cross session the Grand Power rule never refuses anything.** The
assists' costs still add to the left number, show on their plates (`cost % 10`) and drive the assists' tab's cost
filter. A fighter's GP is hidden on its plate (section 7, round 20, item 3).

**What the original enforced for a cross team:**

| | One Piece's side (its own select) | Dragon Ball's side (its own select) |
|---|---|---|
| Who | One Piece's 23 fighters and 102 assists only | Dragon Ball's 25 fighters and 122 assists only; **no EX forms** in a network cross session |
| Shape | three columns, each one fighter or two assists: 1 to 3 fighters, at most `(3 − fighters) × 2` assists, at least one fighter | the same: six cells `obj + 0x3A6..0x3B0`, a fighter takes two (`0x002DB87C`); at most 5 members |
| Cost | every fighter 99, assists their own cost; **no limit in effect** | **all members' costs together ≤ the room's limit** (`obj + 0x3A4` against `+0x3A5`; refused at OK with `sys_04`, `0x001D59CC`) |
| The limit | – | **35** outside a network mode; in modes 4 / 5 the session's byte `+0x288`, from the room record `+0x56`, which the room builder sets from the room's setting: **5, 10, 15, 20, 25, 30 or 35 (default)** (`0x00409334` in Dragon Ball, the same code at `0x003FF5D4` and `0x00400940` in One Piece; One Piece's select does not read it) |
| Costs | (One Piece's table) | fighters 1 to 7, assists 0 to 7 (F, `DBZ_AllCharRatioList_JP.dat`); an EX form 7 |

So the owner's choice is between:

- **One Piece's side's rule for the whole mixed team** (what our select does now): columns only, no cost limit.
  Dragon Ball's members bring no cost rule along. Recommended: it is what our select already enforces, it needs
  no new check, and our team rule (`opfg_ids`) checks the same shapes.
- **Dragon Ball's cost limit** (35) for a mixed team: it needs a cost for One Piece's members in Dragon Ball's
  scale, which neither game has. That is a new rule, not the original's.

The original never mixed: each game's select listed only its own game, and a cross battle was one game's team
against the other's (round 20, item 3).

# The overrides on the Dragon Ball program: what `opfg_net.c`, `opfg_online.c` and `opfg_menu.c` must change

For the rollback and runtime sessions. One Piece = `op-jp update`, Dragon Ball = `dbz-jp update` (1.6.0).
Sources: `DBZ.md` (the address table and the layouts that differ), the shared note `engine-dbz-first.md`
(round 12), the override files as of main `ca123c1`. (C) = read in Dragon Ball's code, (same) = the function
is the same code as One Piece's (`tools\sig\match.py`), (I) = inferred, (R) = needs a run. **Nothing here
was run.**

## 1. The network layer: change the address only (same)

| One Piece override | Name | Dragon Ball |
|---|---|---|
| `0x00213A64` | `net_send_input` | `0x0020C0F4` |
| `0x0021421C` | `net_advance` | `0x0020C8AC` |
| `0x002143A8` | `net_get_input` | `0x0020CA38` |
| `0x00215BD0` | `net_frame` | `0x0020E13C` |
| `0x00216654` | `net_loaded_notify` | `0x0020EBB0` |
| `0x00216C10` | `net_conn_ready` | `0x0020F140` |
| `0x0023F0F8` | `net_sender_send` | `0x00243150` |
| `0x002CD950` | `net_send_to` | `0x002CBB08` |
| `0x002CDF48` | `net_sync_check` | `0x002CC100` |
| `0x002D9920` | `net_all_in_state` | `0x002E024C` |
| `0x0030D74C` | `frame_skip_test` | `0x00309394` |
| `0x0043B1E8` | `obj_script_event` | `0x00430AD8` |
| `0x00214A2C` | `net_send_go` | `0x0020D0BC` (same instructions, other constants: read its offsets before relying on them) |

The offsets these overrides use inside the network objects (the station's `+0x38`, `+0x39`, `+0x4E`; the
frame object's `+0x14`) are read by the same code in both programs, so (I) they are the same.

## 2. The constants of `opfg_net.c`

| Name in the file | One Piece | Dragon Ball | |
|---|---|---|---|
| `GAME_MODE` | `0x006823C4` | **`0x00670124`** | (C) `g_battle_setup + 0xC` in both |
| `SETUP_MODE` | `0x006823CC` | **`0x0067012C`** | (I) `setup + 0x14` |
| `SETUP_TEAM` | `0x006825E4`, `0x174` a team | **`0x0067034C`, `0x68` a team** | (C) |
| `SESSION` | `0x00666D70` | **`0x00658D70`** | (C) |
| `SESSION_GUARD` | `0x00521F38` | **`0x00513F28`** | (C, from the map) |
| `REPLAY_ROUNDS` | `0x00695180` (`g_replay + 0x488`) | **`0x0068F768`** (`g_replay 0x0068F3F8 + 0x370`) | (C) the record is `0x6C` bytes in both; seeds at `+0`, `+4`: (I) |
| `MODE_VERSUS` | 3 | 3 | (I) |
| `OBJMGR` | `0x0052419C` | **`0x0051670C`** | (C) |
| `OBJMGR_WINNER` | `+0x56DC8` | `+0x56DC8` | (I) the head of the object manager is the same to `+0x57E78` at least |
| `STAGE_LIST` | `0x0068A9E8` | **`0x00684F68`** | (I) `misc + 8`, as in One Piece |
| `STAGE_SCREEN` | `0x00526A58` | **`0x005191C0`** | (C) the stage select's object; its fields: see section 3 |
| `SCENE_RUN_SKIP` | `0x001DD990` | **`0x001C5C3C`** | (C) the return of `battle_scene_run`'s call of `frame_skip_test` |
| `opfg_sim` | | the string in `engine-dbz-first.md` section 6 | the `rules` length and the manager's layout (C); `rng`, `camera`, `misc` lengths taken from One Piece (I) |

## 3. The overrides that are not the network layer

| One Piece override | What it does | Dragon Ball | What changes |
|---|---|---|---|
| `0x0023EB3C` stage select's exit (`start_net_fight`) | fills the session header and starts the fight | **`0x0024EC14`** (C) | Another function with the same shape: in modes 4 / 5 it calls `replay_init_rounds` `0x00256FD8`, `setup_from_session` `0x00256D54`, adds the next scene. **Every offset of `start_net_fight` changes**, see below |
| `0x0023EA08` stage select's init | the host reads the team | **`0x0024EA98`** (by its slot in the scene class) | not read |
| `0x0023D910` result's init | match over | **`0x0024E29C`** (C) | another screen object (`*0x0051915C`) |
| `0x0023E5A8` `result_count_record` | no win/loss into the save | **no function: written inline** in the result's step 2 `0x0024E570` (C) | section 6 |
| `0x002F810C` save request | no save in a network mode | **`0x002F67FC`** (C: it starts the save task for the current profile) | in the result it is called from step 3 `0x0024E800`; section 6 |
| `0x0023DBA0` result's exit | back to the select | **`0x0024E700`** (C) | **adds no scene in any mode**, so writing mode 3 does not bring a select back; section 6 |
| `0x001DE3E4` `battle_net_ready_step` (not replaced, asked) | | `0x001C6710` | same instructions, other constants |

**`start_net_fight`'s offsets on Dragon Ball:**

- the session header at `SESSION + 0xE8`, stage at `+2` / `+4`, seeds at `+8` / `+0x10`: the header is made by
  `net_make_header` `0x0020CB28` (same), so (I) the same; **(R) before use**.
- the per-team records in the header (`header + t*0xA6`, ids `+0x1C`, colours `+0x22`, assists `+0x26`,
  assist values `+0x2E`, member records `+0x32`): **Dragon Ball's teams have no member records** and its
  fight object holds a team in `0xA0` bytes (`fight + 0x298 + t*0xA0`: ids `+0x298`, assists `+0x2B0`, C from
  `setup_from_session`). The header's team stride and fields must be read in Dragon Ball's
  `replay_init_rounds` `0x00256FD8` (header → replay → fight). Not read.
- the team in the setup (`SETUP_TEAM + t*0x174`: counts `+0x48` / `+0x4A`, ids `+0x10`, EX flags `+0x4C`,
  colours `+0x1C`, assists `+0x28`, values `+0x38`, members `+0x50`) becomes `0x0067034C + t*0x68`: counts
  `+0x4C` / `+0x4E`, ids `+0x10`, **EX flags `+0x28`**, colours `+0x1C`, **assists `+0x2C`**, values (I)
  `+0x3C`, **no members**. (C, `DBZ.md` section 3.)
- the stage select's object: One Piece's `+0x250` (backed out) and `+0x251` (the stage) were **not found** in
  Dragon Ball's stage select; its exit reads a byte at `+0x24E` ("confirmed"). Read `0x0024EDE4` (its run)
  for the stage.
- the session words `+0x268`, `+0x289`, `+0x28A`, `+0x358`, `+0x360`, `+0x364`: read by network code that is
  the same in both, (I) the same; `+0x28A` (the session type, 5 / `0xF` = cross battle) is read by
  `battle_scene_alloc` at the same offset (C).

## 4. `opfg_online.c` and `opfg_menu.c`: One Piece's main menu only

Everything in these two files is about One Piece's main menu, its Grand Online entry and its Item Shop:
`save_flag_test` `0x002F33E8`, the main menu's exit `0x00224D6C`, the Item Shop factory `0x00250E3C`,
`main_menu_move` `0x002F2B08`, the menu object `*0x00526A04` with `+0x242` / `+0x261`, the cursor
`0x00526A00`, the spare bytes `0x00526A01`..`03`, the return address `0x0018D8A0`, the factories
`0x00503EAC` / `0x00250E5C`. **Dragon Ball's main menu is another screen** (scene class `0x004F5B00`, object
`*0x0051912C`, `DBZ-SCREEN.md` section 5), none of these has a counterpart (`DBZ.md` section 2), and they have to be
written again from a reading of that menu. `0x001F70C8` (`net_timers_tick`) has no counterpart: Dragon
Ball's main loop does not call it (C), so its override is not needed.

## 5. What to read next, in order

1. `replay_init_rounds` `0x00256FD8`: the header's team stride and fields (section 3).
2. The stage select's run `0x0024EDE4`: where the chosen stage and "backed out" are.
3. ~~The result's init~~: read, section 6.
4. Dragon Ball's main menu `0x004F5B00` for an online entry (entry 5 leads to wireless and online versus), if the menus are to be shared.

## 6. The second match: why it does not start, and what it needs (round 14)

For the rollback session's finding (`ROLLBACK.md`, "Dragon Ball's own netplay"): with `--after again,leave`
both sides end `Left` after the first result. Read from code (C) unless marked; nothing run.

### What the game does after a fight in mode 5 (C)

The fight's exit `0x001C52D8`, in modes 4 / 5 with the scene's `+0x44 == 0` (the other side not gone) and
`0x002DA050() != 0`, writes the winner into `g_net_result + 0x8B8` / `+0x938`, fills the replay summary and
adds the scene of descriptor `0x004F7130`. Its factory `0x0025F254` builds the class `0x004F6774` (the
"Result" class of `DBZ.md`; the same class is also reached from a menu, `0x00227F08` entry 6). Its slots and
what each does **in mode 5**:

| Step (`scene + 0x2C`) | Function | In mode 5 |
|---|---|---|
| 0 | `0x0024E29C` init | frees `*0x0051915C`; builds the screen object **only in mode 4** (in mode 5 there is none); `+0x44 = 0`; next |
| 1 | `0x0024E90C` | mode 4 waits for the screen object; mode 5: next at once |
| 2 | `0x0024E570` | stops and starts sounds, `0x0020E5B0`, rewards into `g_net_result` (`0x00179CC0`), then **adds the battle points: `*(0x0065AC24 + *0x006623B0 * 0x2B80) += 3` for a win of the local side (`net_role`), `+= 1` otherwise, at most 99999**; `+0x68 = 1199`, `+0x64 = 20`, `+0x60 = 0`; mode 4: state 0 (the screen), else **state 1 (save)** through `0x002C1358`; next |
| 3 | `0x0024E800` every frame | `+0x70 != 0`: next. State 1: `+0x53` 0 → 2 and **the save request `0x002F67FC`**, then waits until `0x002DF498() == 0` (save done), state 2, next; sets `*0x00672908 = 1` meanwhile |
| 4 | `0x0024E700` exit | stops sounds; `+0x70 == 0`: `0x0020ECA8` (the network's "result done", the same code as One Piece's `0x0021674C`; with `SESSION + 0x358 == 0`, as our exit override writes, it does nothing); frees `*0x0051915C`; `+0x14 = 2`. **No scene is added**, in any mode |

So in mode 5 Dragon Ball shows **no result screen at all**: the winner is shown by the fight's own phase 5,
and the result scene is a few frames of bookkeeping and the save. One Piece's result scene in mode 5 builds a
screen and stays up until a button (`0x0023DD38`), which is the time the session uses for the two choices.

### Why the session ends `Left` (C for the game; the core from `net.rs` at Zakuro `76adc7b`)

The core takes the result from `opfg_link.results` (the override on step 0) and then waits for both choices;
`OPFG_TEST_AFTER` says it 90 ticks later. But Dragon Ball's scene reaches its exit a few frames after step 0,
as soon as the save task is done; the exit override counts `opfg_link.exits`, the core marks the frame
(`marks.exit`), and once it is confirmed with no decision yet, `None if ended => finish(.., End::Left)`. So
the session ends before either side has chosen. (I) "Counted twice": the exit's frame was run again in a
take-back, and the link is the host's memory, not the console's, so the second run counted again.

Besides that, in a session as it is now, Dragon Ball's result **writes the save**: the points in memory
(different on the two sides: 3 and 1) and the save request in step 3.

**The win count (round 17, one line):** the word is the profile's battle points in the save block. It is at
`g_save_block` `0x0065A0C8` + `0xB5C` + profile × `0x2B80`: +3 for a win, +1 otherwise, at most 99,999
(rollback, run). It is added inline in step 2, so there is no function to skip. Skipping the save request
keeps it out of the file only until **any later save** writes the whole block, for example from the options
or a story fight after the session (I: saves write the block, `SAVE.md`). So do what point 1 below does:
keep the word before step 2 (`0x0024E570`) and write it back in step 3. It is outside the regions compared,
so it never needs to be equal on the two consoles.

### What it needs (proposal for `overrides\dbz-jp\opfg_net.c`; not built, not run)

1. **Hold the scene in step 3 while the session is on**, and never save in a network mode. The core writes
   `opfg_link.net = 1` before every frame of a session (`tell`) and 0 when it ends (`finish`, `alone`),
   so that is the hold:

        #define POINTS   0x0065AC24u  /* + profile * 0x2B80: the profile's battle points (I: the save block) */
        #define PROFILE  0x006623B0u  /* the profile in use (I) */
        static uint32_t points_at, points_before;

        RECOMP_OVERRIDE(0x0024E570) {         /* result step 2: adds the battle points */
            if (net_mode(ctx)) {
                points_at = POINTS + mem_read32(ctx, PROFILE) * 0x2B80;
                points_before = mem_read32(ctx, points_at);
            }
            TAIL_CALL(RECOMP_ORIGINAL(0x0024E570));
        }

        RECOMP_OVERRIDE(0x0024E800) {         /* result step 3: the save; held while the session is on */
            if (!net_mode(ctx))
                TAIL_CALL(RECOMP_ORIGINAL(0x0024E800));
            uint32_t scene = ctx->r[0];
            if (points_at)
                mem_write32(ctx, points_at, points_before);   /* the session does not change the save */
            if (opfg_link.net && mem_read32(ctx, scene + 0x70) == 0)
                RETURN_TO(ctx->r[14]);                         /* held: the choices are made meanwhile */
            mem_write32(ctx, scene + 0x44, 2);                 /* done, without the save request */
            mem_write32(ctx, scene + 0x2C, mem_read32(ctx, scene + 0x2C) + 1);
            RETURN_TO(ctx->r[14]);
        }

   Both are a leaf or end in the original. The capture runs again with the step whenever a take-back runs it
   again, always before the add, so it reads the same value. The hold depends only on `opfg_link.net`, the
   same on both sides for the frame, so the scene's steps stay in step on both consoles. With it, "again"
   from both comes while the scene is held; the core loads the start state as for One Piece and nothing of
   the result is left (it is not in the start state).
2. **After "leave"** (`net = 0`) the scene goes on to its exit, and the exit adds no scene: (I) the game is
   left with no scene of its own, a still or black picture. Writing mode 3 in the exit, as One Piece's
   override does, does not help here: One Piece's exit adds the select in mode 3 (`0x0050404C`), Dragon
   Ball's adds nothing in any mode. Free Battle's own way back after a fight is the fight exit's case 3:
   `task_add(*(g_app + 4) + 4, &0x004F70BC, 0x8000000)` (C). An override cannot call that (the rule: a leaf
   or a tail call). So: **the app loads its own state after the session ends** (the Free Battle stage select
   state the session started from, `d2.state` in the harness), which `ROLLBACK.md` already leaves to the app;
   or a core service that adds a scene, later.
3. Nothing else in the rematch is new for Dragon Ball: the next match starts from the start state through
   the stage select exit `0x0024EC14`, as the first did (run, the first match).

Not read: what sets the scene's `+0x70` (the other side gone; One Piece's counterpart is `+0x78`); the
meaning of `*0x00672908`; whether the points word is inside the save file's block (the save request copies
the profile, `0x002F67FC`, so (I) yes).

## 7. Two walls of the rollback session's evening round (round 15)

Long form in the shared note `engine-dbz-walls.md`. Nothing run.

**Team shapes that never load** (`dbzteams.py` pairs 7, 14, 15): the Dragon Ball program's assist code table
is `0x00515B2C` (by id, `0x19`..`0x9A`), with **8 empty slots: 49, 50, 104, 110, 122, 123, 126, 134** (the
same as One Piece's copy at `0x005239F0`). The three failing pairs hold 126, 123 and **50** (pair 15's
empty id is on the full team, not 130 or 131); none of the 16 passing pairs holds one (C, computed from the
tool's own plan). (I) the loader asks for the files of an empty code and waits for ever. The team rule:
`assists=25..49;51..104;105..110;111..122;124..126;127..134;135..155`.

**The real cards from a mods folder**: the paths and the title folder are right (C); the folder has no
`ch_A_` assist cards, which the VERSUS screen asks for every Dragon Ball assist (C); the game opens files by
name every time and lists nothing at boot (C, `0x0024D6EC` → `0x0032D744`); (I) the `rom:` archive object
keeps the RomFS file table in game memory from the mount, so a start state made without the folder cannot
see the added files: make the start state with the folder on both sides.

## 8. An ONLINE row in Dragon Ball's main menu (round 17)

A plan for the rollback and runtime sessions, in the shape of One Piece's `opfg_menu.c` / `opfg_online.c`.
Read in code (C) unless marked; nothing run. The menu's other facts are in `DBZ-SCREEN.md` section 5.

### There is no row list to add to; reuse entry 5

- The main menu (class `0x004F5B00`, object `*0x0051912C`) is a fixed list of eight entries, 0..7.
- They are drawn by fixed parts of the bottom layout `mainmenu_l` (layout index 1), `Parts_01`..`Parts_08`,
  entry *i* in `Parts_<i+1>` (I, from the three locked entries below).
- Each row's name is a picture (`MODE_L_main_title_L0n` / `S0n`, large when chosen) with an icon
  (`MODE_L_ic0n`). Nothing in the code builds or counts rows, so a ninth row would mean a new part in the
  layout and a new cursor range. Do not do that.
- **Entry 5 is already Dragon Ball's network row.** Its exit leads to the local-wireless warning
  `0x004F600C` and from there to the VS Battle network pages (`VSBattle_top_menu_l`, `VSBattle_online_*`).
- **Like Grand Online in One Piece, it is the row to take over.** Unlike Grand Online, it is never locked.
  `0x0019D050` (the menu's lock setup) writes the lock bytes `+0x24A + entry`:
  - 1 (open) always for entries 0, 3, 4, 5 and 7;
  - entry 1 on save flag 1 (`0x002F35C4(save, 1)`), entry 2 on flag 2, entry 6 on flag 4.
  - A locked row gets its grey pictures `MODE_L_ic02g` / `ic03g` / `ic06g`.
  - So no counterpart of One Piece's `save_flag_test` override is needed.
- Choosing: A on the cursor `+0x23D` = 5, or a touch on button id 5 of `mainmenu_l`. Both set the choice
  `+0x23E` = 5, and the scene's exit `0x00227F08` then does, for 5:
  - the shared clean-up (`0x002FCE40`, the object's `+0x0C` and its delete, `*0x0051912C = 0`);
  - `*0x0067012C = 0` and then `= 5` (the setup mode);
  - `task_add(…, &0x004F7060, 0x8000000)`. The descriptor's factory is **`0x0025D024`**: it allocates
    `0x44` bytes and builds the warning scene.
- **The main menu's own descriptor is `0x004F6F0C`**, with factory **`0x0025AF5C`**: the same `0x44`
  bytes, building class `0x004F5B00`. The versus menu's "back" uses it with `*0x0067012C = 3`.
- When the main menu is built with setup mode 5, its update puts the cursor back on entry 5 (`0x0019E59C`:
  4 or 5 → 5).

### The overrides (two, both leaves or ending in the game's code)

```c
#define MENU            0x0051912Cu /* pointer to the main menu's object */
#define MENU_CHOSEN     0x23Eu      /* in it: the entry chosen, 0..7, 8 = title */
#define ONLINE_ASKED    0x0051912Au /* ours: how often the online row was chosen */
#define ONLINE_PENDING  0x0051912Bu /* ours: 1 from that choice until the next scene is made */
#define ENTRY_ONLINE    5u
#define MAIN_MENU_MAKE  0x0025AF5Cu /* the main menu's factory (descriptor 0x004F6F0C) */

/* the main menu's exit: the choice of entry 5 is counted and marked; the game's own case 5 then runs as it is
   (clean-up, setup mode 5, the warning's descriptor) */
RECOMP_OVERRIDE(0x00227F08) {
    uint32_t menu = mem_read32(ctx, MENU);
    if (menu && mem_read8(ctx, menu + MENU_CHOSEN) == ENTRY_ONLINE) {
        mem_write8(ctx, ONLINE_ASKED, (uint8_t)(mem_read8(ctx, ONLINE_ASKED) + 1));
        mem_write8(ctx, ONLINE_PENDING, 1);
    }
    TAIL_CALL(RECOMP_ORIGINAL(0x00227F08));
}

/* the warning scene's factory: for that choice it makes the main menu instead (same size, same shape) */
RECOMP_OVERRIDE(0x0025D024) {
    if (mem_read8(ctx, ONLINE_PENDING)) {
        mem_write8(ctx, ONLINE_PENDING, 0);
        ctx->r[15] = MAIN_MENU_MAKE;
        ctx->thumb = 0;
        TAIL_CALL(f_0025AF5C);
    }
    TAIL_CALL(RECOMP_ORIGINAL(0x0025D024));
}
```

- **The two bytes:** `0x0051912A` and `0x0051912B` lie between two bytes the program uses (`0x00519128`,
  `0x00519129`: written by `0x00227C2C`, `0x002D196C`, `0x002D25C0`) and the menu pointer `0x0051912C`.
  - No instruction of the export reads or writes them (C: the export resolves base-plus-offset accesses, and
    only `+0`, `+1`, `+4` and `+8` of that block appear). That they are padding is (I).
  - They are the counterpart of One Piece's `0x00526A01`..`02`. There is no third byte, so a sound request
    as One Piece's `SOUND_ASKED` needs another place, and another leaf too: Dragon Ball's main loop has no
    counterpart of `0x001F70C8` (section 4).
- The factories take no argument (`mov r0, #0x44` first). Unlike One Piece's, nothing reads the word `r0`
  points at, so only the jump is needed. That the scheduler keeps nothing else from the descriptor (for
  instance to name the scene) is (I). Scenes are recognised by class (`SCREEN.md` section 1), and the class
  built is the main menu's.
- What the player gets: A on the row brings back the main menu with the cursor on the same row (setup mode 5),
  after the usual fade of a scene change (I). `ONLINE_ASKED` goes up by one, and the app puts its online
  screen over the game, as in One Piece.
  - The warning scene, the wireless check and the game's network pages never start.
  - The save is not touched.
- **Setup mode 5 stays in `*0x0067012C` while the menu is up.**
  - Every exit but B writes it again first thing (`= 0`, then the case's value).
  - B (choice 8, the title) leaves it as it is.
  - That is also the state the game is in when it comes back from its own network pages: the menu's
    "4 or 5 → entry 5" is for that way back (I). So nothing new is reached.
  - (C for the exit. That no menu code reads it as "wireless" in between is (I), from the update's reads only.)

### What the runtime draws

- The rows are on the bottom screen (`mainmenu_l`), seven on screen at a time.
  - The list scrolls one place when the cursor enters 7 and back when it enters 0: `*0x0067045C` = 0 / 1,
    through `0x002F3BC8`.
  - The top screen (`mainmenu_u`) shows the chosen mode's description (`TextBox_01`..`_08`, layout text,
    `DBZ-SCREEN.md` section 8) and its art.
- **Read for a list of our own:**
  - the cursor `*(0x0051912C) + 0x23D` (0..7);
  - the locks `+0x24A + i` (0 = locked: draw grey, A gives the refusal sound);
  - the step `+0x23F` (3 = taking keys);
  - the scroll `*0x0067045C`.
- **Row 5's look:** the row's name pictures (`MODE_L_main_title_L06` / `S06`, (I) from `Parts_06`) and the
  description box are formats-text's: an ONLINE picture as they made for row 4, and our description text.
- **Or without drawing:** the bottom layout object's `+0x7C = 0` puts `mainmenu_l` on the top picture (R, as
  in One Piece's `MENUS.md` section 1).
- **Keys:** Up / Down move with wrap, A chooses, B goes to the title. All of it is the game's own; no
  override of the moves is needed: Dragon Ball's menu is already a one-line list, where One Piece needed
  `opfg_menu.c`.
- **To check in a run (R):** A on row 5 brings the menu back with the cursor on 5 and `0x0051912A` = 1; a touch
  on row 5 does the same; the wireless warning never shows; a second A counts 2.

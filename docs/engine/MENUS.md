# Menus: how a menu scene is built, the main menu as one list, the character select

Binary: **`op-jp update`** (One Piece 1.1.0). (C) read in Ghidra, (I) inferred, (R) needs a run, **(run)**
= seen in a headless run on 2026-12-03. Names in brackets are in `tools\sig\addresses.tsv`. For decisions
23, 30 and 35. Facts and options; no design.

## Short answer

- **A menu is two layout files, one per screen**, drawn by the game's layout manager. **Which screen a
  layout is drawn on is one field of the layout object** (`+0x8C`: 0 top, 1 bottom). With it set to 0 the
  game draws the bottom layout on the top screen, in the middle, over the top layout, and the menu works
  as before. (run)
- **Main menu**: the cursor is one byte, and where each direction goes is a `switch` in one function,
  `0x002F2B08` [`main_menu_move`]. Down as one line is an override of that function. No table to edit.
- **Online is already an entry of the main menu** (entry 2, "Grand Online"). It is locked while bit `0x10`
  of the save's flag word is clear; the game sets that bit when a counter in the save reaches 300. With
  the bit set the button opens and starts mode 4 and the terms-of-use screen. (run) No new entry is
  needed: open the lock and take over what entry 2 starts.
- **Character select**: the list is 230 × 170 on a 320 × 240 layout, the three slots are 320 × 192 on a
  400 × 240 layout. Both do not fit on 400 × 240 side by side at full size. The options are in section 3.

## 1. How a menu scene is built (C)

**The scene** is a task of priority `0x8000000` (`SCREEN.md` section 1). Its update is
`scene_update_base`, a step counter at `scene + 0x2C` that calls the scene's virtuals: `+0x0C` make the
menu object, `+0x10` load (called until done), `+0x14` start, `+0x18` run (every frame), `+0x1C` exit
(starts the next scene).

**The menu object** holds the logic. Every menu's object starts with the same base (`0x002F1E18`) and has
its update at virtual `+0x14`; the scene's run calls it and leaves when the object says so.

| Menu | Scene class | Object | Update |
|---|---|---|---|
| Main menu | `0x00502AA8` | `*0x00526A04`, `0x270` bytes, class `0x00500DA0` | `0x0018D1C4` [`main_menu_update`] |
| Character select | `0x0050325C` | `*0x005269C8` [`g_charsel`], `0x2B0` bytes, class `0x005010B4` | `0x001BB6E8` [`charsel_update`] |

**The layout manager** is `*0x00520E3C` [`g_layout_mgr`]:

| Offset | What |
|---|---|
| `+0x0C`..`+0x10` | list of **pointers** to the layout objects (`0x98` bytes each): 0 = top screen, 1 = bottom screen, 2 = an extra one in some menus (run, round 19: a pointer list in both games, 2 to 8 entries seen; VS menu 1 bottom layout, Options 5) |
| `+0x1C`..`+0x20` | list of loaded layout archives |
| `+0x69`, `+0x6A` | draw the top layouts / the bottom layouts at all (cleared when a menu exits) |

A layout object: `+0x04` the layout itself, `+0x5C` its list of buttons, **`+0x8C` the screen it is drawn
on**, `+0x90` loaded, `+0x91` takes touches, `+0x92` shown.

- Files: a menu loads `rom:/data_n3ds/OPMenu/<name>_top_LZ.bin` and `<name>_under_LZ.bin` (49 such files:
  `mainmenu`, `vsbattle`, `battle_charselect`, `stageselect`, …) and the font
  `layout/LayoutFont.bffnt`. Each is LZ11 over a SARC with `blyt\*.bflyt` (one main layout and many small
  part layouts), `anim\*.bflan` and `timg\*.bflim`; `tools\formats\` reads all of it. Loading:
  `0x002F4458` [`layout_make`]`(mgr, count)`, `0x002F4368` [`layout_archive_load`]`(mgr, path, index, 0)`.
- Lookups the menu code uses: `0x0030D7DC` [`pane_find`]`(layout + 4, name)`; a pane's virtual `+0x2C`
  `(name, recursive)`; `0x00300FE4` [`button_by_id`]`(layout + 0x5C, id)`; [`touch_buttons_update`]`(mgr)`
  every frame; keys through [`menu_key_pressed`] (`CONTROLS.md`).
- Drawing: `0x001E0458` [`frame_draw`] draws the top screen in five layers (twice; (I) once per eye) and then
  the bottom screen. Layer 3 of the top calls `0x00408FA0` [`layout_draw_top`] when `mgr + 0x69` is set;
  the bottom calls `0x004094C4` [`layout_draw_bottom`] when `mgr + 0x6A` is set, then the fight's cards.
  Each of the two walks the whole list and draws the layout objects whose `+0x8C` is its screen and that
  are loaded and shown.
- **(run `em-d2`)** In the character select, bottom layout object `+0x8C` set from 1 to 0: the list, its
  tabs, Info, Crew and Back appear on the top screen, centred at 320 × 240, over the slots; the bottom
  screen is empty; A on a row still picks the fighter. So the game can draw a bottom layout on the top
  screen by itself. Where it lands is the layout's own coordinates (origin in the middle of the screen);
  moving or shrinking it means writing the position or scale of its panes, which was not tried. (R)
- **(run, runtime round 19)** `+0x8C = 0` on every loaded bottom layout puts the VS menu, Extras and Options on
  the top screen with the pad working. Not in a fight: in the fight's scene the pause menu's bars move but
  its texts do not. Dragon Ball's `+0x7C` (`DBZ-SCREEN.md` section 5) was also confirmed in a run.
- **The game's message box is not one of these layouts (run, round 19).** It stays on the bottom screen when
  they are moved. It is one box for all screens, with globals of its own:

  | Address | What (run) |
  |---|---|
  | `0x0068AF24` | the label of its sentence, as text (a message-table label) |
  | `0x0068B13C` | 1 from the frame it opens to the frame it is answered |
  | `0x0068B170` | 2 with one button, 3 with two |
  | `0x0068B180` | 1 with the cursor on the second button (No) |
  | `0x0068B104` | set: Yes / No; clear with two buttons: OK / Cancel (0 with one button: OK) |
  | `0x0068B108` | 1 for the whole of a pause, box or not, and while a box is up |

## 2. The main menu

Bottom layout `mainmenu_under` (320 × 240): the mode buttons `dantuku_icon`, `graon_icon`, `vs_icon`,
`local_icon`, `training_icon`, and the row `icon_back`, `icon_shop`, `icon_extra`, `icon_KOs`. Top layout
`mainmenu_top` (400 × 240): the chosen entry's picture (`mode_images`), the INFO line, and the records
panel.

**The cursor** is the byte `0x00526A00` [`g_main_menu_cursor`] (it outlives the menu, so the menu comes
back on the last entry). The previous entry is `menu + 0x240`. (run: 1 at the start, 2 after Right.)

| Entry | Button | What A starts (`0x00224D6C` [`main_menu_start_mode`], from `menu + 0x242`) |
|---|---|---|
| 1 | Build a Pirate Crew | mode `0x1A`, scene factory `0x00502E20` |
| 2 | **Grand Online** | below |
| 3 | VS Battle | mode 3, the VS menu (`0x00503EB8`) |
| 4 | Local Play | mode 5, the network session task (`0x00503E94`, priority `0x1020000`) |
| 5 | Training | mode `0xB`, the character select (`0x0050404C`) |
| 6 | Item Shop | scene factory `0x00503EA0` |
| 7 | Extras | scene factory `0x0050399C` |
| 8 | Records | no scene: A does nothing. (I) the records are the top-screen panel shown while the cursor is on it |
| 9 | Back | the title; reached with B or a touch, never with a direction |

**Where each direction goes** is code, `0x002F2B08` [`main_menu_move`]`(menu, key code)` (7 Up, 8 Down,
9 Left, 10 Right), called from `main_menu_update` when the key was pressed:

| From | Up | Down | Left | Right |
|---|---|---|---|---|
| 1 | – | 3 | – | 2 (not while locked) |
| 2 | – | 5 | 1 | – |
| 3 | 1 | 6 | – | 4 |
| 4 | 2 (1 while locked) | 7 | 3 | 5 |
| 5 | 2 (1 while locked) | 8 | 4 | – |
| 6 | 3 | – | – | 7 |
| 7 | 4 | – | 6 | 8 |
| 8 | 5 | – | 7 | – |

After a move it stores the old entry in `menu + 0x240`, writes the cursor and plays `sys_001`. The rest of
`main_menu_update` follows the cursor by itself: it sets every button's state from the cursor each time a
direction was pressed, and swaps the top picture (`vsbattle_image01`, `dantuku_image01`, … one per entry)
when the cursor differs from the frame before.

**Down as one line (decision 35)**: override `main_menu_move`. Down = the next entry of
1, 2, 3, 4, 5, 6, 7, 8, Up = the one before (leave 2 out while `menu + 0x261` is set), Left and Right
nothing or the same; then the same three writes as the original. Nothing else has to change: the picture
and the highlight follow the byte. As data it cannot be done: there is no table, and the buttons'
positions in the layout play no part in the moves. Not run as an override. (R)

**The lock.** `menu + 0x260 + (entry − 1)` is one "locked" byte per entry; only `+0x261` (Online) is ever
set: `main_menu_update` sets it when `0x002F33E8` [`save_flag_test`]`(save, 0x10)` is false, that is while
bit `0x10` of the save's flag word (file offset `0x9EC`, memory `0x00668BB4`) is clear. A locked entry
shows the lock picture, is skipped by the moves and cannot be touched.

- The bit is set by `0x001E4EA0` [`online_unlock`] the first time the save's u32 at file offset `0x94`
  (memory `0x0066825C`) is 300 or more (C). (I) the result screen adds to that counter (it is one of the
  two places that use it): the game's own "play some fights first" gate. A new save has the flag word
  `0xEF`: locked.
- **(run `em-c1`)** Flag word poked to `0xFF` before the menu loads: the button shows "Grand Online"
  without the lock, Right from entry 1 reaches it, and A starts **mode 4** and the scene of class
  `0x00503EC4`: the terms of use of the online service, ten pages, an Agree button, then "go on to Grand
  Online?". That scene comes while the save's byte at file offset `0x6030` is 0; once it is set, entry 2
  starts the network session task directly, like Local Play but with mode 4 (C). That task then wants the
  console's online services (`NETSTART.md`), which we do not have.

**For decision 23**, the hooks this gives:

- Open the button: clear `menu + 0x261` after the menu loaded, or have bit `0x10` set in the play save.
  The netplay save's bytes are fixed (`SAVE.md`), so the first is the safe one.
- What it starts: case 2 of `main_menu_start_mode`. An override there can start our own screen instead of
  the terms and the session task. The scene to copy the shape from is any small menu (the VS menu, class
  `0x00502AE4`: two buttons and Back).
- A tenth, new entry would need a new button in the layout file (a part with its animations), a new id in
  three switches (picture, moves, dispatch) and a lock byte. Entry 2 is there and does nothing else.

The title's "touch the screen" already takes Start. (run)

### The main menu as one list, for the app (round 19, C unless marked)

Everything above still holds: the entry table (rows 1..9), the cursor byte `0x00526A00`, the moves
`0x002F2B08`, the lock bytes `menu + 0x260 + (row − 1)`. What was missing:

| Row | Button (bottom layout `mainmenu_under`) | Top picture | INFO line label | Locked / hidden |
|---|---|---|---|---|
| 1 | `dantuku_icon` | `dantuku_image01` | `ModeText_Dantuku` | – |
| 2 | `graon_icon` | `graon_image01` | `ModeText_Online` | locked while `menu + 0x261` (save flag `0x10` clear) |
| 3 | `vs_icon` | `vsbattle_image01` | `ModeText_Vsbattle` | – |
| 4 | `local_icon` | `local_image01` | `ModeText_Local` | – |
| 5 | `training_icon` | `training_image01` | `ModeText_Training` | – |
| 6 | `icon_shop` | `shop_image01` | `ModeText_Shop` | – |
| 7 | `icon_extra` | `extra_image01` | `ModeText_EX` | – |
| 8 | `icon_KOs` | `player_profile` (the records panel) | `ModeText_Senseki` | A does nothing (the update skips A on 8) |
| 9 | `icon_back` | – | none (the default case writes an empty label) | not reached by a direction; B or touch |

- **The rows' names are pictures, not text**: each button's name is drawn in the layout's own textures
  (`modeicon_dantuku01/02`, `modeicon_graon01/02`, …, `icon_shop01/02`, `icon_extra01/02`, `icon_KOs01/02`;
  `01` normal, `02` lit; `docs\formats\TEXT.md`, `mainmenu_under`). There is **no message id for a row's
  name**: the app needs its own names (decision on English: from our own words).
- **The description line** is `0x002F2F24` [`main_menu_info`]`(menu)`: it picks the label above by the
  cursor (`switch` on `0x00526A00`) and writes it into the top layout's pane `info_text_main`. The labels
  are in One Piece's message table (the same table the shop's `ModeText_Shop` is in). It is called when the
  menu comes up and when the cursor differs from the frame's start (`0x0018DB30`, `0x0018E59C`).
- **Rows count**: 8 the cursor can stand on plus Back. Order for one list: 1, 2, 3, 4, 5, 6, 7, 8, then Back.
- **How A works**: key 3 with the cursor on 1..7 plays `sys_002`, starts the leave animation; when it ends
  (`menu + 0x235` = 2) the update copies the cursor into `menu + 0x242` and `0x00224D6C` starts the mode.
  So **A acts on whatever row the cursor byte holds**: the app only has to get the cursor right.

**Driving the cursor from the app.** The update notices a new row only by comparing the cursor at the start
of its frame with the cursor after the keys (`local_70 != 0x00526A00`, `0x0018D1C4`): a row written into the
byte *between* frames is taken for A, but the top picture, the lit button and the INFO line stay on the old
row. Two ways, in order of preference:

1. **Override `main_menu_move` `0x002F2B08`** (decision 35, a leaf): Down → next of 1..8, Up → previous,
   skipping 2 while `menu + 0x261` is set; then its three writes (`menu + 0x240` = old row, the cursor,
   `sys_001`). The app sends Up / Down as keys and reads the cursor byte to light its own row. A touch on a
   row of the app's list = as many Up / Down as it takes, or (2).
2. **The app's chosen row**: keep a wanted row in our code; in the same override, on any direction write the
   wanted row instead. One injected key moves the cursor to any row with the picture and INFO following.

Not run (R). The lock byte must also be honoured by the app (do not move onto 2 while `menu + 0x261`).

### ARCADE, a row of ours, and what it drives (round 33; C = seen in a run)

The app's list of the main menu has two rows of ours under the game's eight: **ARCADE** (only in the player's
own game, not the launcher's) and **CONTROLS**. The game's cursor stays on row 8 while ours is on one of them:
Down from 8 is kept from the game, Up from the first of ours gives the cursor back (C). Ten rows keep the size
the rows had with nine (C, picture `work\opfg-runtime\seen\round33\main-menu-ten-rows.png`).

ARCADE's four modes are the game's own VS Battle, driven by the app (`arcade.rs` in Zakuro patch `0088`). What
that needed of the menus, all C:

| Step | What the app does | What the game does |
|---|---|---|
| Into VS Battle | writes the cursor byte `0x00526A00` = 3 between frames, presses A | A takes the row the byte holds (the top picture stays on the old row: covered by our card); the VS menu comes |
| The VS menu (class `0x00502AE4`) | Up, then A | "VS CPU: Normal" starts the character select |
| One select | in the select's closing after the Yes (step `+0x248` = 6) writes the team byte `+0x25A` = 1; keeps the first team's block `0x006825E4` (0x174 bytes) | goes on to the stage select, no select for the CPU |
| The stage select (`*0x00526A58`) | writes the row `+0x240` and the scroll `+0x241` (the stage is their sum, 0 to 14), the second team's block and the level word `0x005213BC`; presses A | the stage of the written row is loaded (C: the setup's stage word follows the two bytes) |
| The VERSUS screen | nothing | stands about 16 s unless A is pressed |
| After the fight | reads the winner (`om + 0x56DC8`) | the result screen (class `0x00503424`, object `*0x00526A20`): its pages take A or go on after 240 frames; its state `+0x23C` = 3 is the NEXT button, which only A presses; then the character select |
| The next fight | at the select's step 1: the kept team block, `+0x24E` = 1, the step = 2 | the select ends as after a commit: the stage select |
| Out | at the select's step 1: `+0x24E` = 0, the step = 2; then B on the VS menu, with the cursor byte = 8 written while the VS menu is up | the VS menu, then the main menu with its cursor on row 8 (C: the Records panel shows) |

**The pause menu of a VS fight** (C, picture `pause-menu-character-select-then-main-menu.png`): Character Select,
Title Screen, Main Menu, Resume, the cursor on Resume. Each of the first three asks "Your progress will not be
saved. …?" with OK and CANCEL, the cursor on CANCEL. Character Select leads to the select (step 0, empty),
Main Menu to the main menu with the cursor on VS Battle, Title Screen to the title.

**B on VS Battle's select** with nobody picked leads straight to the VS menu, no question (C).

## 3. The character select: the facts for a design

**Bottom layout** `battle_charselect_under`, 320 × 240 (origin in the middle, y up):

| Pane | Size | At | What |
|---|---|---|---|
| `list_bg` | 240 × 218 | 38, −6 | the paper behind the list |
| `character_list` | 230 × 170 | 34, −4 | the list: five rows of portrait, name, GP; a scroll bar |
| `tab_icons` (`tab_battle`, `tab_assist`) | 224 × 20 | 37, 90 | the two tabs, changed with L / R |
| `icon_underinfo` | 70 × 26 | −118, −14 | Info (X) |
| `pirates` | 74 × 38 | −117, −52 | Crew |
| `icon_back` | 56 × 34 | −126, −98 | Back (B) |
| `sort_01`, `tab_gp` | 64 × 54, 260 × 24 | −118, 53 and 30, −102 | sort and the GP row (not shown in the versus runs) |
| `pirates_select` | – | – | the crew list, in place of the fighter list |

**Top layout** `battle_charselect_top`, 400 × 240:

| Pane | Size | At | What |
|---|---|---|---|
| `charplate` | 320 × 192 | 0, 0 | **the three slots** |
| `title`, `text` | 400 × 30 | y 105 to 118 | "Character select", whose turn (1P / 2P / CPU) |
| `grandpower` | 400 × 30 | 0, −105 | the GRAND POWER bar with two two-digit numbers |
| `online_timelimit`, `top_text` | | | the timer of network play; the Info text |

So the top screen has 40 pixels free left and right of the slots, 24 above and below.

**The three slots** are the part layout `teamplate` (320 × 192): three columns of 102 × 186 at x = −104,
0, 104. A column holds one fighter picture (`battle_00`..`02`, 102 × 162) or two assist pictures
(`assist_left`, `_center`, `_right`), and over it the GP numbers and the label (`typeA` / `typeB`).

- What they read: **the nine plates**, s16 ids at `plates + 0x0C + i*2`, `plates = *(g_charsel + 0x240)`
  (`TEAMS.md`). `0x00301E78` [`charsel_plate_set`]`(data, charplate pane, plate, id, 0, 4)` puts an id's
  picture on a plate, `0x003025B0` [`charsel_plate_clear`] empties one; both are called from
  [`charsel_pick`] on every A.
- The two numbers of the GRAND POWER bar are the sums at `*0x00527D84 + 0x254` (assists) and `+ 0x252`
  (fighters), drawn as number pictures.
- The slots do not read the list or its cursor: they change only when a pick changes.

**The task and its state** (C; the cursor values run): scene class `0x0050325C`, run `0x0023849C`; it
calls `charsel_update` and, while that returns 0, `0x001B883C` (the list). In `g_charsel`: `+0x248` step,
`+0x249` cursor (the id of the list row's button; `0x11` for the first row, +1 per row), `+0x24C` which
list is shown (1 = fighters at the start; the other values were not checked), `+0x250` the pick
(`TEAMS.md`), `plates + 2` how far the list is scrolled.
Keys: Up / Down, A pick or take off, B back, X Info, L / R tab, Start done. Everything on the bottom
screen has a key; no touch is needed.

**Can the list be drawn on the top screen by the game itself?** Yes, by the field of section 1 (run). What
that gives and costs:

| Option | What the player sees | Cost | Open points |
|---|---|---|---|
| A. **We put the two pictures side by side** (the host shows the top screen and, next to it, the bottom screen or only its list part, 240 × 218) | slots at full size, list at full size, both the game's own drawing | no game change; the picture is 640 × 240 or 720 × 240, wider than 16:9, so bands above and below | which part of the bottom screen to cut; the same trick fits every menu |
| B. **The game draws the list on the top screen** (`+0x8C = 0`) and an override moves and shrinks the panes | one 400 × 240 picture | an override that writes pane positions and scales every frame (animations write them too); slots and list together are 550 wide, so one or both shrink to about 70 % | pane writes not tried (R); small text at 70 % |
| C. As B, without shrinking: the list over the slots | the list covers most of the slots | one write | the owner asked for the slots not to be covered |
| D. **We draw our own list** over the top screen from the game's data (ids of the rows, cursor, tab, GP) | any design | names and portraits must come from the game's files at run time (fonts, pictures), the list's content from `roster_list` | the most work; the look is ours, not the game's |
| E. The slots as the picture, the list shown only while it is used (the bottom screen takes over while Up / Down are pressed, the slots return after a pick) | one screen at a time | a rule in the host only | the player never sees both at once |

A mix is possible: B's field for the small parts (tabs, Info, Crew, Back fit into the 40-pixel margins
and the bars) with A for the list.

Not read: the Crew list (`pirates_select`), the Info page (`0x001B8DB8`), and the same screen in network
play (the timer and the second player's turn).

## 4. The character select and the stage select drawn by the runtime on the top picture (round 16)

For the play build, which today shows the bottom screen beside the top one in these two scenes. What the
runtime has to read to draw the lists itself, and what already drives them. (C) read, (run) seen in the
runs of section 3, (I), (R). Nothing new was run. Detect the scene by class (`SCREEN.md` section 1):
`0x0050325C` character select, `0x00503460` stage select.

### Character select (`g_charsel` = `*0x005269C8`, `plates` = `*(g_charsel + 0x240)`)

| Element | Where it lives | What drives it |
|---|---|---|
| **The list rows** | `plates + 0x20 + 4 * n`: `{u8 cost, u8 0, s16 id}`, written by `roster_list` `0x003013E8` (C, `TEAMS.md` section 7); the number of rows is its return value (not kept in a field we read: count rows until the list's end, (R) where the game keeps it) | rebuilt when the tab or the GP filter changes |
| **Scroll** | `plates + 2` (rows above the first one shown); five rows are shown (`character_list` pane, 230 × 170) | Up / Down past the edge |
| **The cursor** | `g_charsel + 0x249`: the button id of the row, `0x11` for the first row shown, + 1 per row (run) | Up / Down (keys 7 / 8) |
| **Number of rows** | `plates + 0` (run, round 18) | rebuilt with the list |
| **GP filter** (assists) | `plates + 5`: 0 all, 1 to 7 (run, round 18) | the filter button |
| **The two tabs** | **`plates + 7`**: 1 fighters, `0x10` assists (run, round 18). `g_charsel + 0x24C` is not the tab but which list is up: 1 the members, `0x10` the crews (after a touch on Crew) | L / R (keys `0xF` / `0x10`) |
| **The pick** (the three slots) | `g_charsel + 0x250`: five s16 ids, −1 empty (`TEAMS.md`); the nine plates at `plates + 0x0C + 2 i` | A on a row (pick or take off) |
| **Grand Power sums** | `*0x00527D84 + 0x252` (fighters), `+ 0x254` (assists), drawn as two two-digit numbers in the top bar | follow the pick |
| **Whose turn** | `g_charsel + 0x25A` (0 = team 0, 1 = the second team) and the step `+0x248` (`engine-charsel-flow.md`) | the select's own steps |
| **Info** | the `top_text` / Info panel; button `icon_underinfo` | X (key 5) |
| **Crew** | button `pirates`; the crew list `pirates_select` replaces the fighter list: rows `plates + 0` (3 on a save without crews), cursor `g_charsel + 0x249 − 0x62` (run, round 18; a made crew never seen) | touch only (run: the app gives Y as a touch at (42, 172)) |
| **Back** | button `icon_back` | B (key 4) |
| **Done** | "Go with these members?" (step 5): `plates + 0x6BC` = 1 with the cursor on Yes (run, round 18) | Start, then A / B |
| **Message box** (step 7) | the game's one message box (section 1), not only "leave?": also the no-fighter refusal and the clear-all question (run, round 18); its sentence's label at `0x0068AF24` (run, round 19) | A / B, Left / Right |

Names and portraits of a row: the list pane draws them from the row's id (`character_%02d` part layouts,
`0x002EC79C` / `0x002EF0A0`); a runtime-drawn list needs the names and portraits by id from the game's
files at run time (the formats session's tools) or a cut of the game's own drawing of the list pane.

**Everything has a key** except Crew (C for the keys listed; Crew touch only, run). So a runtime-drawn list needs no
touch: it only shows `plates + 0x20` rows from `plates + 2`, highlights the row `g_charsel + 0x249 − 0x11`,
the tab `plates + 7`, the two GP numbers, and leaves the input to the game.

### Stage select (`*0x00526A58`, class `0x00501B58`, update `0x001E9950`)

| Element | Where | What drives it |
|---|---|---|
| **The cursor row** | `+0x240`, 0..4: five rows shown | Up / Down (keys 7 / 8, with repeat); past row 4 or 0 the list scrolls |
| **Scroll** | `+0x241`; the stage under the cursor is `+0x240 + +0x241` | Up / Down at the edges |
| **The list** | 15 stages, a constant (`SAVE.md`); names and pictures from the stage files (`stage_list_draw` `0x0020A5E8`, the top picture of the chosen stage) | – |
| **Chosen** | `+0x251` = the stage index, `+0x23E` = row + 2 | A (key 3) or a touch on the row |
| **Backed out** | `+0x250 = 1` | B (key 4) |

Touch on a row moves the cursor there and chooses (C, the update's touch branch sets `+0x240` from the
touched button). With the pad alone the stage select is complete.

**The top picture's files (round 31, seen in the files and in a run).** The picture of a stage is two halves
of 186 x 190 in the layout archive `OPMenu/stageselect_top_LZ.bin` (`timg/<stage>_1.bflim`, `_2.bflim`; the
frame and the name are in them), laid side by side by `blyt/stageselect_top.bflyt` at x 14 to 386, y 29 to 219
of the top screen. Details and the cross battle's pictures: `CROSS.md`, "The pictures of the stage select".

**The cross mode (round 19, C).** The stage select has a cross mode, the byte **`+0x263`**:

- **What turns it on:** only the object's maker `0x0023EA08`, once, when the object is made. It writes 1 when
  `g_game_mode` (`0x006823C4`) is 4 or 5 **and** `0x00300BC8(net_session_get() + 0x268)` is true. That test
  is: the session's type byte, **`0x00666FFA`** (`g_net_session` `0x00666D70` + `0x268` + `0x22`), is 5
  or `0xF`. It is the same test that `roster_list` and `charsel_cost` use for the 99s. Nothing writes the
  byte later.
- **What it changes:**
  - the load step `0x001E8608` loads a third layout, `stageselect_texpac_LZ.bin`, which holds the Dragon
    Ball pictures (`+0x264` = 3 layouts instead of 2). So the byte must already be 1 when the load runs:
    writing it after the scene is up does not bring the pictures;
  - the list has 6 rows (`0x001E8FB0`: `+0x23F` = 6);
  - the names come from a second table, and the pictures from a second list.
- **The six stages, as stage ids 0..5** (the fight reads them with the cross flag from `0x00522BC4`,
  `CROSS.md`). The chosen index `+0x251` = row + scroll, 0..5, unchanged:

| Id | Stage | Name label (table `0x00526AC4`, from `0x001E8C0C`) | Pictures (`0x002D7E00`) |
|---|---|---|---|
| 0 | Sabaody (`shabondy`) | `Stage_Name_OP05` | `shabondy_1` / `_2.bflim`, layout `stageselect_top` |
| 1 | Skypiea (`skypia`) | `Stage_Name_OP08` | `skypia_1` / `_2` |
| 2 | Zou (`zou`) | `Stage_Name_OP12` | `zou_1` / `_2` |
| 3 | Dragon Ball's plain (`heichi`) | `Stage_Name_CROSS_BATTLE_01` | `DBZ_heiti_01` / `_02.bflim`, layout `stageselect_texpac` |
| 4 | Cell Games (`cellgame`) | `Stage_Name_CROSS_BATTLE_02` | `DBZ_cellgame_01` / `_02` |
| 5 | Wasteland (`kouya`) | `Stage_Name_CROSS_BATTLE_03` | `DBZ_kouya_01` / `_02` |

  (The plain list's names are `Stage_Name_OP01`..`OP15` from `0x00526A88`.)
- **Which data has the names** (F, the label hash of `grtx.py` checked against both games'
  `gr_johchu_jpn.pac`):
  - **One Piece's own table** (base and update) has all six labels above.
  - Dragon Ball's has none of them. Its own `Stage_NameExVs01`..`06` are in Dragon Ball's update table only,
    and One Piece's program never asks for them. So the runtime's list needs no Dragon Ball file. The English
    for the three `CROSS_BATTLE` labels is for formats-text, if its table lacks them.
- **Why the runtime sees the plain stages** (I): the byte was 0 when the object was made. In a cross session
  the type byte `0x00666FFA` was not 5 or `0xF` at the stage select's start, or the mode was not 4 / 5.
  - Check those two at the frame the stage select's scene appears (R).
  - The fix belongs where the session type is written (rollback's library), so the byte is right before the
    stage select is made. Writing `+0x263` after the object exists is too late for the pictures.
  - (R) whether something else rewrites the session's type between the character select and here.

### What the runtime needs, in short

- Read: the class of the scene; for the select `plates + 0`, `plates + 0x20`, `plates + 2`, `plates + 7`,
  `g_charsel + 0x249`, `+0x24C`, `+0x250`, `+0x25A`, `*0x00527D84 + 0x252` / `+0x254`; for the stage select `+0x240`, `+0x241`.
- Draw: five rows of the list (portrait, name, cost) with the cursor; the tabs; the GP numbers already on
  the top screen (`grandpower` pane); the stage list as five rows.
- Input: nothing new; every element above is driven by the pad presses listed.
- Or, without drawing: `+0x8C = 0` on the bottom layout object puts the game's own list over the top
  picture (run, section 1); the cost is covering the slots.

## 5. The gallery's character list and the item shop's list (round 18)

For lists drawn by the runtime beside the picture (runtime round 20's question). (C) read, (I) inferred,
(R) needs a run; nothing run.

### Extras and its pages (scene class `0x00501C00`)

- **Object** `*0x005270A8`, `0x33D0` bytes, class `0x0050454C`, made by `0x0041E630`, update `0x004309A8`.
- **Which page is up: byte `+0x243`.** The update dispatches on it:

  | `+0x243` | Page | Its update |
  |---|---|---|
  | 2 | Extras' top list (`EXTRA_INFO_TOP`) | `0x0041B0F8` |
  | 3..8 | Registration (`EXTRA_INFO_REGISTER`, team names) | `0x0042E548` |
  | 10..16 | **Gallery**: 10 its menu, **11 (`0xB`) the character list**, 12 the sound lists (BGM / SE / voice), 13..15 views | `0x00428EB8` |
  | `0x12` | Options (`EXTRA_INFO_OPTION`) | `0x0041D628` |
  | `0x14`..`0x16` | Data link (`EXTRA_INFO_DATALINK`) | `0x0041F644` |

  `+0x244` is the page to go back to and `+0x245` the page left, both written on a page change (`0x00428EB8`
  case 2). `+0x23E` is the page's own step: 0 build, 1 input, 2 leaving, 3 the fade.

### The gallery's character list (`+0x243` = `0xB`)

| Element | Where (C) |
|---|---|
| Entries | `*(obj + 0x2BC)`: an array of 102 records of 4 bytes, `{u8 cost (0: an empty row), u8, u16 id}`. It is filled by `0x00301398(obj, 0, 1, list)`, the same roster helper as the character select's (`TEAMS.md` section 7) |
| Number of rows | `obj + 0x250` (s32) |
| Scroll | `obj + 0x254` (s32): the first row shown; five rows are shown (`character_00`..`04` in `character_list`) |
| Cursor | `obj + 0x258` (s8), 0..4 on screen; the row under it is `+0x254 + +0x258` |
| Keys (`0x00284A48`) | Up / Down (keys 7 / 8) move one row and scroll at the edges; Left / Right (9 / 10) move five; A (3) shows the character (`0x0028468C`); B (4) goes back to the gallery's menu (`+0x244` = 10). The tabs `tab_battle` / `tab_assist` are touch buttons; which field holds the tab is (R) |
| Name of a row | drawn by `0x00286D70(obj, pane, …, "char_name", obj + 0x25C)` from the row's id, the same way the select draws its plates (`MENUS.md` section 4) |
| Info line | label `EXTRA_INFO_GALLERY_CHARACTER` |

### The item shop (scene class `0x00502A6C`)

- **Object** `*0x005269E4`, `0x278` bytes, class `0x00500D7C`. It is made by the scene's init `0x0022483C`;
  the update `0x0018AA6C` has steps at `+0x241` (0 build, 1 input, 3 the fade in).

| Element | Where (C) |
|---|---|
| Entries | `*(obj + 0x244)`: records of 4 bytes, `{u16 item id, u8 count owned, u8}`. The count is copied from the save's item list (`0x0066DBA8` + slot × `0x8000`, `0x180` records), and `'c'` (99) is the most |
| Number | `obj + 0x24C`: 50, or `0x93` (147) once save flag `0x100` of `0x00668BB4` is set. The ids are 0..49, then `0x6D` and up with a few gaps (`0x0018A55C`) |
| Cursor | `obj + 0x242`: the **button id** of the row, `0x17`..`0x1B` for the five rows shown; `+0x243` the previous one |
| Scroll | `obj + 0x250` (s16) |
| The entry under the cursor | `list + (+0x242 − 0x17 + +0x250) * 4`, kept in `obj + 0x248` while a purchase is under way |
| Price | `0x002F5174(obj, &entry)`, from a table object at `obj + 0x254` (I: a parameter file) by the id's range (< `0x32`, < `0x9E`, < `0x105`); 0 from `0x105` up |
| Money | `obj + 0x264`, copied from the save (`0x0066E1EC` + slot × `0x8000`) and written back on a purchase |
| Keys | the five-row list helper `0x00307608(&cursor, &previous, &scroll, count)`; A (3) buys, B (4) leaves (`icon_back`) |
| **Item names in the message table** | `0x002F51F8` builds the label from the id: **`EV_ITEM_%03d`** with id + 1 when bit 12 is clear, **`BT_ITEM_%03d`** with (id & `0xFFF`) + 1 when it is set. From `0x105` (event items) or `0x32` (battle items) up, the number restarts and `ITEM_ATTR_DLC` is appended. The shop's ids have bit 12 clear, so its names are `EV_ITEM_001`.. |
| Info and title | `ModeText_Shop`, the pane `info_text_main` |

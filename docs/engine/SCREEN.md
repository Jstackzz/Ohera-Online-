# One screen: what the app reads from memory

Binary: **`op-jp update`** (One Piece 1.1.0). (C) read in Ghidra, (I) inferred, (R) needs a run, **(run)**
= seen in a headless run on 2026-12-03 (versus CPU, team 0 = 2 fighters + 2 assists or 1 fighter + 4
assists, set by poking the fight setup at the stage select). Names in brackets are in
`tools\sig\addresses.tsv`. For decisions 30, 33 and 35.

## Short answer

- **Which scene is on screen** is the class of the task with priority `0x8000000` in the task list
  (section 1). A fight is on screen when that class is the battle scene and `g_battle_setup + 0x2A7C` is 1.
- **Facing** is `char + 0x19C8` of the fighter in play: **0 = faces right, 1 = faces left** (section 2).
- **Everything the cards show** is in the object manager and the characters block (section 3): life and
  full life per fighter, the fighter in play, a wait and its length per member, a cost per member, and one
  gauge of 7 points per team that the assists on the field use up.
- **The five zones** are the cards' places in pick order, not the select's columns (section 4):
  2 + 2 = fighter, fighter, two assists; 1 + 4 = fighter, two assists, two assists.

## 1. Which scene is on screen

Task list (C): `list = *(g_app + 4) + 4` (`g_app` = `*0x00523FD8` = `0x00684EB0`), first task
`*(list + 8)`. A task: `+0x00` class, `+0x04` next task, `+0x0C` id, `+0x10` priority, `+0x14` 0 = runs,
2 = to be deleted. The scene is the task whose priority is `0x8000000`; walk the list, its place changes
(13th to 16th in the runs). For one frame at a change there are two: the old one in step 9 and the new one
in step 0; take the last. A scene's step is `scene + 0x2C` (`scene_update_base`): 8 = running, 9 = leaving.

| Class (`*task`) | Scene | Seen |
|---|---|---|
| `0x00501AC0` | start of the program | (run) |
| `0x00501C3C` | logos, opening film, title ("touch the screen") | (run) |
| `0x00502AA8` | main menu | (run) |
| `0x00502AE4` | VS menu (against CPU: normal / crew) | (run) |
| `0x0050325C` | character select (both teams, also training) | (run) |
| `0x00503460` | stage select | (run) |
| `0x00501F44` | VERSUS screen and "Now Loading" | (run) |
| `0x00501A0C` | **battle scene** | (run) |
| `0x00503424` | result screen ([`result_scene_new`]) | (C) |
| `0x00503EC4` | terms of use of the online service (first press of Online) | (run) |
| `0x00500E34`, `0x00502A6C` | Build a Pirate Crew; item shop | (C) from the menu's dispatch, class (I) |

Other scenes (extras, records, the rooms of local play) have classes of their own that were not listed;
the walk still finds them, and anything that is not the battle scene is a menu.

In the fight (run, frames of run `em-a6`):

| What | Where | Values |
|---|---|---|
| The fight's objects exist | `g_battle_setup + 0x2A7C` = `0x00684E34` (u32) | 1 from the end of [`battle_scene_init`] to [`battle_scene_dtor`]; 0 during "Now Loading" |
| Object manager | `*0x0052419C` [`g_objmgr`] | 0 outside a fight |
| Phase | `objmgr + 0x56DB4` (u32) | 0 start, 2 intro, **3 fighting** |
| Pause menu open | `*(u8 *)(*0x005265D8 + 0x244)` [`g_pause_menu`] | 1 while the menu is shown; the object exists only in a fight |

- Battle scene steps: 1 to 7 loading (83 frames in the run), 8 from the frame the flag becomes 1. The
  intro (phase 2) began 453 frames later, the fight (phase 3) 616 frames later.
- **Rule for the layout**: fight layout when the scene's class is `0x00501A0C` and `0x00684E34` is 1; the
  menu layout otherwise.
- **The pause menu is on the bottom screen** (four entries: back to the character select, to the title, to
  the main menu, go on), and while it is open the top screen shows the list of moves, seven pages, L and R
  turn them. Start opens it and Start closes it; B does not. (run) So with one screen the bottom one has
  to be shown while `+0x244` is 1, or the menu drawn by us from `+0x246` (cursor, 3 = go on at the start).

## 2. Which way the player's fighter faces

`facing = *(u32 *)(char + 0x19C8)`: **0 = faces right, 1 = faces left**.

- `char` of the fighter in play of team `t`:
  `*(objmgr + 0x56D8C) + (t*5 + cur) * 0xF3E0`, `cur = *(s8 *)(objmgr + 0x57DEC + t)`.
  The local team is `net_role() − 1` in modes 4 and 5, else 0.
- (run) Team 0 starts with 0, team 1 with 1. When the two cross, each changes within about 50 frames, not
  in the same frame: a fighter turns when its state lets it.
- (C) It is the value the command reader works with: the command flags are two sets of `0x103` bytes at
  `char + 0xDA98`, and the fight picks the set with this field. So it is the right source for "forward" of
  a motion.
- (C) The 16-bit word holds the direction as it is on the pad (4 = left, 6 = right):
  [`battle_input_encode`] is only ever called with its mirror argument 0. Forward is 6 when facing is 0.
- Valid after the frame's `battle_frame`, like everything in section 3.

## 3. What the cards show

The cards are `0x004125B8` [`cards_init`] (builds the sprites; places below) and `0x00412180`
[`cards_update`] (every frame while `0x00684E34` is 1). They read exactly this (C), all checked (run):

`om = *0x0052419C`, `chars = *(om + 0x56D8C)`, team `t`, member `m` = 0..4: **fighters first, then
assists, in pick order**; `char(t, m) = chars + (t*5 + m) * 0xF3E0` (`0x002FBD2C` [`objmgr_char`];
`0x002FC080` [`objmgr_member`] goes through the table `om + 0x57E6E + t*5 + m`, s8 character index,
−1 = none, the same place in every run).

| What | Where | Notes |
|---|---|---|
| Number of fighters, assists | `om + 0x57DF0 + t*4`, `om + 0x57DF8 + t*4` (u32) | the same as the setup's counts |
| Ids | setup: fighters `0x006825F4 + t*0x174 + i*4`, assists `0x0068260C + t*0x174 + j*4`; counts s16 `0x0068262C`, `0x0068262E` (`+ t*0x174`) | fixed addresses, valid from the stage select's exit |
| Fighter in play | `om + 0x57DEC + t` (s8) | `+0x57DEE + t`: the one that left last |
| Life, full life | `char + 0x904`, `char + 0x908` (s32) | 10000 / 10000 at the start (run); the card prints the number and a bar |
| Cost (the "GP" number of a card) | `char + 0x1A79` (u8) | Luffy 9, Sanji 7, assists 1, 3, 4, 3 (run) |
| Wait of a member | `om + 0x57E18 + t*10 + m*2` (s16) | 0 = free. An assist gets its wait when it is called and the wait **counts down only after it has left the field**; a fighter gets 600 when it is switched out |
| Length of that wait | `om + 0x57E2C + t*10 + m*2` (s16) | for the bar `wait / length`. **Not set before the member's first wait** (old memory): use it only while the wait is above 0 |
| The member's own wait length | `char + 0x1A80` (u16) | 600 for the fighters, 700, 600, 1100, 1300 for the four assists run; `0x7FFF` = once a round |
| On the field or not | `char + 0x18` (u32) | 8 = not on the field; an assist is 1 while it is out (99 to 223 frames in the runs) |
| Team gauge | `om + 0x57EB8 + t` (s8) | **7 points a team.** Calling an assist takes its cost, and the cost comes back when the assist leaves (`0x001CB8F0` [`char_assist_left`]). So the costs of the assists on the field together are at most 7 |

**"Can this assist be called now"**, as the game decides it (C: step 5 of `objmgr_input_stage` and
`objmgr_assist_request`):

1. phase 3, the wait of the member is 0, and the assist is not on the field (`char + 0x18 == 8`);
2. the team gauge is at least the assist's cost (else the local player only hears a sound);
3. the fighter in play is in a state that allows it (flag `0x400` of `char + 0x1E8` clear, and more flags
   in the request). (run) Every call made while the fighter was being hit was refused, with an idle
   opponent every call came out in the frame after the touch.

For a HUD, 1 and 2 are what to show (ready / waiting with a bar / not enough gauge); 3 changes too fast to
draw. A switch needs the other fighter's wait 0 and flag `0x200` clear.

Not on the cards and not read: the picture of a fighter with no life left. (R)

**The name of a member, for its picture (C).** Two tables of pointers to short name codes:

| Ids | Table | Entry | Codes |
|---|---|---|---|
| assists 523..624 | `0x00523DF4` [`g_assist_names`], 102 entries | `*(0x00523DF4 + (id − 523)*4)` | four letters, lower case; all 102 are different, none is empty; the entry after the last is 0 |
| fighters 500..522 | `0x005239F8` [`g_fighter_names`], 23 entries | `*(0x005239F8 + (id − 500)*4)` | three letters, upper case |

The program itself reads both as one base plus `id*4` (`0x005235C8 + id*4` for an assist, `0x00523228 +
id*4` for a fighter) and always asks `id < 523` first. So **`table[id − 523]` at `0x00523DF4` is the
assist's name**, for every assist, not only the four seen in pictures. What the game builds from it:

- the fight's card `Bottom/op_char/char_A_%s.hip` (`0x0024B818`, and `battle_load_voice_files`), with
  `char_B_%s.hip` from the fighters' table for a fighter;
- the select's plate `char_A_%s.bflim` ([`charsel_plate_set`]), the VERSUS picture `char_VS_%s.bflim`
  (`0x00435800`), the crew picture `char_crew_%s.bflim` (`0x00170800`);
- the assist's files `sup_%s_img.pac`, `_scr`, `_pal`, `_col` and `se_%s.pac`
  ([`battle_load_fighter_files`]), where a fighter has `char_%s_…`.

A third table, `0x00523C5C`, holds the same 102 codes in upper case, entry for entry; nothing read here
needs it. On `op-jp base` the assists' table was not found by its signature; the fighters' one was.

**Which frame.** All of it is simulation state: written inside `objmgr_update`, held in the object manager
and the characters block, which the session's states and hashes cover. Read it after the last
`battle_frame` of a host frame and it matches the picture of that frame; after a correction it is the
corrected value. (I) nothing here is written by the draw half.

## 4. The five zones, and touch actions 1 to 5

Touch action `n` of the 16-bit word (bits 8 to 10) is key configuration byte `12 + n`, by default the pad
bit of zone `11 + n` (C: [`battle_input_encode`] takes the lowest one held; [`battle_input_decode`] is the
inverse). The fight tests the pad's **pressed** word, so an action counts in the frame it goes from 0 to
`n`; holding it does nothing more.

| Action | Zone | Pad bit | Place on the bottom screen |
|---|---|---|---|
| 1 | 12 | `0x100000` | card 1 (left), whole |
| 2 | 13 | `0x200000` | card 2 (middle), upper half |
| 3 | 14 | `0x400000` | card 2, lower half |
| 4 | 15 | `0x800000` | card 3 (right), upper half |
| 5 | 16 | `0x1000000` | card 3, lower half |

What each does, by team (C: fighter `i` on mask `0x100000`, `0x600000`, `0x1800000`; assist `j` on bit
`0x15 + j` with one fighter, `0x17 + j` with two or three):

| Team | Action 1 | Action 2 | Action 3 | Action 4 | Action 5 |
|---|---|---|---|---|---|
| 3 fighters | fighter 0 | fighter 1 | fighter 1 | fighter 2 | fighter 2 |
| 2 + 2 | fighter 0 | fighter 1 | fighter 1 | **assist 0** | **assist 1** |
| 2 + 1 | fighter 0 | fighter 1 | fighter 1 | assist 0 | nothing |
| 1 + 4 | fighter 0 (nothing to do) | **assist 0** | **assist 1** | **assist 2** | **assist 3** |
| 1 + 2 | fighter 0 | assist 0 | assist 1 | nothing | nothing |

- (run) 2 + 2, runs `em-a4`, `em-a2`: zone 15 called character 2 (assist 0, gauge 7 → 6), zone 16
  character 3 (assist 1, gauge 7 → 4), zones 13 and 14 each switched to fighter 1, zone 12 back to
  fighter 0 once its wait was over.
- (run `em-k3`, round 11) Luffy and Zoro, touches of 6 frames: card 2 with fighter 0 in play → fighter 1
  in play in the next frame, fighter 0's wait 600; card 2 again → nothing (its own card); card 1 with
  fighter 0's wait at 151 → nothing; card 1 fifty frames after the wait reached 0 → fighter 0 in play,
  fighter 1's wait 600; card 2 with that wait at 501 → nothing; card 2 with it at 0 → fighter 1 again. **A
  card is a place in the team, not "the other fighter"**: the button of a card whose fighter is in play
  does nothing, and the way back to fighter 0 is card 1 (action 1). An app button that should mean "the
  other one" sends action 1 when the card's own fighter is the one in play (`om + 0x57DEC + t`).
- (run) 1 + 4, runs `em-a5`, `em-a3`: zone 13 called character 1, zone 14 character 2, zone 15 character
  3, zone 16 character 4; zone 12 did nothing.
- "Fighter `i`" and "assist `j`" are the pick's order (`TEAMS.md`): fighters by the select's column, then
  the assists by plate 3, 4, 5, 6, 7, 8. The fight's cards are filled in that order, so **a card of the
  fight is not always the select's column**: one fighter in the select's middle column with assists left
  and right of it is, in the fight, fighter on card 1 and the assists on cards 2 and 3.
- A fighter's action on the fighter in play does nothing. A switch is asked before an assist: when both
  are pressed in one frame the switch wins.

So for decision 33, with `nf` fighters: the button of card 2 is action 2 (upper) / 3 (lower) when
`nf == 1`, else the switch to fighter 1 (2 or 3, the same); the button of card 3 is action 4 (upper) / 5
(lower) when `nf < 3`, else the switch to fighter 2.

## 5. For a wide screen: what draws the cut-in, the flash and READY's bands

Read in the program only; **partly answered**. (C) unless marked.

- **None of the three is a layout.** The fight makes no layout: [`battle_scene_init`] never calls
  [`layout_make`], and none of that function's 27 callers is fight code. The `.bflyt` layouts made for
  400 are the menus', the VERSUS screen's and the results'.
- **A super's cut-in is a sprite of the fighter's own set.** Each fighter has three packs:
  `char_<name>_img.pac` (file `0xB4 + slot`), `_vri.pac` (`0xE6 + slot`) and `_cti.pac`
  (`0xF0 + slot`); `battle_scene_init` joins the three into the member's one picture table
  (`objmgr + n*0x7DF0 + 0x3F4`). An assist has the first pack only. So the cut-in is an object of the
  fight, drawn by the same code as the fighters, from a picture of the fighter's set; no file is loaded
  when a super starts. (I) it is placed by the fighter's script; whether that place is in screen units
  or in the world's was not read. (R)
- **A full-screen picture stretched onto exactly 400 × 240 exists, but it is not the fight's.**
  `0x00248D78` [`fullscreen_picture_draw`] draws one picture (source 1280 × 768) onto the rectangle
  0,0 to 400,240 through the sprite quad `0x0030D498`, with an alpha that counts up and down; its class
  (`0x00503950`) is made by menu-side code. It is one of only two functions in the program that hold
  both 400.0 and 240.0.
- The other is `0x0040747C` [`draw_state_ctor`], the constructor of a draw-state object (class
  `0x00509BD0`) with the fields 240.0 and 400.0 side by side. (I) this is where the 2D drawing keeps
  "the top screen is 400 wide"; quads drawn in screen units would take their size from it.
- **Not found in the program: the Akuma Drive flash and READY's black bands** (READY's pictures were
  found later in the HUD's pack: section 6). No picture name, no full-screen
  rectangle of the fight's own was found for either; they are not layouts (first point). (I) both are
  objects of the fight like the cut-in (a flash is one white sprite, the bands two black ones), which
  would make them follow whatever the fight's sprite drawing does with a wider view. (R)

To settle it in one run each: widen the projection only and look at the three. A thing that keeps
400 units of width (centred or at the left) is drawn in screen units; a thing that grows with the
view goes through the fight's camera.

## 6. The button pictures a super shows, and READY's pictures (round 9)

Found in the game's files, not in the program: the names are inside the packs. (C) for what is in the
packs and who loads them, (I) for the rest; nothing here was run.

- **The fight's HUD is a script of its own** (the files call it the cockpit): `ETC\Cockpit.pac` (a
  script and its tables), `ETC\Cockpit_img.pac` (56 pictures) and `ETC\Cockpit_dynamicimg.pac` (11
  pictures); the update adds `…ExVs` copies of the three for the cross battle. The program makes the
  HUD's root object by name (`CockpitBaseOP` or `CockpitBaseCrossBattle`, in `0x001F2358` [`hud_make`] and
  `0x001F2370` [`hud_make_b`]); [`battle_load_fighter_files`] loads the packs (the dynamic one is file `0x10D`).
- **The button pictures are `JS_a.hip`, `JS_x.hip` and `JS_y.hip`** in `Cockpit_img.pac` (inside its
  `fullimg.pac`), each 128 × 128, each with a twin `JS_…_white.hip` (the flash when it is pressed, I),
  and one `JS_bar.hip`. There are exactly these three: no B, L or R picture.
- So they are HUD sprites, placed and shown by the HUD's script; the program holds no name of them.
  **To show the player's own buttons**: swap the three pictures (and the white twins) for others of the
  same size when the pack is loaded. Which picture stands for which fight function follows the key
  configuration's first four bytes (`CONTROLS.md`: Y, X, A, B by default); which function the script
  asks for with each picture was not read (R).
- **READY's pictures** are in `Cockpit_dynamicimg.pac`: `text_ready01`, `text_ready02`, `text_fight`,
  `text_ko`, `text_draw`, `text_lose` and two named `BT_Ready_10`, `BT_Ready_11` ((I) the bands behind
  the word). So READY and its bands are **HUD sprites of the same script**, not a layout and not a
  full-screen quad of the program's: they are placed in the HUD's own screen units (I), which is why
  section 5 found no rectangle for them. The Akuma Drive flash is still not found; the HUD pack has
  pictures named `haki_icon01`, `haki_icon02`, no full-screen one.

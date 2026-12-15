# Dragon Ball's two screens: what is on the bottom one, and how touch and pad share the menus

Binary `dbz-jp update` (1.6.0). Read from the code and the file names, **nothing was run** (round 13). (C) =
read in the code, (F) = from the file names of the packages, (I) = inferred, (R) = needs a run. One Piece's
counterpart is `SCREEN.md`. Addresses and our own words only; pane and file names are short identifiers.

## 1. Which screen each scene draws on (F, I)

Dragon Ball names its layouts by screen: **`_u` (upper) and `_l` (lower)**, and loads the pair together in
the scene's init (C: the names are in the init's strings). (I) that `_l` is the bottom screen: it is the
pattern of every pair, and the VERSUS screen, which has no bottom-screen part in One Piece either, has only
`_u`.

| Scene (class, `DBZ.md` section 4) | Top | Bottom |
|---|---|---|
| Title `0x004F4B80` | `tit_u1` | (none named) |
| Main menu `0x004F5B00` (round 14; `0x004F6048` is the extras menu, section 5) | `mainmenu_u` | `mainmenu_l` |
| Versus menus, local and online | `vsbattle_taiki_u`, `vsbattle_online_taiki_u` | `vsbattle_top_menu_l`, `vsbattle_online_menu_l`, `_search_l`, `_sakusei_l`, `vsbattle_kensaku_l` |
| Character select `0x004F61C8` | `charasere_u` | `charasele_l` (and `EXT_charasele_l` in the extras) |
| Stage select `0x004F67BC` | `StageSelect_u` | `StageSelect_l` |
| VERSUS `0x004F4F38` | `VS_u` | none |
| Result (online) `0x004F6774` | `VSBattle_online_result_u` | `VSBattle_online_result_l` |
| Item shop `0x004F5A88` | `ADV_itemshop_u` | `ADV_itemshop_l`, `ADV_item_l` |
| Continue `0x004F5AC4` | `GOV_u` | `GOV_l` |
| Staff roll `0x004F5FD0` | `STF_u` | `STF_l` |
| Adventure area select `0x004F6BBC` | `ADV_AreaSelect_u` | `ADV_AreaSelect_l` |
| Character collection `0x004F6DF4` | `ADV_CHS_list_u` | `ADV_CHS_select_l`, `ADV_CHS_list_l` |
| Fight | the fight | `fbt_menu_l` (I: the fight's bottom menu) and the cards |
| Records | | `tkb_senseki_l` |

So **Dragon Ball puts a part of every menu on the bottom screen**, as One Piece does with its `_under`
layouts (its character select loads `battle_charselect_top` and `_under`). (I, from the names; R to see
what each bottom layout holds.)

## 2. Touch (C)

The touch state is `*0x00512F9C` [`g_touch`]: `+0` x, `+4` y, `+0xC` held, `+0x18` bit 0 "touched this
frame". Four readers:

| Function | Answers |
|---|---|
| `0x002F53D8` | "touched this frame" (`+0x18 & 1`): **62 functions call it, the menu pages** |
| `0x002F7A60` | `+0x18 != 0`: 8 functions |
| `0x002C5A94(x0, x1, y0, y1)` | held inside a rectangle: 3 functions |
| `0x002E0034(x0, x1, y0, y1)` | held inside a rectangle (`touch_zone_test`, the same code as One Piece's): only `0x001C6CE8`, the fight's cards |
| `0x002CD604` | the pointer itself |

- The menu pages are objects (several have vtables at `0x004F39EC` .. `0x004F76B0`) that work on the layout
  manager `0x00512E64` [`g_layout_mgr`]: a page asks "touched this frame", then tests the touch against its
  own layout's panes (C for the first; (I) for the pane test, which goes through the layout manager's
  virtual calls and was not followed). **So a menu's touch zones are the panes of its `_l` layout**: their
  rectangles are in the layout files (not read; the files are the game's, read them on the PC, never into
  git).
- In the fight, touch is the cards' rectangles (`0x001C6CE8`, One Piece's `0x001DE9F8`), as in One Piece
  (`SCREEN.md` section 4).

## 3. The pad's part (C)

Of the 62 page functions that read "touched this frame", **57 also read the menu keys** (`menu_key_pressed`
`0x00307C08`, `menu_key_test` `0x002F4574`, `menu_key_mask` `0x00309424`): every menu can be worked with the
pad and with touch, the same page code taking whichever comes. The five that read touch only are
`0x001A1C74`, `0x00209B9C`, `0x00259910`, `0x002C5830`, `0x002F85AC` (`touch_buttons_update`, the fight).

The pages play three sounds by name for cursor, decide and cancel (I: `sys_01`, `sys_02`, `sys_03` in nearly
every page).

## 4. For the one-screen work

- Everything a Dragon Ball menu needs from the player comes through the pad already; touch is a second way
  in. (C, section 3.) A one-screen build can leave the bottom screen's menus to the pad, as for One Piece.
- What the bottom screen shows in a menu is the menu itself (its buttons), so a one-screen layout that hides
  the bottom screen loses what is selected, not only a picture (I). Showing the bottom screen beside the
  top, or drawing the `_l` layout over the top, are the two ways; which is the runtime's choice.
- Not read: the panes and their rectangles, each page's keys, the options screen (no `_l` layout with an
  options name was found; it may be a window, `OptionWindow`, inside the main menu's scene).

## 5. The menus in detail, for the one-screen work (round 14, C unless marked)

In the shape of One Piece's `MENUS.md`. Nothing run. **Correction**: `DBZ.md` section 4 called `0x004F6048`
the main menu (I); it is not. The main menu is the class **`0x004F5B00`** (its exit dispatches the eight
modes and the title, below); `0x004F6048` is a sub-menu reached from main menu entry 7 (its exits are the
staff roll, the QR reader, a character viewer in mode `0x15` and the class `0x004F4724`).

### The layout manager and the screen field

- `g_layout_mgr` `*0x00512E64` (as in One Piece) keeps its layout objects at `+0x0C`..`+0x10`. **In
  Dragon Ball they come from one fixed list of 78 archive names**, the table at `0x0051578C` (index 0
  `mainmenu_u`, 1 `mainmenu_l`, 2 `VSBattle_menu_l`, 7 `EXT_menu_main_l`, 13 `EXT_option_l`,
  14 `EXT_option2_l`, 15 `TKB_senseki_l`, 18 `FBT_menu_l`, 19 `VSBattle_top_menu_l`, …): the menu code asks
  for layout object *n* by this index (`*(*(mgr + 0x0C) + 4 n)`). (C for the reads below; that the
  manager's list follows the table one to one is (I) from the indices that match.)
- **A layout object's fields are One Piece's minus `0x10`**: `+0x4C` its buttons (`button_by_id(layout +
  0x4C, id)`), **`+0x7C` the screen it is drawn on (1 = bottom)**, `+0x80` loaded, `+0x81` takes touches,
  `+0x82` shown. (C: `layout_draw_bottom` `0x00410FDC` tests `+0x7C == 1`, `+0x80`, `+0x82` where One
  Piece's `0x004094C4` tests `+0x8C`, `+0x90`, `+0x92`.) So One Piece's trick (bottom layout drawn on the
  top screen by writing the field to 0, `MENUS.md` section 1, run there) is `+0x7C = 0` here: (R).

### Main menu: class `0x004F5B00`, object `*0x0051912C`

Object `0x336C` bytes, class (vtable) `0x004F39FC`, update **`0x0019E59C`** (vtable `+0x14`), built in the
scene's init `0x00227AD8`, the shell layouts loaded by `0x002D25C0` / `0x002D1A2C` (shared with four other
scenes). Its step is the byte `+0x23F` (0 open, 2 a 30-frame wait that puts the cursor back, 3 running).

- **The cursor is the byte `+0x23D`, 0..7, one list**: Down (key 8) +1 and 7 wraps to 0, Up (key 7) −1
  and 0 wraps to 7, with repeat (`menu_key_test`). There is no grid as in One Piece: a one-line Up/Down
  menu already. The list shows seven rows: entering 7 scrolls it to its second position and entering 0
  back (`*0x0067045C` = 0 / 1, `0x002F3BC8`); `0x002F3C64` (I: a slide on the touch screen) moves it too.
- **A** (key 3): when the entry's lock byte `+0x24A + cursor` is not 0, the choice `+0x23E` = cursor and the
  menu closes; locked: a refusal sound only. **B** (key 4): choice 8 (the title).
- **Touch** (`touch_pressed` and the touched button's id at `+0x48` of the layout's touched button
  `+0x5C`): ids 0..7 the entries (a touch on the selected one chooses it, on another one moves the cursor),
  8 back, **9 opens the records window** (layout 15, `TKB_senseki_l`, shown with `+0x82`, closed with A or a
  touch), 10 nothing.
- The buttons are in layout 1 (`mainmenu_l`, the bottom screen), ids 0..9.
- **On return** the cursor is put back from the setup's mode `*0x0067012C`: `0x16` or other 0, `0x12` 1,
  `0x13` 2, `0x1B` 3, 3 4, 4 or 5 5, `0x18` 6, `0x17` 7.

The exit `0x00227F08` (from `+0x23E`; descriptor → class through its factory, read with a script):

| Entry | Next scene | Mode written | Our reading |
|---|---|---|---|
| 0 | class `0x004F67F8` | – | (I) the story |
| 1 | `0x004F6BBC` (`ADV_AreaSelect`) | – | the adventure map |
| 2 | character select `0x004F61C8` | `g_game_mode` `0x13`, a name into the save manager | (I) a tournament |
| 3 | character select | `0x1B` | (I) another tournament form (`*0x00670410` decides the next scene after a fight) |
| 4 | **versus menu** `0x004F6E30` | setup mode `0xF` | Free Battle and Training (below) |
| 5 | `0x004F600C` (the local-wireless warning) | setup mode 5 | wireless and online versus |
| 6 | class `0x004F46E8` | – | not read |
| 7 | **extras menu** `0x004F6048` | setup mode `0xF` | staff roll, QR reader, viewer, options (below) |
| 8 | the title `0x004F4B80` | `*0x0067042C = 1` | back |

### Versus menu: class `0x004F6E30`, object `*0x005190D0`

Object built by `0x0021F658` (class `0x004F58B4`), update `0x0021F4BC`, input `0x0021EDEC`, layout 18
(`FBT_menu_l`). **Cursor `+0x240`, 0..1** (Down +1, Up −1, both wrap; `+0x241` the previous one); A: choice
`+0x242` = cursor; B or the Back button (id 2): `0xFF`. Exit `0x002593F4`: 0 → mode 3 (Free Battle), 1 →
mode `0xB` (Training), both to the character select `0x004F61C8`; `0xFF` → the main menu with setup mode 3
(so its cursor comes back on entry 4).

### Character select: class `0x004F61C8`, object `*0x00519000`

Object `0x488` bytes, class `0x004F462C`, update **`0x001D59CC`** (`0x1C34` bytes; **no One Piece
counterpart**: Dragon Ball's select is its own code, so nothing of `engine-charsel-flow.md` carries over by
address). Scene run `0x00242558`. Step byte `+0x244`.

- The list: Up / Down (keys 7 / 8, with repeat) move the row `+0x246` (rows 1..6 on screen) and scroll
  `+0x248` (s16); the number of entries is `+0x388`. A on a row in range picks.
- Left / Right (keys 9 / 10) step **`+0x252`, 0..7 with wrap**: (I) eight tabs of the list; touch buttons
  `0x16`..`0x1C` set it to 1..7 and `0x1D` to 0.
- B (key 4) back; X (key 5) and L / R (keys `0xF` / `0x10`) call `0x002DB630` (a window, (I)); `+0x24A` is a
  0 / 1 toggle the list reads (I: fighters or assists).
- **Two teams in one object, as in One Piece**: in modes 3 and `0xB` the scene run restarts the select
  (`0x001D2DF0`, then the object's virtual `+0x1C`) for the second team; `+0x3B4` is the team being picked.
  In modes 4 / 5 the run waits for the other side instead (`net_dialog`, `0x002C86C8`).
- Layouts: `charasere_u` (top) and `charasele_l` (bottom); the list and its tabs are on the bottom (I, from
  the touch ids being the bottom layout's buttons).

### Options

The options are two bottom layouts of the extras group, `EXT_option_l` and `EXT_option2_l` (table indices
13, 14). The extras menu is `0x004F6048` (object `*0x00519070`, choice byte `+0x241`: −1 back to the main
menu, 1 class `0x004F4724`, 2 the viewer in mode `0x15`, 3 the staff roll, 4 the QR reader). (I) the
options are class `0x004F4724` (object `*0x005193A0`, class `0x004F39B4`, update `0x0019B144`, seven
layouts made); its update and keys were not read.

### For the runtime

- Every menu read here is complete with the pad (C): Up / Down lists, A, B; the main menu and the versus
  menu are already one-line lists. Touch adds only the records window (main menu id 9) and direct taps.
- To draw a menu on one screen the choices are One Piece's (`MENUS.md` section 3): show both screens side by
  side, or move the bottom layout to the top with `+0x7C = 0` (R) and place it. What to watch per menu:
  main menu `*(0x0051912C) + 0x23D`; versus menu `*(0x005190D0) + 0x240`; character select
  `*(0x00519000) + 0x246`, `+0x248`, `+0x252`, `+0x3B4`; the scene by class as in `SCREEN.md` section 1.
- Not read: the pane rectangles (in the layout files), class `0x004F67F8`, `0x004F46E8`, the options' update,
  the select's pick and commit (where the team is written; `TEAMS.md` has One Piece's).

## 6. The fight's touch zones and the card / assist controls (round 15, C)

**The same as One Piece's, by the same code**: the button mapping the One Piece port has (`SCREEN.md`
section 4) works for Dragon Ball's own program unchanged.

- The device update `0x001C6CE8` (One Piece `0x001DE9F8`) is the same function, word for word (`map-dbz.tsv`:
  same, 100): the five zones are the same rectangles on the bottom screen, tested with `touch_zone_test`
  `0x002E0034` (x0, x1, y0, y1): card 1 `6..110 × 30..190` → `0x1000`; card 2 upper `110..214 × 30..110` →
  `0x2000`, lower `110..214 × 110..190` → `0x4000`; card 3 upper `214..318 × 30..110` → `0x8000`, lower
  `214..318 × 110..190` → `0x10000`. These become the pad bits of zones 12..16 and touch actions 1..5 as in
  One Piece (`battle_input_encode` `0x001FB7BC` and `battle_input_decode` `0x002ED138` are the same code).
- What an action does, by team, is `objmgr_input_stage` `0x002475D4` (One Piece `0x002449E4`): the same
  code but for its addresses. Fighter `i` on masks `0x100000`, `0x600000`, `0x1800000`; assist `j` on bit
  `0x15 + j` with one fighter, `0x17 + j` with two or three; a switch is taken before an assist. So the table
  of `SCREEN.md` section 4 (3 fighters, 2 + 2, 2 + 1, 1 + 4, 1 + 2) holds for Dragon Ball.
- What differs is behind the request, not the controls: `objmgr_switch_request` `0x00243788` and
  `objmgr_assist_request` `0x00243C60` scale the wait after a switch or an assist by other rules than One
  Piece's (`DBZ-RULES.md`, round 15). The cards' drawing (`cards_update` `0x00418C18`, 65 % alike) was not
  compared.

## 7. Dragon Ball's character select drawn by the runtime on the top picture (round 16)

As `MENUS.md` section 4 does for One Piece. Object `*0x00519000`, update `0x001D59CC` (section 5). (C) read
in the update, (I), (R). Nothing run.

| Element | Where it lives | What drives it |
|---|---|---|
| **The list** | entries at `obj + 0x274 + 2 * index` (one byte used each); **the id is that byte when `+0x24A == 0` (the fighters' list) and byte + `0x19` when `+0x24A == 1` (the assists' list)** (C); number of entries `+0x388` | built by `0x002DD490` / `0x002DDA1C` when the list or tab changes |
| **Scroll and cursor** | the entry under the cursor is `+0x248` (s16, scroll) `+ +0x246` (s16, row 1..6) `− 1` | Up / Down (keys 7 / 8, with repeat) |
| **Fighters / assists** | `+0x24A` (0 / 1) | toggled by the update (the branch at its toggle; key not pinned: (R)) |
| **Tabs** | `+0x252`, 0..7 | Left / Right (keys 9 / 10, wrap); touch buttons `0x16`..`0x1D` |
| **The pick** | **five s16 slots `obj + 0x38C`..`+0x394`** (−1 empty), filled in pick order (round 18, below); `+0x396` = members picked (at most 5), `+0x397` = fighters among them, `+0x3A5` = the cost sum | A on an entry (`0x001D329C(obj, id)`) |
| **Whose team** | `+0x3B4` (0, then 1 in modes 3 / `0xB`) | the scene run `0x00242558` |
| **Window** | `0x002DB630` (I: the info or the form window) | X (key 5), L / R (keys `0xF` / `0x10`). (Corrected in round 18: `+0x397` is the fighters' count, not this window's state) |
| **Back** | | B (key 4) |

- Every element has a pad key; touch is a second way in (section 3).
- Not read: the team's cost rule (Dragon Ball's shapes: up to
  three fighters, `(3 − fighters) * 2` assists, as the rollback tests use), the panes' rectangles of
  `charasele_l`, the portraits by id (Dragon Ball's own files, `CS_g_<CODE>_EX.bflim` and the like).
- Without drawing: the bottom layout object's `+0x7C = 0` puts the game's own list on the top picture (R,
  section 5).

### Where the pick is kept before OK (round 18, C)

The counterpart of One Piece's five slots at `g_charsel + 0x250`:

- **`obj + 0x38C + 2 * i`, i = 0..4**: s16 ids in the order picked, fighters and assists mixed, −1 empty.
  - A fighter is 0..24, or **200..224 for its EX form** (id + 200).
  - An assist is `0x19`..`0x9A`, already offset (the list's byte + `0x19`).
- `0x001D329C(obj, id)` writes the first empty slot and adds to the counts: `+0x396` (all), `+0x397`
  (fighters), `+0x3A5` (the cost sum, the entry's second byte).
- The slots are cleared to −1 (and the counts to 0) when the select starts and when a team is reset or
  taken back: `0x001D3480`, `0x001D40F4`.
- **The commit is `0x001D5670`**, called by the scene's run `0x00242558`: it reads the five slots and splits
  them into fighters and assists. Then, for team `T = obj + 0x3B4`:
  - fighters go into `0x00670118 + (T × 0x1A + 0x91 + i) × 4`, with id − 200 for an EX form;
  - the EX flag byte goes at `0x00670118 + T × 0x68 + 0x25C + i`;
  - the assists go in the words from `+0x98`.
  - In mode `0x14` with `+0x268` set, it also writes them into the record at `0x002DB938()`.
- **For a pick clock that runs out:** the half-built team is the non-empty slots at `+0x38C`. To end the
  pick, fill the slots the rule still allows (the shapes: at most 3 fighters, `(3 − fighters) * 2`
  assists; (I) one fighter at least) and let the game's OK path commit them. Or, if nothing is picked,
  write one id into slot 0 with `+0x396` = `+0x397` = 1 before the commit (I: the cost sum `+0x3A5` only
  feeds the display and the limit check).

## 8. Where the text of the run-time text boxes comes from (round 17)

For the formats-text session. These are the panes that are still Japanese in the English build, plus two faults.
No game text is quoted below: strings are named by message label or by address.

### The lookup by label (C)

- `0x002F8974` [`msg_open`] and `0x002F8798` [`msg_copy`] are the game's label lookup. The caller fills a
  record `{+0 = 0x00685B44 (the message table holder), +0x11C = label, +0x1F0 = id or −1}`. With −1, the id is
  the hash `h = h*0x89 + byte` over the label (`0x0032D068`, the same hash as `tools/formats/grtx.py`). The
  sorted `{id, string}` table is at `*(holder) + 0x13F8`, with its count at `+0x13E8`.
- A label that is not in the table is drawn as the label itself, in Latin letters.
- `msg_copy` turns `^n` into CR LF and `^d` into `%d`.

### Two ways the two games fill a text pane

- **The US game has a pass at layout load that the Japanese game lacks (C).** The US layout load
  `0x0023BADC` collects up to 64 panes that carry user data named `LocalizeID`. For each one it sets the
  pane's text from the message whose label is that user data (`0x00235F88`).
- The Japanese 1.6.0 layout load `0x002FBF8C` is the same function without that pass, and `LocalizeID`
  occurs nowhere in the Japanese `code.bin`.
- So in the US game 128 panes in 39 layouts take their words from the message table when the layout is
  loaded. In the Japanese game the same panes show whatever text the layout file holds.
- This is why the US layouts still hold Japanese default text in these panes, and why no message string
  matched them word for word. Each such US pane names its label.
- **This includes the two dialogue buttons.** They are not `button_L.bflyt`'s own text box. They are part
  overrides inside `STR_kaiwa_l.bflyt`: its `prt1` sections `Parts_00` and `Parts_01` each carry a `txt1`
  for `TextBox_00`. In the US layout they carry `LocalizeID` = `STLD_SKIP` and `STLD_NEXT`. Both labels are
  in the Japanese table too.
- The story select's heading pane (`STR_Select_u` `TextBox_00`) is `ZS_Name`.
- The main menu's description panes are `GAMEMODE_01`..`_07`. **Careful:** the Japanese `mainmenu_u` has 8
  such panes against the US 7, because 1.6.0 added a row. Match them by text, as formats-text already does,
  not by pane name.
- The whole list (US arc, bflyt, pane, label; whether the Japanese layout has the pane; whether the label is
  in the Japanese table; English length against the Japanese pane's buffer) is in the shared note
  `engine-dbz-runtime-text.md`.
- **Two ways to make the Japanese build English:**
  1. **At build time:** for each listed pane, lay the English message of its label into the Japanese
     layout's text, including the `txt1` inside `prt1` overrides. Raise the text box's buffer
     (`txt1 + 8 + 0x4C`, in bytes) where the English is longer: 76 of the 128 panes need it; 6 more have no Japanese pane of that name.
  2. **At run time:** an override after `0x002FBF8C` that does the US pass, using the game's own lookup
     above.

  The first needs no code.

### The story select: saga rows and scenario rows (C)

- Story select: class `0x004F67F8`, object `*0x005191DC`, vtable `0x004F4A28`, load `0x001E5828`,
  update `0x001E6420`.
- Top layout `STR_Select_u` (layout name `0x0051A940`); bottom layout `STR_Scenario_l` (`0x0051A93C`).
- `0x001E5168` fills the top panes. `0x002D4E78` fills the bottom list rows.
- **The saga names and scenario names in the Japanese game are wide strings inside `code.bin`, not
  messages.** Two pointer tables in `.data`:
  - `0x00519204` + 4 × saga (7 entries, saga 0..6) → saga name. It goes to the top `SS_c01` /
    `TextBox_02` in scenario mode, and to the bottom saga rows `slot%02d` / `TextBox_00`.
  - `0x00519220` + 4 × k (11 entries) → scenario label. It goes to the top `TextBox_03` and the bottom rows
    `01_%02d` / `title`, with k = scenario + 1, or k = scenario when the saga is 6.
  - The strings themselves are at `0x00508FA4`..`0x005090B0`.
  - The message table does not hold them as text, and no file does. That is why neither the message table
    nor `Static.pac` matched them.
- **The US game does the same with labels:**
  - It builds `StoryName_<saga+1>` (two digits) and `ZS_Scenario_Select_<k>` (two digits) from a label
    table (`0x00371450 + 0xA4` / `+ 0xC0` in the US `code.bin`).
  - It then sets the pane from the message table.
  - Both label sets are in the Japanese table as well (checked: `StoryName_01`..`_07`,
    `ZS_Scenario_Select_00`..`_10`).
- **Fix (run time, small):** once the message table is loaded, write into the 18 pointers the addresses of
  the table's own strings for those labels:
  - `0x00519204 + 4s` ← `StoryName_<s+1>`;
  - `0x00519220 + 4k` ← `ZS_Scenario_Select_<k>`.

  The game then draws the build's English everywhere these rows appear. A hook on the story select's
  init `0x0024F004` (or its load `0x001E5828`) is early enough (I).

  The table's strings are in the heap and are not moved while the game runs (I). The data words are
  writable `.data`.
- **Room in the panes:**
  - The load gives `TextBox_01` and `TextBox_02` a buffer of 16 letters (`vt[0x58](pane, 0x10)`).
  - The US English saga names have 8 to 12 letters; the scenario labels have 11, against `TextBox_03`'s
    32-byte layout buffer and the bottom `title`'s 32 bytes. All fit.
  - The Japanese `STR_Select_u` boxes are narrower than the US ones: `TextBox_00` 60 against 84,
    `TextBox_01` 88 against 150, `TextBox_02` 152 against 180. Lay the US widths in (`bflyt.set_widths`).
  - The saga name in the top `TextBox_01` is squeezed to 75 % width for saga 0 only, in the Japanese code.
    The US code squeezes to 90 % any name longer than 13 letters, and sizes the buffer to the string.

### The story select's line: a ticker (C)

- `0x002DB948` [`ticker_set`]`(ticker, pane, text1, text2)`:
  - sizes the pane's buffer to the strings' length and sets them;
  - puts the pane's x (`pane + 0x1C`) at `+W`, where `W` = the pane's width (`pane + 0x3C`);
  - keeps the speed from `s0`: 1.0 pixel per frame at all five places that call it.
- `0x002DB770` [`ticker_step`]`(ticker)`, every frame: x −= speed. When x ≤ −W, x = W.
- **The run is set by the box width, not by the text width.**
- Users of the ticker:
  - the story select's `INFO_00` / `TextBox_00`, `StorySelect_<saga+1>` (two digits), ticker at
    `obj + 0x2D8`, from `0x001E5028` / `0x001E5168`;
  - the stage select (`Stage_Select`, `obj + 0x2E4`, `0x001E2FDC`);
  - the area select (`0x002042E0`);
  - the character select (`CharSelect_SelectChar%dP` plus a second string, `obj + 0x424`, `0x001D48A8`).
- The `INFO` box is 409 wide (type 13 × 15). By my reckoning from the fonts' advance widths, the US English
  of `StorySelect_01`..`_07` is 337 to 392 px in the Japanese layout font and 295 to 340 px in the US one,
  so it is narrower than the box in both (I). The ticker alone therefore does not show a line twice.
- What the harness saw ("two pieces of itself at once") needs a frame-by-frame look (R).
- Things to rule out first:
  - a second pane holding the same text: the `INFO` part's own default text, if the build laid English
    there too;
  - a line break inside the string: there is none, checked;
  - the text box breaking its line at its width (next part).

### The main menu's description line, and why words break (C / I)

- The main menu's code (class `0x004F5B00` and the functions it calls) sets no text pane.
- Its top description panes `mainmenu_u` `TextBox_01`..`_08` show the layout's own text.
- The one exception is `TextBox_05`. The versus menu (`0x0021EDEC`, `0x0021F2C4`; `0x002593F4` on entry)
  sets it through `0x002C8DBC` to `GAMEMODE_04` or `GAMEMODE_04B` by its cursor `+0x240`, after sizing its
  buffer to **64 letters**. The US English `GAMEMODE_04` has 66: its last two letters are cut (I).
- **The box and the type are the same in both games:** 349 × 31, type 12.8 × 15.8, the font named
  `FOT-NewRodinProDB.bffnt`. **The font file is not:**
  - The Japanese one (`layout/`, 19 high, 17 wide) draws Latin letters about 1.15 to 1.25 times wider at
    the same type size than the US one (`layout/font/`, 26 high, 21 wide).
  - Measured by advance widths: US English `GAMEMODE_01`, `_04`, `_06` and `_07` have a line of 347 to
    375 px in the Japanese font against 305 to 328 px in the US font.
  - A line wider than the box is broken at the box's width, at any letter (I: the layout library's width
    limit; it matches the break seen).
- **Fixes** (formats-text's choice):
  - break the English lines by measuring them in the Japanese font (`bffnt.widths`, scale = type width /
    font width);
  - or lower the box's type size by about a fifth.
- The US font cannot simply replace the Japanese one: it lacks 883 of the Japanese font's 1,276
  characters.

## 9. The options screen (round 17, lean read)

Class `0x004F4724`, object `*0x005193A0`, update `0x0019B144`. (C) unless marked; nothing run. Only the
fields a runtime-drawn list needs; what each page sets was not read.

| Field | What |
|---|---|
| `+0x244` | step: 0 fade in, 1 / 2 the opening (30 frames), **3 taking input**, 4 leaving (`0x00198CDC` decides whether to leave the scene) |
| `+0x245` | the page: 0 and 1 are handled by `0x001990A0`, 2 by `0x00199B14` (a page of its own, with more fields: `+0x24C`, `+0x266`..`+0x26E`; not read) |
| `+0x246` | **the cursor** (s16). Page 0 has 3 rows, page 1 has 2. Up (key 7) / Down (key 8) move with wrap. Page 0 is drawn from layout index 1, the other pages from index 2 (pane `Parts_%02d`) |
| `+0x248` | the choice (s16): the cursor on A (key 3), −1 on B (key 4) or a touch on the back button |
| `+0x235` | 0 input, 1 chosen (the sound plays), 2 acted on by the update's step 3 |
| `+0x250`..`+0x262` | page 0: ten halfwords copied on each move from a table at `0x00691518` + row × `0x1C` (I: the preview of the chosen row's setting), drawn by `0x002F3E5C` |
| `+0x265` | set when page 1's row 1 is chosen (I: a yes on a confirmation) |

- Sounds: `sys_01` move, `sys_02` choose, `sys_03` back.
- Back (−1) on page 0 leaves the screen. Any other choice changes page through step 4 (I: `0x002F84A0(obj,
  2, 30, …)` is a page fade).
- Like the main menu (`DBZ-NET.md` section 8), the list can be drawn by the runtime from `+0x245` / `+0x246`
  with the game's own keys, or the bottom layouts moved to the top with `+0x7C = 0` (section 5).

## 10. Dragon Ball's fight for what One Piece's already has: wide, HUD, cards (round 19)

Binary `dbz-jp update` 1.6.0. (C) read, (I) inferred, (R) needs a run; nothing run. The app's code was read
(`external\zakuro\crates\zakuro\src`, `hud.rs`, `scene.rs`, `lib.rs`; read only).

### (a) The wide fight: one address

The wide view changes no byte of the game (`RUNTIME.md`, round 11): the GPU squeezes the top screen's draws,
and the app turns it on when the scene is the fight, the fight's objects exist and the pause menu is not up.
No camera, projection, culling or stage limit of the game is touched in One Piece, so **Dragon Ball needs no
counterpart of those either**. What it needs is the three tests, in Dragon Ball's addresses:

| Test | One Piece | Dragon Ball | How sure |
|---|---|---|---|
| Scene is the fight | class `0x00501A0C` | class `0x004F4504` (the app has it, `DB_BATTLE`) | C |
| **The fight's objects exist** | `0x00684E34` = `g_battle_setup + 0x2A7C`, 1 from `battle_scene_init` to its dtor | **`0x00672980`** = `g_battle_setup` `0x00670118` + `0x2868`: written 1 at the end of the fight scene's init `0x001C3FD0` (`0x001C4FB0`, the same `mov r0,#1; str` as One Piece's `0x001DCE70`), 0 in its dtor `0x001C693C` | C |
| Pause menu up | `*(u8 *)(*0x005265D8 + 0x244)` | `*(u8 *)(*0x00518C24 + 0x244)` (the app has it); cursor `+0x246` in both | C (`pause_set` `0x002FE8F8` reads and clears `+0x244` as One Piece's does) |

**Why Dragon Ball's fight stays 5:3 today (C, the app's code):** `lib.rs` reads `hud::FIGHT_ON`
(`0x00684E34`) only when `scene.known()`, which is One Piece alone; for Dragon Ball `fight_on` is always
false, so `scene::wide` never turns the view on. Reading `0x00672980` for Dragon Ball there (and in
`hud::dragon_ball`, which today stands in with "object manager pointer ≠ 0") is the whole change. (R) the
fade's cover rule (a quad wider than the view) for Dragon Ball's fades, and the cut-in and READY's bands:
the same functions draw them (`fullscreen_picture_draw` `0x0024DC8C`, `draw_state_ctor` `0x0040F6A4`, both
the same code as One Piece's), so the same look is expected (I).

### (b) The HUD: what ours reads, in Dragon Ball

The object manager, the characters and their fields are One Piece's, offset for offset: `cards_update`
`0x00418C18` reads the same offsets as One Piece's `0x00412180` (`om + 0x57DF0`, `+0x57DF8`, `+0x57E18`,
`+0x57E2C`, `char + 0x904`, `+0x908`, `+0x1A79`), and `objmgr_char` `0x002FA740` / `objmgr_member`
`0x002FAA94` are the same code (`chars = *(om + 0x56D8C)`, `0xF3E0` a member, table `om + 0x57E6E`). (C)

| What | Dragon Ball | Note |
|---|---|---|
| Object manager | `*0x0051670C` | 0 outside a fight |
| Phase | `om + 0x56DB4` | (I) same head as One Piece (`DBZ-NET.md`) |
| Fighter in play, counts, waits, wait lengths | `om + 0x57DEC`, `+0x57DF0`, `+0x57DF8`, `+0x57E18`, `+0x57E2C` | C |
| Team gauge | `om + 0x57EB8` (7 a team) | C for One Piece's writers; Dragon Ball's assist request uses it (`DBZ-RULES.md`) |
| Life, full life, cost, own wait, on field, facing | `char + 0x904`, `+0x908`, `+0x1A79`, `+0x1A80`, `+0x18`, `+0x19C8` | C for the first three (cards), I for the rest |
| Team ids | fighters `0x0067035C + T*0x68` (u32 ×3, EX id − 200), assists `0x00670378 + T*0x68` | C (round 18); the app has them |
| Names for faces | fighters `0x00515A54 + id*4`, assists `0x00515B90 + (id − 0x19)*4` (three-letter codes) | C (round 18, `SAVE.md`) |

All of this is already in `hud.rs` (`dragon_ball`), except the fight flag above. **The timer** is not read
by our HUD in One Piece (the game's bars draw it), so it is not mapped here.

**The game's own HUD** is not a layout: it is the cockpit script (`ETC\Cockpit.pac` and its pictures), started
by name by `0x0032A980(0x00691678, name, 0)` (One Piece `0x0032E35C(0x00697058, …)`) from the fight's step
function `0x001DBD88` (One Piece `0x001F2370`). Dragon Ball's root is **`CockpitBase15`**, or
`CockpitBaseCrossBattle` when the word `0x00672914` is not 0 (I: Dragon Ball's cross flag, setup `+0x27FC`).
In One Piece the app keeps the game's bars and lays ours under them; to do the same in Dragon Ball nothing is
hidden. To hide them, skip those calls (four places in `0x001DBD88`) (R: what else waits on the cockpit).

### (c) The card buttons

Answered in section 6: the touch reaches the fight through the device update `0x001C6CE8`, the same code as
One Piece's `0x001DE9F8` (five zones, pad bits `0x1000`..`0x10000`), then `battle_input_encode` and
`objmgr_input_stage` `0x002475D4`. The app's card buttons work by setting those touch bits (or zones 12..16)
exactly as for One Piece; nothing differs. (C)

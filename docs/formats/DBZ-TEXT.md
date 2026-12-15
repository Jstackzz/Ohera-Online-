# Dragon Ball Z: Extreme Butoden JP 1.6.0 in English from the USA dump

The plan (`docs\TARGETS.md`): run the Japanese game at 1.6.0 (`dbz-jp\base` + `dbz-jp\update`) in English, taken
from the owner's USA 1.0 dump (`dbz-usa\base`) at build time. This page says what lines up and what does not.
Everything here was read from the dumps on the owner's PC on 2026-12-04 with the tools in `tools\formats\`
(**checked**) unless marked **inferred**. Nothing of either game is in git.

## 1. What the USA game has that the JP game lacks

The USA RomFS is the JP 1.0 RomFS plus language files (checked: file lists compared). Leaving out French, German,
Italian and Spanish:

| USA file(s) | JP file it stands for | What |
|---|---|---|
| `gr\gr_johchu_eng.pac` | `gr\gr_johchu_jpn.pac` | the message table (GRTX), 1755 strings |
| `Story\Text\eng\storytext_*.pac` (17) | `Story\Text\jpn\storytext_*.pac` (17, same names) | story dialogue |
| `layout_eng\*.arc` (65) | `layout\*.arc` (same names) | English layout overlays (section 4) |
| `ETC\eng\Cockpit.pac`, `Cockpit_dynamicimg.pac`, `Cockpit_img.pac`, `Static.pac`, `Static_img.pac` | `ETC\<same>` | fight HUD pictures with text |
| `Bottom\eng\bt_bottom_cmn.pac` | `Bottom\bt_bottom_cmn.pac` | fight bottom screen |
| `Story\CG_eng\cg_pro01.pac` | `Story\CG\cg_pro01.pac` | one story picture |
| `support_eng\sup_cic_{col,img,pal,scr}.pac` | `support\<same>` | one support (assist) character's pictures |
| `font\FontTex_00_ENG.hip`, `mapfile_ENG.bin` | `font\FontTex_00.hip`, `mapfile.bin` | the message font with Latin letters |
| `MovieUS\dbz_opening.moflex` | `Movie\dbz_opening.moflex` | the opening film (English credits; inferred) |
| `layout\font\FOT-NewRodinProDB*.bffnt` | `layout\FOT-NewRodinProDB*.bffnt` | the layout font, moved into a folder |

The USA code chooses these by language; the JP code reads only the JP paths (inferred from the JP dump having no
language folders). So **each English file has to be placed at its JP path** (a mods `romfs` overlay). Every pair
above holds the same entries by name (checked for the packs: `bt_bottom_cmn` 27/27, `Static` 2/2, `cg_pro01`
1/1, `sup_cic_*` 7/7 and 2/2; the HUD packs `Cockpit*` hold the same names with other sizes, being other
drawings). Not checked: the JP update's `support\sup_cic_scr.pac` is not a plain FPAC (compressed?), so whether
the USA copy still fits 1.6.0 is open.

## 2. Which of our One Piece tools read Dragon Ball's files

(As of round 11. What it calls not written yet is written since: sections 8 and 10.)

| Tool | Dragon Ball files | State |
|---|---|---|
| `fpac.py`, `grtx.py` | `gr_johchu_*.pac` | as they are (checked; the build already uses them) |
| `atf.py` | `Story\Text\*\storytext_*.pac` → `string.atf` | as it is (checked: all 17 packs, JP and USA, parse) |
| `glyphs.py` | `gr_johchu_jpn.pac` → `text.abc` | as it is (checked: the build adds glyphs) |
| — | story packs' own glyph table `font.abc` (magic ` WSA`) | **not read yet**: each story pack carries its own glyphs (JP 153 KB, USA English 64 KB) |
| `sarc.py`, `bflyt.py`, `bflim.py` | `layout\*.arc` (plain SARC, no LZ11) | as they are (checked: every picture of the 74 JP arcs that have a USA counterpart decodes; the 8 others not opened) |
| `layouts_en.py` | | **needs a change**: its containers and labels are One Piece's; for Dragon Ball the source of a picture would be the USA overlay, not `redraw.py` |
| `redraw.py`, `fontref.py` | | read `LayoutFont.bffnt` (One Piece); Dragon Ball's layouts use `FOT-NewRodinProDB.bffnt` (BFFNT too; not checked with `fontref.py`) |
| `hip.py` | `Bottom`, `ETC` HIPs | as it is for the face pictures (`FACES.md`) |
| `build_english.py` | | `--dbz-jp` already writes the message table (section 3); stories, overlays and the language packs are not written yet |

## 3. The message table: USA 1.0 against JP 1.6.0 (checked)

- **Ids:** the same ids (a hash of the label, `TEXT.md`). GRTX stores records sorted by id, so order means nothing.
  JP 1.0 has 1718 ids, all in the USA table. JP 1.6.0 has 1894: **176 new in the update**. The USA table has 1755;
  37 of its ids are not in JP 1.6.0.
- **Japanese:** 1705 of the 1718 shared ids have identical Japanese; 13 changed in 1.6.0.
- **USA English:** 166 of the ids the JP game uses are `[LABEL` placeholders in the USA English (no English).
- **The 176 new ids, by area:** menus 58, names 53, titles 27, assist descriptions 25, system 13 (2120 Japanese
  characters). By their areas they are the Cross Battle additions (One Piece fighters and assists, their names and
  lines; inferred from the areas, not read one by one). **42
  of them have the same id and Japanese in One Piece** and take One Piece's English.
- **What is ours:** after the USA text is laid in, **219 strings are written by us** (`text\en\dbz.txt`: the new
  ids One Piece does not cover, and the placeholders the game needs), plus 65 taken from One Piece's tables and
  53 from One Piece's checked BlazBlue leftover. Nothing is left in Japanese.

**Built** (2026-12-04, `build_english.py --op … --dbz-jp … --dbz-usa … --out <dir>`; the Dragon Ball file is
`<dir>\0004000000163C00\romfs\data_n3ds\gr\gr_johchu_jpn.pac`, the same shape as One Piece's English, which
`tools\build\make_play.py --english` copies into Zakuro's `mods\<title id>`):

| Area | Total | Ours | USA | BlazBlue | Latin already | Japanese |
|---|---|---|---|---|---|---|
| menus | 1168 | 138 | 999 | 24 | 7 | 0 |
| titles | 250 | 27 | 223 | 0 | 0 | 0 |
| names | 221 | 51 | 170 | 0 | 0 | 0 |
| system | 127 | 43 | 55 | 29 | 0 | 0 |
| assist descriptions | 127 | 25 | 102 | 0 | 0 | 0 |
| profiles | 1 | 0 | 1 | 0 | 0 | 0 |
| **all** | **1894** | **284** | **1550** | **53** | **7** | **0** |

All checks pass. Glyphs added to the 28 px table: `& , = « ° » — “ ”`. Without `--op` (no One Piece dump), 118 stay
Japanese. 405 strings are over 1.5 times as wide as their Japanese (to look at on screen). **Seen in the game**
(2026-12-04, `tools\build\drive.py --game dbz-jp --hw` with the file under `<data>\mods\0004000000163C00\romfs`,
first boot): the demo-save dialogs are in English ("If you played the demo you can carry over Power Level and
Battle Record.", the "Are you sure?" box with OK / Cancel, "No demo save data was found."), drawn with the JP
message font. **One fault**: in "No demo save data was found." the second line ("Starting without carrying over
Power Level and Battle Record") runs past the box's right edge; that string needs a line break (it is USA
English, fitted to the USA's 32 px glyphs).

## 4. Story text (checked)

**The Dragon Ball story exists in English in the USA dump**: `Story\Text\eng`, the same 17 packs as JP (the
1.6.0 update adds no story file).
- Each pack holds `string.atf` (rows of label + text) and `font.abc`.
- JP: **10,780 rows, ~161,000 characters**.
- By label: every row has a USA English row except **8 speaker-name rows** (`NAME_NMK_09_02_012`,
  `NAME_STC_02_02_003/004`, `NAME_WC1_06_01_013/014/015`, `NAME_CRR_03_02_022`, `NAME_GSN_09_02_020`; 2 to 5
  characters).
- 15 rows have other Japanese in USA 1.0 than in JP. Each pack has one debug row (its label says "for debugging" in Japanese).
- Row order differs only in the 6 packs with a missing name row.

So the story needs **8 lines of ours**. The way in (inferred, not tried):
- either take the USA English pack whole at the JP path, with its own `font.abc`;
- or rebuild the JP pack's `string.atf` from the English by label and take the USA `font.abc`.

The 8 missing labels decide which: the JP game may look them up.

## 5. Menu pictures: can the USA ones stand in file for file? (checked)

Mostly yes.
- **The overlays.** Each `layout_eng\X.arc` is an overlay, not a whole arc: one `.bflyt` (the English layout of
  the screen) and only the pictures that carry text, under the JP file names.
- **Pictures.** The 65 overlays (54 for arcs unchanged since 1.0, 11 for arcs the update changed) hold 375
  pictures:
  - **355 have a JP picture of the same name and size** (a drop-in);
  - 3 have the same name and another size (`ADV_CHS_list_u`: 1, `Result_u`: 2);
  - 17 exist only in the USA overlay (`Result_u` 5, `EXT_Sound_u` 3, `EXT_syougou_u` 2, `charasere_u` 2,
    `PAU_u` 2, `EXT_Gallery_u` 1, `VS_u` 1, `mainmenu_u` 1). These are used by the USA `.bflyt` only.
- **Layouts.** Every overlay's `.bflyt` differs from the JP one. Taking it brings the English layout but may drop
  1.6.0 changes in the 11 updated arcs (`mainmenu_l/u`, `charasele_l`, `charasere_u`, `EXT_charasele_l`,
  `StageSelect_u`, `TEN_kaiwa_u`, `TIT_u1`, `VSBattle_kensaku_l`, `VSBattle_taiki_u`, `VS_u`). The safe first
  step is pictures only (same name and size, JP `.bflyt` kept). The USA `.bflyt` can come next for the 54
  unchanged arcs.
- **Fonts.** The USA layouts name `FOT_HanafuTekuno_E.bffnt` besides `FOT-NewRodinProDB.bffnt`. Its name appears
  only in `VSBattle_taiki_u.arc` (JP and USA); no loose file of that name is in either RomFS.
- **Arcs with no USA counterpart** (new in 1.6.0, ours to redraw as for One Piece): `FBT_menu_l`,
  `VSBattle_top_menu_l`, `VSBattle_online_{menu_l,result_l,result_u,sakusei_l,search_l,taiki_u}`, `face_versus`.
  The 1.6.0 additions to updated arcs (for example `mainmenu_u`: 34 pictures against the overlay's 6) still have
  to be looked at for Japanese. That needs contact sheets, which are not made yet.
- **Arcs without language** (`CharFace`, `CharIconArrow`, `CharIconEye`, `CharIconSmall(Wide)`, `TKB_mainmenu_l`,
  `TKB_senseki_l`, `Title_test`) are the same files in the USA `layout\`.

## 6. Order of work (proposal)

1. Message table: done and seen (section 3). Break the long demo-save line; look at the menus (on the bottom
   screen in this game).
2. The language packs of section 1, placed at their JP paths: the message font `_ENG` and the 11 packs (inferred
   drop-ins; check `sup_cic_scr` and the HUD packs in a fight).
3. The overlays' 355 same-size pictures into the JP arcs (a small change to `layouts_en.py`), then the USA
   `.bflyt` for the 54 unchanged arcs.
4. The story: 17 packs and 8 name lines; read `font.abc` first.
5. The 9 new arcs and the 1.6.0 pictures: contact sheets, then `redraw.py` with the Dragon Ball layout font.

## 7. Dragon Ball's fighter cards for One Piece's cross battle (checked 2026-12-04)

One Piece's program loads the local team's bottom-screen cards (`docs\engine\CROSS.md`):
`Bottom/char/ch_P_<code>_EX.hip` for a Dragon Ball fighter in its cross-battle form, `Bottom/char/ch_P_<code>.hip`
for an id below 500 without it. One Piece has neither; the loader asks again every half second for ever.

- In the Dragon Ball JP dump, `data_n3ds\Bottom\char\`:
  - `ch_P_<code>.hip` for all 25 fighters, in the base;
  - `ch_P_<code>_EX.hip` for 21, in the 1.6.0 update only. **BIL, BUJ, GKG and SGS have no `_EX` card.**
  - The DLC package holds only its content header and icon; the USA dump has the 25 plain cards and no `_EX`.
- **Same format as One Piece's fighter cards** (`Bottom\op_char\char_B_<name>.hip`): HIP, ETC1A4 kind
  `0x40000001`, 128 × 256, 33,808 bytes. All 46 decode with `hip.py`.
- **`tools\formats\cross_cards.py --dbz-jp <game>\dbz-jp --out <dir>`** copies the 25 plain and 25 `_EX` cards to
  `<dir>\000400000018EA00\romfs\data_n3ds\Bottom\char\` (50 files). For the four without one, the plain card is
  laid under the `_EX` name as a stand-in (inferred to be enough for the loader: same size and format; whether
  those four have an EX form at all is not known).
  - With the same `--out` as `build_english.py`, `make_play.py --english` copies both.
  - Not tried in a cross battle yet.
- Round 14 (2026-12-09): the assists' cards too. One Piece's VERSUS card loader asks `Bottom/char/ch_A_<code>.hip`
  for a Dragon Ball assist (docs\engine\CROSS.md); the Dragon Ball JP dump has 122 (102 in the base, 20 more in the
  update: checked), all ETC1A4 HIPs. `cross_cards.py` copies them: 172 files for One Piece in all.
- The mirror: with `--op` the tool copies One Piece's `Bottom/op_char/` (125 HIPs, One Piece JP base) into a Dragon
  Ball overlay, for a One Piece fighter or assist on Dragon Ball's local team (Dragon Ball's loader is the same code
  and builds the same names: inferred from the code notes; not seen in a run).

## 8. The full English build, round 12 (checked in the harness 2026-12-05)

    python -I tools\formats\build_english.py --op <game>\op-jp --dbz-jp <game>\dbz-jp --dbz-usa <game>\dbz-usa --out D
    python -I tools\formats\dbz_english.py --dbz-jp <game>\dbz-jp --dbz-usa <game>\dbz-usa --out D

The second writes, under `D\0004000000163C00\romfs` (start from an empty D; a file left by an older build stays):
- 6 language packs:
  - laid in: `ETC\Cockpit`, `Cockpit_dynamicimg`, `Cockpit_img`, `Static_img`, `Bottom\bt_bottom_cmn`,
    `Story\CG\cg_pro01`;
  - **`ETC\Static.pac` left out**: with the USA copy the JP 1.6.0 game jumps to address 0 at boot (no picture);
    found by bisecting the files;
  - the `sup_cic_*` set left out (its script changed in 1.6.0).
- The USA message font (`font\FontTex_00.hip`, `mapfile.bin`). It has no `※`; that mark is simply not drawn.
- **258 USA pictures in 60 arcs**: every overlay picture whose JP namesake has the same width and height,
  re-encoded in the JP format where the two differ (14 main-menu titles are RGB565 in JP, L8 in USA).
  `bflim.encode` now writes LA8, RGB565 and RGBA5551.
- The 17 story packs: 10,780 rows (USA English by label; 7 speaker names from the same name elsewhere; 1 ours in
  `text\en\dbz_story.txt`), with the USA story glyph table (`tools\formats\storyfont.py` reads it).

**Seen, first boot to the Z Story menu**:
- In English: all dialogs (the demo-save line now breaks in two and fits), the update notice, the unlock lines,
  "New Game", the save slots, "Save complete.", the button hints, the main menu's mode list (6 of 7 rows), the
  "Z STORY" and "STORY SELECT" headings, the story-select line.
- **Still Japanese**:
  - the main menu's row 4 (the mode 1.6.0 added; no USA picture; made in round 13, see the end of this section);
  - the records button under the list;
  - the main menu's top description line and the story select's scenario labels (layout text, not
    pictures). Since round 13 `dbz_english.py` copies every USA overlay text box over its Japanese JP namesake, but
    that changes only 5 boxes: the USA game's own layouts hold the same Japanese in these panes (checked
    2026-12-05: 272 Japanese boxes are left in the JP build, and `mainmenu_u` TextBox_01..06 are Japanese in the USA
    layouts too). So the game fills them at run time (inferred), and the source is not found yet. Not re-checked
    in the harness;
  - the title logo (kept, a logo);
  - the copyright lines (legal).
- Not reached in round 12: a story scene, a fight (HUD packs), Extras.

**Seen in round 13 (2026-12-05), first boot -> Z Story -> the first saga's first scenario, A every 2 seconds**: the
story select, the narration, five speakers' lines with their names and the opening fight with its HUD and
bottom-screen cards, no stop. In English: every story line and speaker name seen (the story packs and their
glyph table), the story select's line and saga heading, the HUD. **Still Japanese**:
- the two buttons on the bottom screen during the dialogue (skip, next), the story select's counter label and
  the saga's row in the list. Their pictures are the same in both games and carry no lettering; the words are
  text boxes whose layout default is Japanese in the USA game too, so the game fills them at run time. The source
  is not our message table (every string of the built table is English but one) and not `ETC/Static.pac`
  (its one differing entry, `Script.bin`, holds no text). Not found yet (inferred: looked up by pane or label
  from a table not read yet).

The USA base layouts (`layout\`, not the overlays) hold English in 25 text boxes whose JP panes are Japanese
(Extras, options, credits, cards). `dbz_english.py` now lays those in too, after the overlay's (25 boxes, 70 arcs).
Those screens are not checked in the harness.

**Round 13, text boxes by message text (seen 2026-12-05, same run to the first scene)**: of the 277 Japanese text
boxes in the JP layouts, 142 hold word for word a string of the message table (spaces and line breaks aside);
`dbz_english.py` gives 123 of them that string's USA English (the rest carry control codes). Seen: the main
menu's description line and records button and the story select's counter now read in English. Faults: the main
menu's line breaks one word across lines (the JP box is narrower than the USA layout's), and the story select's
line now runs long and shows two pieces of itself at once (its box may scroll as a ticker; inferred). Still
Japanese: the saga and scenario rows and the two dialogue buttons (no message string matches their text).

**Round 14 (2026-12-09, harness, runs `ft-r14menu` and `ft-r14fight`, deleted):**
- *Line breaks*: the layouts break a line inside a word. `dbz_english.py` now fits every text box whose text it
  changed (44): the USA layout's width where wider (the USA base layouts widen three of the story select's boxes),
  then the lines broken between words, measured with Dragon Ball's own layout font (`layouts_en.Font`: advances
  times size x over the font's width); where the lines would not fit the box's height (a line takes about size y),
  smaller letters, 5 % at a time (one main-menu description: 90 %). `bflyt.set_sizes` writes the size. Seen: every
  main-menu description reads in whole words, two lines each.
- *The story select's line*: it scrolls (frames 30 apart show it moving across the box): a ticker, not an overlap.
  Nothing to fix.
- *The 1.6.0 arcs' button hints*: the 1.6.0 copies are other bytes of the same pictures, so round 13's match by
  bytes missed them. A picture whose name every overlay gives one and the same English, and whose size matches,
  now takes that English too (60 shared in all). Contact sheet of the 8 arcs after it: no lettering left besides
  digits and pictures already English. `face_versus`: faces only.
- *The fight*: three story fights in a row (A, X, Y pressed through), their scenes between, no stop: the HUD (timer,
  gauges, combo counter, the K.O. call), the bottom-screen cards and their assist label are English or digits.
  Story mode goes from fight to scene with no result screen, so the result screen is still not seen (it needs
  Battle or Versus mode).
- *Battle Mode* (run `ft-r14battle`, deleted): the input stayed in the character select (it needs START to go
  on), so no fight or result screen. Seen there: its sub-menu's two buttons are Japanese (layout text, no message
  match); the hint line is a ticker, and the word-break pass had broken it in two (its second line showed under
  the first). Fixed: a box one line high is no longer broken (43 boxes fitted); the fix is not yet seen in a run.

**Round 14, second part (2026-12-09): the run-time text** (engine-map's `DBZ-SCREEN.md` section 8 and their note
`engine-dbz-runtime-text.md` found the source: the USA layout load fills every pane whose user data has
`LocalizeID` from that message label; the JP load has no such pass).
- `dbz_english.py` now does that pass at build time: for every USA layout pane with `LocalizeID`, the USA English
  of the label goes into the JP pane of the same name **when the JP pane still holds Japanese**, part overrides
  included. `bflyt.py` gained `localize_ids`, `part_text_boxes` and `set_part_texts`. A part pane's override text
  box lives inside the `prt1` section (`prt1` = pane, u32 property count, magnify x/y, 0x28-byte properties of
  name[24], 4 flag bytes and three u32 offsets from the section start: override pane, user data, basic info;
  then the part layout's name; then the override sections); `set_part_texts` rebuilds the section and its
  offsets. **54 boxes** this way, among them the dialogue skip/next buttons (`STR_kaiwa_l` `Parts_00`/`Parts_01`),
  the story select heading and the stage names. A box whose Japanese is word for word a message string keeps that
  string's English instead: the USA main menu's labels are in another order than the JP boxes (a first build
  gave Battle Mode the versus description). Seen in the harness (runs `ft-r14menu2`, `ft-r14kaiwa`, deleted):
  the dialogue buttons, Battle Mode's two buttons and the Extras description in English.
- `text\en\layouts_dbz.txt` (new): the boxes still Japanese after that, mostly in the arcs new in 1.6.0 (no USA
  layout): Battle Mode's two buttons, the Extras description of the main menu, the versus top and online menus,
  the Extras data-link menu, the Adventure mission check's second button pair and replay button: **16 boxes**. A
  value is `@label` or `#id` (the USA English of that label or string id; 9 of the 16) or our English (7, short
  labels in the USA release's terms).
- **Saga and scenario rows: not a file fix.** The JP program reads them as UTF-16 strings from `code.bin`
  through two tables of pointers (checked 2026-12-09 in 1.6.0 `code.bin`, loaded at `0x00100000`):
  - `0x00519204`: 7 words, the saga names, pointing at `0x00509054`..`0x005090A4`; each string has 12 to 20
    bytes of room (NUL and padding included).
  - `0x00519220`: 11 words, the scenario rows, pointing at `0x00508FA4`..`0x00509044`; 16 bytes of room each.
  - The USA English for them (labels `StoryName_01`..`_07` and `ZS_Scenario_Select_00`..`_10`, both sets in the
    JP message table too, as engine-map found; the order is theirs) is 8 to 12 letters, 18 to 26 bytes with the
    NUL: **it does not fit in place.** The fix for the runtime: after `code.bin` loads, write the 18 words to point
    at UTF-16 strings of our own (in memory we own), the English being the message table's string for each
    label (the built table holds it, so the runtime reads it, no text in the patch). No file of ours changes.

**Chara_Name labels the app could not find** (the runtime's round 20; checked 2026-12-09 in 1.6.0 `code.bin`):
- `DLC01`, `DLC02`, `DLC03` are the fighter code table's last three entries (`0x00515A54`, ids 25 to 27, after
  the 25 fighters). No file in either game has those codes and neither message table has their name: **empty
  slots, never filled.** They need no name; the app should leave them out of its list.
- `GFR` is an assist code (the third code table, word `0x00515D20`); its files are `support/sup_gfr_*` and the
  voice `vbtl_gfr_0`, in both games. Neither table has `Chara_NameGFR`; its name is under **`Chara_NameGFZ`** in
  both (the Golden Frieza string, found by the label hash). `text\en\dbz_added.txt` (new) adds `Chara_NameGFR` to
  the built table as a copy of `Chara_NameGFZ` (`build_english.py` reads `<game>_added.txt`: labels the table
  lacks, for our app only; the game's program never asks for them).

**The result screen** (round 14, run `ft-r14surv`, deleted): Extreme Survival, lost on purpose, shows its results
(`TEN_kaiwa_u`; Free Battle has none, as the runtime found). Seen: the streak, the earned points and the total in
English, on one line each. Two faults fixed on the way: the earned-points label (the program sets it from the
message table) broke inside its one-line box, and the total label stayed the layout's Japanese. Both are in
`layouts_dbz.txt` now, with the online result's two same boxes (`VSBattle_online_result_l`, not seen), and
`fit_boxes` now gives a one-line box smaller letters when its line is up to 40 % too wide (a ticker's longer line
keeps its size). The main menu takes no LocalizeID: 1.6.0 put Extreme Survival in row 4, so the USA labels sit one
row off from there on (a first build showed Battle Mode's description on Extreme Survival). Adventure's
description is `@GAMEMODE_02` and Extreme Survival's ours, both in `layouts_dbz.txt`; seen: rows 1 to 5 and 8 each
show their own description. Still open: the character select's hint line (a ticker) shows a second line under
the first, the same before and after round 14's change, so the break is in the string (not checked further).

**Round 15 (2026-12-09, harness run `ft-dbzt`, deleted): the character select's hint ticker.** The break is not
in the strings: the two message strings it shows have no line break. It is the box, `charasere_u.bflyt`
`TextBox_00`, one line high: the game breaks the ticker's line where it passes the box width (409 in JP, 500 in
USA). At 409 the last word showed on a second line; at the USA's 500 it still did later in the scroll, and the
two parts overlapped once. At 1000 it scrolls as one line, nothing under it (checked). `dbz_english.py` now
writes 1000 for that box (`TICKERS`), and takes the USA width for every box the USA layout widens, also boxes
filled at run time (23 more boxes than before; only this one seen).

**What is still Japanese**: see section 10 (2026-12-15); it replaces the list that stood here.

### The 9 arcs new in 1.6.0 (no USA counterpart)

| Arc | What (inferred from the name) | When a player meets it |
|---|---|---|
| `FBT_menu_l` | a menu of the 1.6.0 battle mode | early (main menu row) |
| `face_versus` | faces on the VERSUS screen | every fight |
| `VSBattle_top_menu_l` | the top VS menu | early; our online menu may replace it |
| `VSBattle_online_menu_l`, `_result_l`, `_result_u`, `_sakusei_l`, `_search_l`, `_taiki_u` | the online pages | replaced by our online menu |

Round 13 (checked 2026-12-05 by looking at the pictures):
- `face_versus` holds only One Piece faces, no lettering: nothing to do.
- The other 8 hold Japanese only in common pictures (the button hints, a few plates) that arcs with a USA overlay
  also hold, byte for byte. `dbz_english.py` now gives such a picture the English the overlays gave it elsewhere
  (53 pictures in the 8 arcs and in overlay arcs that leave them out; only where the overlays agree on one).
  Their own text boxes stay as the layout has them (filled at run time, inferred, as in section 8).
- The main menu's row for the 1.6.0 mode (two pictures, large and small, L8 lettering) is made at build time from
  the mode's heading picture, which is already English in the JP game: its letters sit exactly where the large
  row's letters go (left 4, top 5, 13 high), its left-to-right fade is evened out column by column, and the small
  row takes them shrunk to the USA small rows' letter height and place. Nothing is drawn from a font and no text
  is stored. `bflim.encode` writes L8 and A8 for this.
- Seen in the harness (2026-12-05, first boot, main menu, row 4, A): the row reads in English, large when chosen
  and small otherwise, in line with the USA rows; the mode opens the character select (English, no stop). Still
  Japanese there: the main menu's description line, the records button and the character select's team button
  (layout text filled at run time, inferred).

## 9. Dragon Ball's fighters in One Piece's message table (checked 2026-12-05, `tools\formats\dbz_in_op.py`)

Both games key their message strings by a 32-bit id; Dragon Ball keeps each kind of string in its own id group (the
top 12 bits). The kind of each group is read from the USA English (inferred from what the strings are; no text
here). JP 1.6.0 tables of both games (each game's update pack first):

| Group | Strings | Kind | In One Piece (same Japanese) | USA English |
|---|---|---|---|---|
| `2fd` | 152 | fighter, support and speaker names | 142 | 127 |
| `7c1`, `dc3`, `eaf`, `c88`, `481` | 25 each (`481`: 26) | move names, one row per fighter, one group per kind (special, ultimate, ...) | 0 | all but one |
| `0e8` | 127 | move descriptions | 0 | 102 |
| `86e`, `86f`, `871` | 203, 32, 86 | title words | 0 (86 of `86e`'s ids are One Piece's own title words) | 203, 15, 86 |
| `13b`, `9ec`..`9fd` | 18 + 81 | fighter profiles | 0 | all |
| `4f5`, `cfc` | 53 each | items | 0 | all |

What follows (checked unless marked):
- **Names**: One Piece's own table has 142 of the 152 Dragon Ball names under the same ids and the same Japanese
  (One Piece shows Dragon Ball fighters in its own cross mode). The 10 it lacks have no USA English either: names
  1.6.0 added (inferred). The English One Piece build covers all 142: 14 from `text\en\names.txt`, 128 from the USA
  dump at build time (all 142 are in the names area of `areas.txt`).
- **Move lists**: none of the 126 move names or the move descriptions is in One Piece's table. A cross battle
  runs One Piece's program with One Piece's table, so a Dragon Ball fighter's pause-menu command list there would show
  blanks or One Piece's strings (inferred; not seen in the harness). The fix would be to add these groups to One
  Piece's table at build time from the Dragon Ball JP dump (Japanese) or the USA dump (English, 125 of 126). The
  ids don't collide: `none` means the id is free in One Piece.
- **Titles**: Dragon Ball's title words are absent too, and 86 of group `86e`'s ids hold One Piece's own title
  words. So a Dragon Ball player's title sent in a cross match, if it is sent as ids, would read as other words on
  the One Piece side (inferred; how titles travel in a cross match is not looked at).
- **Generic command words** (the shared combo and system move kinds): about 30 single ids that One Piece holds
  with its own Japanese ("other" in the tool's output); One Piece's word stands in.

## 10. Every screen looked at (round 17, 2026-12-15)

The owner, after playing: much of it could not be read. **Checked first:** the play build had all 99 English files. What
was hard to read was mostly English our own tool had put in the wrong place. Seen in the harness with those files, and
right with the new ones:

| Fault | Cause | Now |
|---|---|---|
| names drawn over the faces (select), headings cut | round 15 took the width of the USA box without its place | USA layouts whole, below |
| `?` for an apostrophe in 156 strings | `'` had no entry in the glyph table at the moment it was asked | added like the comma, after the donor glyphs |
| the difficulty option named after its sample text | the JP box holds one sample for all three | the three words by `LocalizeID` |
| control pages of the pause menu over each other | the program writes them at fixed JP places | JP places kept, arrow pictures moved, 16 shorter lines |
| a button option's heading and list cut | box too narrow | 160 and 130 wide |

**How `dbz_english.py` lays out a screen now** (`usa_layouts`): a layout 1.6.0 left as it was in 1.0 is taken from the USA
game whole, with the pictures and moving parts only it has (119 layouts); in a layout 1.6.0 changed, each text box 1.6.0
left alone takes the USA box's place (13 boxes), the rest of the update's version stays. No change of 1.6.0 is undone.
Exceptions, each found by looking: window frames keep the JP sizes (the USA overlays hold 0 and the frame is gone then);
`card.bflyt` keeps a pane the program asks for by name; `PAU_u.bflyt` keeps its places (above).

**By screen.** *Seen* = seen in English in the harness with the new files.

| Screen | State | From |
|---|---|---|
| Title, save slots | seen; the copyright strip is the USA one, the logo was English | USA pictures |
| Main menu, its modes, Battle Mode's two rows | seen | USA; the 1.6.0 rows ours |
| Character select, stage select, VERSUS | seen | USA |
| Fight: READY, FIGHT, RUSH, K.O., LOSE, timer, cards | seen | USA (`ETC`, `Bottom` packs) |
| Pause and its 6 control pages | seen | USA text, 16 lines ours |
| Training: select, fight, pause | seen | USA |
| Extreme Survival's result | seen | 1.6.0 only: ours |
| Z Story: select, narration, dialogue | seen | USA (17 packs, 10,780 rows, with their `font.abc`) |
| Story select: saga and scenario rows | Japanese in the harness; the app writes them (patch `0060`) | `code.bin` |
| Record | seen | headings of 1.6.0 ours; a comma stands for the Japanese counting words |
| Extras: gallery profiles, audio, titles, teams, options, buttons, data link | seen | USA |
| Staff credits | seen to the end | USA names box by box, 4 names and 2 companies ours |
| Adventure (shop, items, missions), Extreme World Tournament, Quest | **not seen**: locked on a new save | USA; static boxes ours |
| Versus Mode, online rooms | **not seen**: needs a network | USA; the 1.6.0 rooms ours |

**The staff roll.** The USA overlay of `STF_l`/`STF_u` is the Japanese list; the English one is in the USA base arc and has
more pages. 1.6.0 stands still on the first page of that one (seen), so the JP pages stay and the boxes of the same number
take the USA text, narrower where they would leave the screen. The opening song's page, its people and two companies are not
in the USA list: read by us. **Inferred**: the reading of the arranger's given name.

**Left:**
- 154 boxes of the built layouts still hold Japanese: samples the program replaces (seen replaced on every screen
  above; inferred for Adventure and the rooms).
- `ETC\CockpitExVs.pac`, `Cockpit_dynamicimgExVs.pac`, `Cockpit_imgExVs.pac`: the cross battle's HUD, 1.6.0 only, the same
  bytes in both games' updates. Not looked at for lettering.
- `Movie\dbz_opening.moflex`: the USA film is another file, not laid in.
- `ETC\Static.pac` and `support\sup_cic_*`: JP on purpose (section 8).

**Pairing.** No file here changes a fight: layouts, pictures, fonts, the message table and the story only. But the app
hashes the whole mods folder (`mods=` in the pairing line) and the files are in the start state, so **all 101 files enter
the pairing**, and both players need the same build. Against the play build of 2026-12-15, 72 files differ and 2 are new:
`gr\gr_johchu_jpn.pac` and 73 arcs of `layout\` (new: `POR_u.arc`, `Title_test.arc`). The 17 story packs, the two fonts,
`ETC`, `Bottom` and the story picture are the same bytes. One Piece's English is byte for byte what it was.

**To take it over** (main checkout, after the merge; the output folder must be empty first):

    python -I tools\formats\build_english.py --op game\op-jp --dbz-jp game\dbz-jp --dbz-usa game\dbz-usa --out <dir>
    python -I tools\formats\dbz_english.py --dbz-jp game\dbz-jp --dbz-usa game\dbz-usa --out <dir>

then `<dir>\0004000000163C00` to `build\dbz-jp\english` and `make_play.py --game dbz-jp --english build\dbz-jp\english`.
Dragon Ball's start state and states have to be made anew; its pairing line is new; One Piece's stays.

**Checks:** both builders' own, and `test_roundtrip.py` over `dbz-jp\update` and `dbz-usa\base`: no failure.

# Text of One Piece: Great Pirate Colosseum (JP 1.1.0) and DRAGON BALL Z: Extreme Butoden (JP 1.6.0)

Where the games' text lives, how it is stored, how much of it there is, how much official English exists for it,
and what the English build does. Numbers come from the extracted dumps on the owner's PC (One Piece base 1.0 +
update 1.1.0, Dragon Ball JP base + update 1.6.0, Dragon Ball USA base; update files replace base files of the
same path). **Checked** = read from the files with the tools in `tools/formats/` (they rebuild every file byte for
byte, see `test_roundtrip.py`). **Inferred** = reasoned, not yet seen in the running game.

No game text and no game picture is in this repository: tables under `text/en/` hold string ids, layout and
picture file names and our own English only.

## Where the text is (One Piece)

| What | Where (RomFS) | Format | Strings | Encoding |
|---|---|---|---|---|
| Menus, system messages, fighter/assist/stage/move names, move lists, Build a Pirate Crew (traits, items, titles, tutorial) | `data_n3ds/gr/gr_johchu_jpn.pac` → `font.pac/text.fontpac/text.txt` (update) | GRTX in FPAC | 2464 | UTF-16LE |
| Glyphs that table may use | same pack → `text.abc` | ASW2 glyph table | 1334 glyphs, 28 px | UTF-16 codes |
| Story dialogue (all modes) | `data_n3ds/Story/Text/jpn/storytext_*.pac` → `*.atf` | ATF in FPAC | 25,194 rows, ~327,000 characters | UTF-16LE text, Shift-JIS labels |
| Layout texts (sample text and static labels) | `data_n3ds/{Dantuku,OPMenu,layout}/…_LZ.bin` (LZ11 + SARC), `layout/*.arc` (SARC) → `blyt/*.bflyt` | BFLYT `txt1` panes | 657 boxes, 94 distinct non-placeholder Japanese texts | UTF-16LE |
| Text drawn into pictures | layout pictures `timg/*.bflim` in the same containers; a few HIPs | BFLIM / HIP | 289 distinct pictures (see below) | pixels |
| Executable | `code.bin` | — | no menu text (checked: no Japanese in UTF-16, UTF-8 or Shift-JIS); the crew-title join format (below) | — |

Dragon Ball JP has the same layout: `gr_johchu_jpn.pac` with 1894 strings in the 1.6.0 update, no English pack.

Checked details:

* **GRTX** (`grtx.py`): `'GRTX'`, u32 count, u32 end of strings, u32 extra count; `count` records of (u32 id, u32
  offset) sorted by id, then the strings (NUL-terminated). The id is a hash of the string's label (`h = h * 0x89
  + byte`; e.g. the label `SVSQ_ReplayAskFinish` gives 0x05559641). The labels themselves are not stored; the DBZ
  USA English table shows some of them as `[LABEL` placeholders. Line breaks are `^n;` (most), `^n` or a real
  newline; button icons and values are markup like `^mOK;`, `^mUpDown;`, `^d;`, `^r`.
* The base game's `gr_johchu_eng/chi/kor.pac` (3441 strings each) are **leftovers of BlazBlue** (Tager, Litchi …);
  only 55 of their ids are One Piece system messages with fitting English (`text/en/blazblue_ok.txt` lists the 53
  we use). `gr_johchu_cmn.pac` holds 1 string. The executable picks the pack by a language name from a table
  `eng chi kor jpn` (string at 0x2f975c in the 1.1.0 code.bin, checked); the English build keeps the language
  `jpn` and replaces that pack.
* **ATF** (`atf.py`): `'ATF\0'`, four section descriptors (offset, count, size): rows of 12 u32 (label ref, text
  ref, 10 zeros), refs (offset, length), labels (Shift-JIS, like `FSG_LUFY_01_00_001`), texts (UTF-16).
  Story packs per mode: `fsgev` 21 files / 1528 rows, `ifev` 21 / 927, `kbtev` 21 / 7854, `senev` 8 / 5143,
  `mainscn1-5` 5 / 4637, `maindbz` (update) 1 / 5104; `storytext_kbtev_luci.pac` is all zeros (placeholder).
  Not translated (left for later on purpose).
* **Layouts** (`bflyt.py`): most text boxes hold placeholder text (rows of one kana, sample names, `○○`
  templates) that the game fills from the GRTX table at run time (inferred from the placeholders). The static
  labels are translated in `text/en/layouts.txt` (below).

## Areas of the message table

Every one of the 2464 One Piece ids has an area in `text/en/areas.txt`, every one of the 1894 Dragon Ball JP ids
one in `text/en/areas_dbz.txt` (ids only; made by a classifier and checked by reading). One Piece:

| Area | Strings | Content |
|---|---|---|
| names | 419 | fighter, assist and crew character names, Dragon Ball Cross Battle names, stages, ships, Devil Fruits, special moves, move-list terms |
| menus | 412 | mode names, menu labels, menu help lines, sound test titles, Build a Pirate Crew labels |
| system | 134 | save data, network, block list, demo data and bonus messages |
| crew-traits | 518 | Build a Pirate Crew: trait names and effects |
| crew-items | 375 | items and their effects |
| crew-titles | 312 | word pieces the game joins into crew titles |
| crew-tutorial | 56 | tutorial pages |
| crew-scenario | 53 | scenario names and goals |
| assist-descriptions | 103 | what each assist character does |
| fighter-styles | 45 | short fighting-style tips |
| fighter-profiles | 23 | character profiles |
| terms | 14 | the Grand Online terms of service (the area was first taken for a glossary) |

Dragon Ball JP: menus 1168, titles 250, names 221, system 127, assist-descriptions 127, profiles 1.

## Official English coverage

Official English comes from DRAGON BALL Z: Extreme Butoden (USA), which shares the engine and much of the system
text. Pairing is by string id and identical Japanese:

* DBZ JP 1.6.0 (update) against DBZ USA: 1718 ids shared, 1705 with identical Japanese, 13 changed; 176 ids
  exist only in the JP update (no English); 166 English entries in the USA dump are `[LABEL` placeholders.
  DBZ JP base against USA Japanese: 1718 shared, 1706 identical.
* One Piece 1.1.0 (2464 strings) against DBZ USA: 337 have the same id and identical Japanese with real English;
  53 more have identical Japanese under another id; 153 share the id but the One Piece Japanese differs (the
  One Piece names of mechanics, e.g. stage and combo names: not usable); 55 have fitting English in One Piece's
  own BlazBlue leftover; 75 exist in DBZ JP only; 1791 exist in One Piece only.
* **Official exact coverage: 390 of 2464 One Piece strings (15.8 %)**, plus 55 leftover BlazBlue lines; **1550
  of 1894 Dragon Ball JP strings (81.8 %)**.
* Story: 632 of 25,194 One Piece story rows have identical Japanese in the DBZ USA story text (short lines);
  not used yet.

## The English build (`tools/formats/build_english.py`)

    python tools/formats/build_english.py --op <game>/op-jp --dbz-jp <game>/dbz-jp --dbz-usa <game>/dbz-usa --out <dir>

Each of `--op` and `--dbz-jp` is optional (one is needed); `--dbz-usa` supplies the official English of Dragon
Ball's table. It writes,
for an emulator's `mods/<title id>/romfs`:

* `<dir>/000400000018EA00/romfs/data_n3ds/gr/gr_johchu_jpn.pac` (One Piece message table and glyphs),
* `<dir>/000400000018EA00/romfs/data_n3ds/{Dantuku,OPMenu,layout}/…` (55 layout containers: labels and
  redrawn pictures),
* `<dir>/0004000000163C00/romfs/data_n3ds/gr/gr_johchu_jpn.pac` (Dragon Ball JP message table and glyphs).

Checks it runs (all pass on this PC): every pack and container parses back with our tools; string ids are
unchanged; every string reads back as built; no Japanese is left in an English string; every English character
has a glyph; every other pack entry and every untouched file in a layout container is byte-identical; redrawn
pictures keep the original size and header; every table entry is used.

### One Piece message table

Sources in order: our tables (`text/en/names.txt`, `menus.txt`, `system.txt`, `shared.txt`, `crew.txt`,
`descriptions.txt`), then One Piece's own BlazBlue leftover for checked ids (names, menus and system only).

**One Piece's files do not depend on an optional dump** (2026-12-15): the app hashes the mods folder, so two players
with different text packs never meet. The 332 strings that took the USA dump's English (313 of them were Japanese or
different without it) have our own words in `text/en/shared.txt`, and the glyphs come from One Piece's own table. The
build fails (`PROBLEM`, exit 1) when a string has no English, or has it only in the USA dump.
`python -I tools/formats/test_same_english.py --op … --dbz-usa … --dbz-jp …` builds One Piece alone and with each dump
and compares every file: 86 files, the same in all three. The Dragon Ball JP dump adds the 172 cards (`cross_cards.py`)
and the cost table (copied by `make_play.py` and `build.py`), nothing else.

| Area | Total | Ours | Official | BlazBlue | Latin already | Still Japanese | English |
|---|---|---|---|---|---|---|---|
| crew-traits | 518 | 518 | 0 | 0 | 0 | 0 | 100 % |
| names | 419 | 419 | 0 | 0 | 0 | 0 | 100 % |
| menus | 412 | 356 | 0 | 24 | 32 | 0 | 100 % |
| crew-items | 375 | 375 | 0 | 0 | 0 | 0 | 100 % |
| crew-titles | 312 | 312 | 0 | 0 | 0 | 0 | 100 % |
| system | 134 | 105 | 0 | 29 | 0 | 0 | 100 % |
| assist-descriptions | 103 | 103 | 0 | 0 | 0 | 0 | 100 % |
| crew-tutorial | 56 | 56 | 0 | 0 | 0 | 0 | 100 % |
| crew-scenario | 53 | 53 | 0 | 0 | 0 | 0 | 100 % |
| fighter-styles | 45 | 45 | 0 | 0 | 0 | 0 | 100 % |
| fighter-profiles | 23 | 23 | 0 | 0 | 0 | 0 | 100 % |
| terms | 14 | 14 | 0 | 0 | 0 | 0 | 100 % |
| **all** | **2464** | **2379** | **0** | **53** | **32** | **0** | **100 %** |

Glyphs added to the 28 px table: `& [ ]` (metrics from One Piece's own leftover table). 415 strings are more than
1.5 times as wide as their Japanese (to look at on screen; `--review` writes the ratio per string).

### Dragon Ball JP message table

Sources in order: our `text/en/dbz.txt` (219 ids with no USA English), official USA English by id and identical
Japanese (1537) or by identical Japanese (13), One Piece's tables where id and Japanese are the same as One
Piece's (65: Cross Battle names, shared menu lines), One Piece's checked BlazBlue leftover where the Japanese is
the same (53), Latin already (7).

| Area | Total | Ours | Official | BlazBlue | Latin already | Still Japanese | English |
|---|---|---|---|---|---|---|---|
| menus | 1168 | 138 | 999 | 24 | 7 | 0 | 100 % |
| titles | 250 | 27 | 223 | 0 | 0 | 0 | 100 % |
| names | 221 | 51 | 170 | 0 | 0 | 0 | 100 % |
| system | 127 | 43 | 55 | 29 | 0 | 0 | 100 % |
| assist-descriptions | 127 | 25 | 102 | 0 | 0 | 0 | 100 % |
| profiles | 1 | 0 | 1 | 0 | 0 | 0 | 100 % |
| **all** | **1894** | **284** | **1550** | **53** | **7** | **0** | **100 %** |

"Ours" includes the 65 strings taken from the One Piece tables. 406 strings are more than 1.5 times as wide as
their Japanese (mostly the 219 of our own and the One Piece names; the official ones were fitted by the USA
release, but to the USA's 32 px proportional glyph table, not the JP 28 px one).

### Crew titles (word pieces)

Titles are made of pieces the player picks. Both executables (One Piece at 0x1d38b4, Dragon Ball USA at
0x1a77d8) hold the format `%s%s%s%s%s%s%s%s%s` (checked), which joins up to nine pieces **with no separator**.
So every English piece in `crew.txt` (312) and the 27 of ours in `dbz.txt` ends in a space (a trailing space at
the end of a title is invisible). Dragon Ball USA did the same kind of free remapping (its title words are not
literal translations), which shows the pieces are not read as a sentence. Not known (needs the engine map):
which function uses the format, how many pieces a title has and in which order they come, so whether an
"adjective + noun" reading holds. Pieces were written to read in either order where possible (mostly nouns and
noun-like epithets: "Gum-Gum ", "Sniper King ", "Black Leg "); where the order is reversed, a title can read
oddly ("King Sniper"-style swaps are possible; inferred, not seen).

### Length limits found in the running game (`text/en/limits.txt`)

Some strings are copied by the game into fixed buffers; longer English breaks the screen that uses them. The
build fails when an entry of `limits.txt` is exceeded.

* `e56f51f9`, the main menu's help line for Extras: with 33 or more characters, choosing Extras shows Now
  Loading and falls back to the main menu (so Options could not be reached). 32 characters work, Japanese or
  Latin (checked with the headless driver: length tests on this one string after bisecting all 2412 changed
  strings to it). Now "Game settings and information" (29). The buffer itself is not located (engine map).
  After the fix, Extras, its four entries and the four Options screens open (checked, pictures in
  `work\opfg-runtime\ft-*`, game output, not in git).

### Layout labels (`text/en/layouts.txt`, `tools/formats/layouts_en.py`)

53 labels in 33 layout files (headings, column titles with ideographic spaces kept for alignment, credits
headings, the room screen labels), applied to every container holding that layout, only where the box holds
Japanese; the update's copy of a container is used when both exist (`pirates_under_LZ.bin`). Width is measured
with `LayoutFont.bffnt` at the box's character size: 0 labels are wider than their box. Left out on purpose: boxes
whose text the game replaces at run time (samples), and the Grand Online terms of service
(`graon_kiyaku_top`, legal text of a closed service).

## Pictures with Japanese text (One Piece)

Sorted by decoding every picture of the dump and looking at contact sheets (checked by eye). Decoded: 3666
layout BFLIMs and 970 HIPs (ETC1A4 535 and paletted; fighter sprites excluded) = 2212 distinct pictures. **289
carry Japanese text, 1923 do not.** The ones without text: character portraits and faces (1324 distinct, none
with text), stage backgrounds, island and minimap art, frames, bars, gauges, numbers, button glyphs, the
credits art, and pictures whose text is already English (`BACK`, `INFO`, `NEW`, `SET`, `GOOD`/`BAD`,
`ACCIDENT`, `GET`/`LOST`, `GRAND POWER`, `SET ITEMS`, `TOP20`, `BGM`/`SE`/`VOICE`, `PAUSE`, `VERSUS`,
`DRAW`/`WIN`/`LOSE`, `NOW LOADING`, `LIMIT`, and the battle captions `text_ready/fight/ko/win/lose/draw/timeup`
in `ETC`). Of the HIPs only two carry Japanese (`assist_icon`, the CESA notice in `Title.pac`); everything else
is a layout BFLIM.

Kinds among the 289:

* **Labels on plain ground** (white or black lettering with an outline, no art behind): menu buttons
  `icontex_*`, dialog questions `text_*`, yes/no, the bottom-screen button hints `sousatex_*`/`cmn_U_sousa_*`,
  status words. These can be drawn from scratch.
* **Labels on art** (banner, ribbon, tab, plate): the red title ribbons `title_*`, sort tabs `sort_*`, `icon_*`
  buttons, `tab_*`, command cards `command*_1/2`, mode icons `modeicon_*`, difficulty ships, data-delete
  cards, ship-name flags `icon_hune*`, `result_*` stamps. The art must be kept and only the lettering replaced.
* **Captions on pictures**: stage cards (`<stage>_1/_2`, the name in a corner), mode pictures
  (`dantuku_image0*`, `shop_image0*` …), `extra_image0*`, `localonline_image02`.
* **Legal notices and logos**: the CESA notice (`CESA_3DS_W400`, HIP and BFLIM), copyright lines
  `copyright_01/03`, the title logos `title_fix01/02`, Dragon Ball's logo `DB_logo01` (left as a
  logo). Scenery with signs (the Marineford wall) is not counted.

The full list (first container holding the picture; most dialog pictures are repeated in every bottom-screen
container, shown as ×N):

| Container (first one holding it) | Pictures with Japanese text (width×height; ETC1A4 unless noted; ×N = in N containers) |
|---|---|
| `Bottom/bt_bottom_cmn.pac` | `assist_icon.hip` 128×32 HIP ETC1A4 |
| `Dantuku/battleconditions_top_LZ.bin` | `conditions_left` 160×190, `title_battleconditions` 126×30 |
| `Dantuku/battleconditions_under_LZ.bin` | `icon_back01` 56×34 (×42), `icon_back02` 56×34 (×42), `icon_next01` 156×90 (×7), `sousatex_A` 44×10 (×48), `sousatex_B` 34×10 (×48), `sousatex_LR` 56×10 (×48), `sousatex_STR01` 58×10 (×48), `sousatex_STR02` 58×10 (×47), `sousatex_key` 44×10 (×48) |
| `Dantuku/charselect_top_LZ.bin` | `title_charselect01` 164×30 (×3) |
| `Dantuku/charstatus_top_LZ.bin` | `charstatus_p2` 60×64 (×2), `charstatus_p3` 70×114 (×2), `charstatus_p4` 60×64 |
| `Dantuku/charstatus_under_LZ.bin` | `levelup_bg01` 204×28, `levelup_bg02` 204×28, `sort_assist01` 64×26 (×7), `sort_assist02` 64×26 (×7), `sort_battle01` 64×26 (×7), `sort_battle02` 64×26 (×7), `sort_carry01` 64×26 (×7), `sort_carry02` 64×26 (×7), `sort_consume01` 64×26 (×7), `sort_consume02` 64×26 (×7), `sort_crate01` 64×26 (×7), `sort_crate02` 64×26 (×7), `sort_efficacy01` 64×26 (×7), `sort_efficacy02` 64×26 (×7), `sort_gp01` 64×26 (×7), `sort_gp02` 64×26 (×7), `sort_name01` 64×26 (×7), `sort_name02` 64×26 (×7), `sort_seityou02` 64×26 (×7), `sort_seityou1` 64×26 (×7), `sort_skills01` 64×26 (×7), `sort_skills02` 64×26 (×7), `text_backicon` 202×48 (×36), `text_check` 202×48 (×36), `text_datadelete` 212×48 (×36), `text_newgame` 202×48 (×36), `text_no` 60×22 (×36), `text_piratesselect` 202×48 (×36), `text_yes` 60×22 (×36) |
| `Dantuku/command_top_LZ.bin` | `icon_com01` 74×16, `icon_com02` 74×16, `icon_com03` 74×16, `icon_com04` 74×16, `icon_com05` 74×16, `icon_com06` 74×16, `icon_com07` 74×16, `icon_com08` 74×16, `icon_com09` 74×16, `icon_hune01` 70×50, `icon_hune02` 70×50, `icon_hune03` 70×50, `icon_hune04` 70×50, `icon_hune05` 70×50, `icon_hune06` 70×50, `icon_hune07` 70×50, `icontex_next01` 166×24 (×2), `status_text01` 106×44 |
| `Dantuku/command_under_LZ.bin` | `command01_1` 86×120, `command01_2` 86×120, `command02_1` 86×120, `command02_2` 86×120, `command03_1` 86×120, `command03_2` 86×120, `command04_1` 86×120, `command04_2` 86×120, `command05_1` 86×120, `command05_2` 86×120, `command06_1` 86×120, `command06_2` 86×120, `command07_1` 86×120, `command07_2` 86×120, `command08_1` 86×120, `command08_2` 86×120, `command09_1` 86×120, `command09_2` 86×120, `command10_1` 86×120, `command10_2` 86×120, `icon_danninn01` 70×30, `icon_danninn02` 70×30, `icon_treasure01` 70×30, `icon_treasure02` 70×30, `text_getskill` 202×48 (×5), `text_levelup` 202×48 (×6) |
| `Dantuku/event_under_LZ.bin` | `icon_skip01` 92×24, `icon_skip02` 92×24 |
| `Dantuku/goodbad_top_LZ.bin` | `result_charisma` 160×52, `result_kizuna` 130×52, `result_popularity` 188×52 |
| `Dantuku/islandselect_under_LZ.bin` | `sousatex_ASkip` 44×10 |
| `Dantuku/itemselect_top_LZ.bin` | `title_itemselect` 136×30 (×2) |
| `Dantuku/levelup_top_LZ.bin` | `charstatus_p2` 60×74, `charstatus_p3` 56×114, `text_info09` 180×12, `text_info10` 180×12 |
| `Dantuku/levelup_under_LZ.bin` | `icon_back01` 62×38, `icon_back02` 62×38, `sousatex_A` 56×8, `sousatex_B` 56×8, `sousatex_LR` 56×8, `sousatex_STR01` 58×8, `sousatex_STR02` 58×8, `sousatex_key` 56×8, `text_backicon` 202×48 (×36), `text_datadelete` 212×48 (×36) |
| `Dantuku/pirates_top_LZ.bin` | `icon_assistchar` 102×18 (×5), `icon_battolechar` 102×18 (×5), `title_pirates` 98×30 (×2) |
| `Dantuku/pirates_under_LZ.bin` | `icon_underinfo01` 70×26 (×2), `icon_underinfo02` 70×26 (×2), `sort_crate01` 64×26 (×7), `sort_crate02` 64×26 (×7) |
| `Dantuku/piratesselect_under_LZ.bin` | `icon_enter01` 56×34 (×3), `icon_enter02` 56×34 (×3), `tab_assist01` 110×20 (×2), `tab_assist02` 110×20 (×2), `tab_battle01` 110×20 (×2), `tab_battle02` 110×20 (×2) |
| `Dantuku/prologue_under_LZ.bin` | `icontex_prologue01` 162×24 |
| `Dantuku/savedata_top_LZ.bin` | `text01` 80×34, `title_savedata01` 202×30 |
| `Dantuku/savedata_under_LZ.bin` | `icontex_continue01` 74×26, `icontex_newgame01` 90×26 |
| `Dantuku/scenarioselect_top_LZ.bin` | `title_scenarioselect` 138×30 |
| `Dantuku/scenarioselect_under_LZ.bin` | `icon_pirates01` 74×38 (×2), `icon_pirates02` 74×38 (×2), `icon_treasurehouse01` 74×38, `icon_treasurehouse02` 74×38 |
| `Dantuku/starting_under_LZ.bin` | `icon_start01` 130×84, `icontex_charselect01` 142×24, `icontex_itemselect01` 108×24 |
| `Dantuku/treasurehouse_top_LZ.bin` | `title_treasurehouse` 98×30 (×2) |
| `ETC/Title.pac/fullimg.pac` | `CESA_3DS_W400.hip` 400×240 HIP ETC1A4 |
| `OPMenu/battle_pause_top2_LZ.bin` | `title_pause` 118×30 (×2) |
| `OPMenu/battle_versus_top_LZ.bin` | `icontex_newregistration` 124×24 (×4) |
| `OPMenu/extra_DL_under_LZ.bin` | `icon_DL01` 132×24, `icon_DL02` 132×24, `icontex_DL1` 168×24 |
| `OPMenu/extra_datalink_under_LZ.bin` | `icon_back01` 56×34 (×42), `icon_back02` 56×34 (×42), `icontex_DLC1` 130×24, `icontex_savedata1` 130×24 |
| `OPMenu/extra_register_top_LZ.bin` | `profile_text00` 46×20 (×4), `profile_text01` 180×30 (×4), `profile_text02` 180×30 (×4), `profile_text03` 180×30 (×4), `profile_text04` 180×30 (×4), `profile_text05` 180×30 (×4), `text_roomsetting02` 104×34 (×5), `text_roomsetting04` 104×34 (×5) |
| `OPMenu/extra_register_under_LZ.bin` | `icontex_extrateam1` 116×24 (×2), `icontex_profireset1` 160×24 |
| `OPMenu/extra_top_LZ.bin` | `extra_image01` 200×224 (×2), `extra_image02` 200×224 (×2) |
| `OPMenu/extra_under_LZ.bin` | `icontex_datalink1` 94×24 (×2), `icontex_galley1` 86×22 (×2), `icontex_option1` 90×24 (×2), `icontex_register1` 46×24 |
| `OPMenu/extraoption_button_under_LZ.bin` | `icontex_backdefault1` 104×18 (×3), `icontex_button1` 96×22 (×2), `keyconfig_text01` 262×100 |
| `OPMenu/extraoption_datadelete_under_LZ.bin` | `datadelete_no01` 142×122, `datadelete_no02` 142×122, `datadelete_yes01` 142×122, `datadelete_yes02` 142×122 |
| `OPMenu/extraoption_difficulty_under_LZ.bin` | `difficulty_difficult01` 102×100, `difficulty_difficult02` 102×100, `difficulty_easy01` 86×82, `difficulty_easy02` 86×82, `difficulty_normal01` 96×90, `difficulty_normal02` 96×90 |
| `OPMenu/extraoption_menu_under_LZ.bin` | `icontex_datadelete1` 94×24, `icontex_difficulty1` 102×24, `icontex_time1` 84×24 |
| `OPMenu/extrateam_menu_under_LZ.bin` | `icontex_menberselect` 116×24 (×2), `icontex_teamname` 116×24 (×2) |
| `OPMenu/extrateam_top_LZ.bin` | `title_extra` 118×30 |
| `OPMenu/galley_under_LZ.bin` | `icontex_character1` 104×24, `icontex_credit1` 104×24, `icontex_sound1` 104×24 |
| `OPMenu/graon_kiyaku_under_LZ.bin` | `icontex_doui` 84×24, `sousatex_A2` 44×10, `sousatex_B2` 48×10, `sousatex_key2` 44×10 |
| `OPMenu/graon_result_top_LZ.bin` | `result_text01` 184×136 (×2), `result_text02` 200×80 (×2), `result_text03` 200×80 (×2), `result_window03` 196×68, `title_result` 108×30 (×2) |
| `OPMenu/graon_result_under_LZ.bin` | `icon_block01` 98×24 (×2), `icon_block02` 98×24 (×2) |
| `OPMenu/itemshop_top_LZ.bin` | `title_itemshop` 162×30 |
| `OPMenu/itemshop_under_LZ.bin` | `money_bg` 216×16 |
| `OPMenu/localonline_top_LZ.bin` | `localonline_image02` 200×180, `text_info14-1` 200×12, `text_info14-2` 106×12 |
| `OPMenu/localplay_top_LZ.bin` | `graon_image01` 200×224 (×2), `graon_image02` 200×224 (×2), `local_image01` 200×224 (×2), `local_image02` 200×224 (×2) |
| `OPMenu/mainmenu_top_LZ.bin` | `dantuku_image01` 200×224, `dantuku_image02` 200×224, `shop_image01` 200×224, `shop_image02` 200×224, `training_image01` 200×224, `training_image02` 200×224, `vsbattle_image01` 200×224 (×2), `vsbattle_image02` 200×224 (×2) |
| `OPMenu/mainmenu_under_LZ.bin` | `icon_KOs01` 60×24 (×2), `icon_KOs02` 62×24 (×2), `icon_extra01` 90×24, `icon_extra02` 90×24, `icon_shop01` 90×24, `icon_shop02` 90×24, `modeicon_dantuku01` 128×100, `modeicon_dantuku02` 128×100, `modeicon_graon01` 128×86, `modeicon_graon02` 128×86, `modeicon_local01` 92×64, `modeicon_local02` 92×64, `modeicon_training01` 92×62, `modeicon_training02` 92×62, `modeicon_vs01` 92×64, `modeicon_vs02` 92×64 |
| `OPMenu/ranking_top_LZ.bin` | `title_ranking` 122×30 |
| `OPMenu/ranking_under_LZ.bin` | `rankingnear_01` 64×24, `rankingnear_02` 64×24, `search_01` 80×28 (×2) |
| `OPMenu/roomsetting_under_LZ.bin` | `battlecode_del01` 64×32, `battlecode_ent01` 64×32, `icon_battlecode01` 102×24, `icon_battlecode02` 102×24, `icontex_localcreate1` 138×24, `icontex_localsearch1` 138×24, `icontex_ranking1` 94×24, `sousatex_STR03` 108×16 ETC1, `text_roomsetting01` 144×24, `wait_icon` 110×36 |
| `OPMenu/stageselect_texpac_LZ.bin` | `DBZ_cellgame_02` 186×190, `DBZ_heiti_02` 186×190, `DBZ_kouya_02` 186×190 |
| `OPMenu/stageselect_top_LZ.bin` | `casino_2` 186×190, `checkpoint_isle_1` 186×190, `checkpoint_isle_2` 186×190, `climax1_1` 186×190, `climax1_2` 186×190, `climax2_1` 186×190, `climax2_2` 186×190, `colosseum_1` 186×190, `colosseum_2` 186×190, `gyoncold_1` 186×190, `gyoncold_2` 186×190, `impeldown_1` 186×190, `impeldown_2` 186×190, `marineford_1` 186×190, `marineford_2` 186×190, `punkhazard_1` 186×190, `punkhazard_2` 186×190, `rocketman_1` 186×190, `rocketman_2` 186×190, `sandy_1` 186×190, `sandy_2` 186×190, `shabondy_1` 186×190, `shabondy_2` 186×190, `skypia_1` 186×190, `skypia_2` 186×190, `thrillerbark_1` 186×190, `thrillerbark_2` 186×190, `title_stageselect` 138×30, `zou_1` 186×190, `zou_2` 186×190 |
| `OPMenu/title_main_cross_under_LZ.bin` | `copyright_01` 256×38 (×2), `copyright_03` 300×38, `touch_text01` 256×48 (×2), `touch_text02` 256×48 (×2) |
| `OPMenu/title_main_top_LZ.bin` | `title_fix01` 200×240 ETC1, `title_fix02` 200×240 ETC1 |
| `OPMenu/vsbattle_under_LZ.bin` | `icontex_vsdantuku1` 158×24, `icontex_vsnromal1` 158×24 |
| `layout/DBZLogo.arc` | `CESA_3DS_W400` 400×240 RGB8 |
| `layout/STR_kaiwa_l.arc` | `cmn_U_sousa_kettei` 60×30 ETC1, `cmn_U_sousa_modoru` 48×30 ETC1, `cmn_U_sousa_sentaku` 60×30 ETC1, `cmn_U_sousa_start` 92×30 ETC1 |

### Redraw plan and proof (`text/en/pictures.txt`, `tools/formats/redraw.py`)

Pictures are made at build time from drawing instructions; no picture cut from the game is stored. The letters
come from the game's own `LayoutFont.bffnt` (a bold serif, the same face as the game's dialog pictures), read
from the player's dump; the build renders the English at the size of the original lettering, adds weight and an
outline in the original's colours, squeezes long text sideways to fit (as the game does with long labels), and
encodes the result in the original's format and size (`bflim.encode`), keeping the header, so the layout is
unchanged.

Proof built and checked (14 instructions, 13 picture names, written into 36 containers): yes/no, the five dialog
questions (`text_check`, `text_piratesselect`, `text_newgame`, both `text_backicon`), and seven menu buttons
(Continue, New Game, Options, Gallery, Characters, Credits, Sound). Each name was checked to hold one picture
across all containers (`text_backicon` holds two, keyed by container).

Plan for the rest, by kind:

1. Labels on plain ground (about 120, estimated): instructions only, as the proof. Fine tuning per kind of label (weight,
   outline width) after seeing them on screen.
2. Labels on art (about 110, estimated): the build reads the original picture from the dump, clears the lettering inside a
   rectangle given in the instruction (filling from the ground colours around it, which are flat or a simple
   gradient on these ribbons and plates), and draws the English on it. Needs a `clear=x,y,w,h` setting and a
   gradient fill for the gold/blue tab lettering (`fill=` already takes a top/bottom gradient).
3. Captions on pictures (about 40, estimated): the same, clearing only the caption strip.
4. Logos and legal notices: leave the title logos (a logo is a logo); the CESA and copyright notices can stay
   Japanese or be drawn as plain text (legal text: our call).
5. The ETC system font sheets and HIP pictures: only two HIPs carry Japanese (`assist_icon`: "D-Assist"; the
   CESA notice); `hip.encode` already writes HIPs, so the same drawing applies.

**Status, 2026-12-03 late (checked in the game with the driver, runs `ft-…`):** `pictures.txt` now names **269
pictures** (several lines per picture where one picture holds several texts). By name, **every picture of the
tables above with Japanese is redrawn except the ones kept on purpose**: the title logos `title_fix01/02`, the
CESA notice (`CESA_3DS_W400`, HIP and BFLIM) and `copyright_01/03`. (The earlier "289 / 36 left" counted
copies apart; by name nothing else is left.) **147 seen on screen, 122 redrawn but not seen.**
* Redrawn 2026-12-03 late, not seen: the local wireless lobby (`localonline_image01/02`, its title runs across
  both halves; `text_info14-1/2`; `icontex_doui`; `sousatex_A2/B2/key2`) and the online result window
  `result_window03` (B / W / L / D after the numbers). In the driver, Local Play stops at the "wireless
  communication disabled" message, so these wait for a run with the network layer. The Dragon Ball stage
  cards `DBZ_cellgame_02/heiti_02/kouya_02` (Cell Games, Plains, Wasteland; faint traces of the old lettering
  are left above "Plains") and the story-dialog hints `cmn_U_sousa_kettei/modoru/sentaku/start`
  (`STR_kaiwa_l.arc`, Confirm / Back / Select / Skip) were not met either.
* Seen 2026-12-03 late (Build a Pirate Crew, touch on "Set Sail!" from the starting menu): `icontex_prologue01`
  ("Skip Cutscenes"), `icon_skip01/02` (the Skip button, both states), the "Skip?" dialog; and the captain
  screen's descriptions, now broken between words (each line at most 179 LayoutFont advance units). The story
  dialogue after it is still Japanese (story text, not pictures). Each story part needs its own skip, so the
  command screen (cards, stat labels, stamps) was still not reached.
* Seen since 2026-12-02: the title screen's bottom line (`touch_text01/02`, now "Press START": decision 30 wants
  no touch, and START works there), the pause dialog's two lines (message text, `system.txt`).
* Redrawn 2026-12-03, not seen yet (Build a Pirate Crew, in the order a player meets them): `text01` (save
  screen), `sousatex_ASkip`, the ten command cards `command01..10_1/2`,
  the nine stat labels `icon_com01..09`, `text_datadelete`, `text_info09/10`. (`icon_treasurehouse01`,
  `icontex_charselect01`, `icontex_itemselect01` and `icon_start01` have been seen on the starting menu.)
* Seen: main menu (mode icons, plates, top-screen mode pictures, button hints, info line), VS menu, character
  select, stage select (the 15 stage cards), fight, pause, result screen (labels, Next arrow), Item Shop (name
  box widened, Points bar), Extras (Profile: Records card, Register Profile / Register Team; Gallery; Data Link:
  Save Data / Extra Content), Options (Time Limit, Difficulty ships, Buttons key-config sheet, Delete Data).
* Redrawn, not seen (28): the fight card's `assist_icon` "D-Assist" (no run has had a team with assists yet; the
  all-unlocked save from `tools/save/mksave.py` with the usual fight script still picks one fighter), the 20 sort
  tabs `sort_*` (crew item lists), `icon_DL01/02` and `icontex_DL1` (inside Extra Content), `icontex_menberselect`
  and `icontex_teamname` (inside a team slot), `text_roomsetting02/04` (online room).

* Looked at off-screen 2026-12-05 (every redrawn-not-seen picture above, as the build writes it, on contact
  sheets; not in the game, so where it sits on its screen is still unchecked): fine apart from these. **Fixed**:
  the blue sort tabs `sort_carry01/consume01/crate01/efficacy01/name01/skills01` and `sort_seityou1` had a dark
  band through the new letters (the old lettering was dense and dark-edged, so `/r` took dark navy as some rows'
  ground; the new `/b` leaves dark pixels out of the ground), and `icon_com02`'s label ran into its arrow (box
  narrowed). **Left**: a faint smear left of the lettering where `localonline_image01` meets `_image02`, and the
  traces above "Plains" on `DBZ_heiti_02` (known).

**Round 15 (2026-12-09, harness runs `ft-op*` on the all-unlocked save from `mksave.py`, deleted), by screen:**
* *Main menu* (both screens: mode icons, top-screen mode pictures and headings, INFO line, button hints): right.
* *Extras*: the four buttons, Profile (Records card, Register Profile / Register Team), a team slot (Team Name /
  Crew Members: `icontex_teamname`, `icontex_menberselect`, seen now), Data Link (Save Data / Extra Content):
  right. **Extra Content** starts a system applet (`0x406`) that the harness closes at once, so `icon_DL01/02`
  and `icontex_DL1` cannot be seen here.
* *VS Battle*: sub-menu (VS CPU: Normal / Your Crew), character select (title, 1P / CPU headings, tabs Battle
  Characters / Assist Characters, the GP ALL..GP 7 tabs, Info / Crew buttons, Go with these members? Yes / No),
  the plates' Battle and **D-Assist** tags, stage select, the VERSUS screen, the fight's bottom-screen card with
  **D-Assist** (`assist_icon`, seen now): right.
* *Stage cards*: **fixed.** Every card wiped the same 261-pixel strip, whatever the length of its old name, so
  short names (Zou, Skypiea) sat after a wide blur. Each card's wipe now starts 12 pixels left of
  its own old caption (found by looking for the caption's white letters with black edges; left edges from x 155
  to x 284 of the joined 372-pixel card) and is 37 rows high, not 32 (the old letters' feet showed as white dots
  under the English). Seen: the blur is down to a small patch just left of each name; on long names over dark
  art (Limited Island, Corrida Colosseum) that patch is a little darker.
* *The Dragon Ball stage cards* (`DBZ_cellgame_02/heiti_02/kouya_02`) are not in One Piece's stage list (it ends
  at Limited Legacy), so they cannot be met in VS Battle; the traces above "Plains" stay as noted.
* Not reached this round (left): the Build a Pirate Crew screens past the starting menu (`text01`,
  `sousatex_ASkip`, the command cards, `icon_com01..09` with the narrowed `icon_com02`, the sort tabs with the
  `/b` wipe, `text_datadelete`, `text_info09/10`: each story part needs its own skip), the local wireless lobby
  (`localonline_image01/02` and its faint smear) and the online room and result pictures (need the network
  layer). The result screen and the shop, gallery and Options headings were seen before (2026-12-03) and are
  unchanged.

**Round 16 (2026-12-10, harness runs `ft-gal`, `ft-shop`, deleted): word breaks.**
* *Gallery, characters*: the description box breaks a line between any two letters where it passes 14.0 of
  LayoutFont's advance at size 1 (measured on Luffy's profile: every line that fit is at most 14.0, every line
  that broke at least 14.1; so it is a width, not a count of letters). `build_english.py` now reads
  `text/en/wrap.txt` and puts the game's `^n;` between words first (`wrap_words`, our own breaks kept): the 25
  fighter profiles at 13.9 (23 changed). Seen: Luffy, Zoro, Chopper and Nami break between words; Luffy and Nami
  take 9 lines and fit the box. In the gallery the description changes only when an entry is opened with A
  (the cursor moves with a held Down).
* *Item shop*: every entry's description seen (the list wraps round to the start after the last): all break
  between words already (their breaks are in our strings); nothing changed. The crew mode's scenario items
  (`9d97b7..`, `9d9772..`, lines up to 31 units) are not sold in the shop; their box is not seen.
* *INFO line*: one line that scrolls as a ticker; no break seen.

Ways of wiping (`clear=` in `redraw.py`): `/r` fills each row with the plate's ground colour (`/b`: leaving dark pixels out of it), `/g` wipes only
grey/black/white pixels over coloured art, `/e` is `/g` keeping light pixels next to the picture's clear edge
(the white rim of the Difficulty ships), `/w` near-white, near-black and grey over photos, `/k` black only, `/t`
makes pixels clear; a trailing `s` (`/ws`, `/rs`, `/es`) then evens out the filled pixels, which removed the
streaks on the stage cards and the stripes on the Crew plate (seen). HIPs (`<pack>/<name>.hip`) are redrawn
the same way. Known faults left: where the old lettering stuck out of a Difficulty ship (Easy) its white
outline stays as a tab; a little smoke-like blur where the old stage names were.

A heavier display face for the big ribbon titles would match better than LayoutFont; any face we use must be one
we may ship or one read from the player's system at build time.

## Fonts and limits

* **Message text** uses the GRTX glyph table (checked): 28 px for Japanese (1334 glyphs: kana, kanji, full ASCII
  except ``" # $ & ' * < > @ [ \ ] ` { | } ~``), 32 px in the English/USA packs. Records: UV rectangle in a
  1024×1024 atlas, left bearing, width, advance, and the cell in pixels. Its Latin letters are nearly fixed
  width (advance `i` 12, `a` 11, `A` 13, `W` 16, space 8 px), so English runs wide; the 32 px English table of
  the USA dump is properly proportional.
  The pack has no atlas picture (`img.pac`/`dds.pac` are empty), so the game draws the glyphs from a font at run
  time (inferred). The build adds the characters the English needs with metrics scaled from the USA table
  (`glyphs.add_glyphs`); `--no-glyphs` replaces them instead (`'` dropped, `&` → `＆` …).
* **What the game draws for message text** (checked in the game with the driver): the glyphs come from
  `romfs/font/font.bcfna` (a `CFNA` file our tools do not read yet) with `FontTex_00.hip` and `mapfile.bin`, not
  from the glyph table. A character missing from that font is invisible even when the table has it: `'` `#` `*`
  `‘` are not drawn, a straight `"` comes out as a tick. These are drawn: `’` `&` `[` `]` `“` `”` `＆` `※`. The build
  therefore writes `'` → `’`, `"` → `“`/`”` in turn, `#` → `No.`, `*` → `※` (`build_english.drawable`), and adds `’`
  to the table with the metrics of `,` (`glyphs.add_like`; the Dragon Ball table has no `,`, so there it is drawn in
  like the other missing characters). The `’` kept a gap after it ("demo’ s"): the game advances by the character's cell in `romfs/font/mapfile.bin` (checked: 12-byte records, code, x0, y0, x1, y1 in `FontTex_00.hip`; `tools/formats/fontmap.py`), and the cell of `’` is 19 px like `“` `”` with the mark in its first 6 px. The build writes the player's `mapfile.bin` with the cell width of `,` for `’` (`build_english.narrow_apostrophe`); checked in the game: "demo’s". `font.bcfna` has its own widths (`’` 3 px) that the message text does not use (inferred). `′` `´` `` ` `` cannot stand in: the build has no glyph for them and they come out as `?`.
* **Boxes that squeeze text** (checked in the game): the character select list squeezes a name to its
  `char_name` box at about half the box width in pixels; `text/en/layout_boxes.txt` widens such boxes
  (`bflyt.set_widths`, applied by `layouts_en.py`). Pause buttons, the move list's Guard line and the first-boot
  dialog overflowed with the official English and were shortened in `menus.txt`, `names.txt` and `system.txt`.
* **Layout text** uses `LayoutFont.bffnt` (checked: 1904 glyphs, full ASCII, `’` yes, `é` no; proportional:
  `T` 11, `i` 6, `W` 16; cell 17×19, line feed 19). Its glyph sheet is one 1024×1024 A4 texture (8×8 tiles,
  Morton order, low nibble first), 56×51 cells of 18×20 pixels (checked by drawing: `bffnt.Glyphs`). Box sizes
  are in each `txt1` pane (`bflyt.text_boxes`: width, height, character size, buffer size; `set_texts` grows the
  buffer when needed).
* **BFLIM** (`bflim.py`, checked on all 3666 One Piece layout pictures): pixels first, then a 0x28-byte footer
  (`FLIM` header, `imag`: width, height, alignment, format, swizzle, data size). The stored picture is always
  height × width, padded to powers of two: swizzle 8 = transposed (all ETC1/ETC1A4 pictures), swizzle 4 = turned
  a quarter (the rest: RGB8 logos, RGB565/RGBA5551/L8/LA4/L4 pieces).
* Story text uses `Story/font.abc`, a ` WSA` variant (24 px, a direct code table) not fully decoded; the ETC
  system font `Font.pac` (`Font00.abc`, ASW3, with prerendered 4-bit sheets) is not decoded either (see below).

## What has to be checked on screen

1. That the mods folder wins: `mods/<title>/romfs/data_n3ds/gr/gr_johchu_jpn.pac` over the update's file
   (the update is `rom2:`, picked file by file, see `docs/engine/FILES.md`), and the layout containers over
   base and update (`pirates_under_LZ.bin` exists in both).
2. That the added glyphs (One Piece `" # & ' * [ ]`; Dragon Ball the same plus a few more) are drawn (the run-time
   atlas is inferred) and line up.
3. Overflow: the 442 (One Piece) and 406 (Dragon Ball) widest strings, above all move names in the move list
   and the character select, top-screen help lines, two- and three-line system dialogs, crew labels, item and
   trait descriptions on the bottom screen, the tutorial pages.
4. Names inserted into sentences: `7508d237` and `9ef3e6ad` follow a character name (" gains this trait." /
   " will level up."); the layout labels `charstatus_under:text_lvUP/text_skill` do the same.
5. Crew titles: how the pieces join (order, count; see above).
6. Layout labels: the credits page (`credit_under:TextBox_01`, split into lines), the column headings aligned
   with ideographic spaces, and whether any "static" label is in fact replaced at run time.
7. Redrawn pictures: weight, size and position against the Japanese ones around them; whether the layout tints
   them (the dialog lines are black in the file).

## Formats not cracked

* Fighter and assist sprites (HIP `0x22000401`, 15,755 in One Piece, and `0x22000402`): cropped and compressed.
* The two 4-bit system font sheets of `ETC/Font.pac` (HIP `0x2`, `0x08000002`): pixel order not found.
* DBZ USA has HIP kinds `0x82` and `0x441` not seen in One Piece.
* Story `font.abc` (` WSA`) glyph records after the code table.

## Sources

Formats were worked out from the files themselves, checked by rebuilding every file byte for byte. Public
descriptions used for orientation (no code copied from anywhere): 3dbrew (3DS texture layout, ETC1 tiling,
BCFNT), the Khronos ETC1 specification, Nintendo layout (BFLYT/BFLIM/BFFNT) and SARC/LZ11 descriptions in
community wikis. BlazBlue community tools for FPAC/HIP were not copied; the FPAC name hash and layout here were
checked against the One Piece files.

## Tools (`tools/formats/`, Python standard library only)

| Tool | Does |
|---|---|
| `fpac.py` | FPAC archives: list, unpack, repack; `get_file`/`replace_file` by path through nested packs and ZCMP |
| `zcmp.py`, `lz11.py` | ZCMP (zlib) and LZ11 compression |
| `sarc.py`, `bflyt.py` | layout archives, layout text boxes (read and replace) |
| `bffnt.py` | layout font maps, widths and glyph pictures (`Glyphs`) |
| `bflim.py` | layout pictures to RGBA (all formats seen) and back (ETC1/ETC1A4) |
| `grtx.py`, `glyphs.py`, `atf.py` | message tables, their glyph tables, story tables |
| `hip.py`, `etc1.py`, `png.py` | HIP pictures (ETC1A4 and paletted) to PNG and back |
| `layouts_en.py`, `redraw.py` | English layout labels; pictures drawn from instructions |
| `test_roundtrip.py` | rebuilds every file of a dump and compares |
| `build_english.py` | the English build above |
| `test_same_english.py` | One Piece's English is the same with and without the optional dumps |

Round trip (checked on this PC, all identical): One Piece base + update: FPAC 3214, ZCMP 400, SARC 118, LZ11
112 (content), GRTX 6, glyph tables 6, ATF 78, layout text boxes 980 files, HIP paletted 502, HIP ETC1A4 535
decoded, BFLIM 3666 decoded. DBZ USA + DBZ JP base + update: FPAC 5966, ZCMP 535, SARC 496, GRTX 10, glyph
tables 10, ATF 119, layouts 1098, HIP paletted 1684, ETC1A4 2400 decoded. HIP kinds not handled are listed above.

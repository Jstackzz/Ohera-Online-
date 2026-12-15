# The game's menu font: drawing a Latin string as the game's menus do

For the runtime's online menu (look A, decision 62): what is needed to draw text with the game's own letters,
read from the player's own files at run time. Reference reader: `tools\formats\fontref.py` (standard library
only; `--info`, a glyph table per string, `--png` to look). Its numbers are the ones to check a Rust reader
against. Nothing of the font is in git; pictures made with it stay out of git.

"Checked" means read from the file or seen in a picture; "inferred" means not seen in the game's code or a run.

## 1. Which file

- **`romfs/data_n3ds/layout/LayoutFont.bffnt`** (One Piece JP base, 545,528 bytes; the update has none).
- It is in the font list (`fnl1`) of 278 layouts and is the font of their text boxes (checked on every
  `.bflyt` of the base game). That
  includes the INFO line (`top_info.bflyt` `info_text_main`), the character list (`listicon_char` `char_name`,
  `gp`), the room list (`listicon_room`), the profile panel and the "1P Character Select" line.
- The other two are not for menus:
  - `LayoutFont_staffroll.bffnt` is the credits font.
  - `Dantuku/FOT-NewRodinProDB.bffnt` is in the font list of 7 story layouts.
  - `LayoutFont_staffroll.bffnt` is in the font list of 6 layouts.
- **Not the dialog font.** Message boxes ("Are you sure?", the first-boot dialogs) are drawn from
  `romfs/font/` (`mapfile.bin`, `FontTex_00.hip`, `font.bcfna`; see section 6). Look A uses the layouts' font.

## 2. The file (checked)

The file is little-endian `FFNT`, version `0x04000000`. The header is 0x14 bytes:

| Offset | What |
|---|---|
| 0 | magic `FFNT` |
| 4 | BOM `FF FE` |
| 6 | u16 header size, 0x14 |
| 8 | u32 version |
| 12 | u32 file size |
| 16 | u16 section count, 8 |

Then the sections follow one after another, each with a 4-byte magic and a u32 size that includes the 8-byte
section header.

| Section | Fields used (offsets from the section start) |
|---|---|
| `FINF` | +8 u8 type (1), u8 **height 19**, u8 **width 16**, u8 **ascent 15**, u16 **line feed 19**, u16 alternative glyph (0 = space), default widths (s8 left 0, u8 glyph 17, s8 advance 17), u8 encoding (1 = UTF-16), then three u32 pointers to TGLP, CWDH and CMAP data |
| `TGLP` | +8 u8 **cell width 17**, u8 **cell height 19**, u8 sheet count 1, u8 max width 16, u32 sheet bytes 524,288, u16 **baseline 15**, u16 **format 11 (A4)**, u16 **56 columns**, u16 **51 rows**, u16 sheet width 1024, u16 sheet height 1024, u32 **sheet data offset 0x2000** (from the file start) |
| `CWDH` | +8 u16 first glyph, u16 last glyph, u32 next; at +0x10, 3 bytes a glyph: **s8 left, u8 glyph width, s8 advance**. 1,904 glyphs |
| `CMAP` (×4) | +8 u16 first code, u16 last code, u16 method, u16 pad, u32 next; data at +0x14. Method 0 (direct): u16 first glyph, glyph = first + code − first code. Method 1 (table): one u16 glyph a code, `FFFF` = none. Method 2 (scan): u16 count, then (u16 code, u16 glyph) pairs. 1,904 characters |
| `KRNG` | +8 u16 count of first characters, then (u16 first char, u16 offset) pairs; each offset, counted in **16-bit units from +8**, points at a u16 count and (u16 second char, s16 value) pairs. 57 pairs |

The `KRNG` pairs are all −1 to +2 px, for example `T`+`a` −1, `A`+`V` −1, `P`+`.` −2.

**What the font holds:** all of ASCII, the Japanese set, and `’` `“` `”`. It has no `é`. An unknown character
falls back to glyph 0, the space (FINF alternative glyph).

**How glyphs are stored:**
- **One 1024 × 1024 sheet**, format **A4**: 4 bits a pixel, coverage only, no colour.
  - The pixels are 8 × 8 tiles, left to right and top to bottom.
  - Inside a tile the 64 pixels are in Morton order: x = bits 0, 2, 4 of the index, y = bits 1, 3, 5.
  - Two pixels a byte, the **low nibble first**. Coverage = nibble × 17 (0..255).
  - The sheet is read top row first (checked: glyphs come out upright).
- **Cells** are 17 × 19, placed (cell width + 1) × (cell height + 1) = 18 × 20 apart from the sheet's top-left
  corner. Glyph g sits in column g mod 56 and row g div 56.
- A glyph's pixels are the first *glyph width* columns of its cell, over all 19 rows.

## 3. Placing a string (checked against the file; the game's own text writer not read)

A layout text pane has a font size (sx, sy), a character space and a line space. Seen in the menus:

| Size | Character space | Used for |
|---|---|---|
| 16 × 19 | | room and list names, "tanken" |
| 14.4 × 17.1 | −1 | battle code |
| 12.8 × 15.2 | 0 or −1 | INFO line, list names, GP |
| 11.2 × 13.3 | −1 | the online timer's player names |

Line space is 0 or 2.

**Scale.** Horizontal scale = sx / 16 (FINF width) and vertical scale = sy / 19 (FINF height). 16 × 19 is
scale 1, and 12.8 × 15.2 is 0.8 both ways.

**Per character:**
- Find the glyph through CMAP.
- Draw its pixels with their left edge at **pen + left × scale x** and the cell's top on the line's top.
- Move the pen by **advance × scale x + character space**.
- Kerning, when the pair is in KRNG, adds value × scale x. Whether the game's text writer applies KRNG was
  not checked; the difference is at most 2 px.

**Lines.**
- The baseline is 15 font pixels (TGLP baseline = FINF ascent) below the line's top.
- The next line starts **line feed × scale y + line space** lower (19 at size 16 × 19).

Examples, with advance in font pixels:

| Char | `space` | `i` | `a` | `A` | `T` | `W` | `1` | `.` | `,` | `’` |
|---|---|---|---|---|---|---|---|---|---|---|
| Advance | 6 | 6 | 10 | 11 | 11 | 16 | 11 | 6 | 6 | **16** |

**`’` has an advance of 16**, the width of a full Japanese character, so "Wy’s" shows a gap after the
apostrophe. Our own drawing should give `’` the advance of `,` (6), as the build does for the message font
(`fontmap.py`).

**Readability at 3DS size.** At the font's own size letters are 11 to 16 px wide. The game's menus mostly use
character space −1 (at 0.8) or −1 to −2 (at 1.0); without it lowercase looks loose. For our lists, 16 × 19
(or 14.4 × 17.1) with character space −1 matches the game's list rows.

## 4. Colours and outline (checked in the layouts and on screen)

- **The glyphs carry no colour and no outline**; A4 is coverage only. A pane's letter colour is its
  material's colour multiplied by the pane's top and bottom colours. Those two are `FFFFFFFF` in every pane
  looked at.
- In the layouts' `mat1` (version `0x07020100`), each material is a 20-byte name followed by colours. The
  RGBA at **+12 after the name** is the letter colour (inferred from the values). It is:
  - **white `FFFFFFFF`** for the INFO line and "1P Character Select" (on the dark red band);
  - **black `000000FF`** for the list rows' names and GP (on the light paper).
- **No shadow and no outline** on these panes: text flags byte 0, so the shadow, though stored as offset
  (1, 1), scale (1, 1) and colour `000000FF`, is off.
- The outlined lettering seen in the menus is not font text. Titles ("Character Select", "Stage Select"),
  buttons ("Back", "Info") and plates are pictures (`timg/*.bflim`), redrawn by us with LayoutFont plus an
  outline we add (`redraw.py`).
- **For look A:**
  - White letters, no outline, on the dark red boxes and the INFO band.
  - Black letters on light (gold or paper) boxes. The gold of a highlighted row is a picture colour, not text.
  - Where white text sits on a busy picture, the game uses a picture with an outline; we may add a 1 px dark
    edge, but plain white is the game's own style.

## 5. Checking a Rust reader against the reference

```
python -I tools\formats\fontref.py <player's LayoutFont.bffnt> --info
python -I tools\formats\fontref.py <font> "TAVERN Wy’s" --size 12.8x15.2 --cs -1
```

The second prints, per character:
- the glyph index;
- the cell column and row, and the cell's pixel origin;
- left, glyph width and advance;
- the kerning against the next character;
- the pen and drawn x;
- `sum`, the sum of the glyph's coverage over glyph width × 19.

Matching the sums checks the sheet decoding (tiles, Morton order, nibble order). Some values on this PC's
dump:

| Char | Glyph | Cell | At | Left, width, advance | Sum |
|---|---|---|---|---|---|
| `T` | 52 | 52,0 | 936,0 | 0, 11, 11 | 10880 |
| `A` | 33 | | | −1, 13, 11 | 11050 |
| `W` | 55 | | | 0, 17, 16 | 18224 |
| `y` | 89 | 33,1 | 594,20 | | 8211 |
| `’` | 98 | | | 0, 4, 16 | 1989 |

`--png FILE` draws the line in one colour on a clear ground (nearest-pixel scaling) for looking at.

## 6. The other font: message boxes (for reference)

- Dialog and message text is drawn from `romfs/font/FontTex_00.hip`: a 1024 × 1024 ETC1A4 HIP; decode it with
  `tools\formats\hip.py`.
- `romfs/font/mapfile.bin` places each character in that sheet: 12-byte records of u16 UTF-16 code, x0, y0,
  x1, y1, 0. The game advances by the cell width x1 − x0, in 24-px rows.
- `font.bcfna` next to them has widths the message text does not use.
- See `TEXT.md` and `tools\formats\fontmap.py`. This font is pre-coloured (dark letters with a light edge), so
  it suits dialog boxes, not look A's red boxes.

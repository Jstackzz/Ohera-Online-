# Fighter and assist face pictures (for our HUD, loaded from the player's own game at run time)

Paths are under `romfs/data_n3ds/` of One Piece JP. Look in `update/` first and fall back to `base/`; for
these files only `base/` has them. All are single HIP files, kind `0x40000001`: ETC1A4, 3DS-tiled, after an
unused 1024-byte palette block. `tools/formats/hip.py` `decode()` returns width, height and RGBA (checked by
decoding and looking, 2026-12-03). Nothing from these files is in git.

| What | File | Size | Count |
|---|---|---|---|
| **Fighter face of the life bar, 1P side** (the face in the slanted box at the end of the top-screen life bar) | `ETC/OP_FaceIcon/BT_1P_<name>.hip` | 64 × 32 | 23 |
| Fighter face of the life bar, 2P side (the same face mirrored, for the right-hand bar) | `ETC/OP_FaceIcon/BT_2P_<name>.hip` | 64 × 32 | 23 |
| **Assist card** (the assist's portrait on a blue card, as on the bottom-screen cards and the character select slots) | `Bottom/op_char/char_A_<name>.hip` | 128 × 128 | 102 |
| Fighter card (full figure on a red card) | `Bottom/op_char/char_B_<name>.hip` | 128 × 256 | 23 |

The assists have no small face of their own in these folders. For a small assist face, scale `char_A` down or
cut its upper part (the face sits in about the top 60 %).

The code builds the names with these patterns (checked in `update/c0/code.bin`): `ETC/OP_FaceIcon/` +
`BT_1P_%s.hip`, and `op_char/char_A_%s.hip` / `op_char/char_B_%s.hip` under `rom:/data_n3ds/Bottom/`.
Dragon Ball's faces are in `ETC/DBZ_FaceIcon/` of the Dragon Ball update, with three-capital names
(`BT_1P_GKN.hip`, …).

## From id to `<name>`

- **Fighters, ids 500 to 522** (checked, `engine/FILES.md`: the pointer table at `0x00523228 + id*4`):
  500 lufy, 501 zoro, 502 sanj, 503 robi, 504 fran, 505 nami, 506 chop, 507 usop, 508 brok, 509 sabo,
  510 bart, 511 akai, 512 dofy, 513 jinb, 514 hanc, 515 tlow, 516 ukid, 517 fuji, 518 tech, 519 teso,
  520 luci, 521 cave, 522 asce.
- **Assists, ids 523 to 624:** the lower-case table of 102 pointers at `0x00523DF4` (1.1.0 `code.bin`;
  the upper-case copy of the same names is at `0x00523C5C`).
  - Read as `table[id − 523]` (inferred). The table's order is the order of the assist list in the character
    select (seen: Vergo, Diamante, Trebol, Pica, Bepo first), and the fight's first assist is id 523
    (`engine/SAVE.md`). Whether the code indexes it this way was not read; confirm it in Ghidra before relying
    on it.
  - The order: wrgo diam tole pika bepo blmy caes dazu bonc bibi koar srhs gome miho pink suga baby lyly
    jack shee rebe culo mans hody pero kine momo kanj kuma mori alub siro sisi jozz mark sato syur geda oumu
    syan herc tiba hare mthr thun mary guro ewan maze aron coby tasi kilr hoke apou jewe marg ssgo saii hail
    ooro ideo reoo blgr vano uluj garp capo calu croc duba baje shan siry span smok seng band wada neko docq
    inua bugy keim hach kuza bors enel wand dora dice tana cari bacc drak lafy rais peko msya kaid nnam nrob.
  - Each name has a `char_A_<name>.hip` (102 files, the same set).

## Dragon Ball's faces (checked 2026-12-09 by reading the files and both `code.bin`; not seen through the app)

The same HIP kind, header and sizes as One Piece's: `faces.rs` `decode()` reads them as they are.

| Member (ids are one numbering in both programs) | File | Size | Where |
|---|---|---|---|
| Dragon Ball fighter, 0..24 | `ETC/DBZ_FaceIcon/BT_1P_<CODE>.hip`, `BT_2P_` | 64 × 32 | One Piece's update (all 25), Dragon Ball's update |
| Dragon Ball assist, 25..154 | `Bottom/char/ch_A_<CODE>.hip` (card 100 × 79 in the corner) | 128 × 128 | Dragon Ball only: base for 25..133, update for 135..154 |
| One Piece fighter, 500..522 | `ETC/OP_FaceIcon/BT_?P_<name>.hip` | 64 × 32 | also in Dragon Ball's update |
| One Piece assist, 523..624 | `Bottom/op_char/char_A_<name>.hip` | 128 × 128 | One Piece only |

`<CODE>`: fighters Dragon Ball `0x00515A54 + id*4` (One Piece's copy `0x0052392C + id*4`); assists Dragon Ball
`0x00515B90 + (id − 25)*4` (One Piece's copy `0x005239F0 + id*4`). Ids 49, 50, 104, 110, 122, 123, 126, 134 are
empty. Two codes differ from their files: fighter 23 (files `BRL`) and assist 125 (card `ch_A_GFZ`); both programs
special-case them. The head crop `(15, 3, 72)` fits Dragon Ball's cards too.

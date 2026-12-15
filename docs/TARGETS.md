# The game files

Checked 2026-12-02. All dumps are in `<your dumps folder>` (read only). Each was extracted once with
`python -I tools\rom\extract.py <image> game\<folder>` into the ignored `game\` folder of the main checkout.

A package has several contents; content 0 (`c0`) is the game: `exheader.bin`, `code.bin` (the program,
decompressed), `exefs\`, `romfs\`, and `files.txt` (size, first 16 bytes, path of every RomFS file).

| Folder under `game\` | Title | Title ID | Dump (in the folder of dumps) | SHA-1 of the dump |
|---|---|---|---|---|
| `op-jp\base` | One Piece 1.0, cart, CTR-P-BUZJ | `000400000018EA00` | `One Piece - Dai Kaizoku Colosseum (Japan)\… Decrypted.3ds` | `eb6d0c458e72a143941b1d84c8219e84f22a5408` |
| `op-jp\update` | One Piece update 1.1.0 (title version 2080), CTR-U-BUZJ | `0004000E0018EA00` | `One Piece (Japan) update 1.1.0 - decrypted.cia` | `38cf08c86faf4fa4fdf8e21efc18d8eeb514ce8c` |
| `op-jp\dlc` | One Piece DLC | `0004008C0018EA00` | `One Piece (Japan) DLC - decrypted.cia` | `860eb68f2f863686cc9cdd76ca79c169a7f15b49` |
| `dbz-jp\base` | Dragon Ball (Japan) 1.0, eShop, CTR-P-BDVJ | `0004000000163C00` | `Dragon Ball Z Extreme Butoden (Japan) game - decrypted.cci` | `ba8582ac27de49dc907b5b31665f53f8929fe55e` |
| `dbz-jp\update` | Dragon Ball (Japan) update 1.6.0 (title version 7328), CTR-U-BDVJ | `0004000E00163C00` | `Dragon Ball Z Extreme Butoden (Japan) update 1.6.0 - decrypted.cia` | `4f42fe2656a7120bcdc8c34428398d9ce643244a` |
| `dbz-jp\dlc` | Dragon Ball (Japan) DLC | `0004008C00163C00` | `Dragon Ball Z Extreme Butoden (Japan) DLC - decrypted.cia` | `8e37ffc489e492b982bb5d094b56554fec9026dc` |
| `dbz-usa\base` | Dragon Ball (USA) 1.0, cart, CTR-P-BDVE | `000400000016CD00` | `Dragon Ball Z - Extreme Butoden (USA)\… (USA).cci` | `77c5a180a44f5c3af06ea2c2f425c8b6668322e9` |

The two cart dumps match No-Intro. The decrypted `.cia`/`.cci` files were rebuilt by a PC decrypting tool, so
another player's copy of the same title will not have the same file hash: identify a title by its program.

## The programs (`c0\code.bin`)

All load at `0x00100000`, ARM11 (ARM and Thumb, VFP).

| Program | Size | text | rodata | data | bss | SHA-1 of `code.bin` |
|---|---|---|---|---|---|---|
| **`op-jp\update`** (One Piece 1.1.0: **the main target**) | 0x44F000 | 0x100000 + 0x3BA254 | 0x4BB000 + 0x5D73C | 0x519000 + 0x35258 | 0x1BCB04 | `0c7830ba1b5580ed5f53391194de89ccbe344009` |
| `op-jp\base` (One Piece 1.0) | 0x444000 | 0x100000 + 0x3AFD34 | 0x4B0000 + 0x5D43C | 0x50E000 + 0x351B8 | 0x1BCBA4 | `7a750ddb7a7aa8f1e4335033f71c0f7bc4ee8836` |
| `dbz-jp\update` (Dragon Ball JP 1.6.0: Phase 3 target) | 0x441000 | 0x100000 + 0x3A934C | 0x4AA000 + 0x600C0 | 0x50B000 + 0x3508C | 0x188578 | `eac45decb2cb4c7059c67223c3aa0058079e6542` |
| `dbz-jp\base` (Dragon Ball JP 1.0) | 0x2D1000 | 0x100000 + 0x276760 | 0x377000 + 0x37BFC | 0x3AF000 + 0x21660 | 0x238ECC | `88963706be306c400fe11425694eee687168fd3f` |
| `dbz-usa\base` (Dragon Ball USA 1.0: English text source) | 0x2C1000 | 0x100000 + 0x266A58 | 0x367000 + 0x37108 | 0x39F000 + 0x2156C | 0x2404B0 | `957e0e8ae4888a68e7c1926c340349d4a88474b3` |

## How an update sits on its game

On the console an update title replaces the game's program, and the game sees the update's RomFS as well as
the base RomFS. The update RomFS holds only new and changed files (One Piece: 1124 files, 78 MB; Dragon Ball
JP: 1425 files, 117 MB).

How One Piece 1.1.0 opens the two (written by the runtime session, 2026-12-02; checked by tracing `fs:USER`
in Zakuro from boot into a fight, unless marked inferred; addresses are in the `op-jp\update` `code.bin`):

- **Two mounts, no overlay.** The base RomFS is `rom:`, opened once at boot and read in place (archive
  SelfNCCH, id 3, binary path type 0). The update RomFS is `rom2:` (same archive, path type 5), and
  is **not kept open**: for every file it serves, the game mounts it, looks the path up in the update's
  tables, reads, and closes, once to get the size and once more to read the data.
  Signatures: the strings `rom2:/` (at `0x174E58` and `0x2DA3A0`), `rom:/data_n3ds/` (`0x4C0894`),
  `rom2:/data_n3ds/` (`0x4C08AE`); also `content:/` (`0x4C08A4`, inferred: the DLC mount) and `data:`
  (`0x2FEABC`, the save).
- **The update wins, and the program knows beforehand where a file is.** Every file the update holds was
  read from the update (seen: `gr\gr_johchu_jpn.pac`, `OPMenu\title_main_cross_under_LZ.bin`,
  `Char\char_lufy_scr.pac`, `Char\char_zoro_scr.pac`), never from the base. Files only in the base
  (`Char\char_lufy_img.pac`, `ETC\Static.pac`, …) are read from `rom:` with **no probe** of `rom2:` first.
  So it is not "try the update, fall back to the base".
- **How it knows:** each loader in the program has it built in, by name lists and fighter ids (read from
  the program by the engine-map session: `docs\engine\FILES.md` on branch `engine-map`, which also names the
  loader thread and the size query, and notes that a missing `rom2:` shows as a hang in loading, not as an
  error). Seen from the files: 912 of the 1,124 file names of the update stand literally in the 1.1.0
  program's data (around `0x50AB70`, with pointer tables at `0x5221D8`, `0x523710` and `0x4C4380`); the
  other 212 do not (103 `sup_*_scr.pac`, 23 `char_*_scr.pac`, 86 others, palettes among them) and are
  reached by id (inferred): `char_lufy_scr.pac` and `char_zoro_scr.pac` were read from `rom2:`.
- **Counts:** base 1,797 files, update 1,124, 182 paths in both (inferred: the base copies of those are never read).
- **For a mod or a translation** this means: a changed file must go where the program will look for that
  name (replace it in the RomFS it is read from), adding it to the other one does nothing.
- **In Zakuro** nothing special is needed: given the update (`ZAKURO_UPDATE`, or the update's `.cia` beside
  the game) it serves path type 5 from the update's RomFS and runs the update's program. 3dsrecomp wants the
  update's program as a plain `.cxi` (`docs\BUILD.md`).

Dragon Ball JP 1.6.0 is **not checked**.

## What is in the RomFS (checked from the file lists)

- `data_n3ds\Char\char_<id>_{scr,col,img,pal,pal_00,vri,cti}.pac`: one fighter (script, hit boxes, pictures,
  palettes, voice, cut-in; which suffix is which is inferred from BlazBlue, not checked). One Piece ids have
  four letters (`lufy`, `zoro`, `robi`), Dragon Ball ids three (`gkn`, `vgn`, `frz`). `data_n3ds\support\`:
  the assist characters.
- **One Piece 1.1.0 = `op-jp\base` (22 One Piece fighters) + `op-jp\update` (all 25 Dragon Ball fighters,
  complete, plus patches to some One Piece ones).** Dragon Ball JP 1.6.0 mirrors it with all 22 One Piece
  fighters in its update. The two updated programs are the same engine build (inferred from size and strings).
- Most `.pac` start with `FPAC`; the `_scr.pac` scripts start with `ZCMP` (compressed).
- The DLC titles hold only small unlock files (`dlc_*.dat`).
- One Piece cart contents 1, 6 and 7 (manual, system update) are still encrypted in this dump. Not needed.
- Other top folders: `Story`, `Sound` (CRI ADX2), `Effect`, `ETC`, `Bottom` (bottom-screen pictures), `layout`,
  `OPMenu`, `Dantuku`, `BG` (stages), `Movie` (Moflex), `font`.

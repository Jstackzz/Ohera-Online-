# Save data

Binary: **`op-jp update`** (One Piece 1.1.0), all addresses from it. (C) read in Ghidra, (I) inferred,
(R) needs a run, **(run)** = seen in a headless run of `tools\build\drive.py` on 2026-12-02 (first boot from
an empty save folder with the dialog answers `400:A,520:A,640:UP,700:A`, then a second and a third boot on
the same folder; memory dumped at `0x006701C0`, `0x00668BB8`, the save file read from the save folder).

## Short answer for the runtime

- **Nothing is wrong in Zakuro's file system here. The first-boot dialogs come back exactly once**: on the
  second boot. On the third boot they are gone (run: logos at frame 380, opening movie by 760, no dialogs).
- Why: the dialogs are shown while the flag at **`0x00668BB8`** (save block offset `0x9F8`, file offset
  `0x9F0`) is 0. On the very first boot the game answers the dialogs and then saves **to slot 1** (file
  offset 0x8000), so the flag never reaches block 0, which is the only block a boot loads. On the second
  boot the load succeeds, the slot index is 0, the dialogs are answered again and the save goes to block 0
  (the file is cut back to 0x8000 bytes). (run, all of it)
- The same program runs on a console, so (I) a console shows the dialogs on the second boot too; only a
  console or Azahar can confirm it, and it changes nothing for us.
- To skip the repeat: boot twice once, or ship a save made that way. Editing the flag by hand also needs
  the block checksum redone (below).
- Archive `0x567890B4` is the look for the **demo version's save data**. "Not found" is the normal answer
  and is what the game got in these runs (result `0x70`).

## The pieces (C)

| Address | What |
|---|---|
| `0x006681C0` | The save block in memory (0x8000 bytes; the key configuration of `MAP.md` lives in it), followed at `+0x8000` (`0x006701C0`) by the request fields: `+0x08` work buffer, `+0x0C` busy, `+0x0D` request code, `+0x0E` request argument, `+0x14` result, `+0x24` **slot index** (`0x006701E4`), `+0x28` per-slot "loaded" bytes, `+0x30` "data valid". |
| `0x00705E10` | Save manager, static (ctor `0x002FEAD8`). `+0x24` command, `+0x2C` buffer, `+0x30` size, `+0x34` slot; `0x002FE8D8(mgr, buffer, size, slot)` sets the three. |
| `0x00410A74` | The save thread's loop. Command 5 = write, 7 and 0xB = read, 0xC = read `data:/DbHeros3ds2.bin`. |
| `0x001EE8BC` | The request task (priority `0x1005000`); `0x001754D8` one step for the game's own save, `0x001786FC` one step for other titles' data. |
| `0x001BDD8C` | The save sequence shown to the player (messages `SVSQ_*`): decides which request is made and for which slot. |
| `0x00203228` | Request `0x0E`: save the whole block at file offset 0 (used to create the file). |
| `0x00203760`, `0x00202E90` | Requests 2 and 0: save slot `argument − 3`. |
| `0x00203868`, `0x00202E14` | Requests 3 and 1: load. |
| `0x00202FBC` | After request `0x0A`: checks the demo's data (0x4F8 bytes, same checksum), copies a few values into the block, and **sets `block+0x9F8 = 1`** (also when there is no demo data). |
| `0x0025AA30` / `0x0025AB08` / `0x0025AAAC` | Mount archive 4 (SaveData) as `data:` / format it / commit. |

Request codes at `0x006701CD` (C, values seen in the run marked): `0x0E` create (run), 1 / 3 load (3: run),
0 / 2 save (0: run), `0x0A`–`0x0C` demo data (`0x0A`: run), `0x0D` other title's ExtSaveData. Results at
`0x006701D4`: 3 saved, 4 loaded, `0x70` / `0x71` demo data not there (run: 3, 4, `0x70`), 100 and up errors.

## The file (C, layout confirmed by the run)

`data:/OP_SAVEDATA.DAT`, blocks of 0x8000 bytes, block `n` at offset `n * 0x8000` (a build constant, the
byte at `0x004C0974` = 1, selects one file over a three-file variant).

- A block is the memory at `0x006681C8 + slot*0x8000`, 0x8000 bytes: file offset `o` ↔ memory
  `0x006681C8 + o`. `+0` u16 checksum, `+2` u16 zero, `+4` u32 random number (`rng_raw(0)`), then the data.
- Checksum: the 16-bit end-around-carry sum of all 0x4000 words of the block must be `0xFFFF` (the stored
  word is the complement of the sum of the rest). (run: holds for both blocks written)
- **Write**: open mode 7, `SetSize(0x8000)`, seek to `slot < 0 ? 0 : slot << 15` (listing `0x00410DA4`),
  write 0x8000 bytes, commit. The seek (`0x0032D63C`) asks for the file size when the position is past the
  size it remembers: that is the `GetSize` in the runtime's trace.
- **Read**: open mode 1, seek to 0, read 0x8000 bytes. Only block 0 is ever read.
- Only slot 0 has memory of its own: "slot 1" is the 0x8000 bytes after the save block, which are the
  request fields above and unrelated variables. So the block the first boot wrote at 0x8000 is not save
  data (run: 18,472 non-zero bytes, differs from block 0 in 18,108 places) and is never read.

## What the run showed, boot by boot

| Boot | Requests (code → result) | Slot index | Flag `0x00668BB8` | File afterwards |
|---|---|---|---|---|
| 1 (empty folder) | `0x0E` → 3 (by frame 300); `0x0A` → `0x70`; after the last answer `0`, argument 4 → 3 | **1** from before frame 300 | 0 → 1 in memory at the answer | 0x10000 bytes; block 0 flag **0** (block 0 = memory except that one byte) |
| 2 | `3` → 4 (loaded); `0x0A` → `0x70`; `0`, argument 3 → 3 | 0 | 0 → 1 | cut to 0x8000 bytes; block 0 flag **1** |
| 3 | `3` → 4 | 0 | 1 from the load | unchanged; no dialogs, no demo request |

Why the slot index is 1 on the first boot: (C) a save request takes its slot from the sequence
(`sequence+0x1C`, copied from `0x006701E4` by the starters `0x00183134`, `0x002D79F4`, `0x002F810C`), and
the boot's load attempts walk the slots through that same index (`0x001BDD8C`: `0x001BE494`, `0x001BEE94`,
and the load requests with `sequence+0x20 + 3`). (I) With no file to load the walk ends on 1 and nothing
puts it back; with a file the first load succeeds at 0. The exact instruction was not single-stepped.

## Other titles' data (C unless marked)

- Requests `0x0A`–`0x0C`: `0x00410930` → `0x0025ADD8` → `0x0025AE40`: opens archive **`0x567890B4`** with a
  12-byte binary path `{media, 0x000018EA, x}`, media 2 then 1, mounts it as `data:` and reads 0x4F8 bytes.
  `0x18EA` is this game's own unique id: it is this game's **demo save** ((I) for the archive's name:
  3dbrew's "Demo SaveData (for check)", from memory, not looked up). The third word is whatever the caller
  had in a register ((I): unused). Failure → result `0x70` / `0x71` → the game goes on and still sets the
  flag. **Answering "not found" is correct.**
- Request `0x0D`: `0x004107EC` → `0x0025AC40`: ExtSaveData (archive 6) of id `0x13D0`, file
  `data:/DbHeros3ds2.bin`: a bonus from another title's data. (I) for whose id that is.

## Unlocks and the rest of the block (round 3)

(C) from the block's initialiser `0x0020330C` [`save_new`] and the accessors named below; **(run)** = runs
`em-u1`, `em-u2` of 2026-12-02 on a save made as described here (deleted afterwards). Offsets are **file
offsets** of block 0; the code's own offsets from `0x006681C0` are 8 higher (`0x002EEE34` writes
`0x006681C0 + 0xE4`, which is file offset `0xDC`).

### Short answer

- **Fighters and assists are one bit table at file offset `0xDC`**: bit `id − 500`, so bits 0..22 are the
  23 fighters (500..522) and bits 23..124 the 102 assists (523..624). A new save has bits 0, 1, 10 and 15:
  Luffy, Zoro, Bartolomeo, Law (the file holds `03 84 00 …`). (C, run)
- **Setting bits 0..124 and redoing the checksum gives a save with every fighter and assist** (run: the
  game loads it, the character select lists the whole roster, the assist tab lists assists, and a
  versus-CPU fight with Luffy and the first assist runs).
- **Stages and colours are not in the save** (C): the stage select's count is a constant, 15, set in
  `0x0023EA08` (6 in cross battle), and the versus character select has no colour step (`TEAMS.md`).
- Items are a table of counts at `0x59E0`. They belong to the crew editor and the shop, not to the
  versus character select. **They come into a match only in a crew battle** (network battle type
  `0x0B`): "What else a lock can hide in a match" below.

### Making the save: `tools\save\mksave.py`

    python -I tools\save\mksave.py IN            show what is in a save
    python -I tools\save\mksave.py IN OUT        write the fixed netplay save

`IN` is `OP_SAVEDATA.DAT` or a folder with one below it (a Zakuro data folder); `OUT` a file, or a folder
that gets `OP_SAVEDATA.DAT`. The tool takes block 0 of a save the game made and sets: bits 0..124 at
`0xDC`; the first-boot flag at `0x9F0` to 1; the save's random number at `0x04` to a fixed value; the last
8 bytes to 0; the checksum. It holds nothing from the game. The result is 0x8000 bytes.

- **From a first boot's save the result is the same bytes on every PC**, SHA-256
  `9b8eaed0d1c9456f89d5233c1d6124b7a17cecba997ddedd78423d1ed9ce9b42` (the tool compares and says "the
  fixed netplay save"; exit code 0). Checked on 7 saves: two first boots, the round-3 save the game
  wrote back after the dialogs, and four saves of other sessions' runs. A first boot's file is 0x10000
  bytes; only block 0 is used. Not checked: a first boot in the app's window with the real clock (the
  random number is the only field expected to differ, and the tool fixes it).
- A save with settings, records or progress of its own gives other bytes: the tool then writes nothing
  and returns 1, or with `--force` writes it and returns 2.
- **Why the last 8 bytes**: the file block is the memory `0x006681C8`…`0x006701C8`, so its last 8 bytes are
  the first 8 of the request fields at `0x006701C0`, not save data. They are 0 in a first boot's file and
  not 0 in a file written later in a run (run).
- **On this save the game boots without the first-boot dialogs and does not write the file** on the way
  into a versus-CPU fight (run `em-n1`: the file is byte for byte the same after 4,500 frames; logos at
  420 and 700, title at 1700, fight on screen by 3700). The menu script is the usual one without its four
  dialog presses: `1560:START,1800:START,2040:DOWN,2060:DOWN,2100:A,2280:A,2460:A,2520:START,2640:A,`
  `2880:DOWN,2920:A,2980:START,3070:A,3420:A,3540:A`. **VS Battle is Down twice** since the main menu is
  one list with Grand Online open in it (decisions 42 and 58; the rollback session ran this script on
  2026-12-03: stage select at frame 3229, the save file unchanged). Run `em-n1` itself was made on the
  older library, where one Down was enough. **The press of DOWN at 2880 lands on Zoro only because he
  is still second in the list; with every fighter unlocked the lists are longer** (23 fighters, 102
  assists), so scripts that count cursor steps on a new save pick other entries on this one.
- The game saves after a fight's result in the network modes (`ROLLBACK.md`) and in versus CPU when it
  goes back to the menus; a session should start from a fresh copy of the netplay save each time.

### The block

| File offset | Memory | What |
|---|---|---|
| `0x00` | `0x006681C8` | u16 checksum, u16 0, u32 random |
| `0x08` | `0x006681D0` | `Save`, u32 size `0x8000`, u32 version `0x1770` (`*0x00522018`) |
| `0x14`, `0x18` | `0x006681DC`, `0x006681E0` | two words kept by menus of the `0x0041D000`–`0x0042F000` modules (meaning not read) |
| `0x1C` | `0x006681E4` | u32 language: 0 `jpn`, 1 `eng`, 2 `chi`, 3 `kor` (`0x0032BB78`, `0x002F970C`) |
| `0x24`, `0x44` | `0x006681EC` | key configuration, two sets of 0x20 bytes (0x14 used; default `0x00522070`) |
| `0x64`…`0x90` | `0x0066822C`… | win / loss counters of the network modes (`0x002F3660`…`0x002F3864`) |
| `0x98` | `0x00668260` | u32 money of the shop (`0x001A020C` adds, capped at 9999) |
| **`0xDC`** | **`0x006682A4`** | **fighter and assist bits**, bit `id − 500`; 0x400 bytes reserved (size at `0x4DC`). Set: `0x002EEE34` [`save_unlock_fighter`]`(block, slot, n)`. Test: `0x00300BA0` [`save_fighter_unlocked`], `0x002D769C`. |
| `0x4E0` | `0x006686A8` | a second bit table, 0x500 bytes (size at `0x9E0`); a new save has bits 283..312. Set by a script command (`0x0021CF28`, table slot `0x00502960`), tested by `0x00300EF4` from `0x00285F50`, `0x002EC79C`, `0x00423304`. (I) story and gallery progress; not read by the versus menus. |
| `0x9EC` | `0x00668BB4` | flag word, `0xEF` in a new save. Test `0x002F33E8`, set `0x002D8628`. Bit `0x10`: set once by `0x001E4EA0` and by the demo-data check; bit `0x100`: the credits entry of the gallery (`0x002298BC`). |
| `0x9F0` | `0x00668BB8` | first-boot flag (above) |
| `0x9F8` | `0x00668BC0` | 6 bytes, the first is 1 in a new save; set by a script command (`0x0021FBBC`), read by `0x001AB98C` (shop module) |
| `0x9FE` | `0x00668BC6` | **crews**, 100 × 0xBC bytes: `+0` used, `+1` member count, members of 0x24 bytes from `+8` (u16 id, byte cost at `+2`) |
| `0x5370` | `0x0066D538` | a profile block written by `0x002F8178` (present flag, 0x4C8 + 0x146 + 0x30 bytes, eight words) |
| **`0x59E0`** | **`0x0066DBA8`** | **items**, 0x180 entries of 4 bytes: u16 id (`0xFFFF` empty), u8 count (99 at most), u8 "new". Entry index = id for ids 0..`0x104`, `0x105 + (id & 0xFFF)` for ids `0x1000`..`0x1031`. Add: `0x002F46D8` [`save_item_add`]; take: `0x002EE608`. |
| `0x5FE0` | `0x0066E1A8` | three saved teams of 0x16 bytes: `+0` used, u16 ids from `+2` (three fighters, then assists), `0xFFFF` empty |
| `0x6024` | `0x0066E1EC` | u32, 0 in a new save, 100 after one versus-CPU match (run); shown by the profile (`0x0023E2D4`) |
| `0x6028` | `0x0066E1F0` | u16 fighter id of the profile, 500 in a new save |
| `0x6030` | `0x0066E1F8` | the online entry flag (`NETSTART.md`) |
| `0x6032` | `0x0066E1FA` | a second item table, 0x80 entries of 8 bytes, for item ids above `0x104` / `0x1031` |
| `0x6432` | `0x0066E5FA` | 0x80 "reward taken" bytes (`0x001EC2C0`: a table of rewards, each a fighter id or an item id) |
| `0x64B2` | `0x0066E67A` | 0x400 bytes copied from a system object |

### Who reads the bits

- `0x003013E8` [`roster_list`]`(…, out, cost, kind)` builds the lists of the character select: kind 1 =
  fighters (bits 0..22), kind `0x10` = assists (bit `i + 23` for assist `523 + i`, `i < 102`). An entry is
  listed when its save bit is set **or** its bit is set in a second table inside the fight setup,
  `0x00682924` (`setup+0x56C`): the **DLC table**, below. So the order and the length of the lists
  depend on the save: **two players with different saves see different lists**.
- How fighters get unlocked in play: `0x001EC2C0` (rewards), `0x001ED3AC`, `0x001A0108` (shop).
- Nothing in the fight code reads the table (C: no reference from the fight modules of `STATE.md`).

### What else a lock can hide in a match (round 10, C, not run)

Every function that references the save block (119) was listed and sorted for this.

- **DLC table** `0x00682924`, bit = id − 500, with three "file read" flags at `0x00682918`. Filled once at
  the title screen by `0x001EDD18` [`dlc_check`] from `content:/dlc_firstbenefit.dat`,
  `dlc_guidebook.dat`, `dlc_vjump.dat`: group 0 of a file is ids for this table, groups 1 and 2 are items,
  which it **writes into the save in memory** (`0x00203DDC`, second item table at `0x6032`). The program
  names five assists that need it: ids 554, 556, 557, 572, 612 (bits 54, 56, 57, 72, 112);
  `0x001EBAF0` [`saved_teams_dlc_clean`] takes them out of the saved teams when neither the save bit nor
  the DLC bit is set. Their files are in the base game, so with every save bit set the table adds
  nothing. (I: none of the five was picked in a run.)
- **Battle type** of a network session, `session+0x28A` (`0x00666FFA`): `0x0B` = crew battle
  (`0x001E4CEC` [`session_is_crew`]; state `0x2C` sets `setup+0x2A10` from it), 5 or `0x0F` = cross
  battle (`0x00300BC8` [`session_is_cross`]), anything else = plain versus. **Only in a crew battle** do
  the save's crews (the character select lists them instead of fighters) and items (each member's 6 bonus
  bytes and `0x12` bytes of item slots, copied by `0x002E9940` into the setup's member records and carried
  in the session header) come into a match. In a plain match nothing but the 125 bits is read.
- **Secret commands**: 11 button sequences on the title screen (`0x001ED68C` → `0x001EC2C0`), one byte each
  in the "reward taken" table at `0x6432`; ten give items, the last gives three assists (bits 54, 56, 57).
- **The online selects' own limits** (game mode 4 only): character select about 119 s (`+0x2A4 = 0x1734`,
  one off on five frames of six, shown / 60: `0x001B8B08` [`charsel_timer`]); stage select 20 s
  (`0x001E9688`). No other test that VS Battle does not make.
- Not locks, but in the save and read in a match: the key configuration (`0x24`, `0x44`) and the
  **language word at `0x1C`** (`save+0x24` in the code, getter `0x0032BB78` [`save_language`]: 0 `jpn`,
  1 `eng`, 2 `chi`, 3 `kor`; values up to 7 are tested).
- Flag word `0x9EC`: only bits `0x10` (Grand Online open; the result screen `0x001E4EA0` sets it once the
  points at `0x94` reach 300) and `0x100` (gallery credits) are tested.
- The second bit table (`0x4E0`) is read by the crew editor's name page (`0x002EC79C`, key words) and two
  story and gallery modules: not by a match.

### Not done

- All items at count 99: the table is simple, but which ids are real items was not read
  (`OP_ItemPriceList.dat` has the list) and no run tried it.
- The meaning of the 6 bytes at `0x9F8`; which ids each DLC file lists (the files were not opened).

## Not checked

Whether real progress (options, unlocks, records) survives a restart: nothing here says it would not (all
of it is in block 0, and from the second boot on saves go to block 0), but no run tested it. (R)

## Dragon Ball's save and its unlock bits (round 18)

Binary `dbz-jp update` (1.6.0). (C) read, (F) checked on the netplay save of the rollback harness
(`work\opfg-rollback\dbz\d2.data0`), (I), (R). Nothing run.

### The files

- `0004000000163C00\SYSTEM0.DAT`, `SYSTEM1.DAT`, `SYSTEM2.DAT`: **three profiles of `0x2B80` bytes each**,
  not one block of `0x8000`. (F)
- Each file has One Piece's header: u16 checksum, u16 0, u32 random, `Save`, u32 size `0x2B80`, u32 version
  `0x1770`. (F)
- The checksum is the same 16-bit end-around-carry sum as One Piece's: it gives `0xFFFF` on all three files,
  computed by `tools\save\mksave.py`'s `checksum`. (F)
- In memory, profile *p* lies at `0x0065A0D0 + p × 0x2B80`, which is `g_save_block` `0x0065A0C8` + 8, as One
  Piece's file lies 8 bytes past its block pointer. The profile in use is the word at
  `g_save_block + 0x82E8` = `0x006623B0`. (C, `0x002F0D34`)

### The unlock bits (C, F)

`0x002F0D34(g_save_block, id)` tests **file offset `0xE4` + id / 8, bit id & 7** of the profile in use.
There is no second table such as One Piece's DLC table, except for two assists (below).

| Ids | What | Listed by |
|---|---|---|
| 0..24 | the 25 fighters | the select's fighter list `0x002DDBF8` (`+0x24A` = 0) |
| 200..224 | **the EX form of fighter id − 200**, a separate entry in the list | the same, but not in mode `0x15` and not in a cross session of modes 4 / 5 |
| `0x19`..`0x9A` | the assists (130 slots; the 8 empty ones are skipped by the table `0x005143CC`) | the assist list (`+0x24A` = 1) |
| 117 (JAK), 118 (GIN) | two assists **not unlocked by their bit**: the word `0x00670454` decides (I: a download or special offer flag, not in the save) | the same |

- **Stages:** no stage test calls `0x002F0D34` (C: its 13 callers test fighters, assists or EX ids). The
  stage list in versus CPU on the netplay save is the full 0..15 (run, rollback). So stages are not locked (I).
- **The netplay save today** (`d2`, profile 0): fighters 21 of 25, missing 20 GKG, 21 BIL, 23 BRI and 24 SGS;
  17 assists; no EX bit. (F)
- Codes by id: the fighters from `0x00515A54`, the assists from `0x00515B90` (id − `0x19`):

      0=GKN 1=CRR 2=GSN 3=PIC 4=RAD 5=NAP 6=VGN 7=GNU 8=FRZ 9=GKS 10=VGS 11=TRK 12=JET 13=GSS 14=CEL 15=GHN
      16=GHS 17=BUZ 18=BUJ 19=GTK 20=GKG 21=BIL 22=BDK 23=BRI 24=SGS
      assists 25..154 as in CROSS.md "Assists across the games" (empty: 49, 50, 104, 110, 122, 123, 126, 134)

- **EX forms that exist:** 21 of 25. BUJ, GKG, BIL and SGS have no `_EX` files (formats-text's note).
  Set their EX bit only if the stand-in cards are there; otherwise the list shows an entry whose files are
  missing (I).

### What `tools\save\mksave.py` needs for Dragon Ball

| One Piece today | Dragon Ball |
|---|---|
| `OP_SAVEDATA.DAT`, one block of `0x8000` | `SYSTEM0.DAT`..`SYSTEM2.DAT`, `0x2B80` each: write all three, or at least the profile in use (the word `0x006623B0`, the profile chosen at the title; (I) 0 on the netplay save) |
| bits at `0xDC`, ids 500..624 | bits at **`0xE4`**: ids 0..24 (fighters), `0x19`..`0x9A` minus the 8 empty slots (assists), and 200..224 for the EX forms (the 21 that exist) |
| first-boot flag `0x9F0` | not read for Dragon Ball. The harness save `d2` is already past its first boot, so take it as the input and set only the bits and the checksum (the tool keeps every byte it does not set) |
| random `0x04`, last 8 bytes `0x7FF8` | random at `0x04` likewise. Whether the last bytes of a `0x2B80` profile are save data is (R); leave them |
| checksum at `0x00` | the same function, over `0x2B80` bytes |
| `EXPECTED` SHA-256 for version `0x1770` | a new table keyed by (game, version): both games have version `0x1770` |

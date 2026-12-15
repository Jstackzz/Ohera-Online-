# How the game opens its files (base game and update)

Binary: **`op-jp update`** (One Piece 1.1.0, `code.bin` SHA-1 `0c7830ba…4009`, loads at `0x00100000`).
Every address below is from that binary; each has a signature in `tools/sig/sigs.json` (names in brackets).
(checked) = read in the Ghidra project; (inferred) = not proven.

## Short answer for the runtime

- The game uses **two separate archives and picks between them itself, file by file**. There is no
  fallback and no layering done by the system:
  - `rom:` is the **base game's RomFS**: `FS:OpenFileDirectly`, archive `0x00000003` (SelfNCCH), binary
    low path `{0, 0, 0}`. Mounted once at start. (checked)
  - `rom2:` is the **update's RomFS**: the same call with binary low path `{5, 0, 0}` (what Citra calls
    `SelfNCCHFilePathType::UpdateRomFS`). (checked: the two mount functions differ only in that word)
- So the runtime must answer SelfNCCH low-path type **0 with the base RomFS and type 5 with the update
  RomFS**. If type 5 is not served, every Dragon Ball fighter, every fighter script and the 1.1.0 story
  scripts fail to load.
- `rom2:` is **not kept mounted**. The loader thread mounts it, reads one file and unmounts it again, for
  every single request that is flagged "update" (and the size query does the same). One more user mounts
  it for as long as a sound stream plays. Mount and unmount must be cheap and repeatable. (checked)
- Which archive a file comes from is **hardcoded in each loader**: a flag passed by the caller, decided
  from a name list or from the fighter id. Examples (checked):
  - story scripts: a NULL-terminated list of 21 file names at `0x00524114`; a name in the list is read
    from `rom2:/data_n3ds/`, anything else from `rom:/data_n3ds/` [`story_script_load`, `0x00184950`];
  - fighter scripts `char_<id>_scr.pac`: always `rom2:` (the update carries a script for all 48 fighters);
  - fighter hit boxes `char_<id>_col.pac`: `rom2:` for every Dragon Ball fighter (id < 500) and for the
    One Piece ids 503, 505, 510, 511, 512, 515 only: exactly the six One Piece `_col.pac` files the
    update ships (robi, nami, bart, akai, dofy, tlow) [`battle_load_fighter_files`, `0x001F9838`].
- (inferred) Because the hardcoded lists mirror what the update ships, **one merged tree in which the
  update's file wins, served for both `rom:` and `rom2:`**, should behave the same. Checked only for the
  hit-box files above; 182 of the update's 1124 files also exist in the base game, and I did not check
  every loader. Serving the two archives separately is the safe choice.
- Paths are plain ASCII built with `sprintf`, converted to UTF-16 for the FS call, always
  `rom:/data_n3ds/<dir>/<file>` or `rom2:/data_n3ds/<dir>/<file>` (a few `rom:/sh/...` shaders).

## The pieces

| Address | Name in `sigs.json` | What (all checked unless marked) |
|---|---|---|
| `0x00107404` | `fs_mount_rom` | Mounts an archive name on SelfNCCH low path `{0,0,0}`. Called once, from `0x00104EB4`, with the name at `0x00104EE8` (`rom:`). |
| `0x002FEEE4` | `fs_mount_rom2` | Same, low path `{5,0,0}`. Always called with the name `rom2:/` and a work buffer the caller allocates. |
| `0x00109E68` | `fs_open_selfncch` | The shared worker: `FS:OpenFileDirectly(archive 3, empty archive path, binary file path of 12 bytes, read)`. |
| `0x0032FD5C` | `fs_register_archive` | Puts the opened archive under a name in the mount table at `0x006DA450` (32 entries of 16 bytes: name as u64, object, flag). |
| `0x002F98E8` | `fs_unmount` | Removes a name from that table and closes the archive. |
| `0x003301BC` | `file_request_add` | Queues a read: `(pool, buffer, path, offset, size, chunk, &handle, command, content_flag, content_arg, update_flag)`. A request is 0x130 bytes: `+0x000` buffer, `+0x004` path (256 chars), `+0x108` offset, `+0x10C` size (0 = whole file), `+0x110` chunk size, `+0x118` state, `+0x11C` command (0 read, 0xFFFF quit), `+0x120` bytes done, `+0x124` content flag, `+0x128` content arg, `+0x12C` **update flag**. The pool is the global at `0x005532D0`. |
| `0x002FF5C0` | `file_request_rom` | Wrapper: read from `rom:` (flags 0). 41 callers. |
| `0x002FF2FC` | `file_request_rom2` | Wrapper: read with update flag 1. 9 callers. |
| `0x002FF2C8` | `file_request_content` | Wrapper: read from the DLC archive `content:` (content flag from the caller). 2 callers. |
| `0x0024DCD4` | `file_thread_main` | The loader thread. Takes requests off the queue; if `+0x12C` is set it allocates a buffer, calls `fs_mount_rom2`, opens and reads the file, then `fs_unmount("rom2:/")`. If `+0x124` is set it goes through the DLC object at `*0x00520FE8`. Retries a failed read forever. |
| `0x0024D940` | `file_size_rom2` | Size of a file in the update: mount `rom2:/`, open, get size, unmount; retries every 0.5 s until it works. Reached through the file system object's vtable (`+0x2C`; `+0x28` is the `rom:` version). The object is at `*(*0x00523FD8 + 0x30)`. |
| `0x002D2C74` | `loader_set_path` | `(loader, slot, mem_tag, dir, name, is_content, content_arg, is_update)`: builds the path of one load slot with the prefix `rom:/data_n3ds/`, `rom2:/data_n3ds/` or `content:/` and stores the file size. Used by the battle loader for every fighter, assist and stage file. |
| `0x002D72E4` | `loader_read_by_prefix` | Reads a whole file given a full path: a path starting with `rom:` goes to `file_request_rom`, **anything else to `file_request_rom2`**. |
| `0x002DA24C` | `stream_open` | Opens a sound stream file; with its second argument set it mounts `rom2:/` and keeps it mounted (buffer in `0x00520F84`) until the next call. Used for the BGM `.awb` files. |
| `0x001F9838` | `battle_load_fighter_files` | Builds the file list of a fight (see the fighter ids below). |

Other archives (located, not studied): save data `0x0025AA30`, a second save archive `0x0025AC40`, DLC
content `0x0025ACDC` (title id high word `0x0004008C`, mounted as `content:`), and archive `0x567890B4`
opened by `0x0025AE40` (inferred: another title's save data, for the cross-game bonus).

## Fighter ids (found on the way, used by every later section)

- (checked) A fighter id **below 500 is a Dragon Ball fighter**: file names come from a table of whole
  names at `0x005221CC` (`char_gkn_scr.pac`, …, 25 entries in roster order: gkn crr gsn pic rad nap vgn gnu
  frz gks vgs trk jet gss cel ghn ghs buz buj gtk gkg bil bdk brl sgs).
- (checked) An id **of 500 or more is a One Piece character**: the name is `char_%s_…` with the short id
  from the pointer table at `0x00523228 + id*4`: 500 lufy, 501 zoro, 502 sanj, 503 robi, 504 fran, 505 nami,
  506 chop, 507 usop, 508 brok, 509 sabo, 510 bart, 511 akai, 512 dofy, 513 jinb, 514 hanc, 515 tlow,
  516 ukid, 517 fuji, 518 tech, 519 teso, 520 luci, 521 cave, 522 asce; 523 and up are the One Piece assist
  characters (three capital letters: KAR, KIB, DEN, …).
- Assist ("sup") files use their own tables (`0x00522500` …) with the split at id `0x20B` (523).

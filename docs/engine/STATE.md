# What is fight state (for rollback)

Binary: **`op-jp update`** (One Piece 1.1.0); all addresses from it. (C) read in Ghidra, (I) inferred,
(R) needs a run. Extends `MAP.md` section 5. "Fight code" below means the modules `0x001C0000`–`0x001DB000`
(characters), `0x0023F000`–`0x00246000` (object manager), `0x00277000`–`0x00285000` (BBScript),
`0x002DC000`–`0x002E7000`, `0x00438000`–`0x0045D000` (objects). `0x00430000`–`0x00437FFF` is the fight's
HUD ("cockpit"), not simulation.

Method for "who touches it": every data reference Ghidra found into each object, grouped by the module of
the referencing function; and for "what the update reaches": the direct-call graph from the update's roots
(`objmgr_update`, `objmgr_cmd_queue`, the camera update, `rules_update`, and every method in the character
and object vtables), 1,514 functions. **Virtual calls other than those vtables are not in that graph**, so
"does not reach" is (I) unless said otherwise.

## Short answer

1. **Two static objects outside the object manager are simulation state and must be in every snapshot**:
   the block at `0x0068AA04` (camera / screen) and the small block at `0x0068A9E0`. (C)
2. The other three (`0x00666BCC`, `0x00697058`, `*0x005268E4`) are written by the fight but not read back
   by it: presentation. They have to be restored for the picture to be right, not for sync. (I)
3. **The per-frame update does not allocate or free heap memory** (I, by the call graph), with three
   exceptions listed below; none happens in an ordinary frame.
4. **`g_frame_skip` is written in one place, the display pacing, from the VBlank counter.** No fight code
   reads it. Calling `battle_frame(scene, 0)` directly is the clean way to re-run a frame.
   **The draw half does three things a frame run with 0 misses** (section 4): the script event `0x16` of
   every drawn object, the animation frame of the stage models, and the flash request.
5. **Every sound start goes through one function, `0x0030D370`, and that function has a mute switch
   nobody uses**: bit `0x20000` of `0x006823C0`. (C)

## 1. Objects outside the object manager

| Object | Fight code touches it | Verdict |
|---|---|---|
| `0x0068AA04`–`0x0068B444` (`0xA40` bytes) [`g_camera`] | **73 fight functions read and write it** (characters `0x001C184C`…`0x001D9100`, scripts `0x00283220`, objects, `objmgr_switch_request`). Most used: flags `+0xC0` (`0x0068AAC4`, 86 references, written), view position `+0x60`/`+0x64`, `+0x6C`…`+0x74`, `+0xA8`, a table from `+0x15C`. Updated every frame by `0x00246990` [`camera_update`] in the update half. | **Simulation state.** (C) |
| `0x0068A9E0`–`0x0068AA04` (0x24 bytes) [`g_battle_misc`] | Read and written by `0x00241AB4` (start of `objmgr_update`), `objmgr_cmd_dispatch`, `0x00244804`, and fight functions `0x002E1D64`, `0x002E2974`, `0x00456300`, `0x00458860`; `+0x10` is written from scripts. Its only other use is the draw-half call `0x0020A5E8`. | **Simulation state.** (C) What it means: not read. |
| `0x00666BCC` [`g_battle_subobjs`] | An array of 9 object pointers; `0x00248F7C` [`battle_subobjs_update`] calls `vptr+0xC` of each active one every update, then updates the layout. Scripts start number 2 (`0x002822C0`, `0x002840C0`: duration, counter, two values); nothing in the fight reads them back. Several of their functions test `g_frame_skip`. | Presentation driven by the fight (screen effects). (I) Not needed for sync; needed for the picture. The objects are heap objects. |
| `0x00697058` (layout / HUD) | Fight code only hands it to HUD calls (`0x002E70E8` → `0x00204C84`, 41 callers; pane lookups). One read at `0x002E1B90`, not followed. | Presentation. (I) |
| `*0x005268E4` | Only the battle scene, `0x001F1BF4` and its constructor / destructor touch it. No fight code. (C) | Presentation. (I) |

Also outside the manager, from `MAP.md`: both random states, the two team pad tasks, the replay object's
counters, the battle setup struct (`+8` flags and the frame counters change during a fight).

Found on the way:

- **Renderer handles owned by objects.** An object holds up to four slot numbers of the graphics object
  `*0x00520E94` (bytes `+0x34`…`+0x37`); `0x00457840` [`obj_release`] gives them back
  (`0x002E5274`) when the object ends. So the update half changes a table inside the renderer. (C) A
  snapshot that restores the fight but not that table can leave an object pointing at a slot that was
  reused. Whole-state snapshots cover it; a reduced snapshot has to include the table. Where the slots are
  taken: not read.
- A scratch buffer of 0x4000 bytes, `*0x00520F8C`, allocated on first use by `0x0033103C` and used inside
  the update (`0x002C57E0`). Contents are per-frame; only the pointer must stay valid. (C)

## 2. Heap during a fight

`new` = `0x00338340` / its copy `0x003358E8`, array `new` = `0x003352F0`, allocator `0x0032AE90`, `free`
= `0x00337200` [`heap_free`]. From the update's roots the call graph reaches them only here:

| Path | When |
|---|---|
| `objmgr_update` → `0x00243E04` → `0x002C57E0` → `0x0033103C` → allocate | Once, the first time (the scratch buffer above). (C) |
| `rules_update` → `0x001F1BF4` / `0x001F2044` → … → `new` | When the rules end a round or the match: the next screens, tasks and loads are created there. (I) for "only then". |
| object release `0x00457840` → `0x0033038C` → free | When an object ends, and only for a pointer inside one pool. (C) for the path; how often: (R). |

Everything else the fight uses is inside the three blocks made at fight start (`MAP.md`). To confirm by a
run: dump the heap's management words at two frames of a fight without a round end and compare. (R)

## 3. `g_frame_skip` (`0x00520DC8`)

- **Written only by `0x00183208`** [`frame_pace`], a method of the display object (vtable slot
  `0x00502214`, called from `0x00208F5C`): it compares the VBlank counter (`0x002FABF8(0x402)`) with the
  count at the last presented frame; while the game is late the counter goes up (to 9 at most) and that
  many passes are not presented; when it is above 1 the function waits 10 ms and counts down. (C)
- Readers: the 17 callers of `frame_skip_test`: `battle_scene_run` (the draw flag), the display's begin
  and end of frame (`0x001DEE10`, `0x001DEF78`), `present_task`, the draw prelude `0x002D9F60`, and
  HUD / effect modules (`0x00176640`, `0x00211088`, `0x002D04E0`, `0x002D19D0`, `0x002D7728`, `0x0030555C`,
  `0x00305D1C`, `0x0030964C`, `0x003098D8`, `0x0030AF84`, `0x0030B338`, `0x00419C84`). **None is in the
  fight code.** (C)
- A pass of the main loop always runs exactly one `battle_frame`, drawn or not. (C) So the simulation does
  not depend on the counter (I); the HUD and effect modules above may animate differently on skipped
  frames (R).

## 4. The draw half of `battle_frame` (round 3)

`battle_frame(scene, draw)` `0x001DE160` runs the same update whatever `draw` is. With `draw` it also
calls, in this order (C):

| Call | What it does | What it writes that outlives the frame |
|---|---|---|
| `0x002D9F60(&0x00666BCC)` [`battle_draw_prelude`], before the update, also when paused | Does nothing when `frame_skip_test()` is true (it tests `g_frame_skip` itself). Calls `vptr+0x10` of the nine screen-effect objects, draws HUD layer 1 (`0x002049E4(&0x00697058, 1)`), and when the flash request `0x00666BF4` is set draws a full-screen quad (`0x002FEE3C`) and **clears the request**. | The flash request ((I) set by the fight, taken by the draw). The screen-effect objects' own draw state: not read. |
| `objmgr_draw` `0x002415C4`, after the update | For every object of the draw list (`objmgr+0x56D5C`, next at `+4`) with `obj+0xDC` set: `0x0043D8BC` [`obj_draw`]. Then the eight trail groups of `*0x00524DB4` (`0x002340F4`; reads the camera scale `0x0068AAC0`). | See below. |
| `0x0020A5E8(&0x0068A9E0, paused)` [`stage_list_draw`] | For every entry of the list `0x0068A9E8` (stage and background models; kind at `+0x40`): `0x0041A9B4`: draws it at frame `entry+0x1C` (`0x0040407C` for the stage) and then does **`entry+0x1C += 1`**. `0x0040407C` also counts down four timers of the stage object (`+0x5C`…, stage 4, or stage 0 in a cross battle) and sets four "shown" bytes (`+0x6C`…). | **The animation frame of every stage and background model, and those timers, advance only in drawn frames.** |
| `0x002049E4(&0x00697058, 0)` [`hud_draw`] | Hands every HUD layout of layer 0 to the layout renderer (`hud+0x223C`, `vptr+0x10`). | Nothing found. (I) |

`obj_draw` (C):

1. **Runs the object's script handler for event `0x16`**: `vptr+0x48` = `0x0043B1E8` [`obj_script_event`]
   `(obj, 0x16)`, which steps the BBScript block at `obj + 0x120C + event*0x18` with `bbs_step` and can
   switch the object's state. `obj_draw` is the only place in the program that raises event `0x16`. **So a
   script can have code that runs only when the frame is drawn.**
2. Draws the sprite through `0x00456300`: it sets the object's sprite part (`obj+0x88`) from an entry of
   the pose ring and **puts the old values back before it returns**. Afterimages are older ring entries.
3. The pose ring itself (18 entries of 0x6C bytes from `obj+0x930`, index `obj+0x10C8`) is filled by
   `0x004545A0` [`obj_pose_push`] (vtable `+0x34`, raises event `0x27`), which **`objmgr_update` calls**:
   the update half, so it is there whether or not the frame is drawn.

### What later frames read from it

- **Nothing the update half reads, with one possible exception.** The update writes the stage models'
  frame counter (to 0, to restart an animation: `0x00241AB4`, `0x002442B4`) but never reads it. (C for those; (I) for the screen-effect objects and the HUD.)
- **The exception is event `0x16`.** If any script registers a handler for it, that handler's effects are
  missing from frames run with `draw = 0`. Run `em-w1` (Luffy against Zoro, 3,300 fight frames, K.O.
  included): the handler pointer of the first six objects of the draw list was 0 in every frame, while
  the pointers of events 0 and 1 of the same objects were set most of the time (run `em-w2`, so the watch
  works). Not checked: other fighters, assists, projectiles further down the list. **To be sure for every
  script, count calls of `0x0043B1E8` with `r1 == 0x16` that find `*(r0 + 0x141C) != 0`** over the
  recorded matches; or, in the override for frames run again, walk the draw list and call
  `obj_script_event(obj, 0x16)` for every object with `obj+0xDC` set: free when there is no handler, and
  right when there is one.
- **Picture state that falls behind**: after going back N frames and running them with `draw = 0`, every
  stage model's `entry+0x1C` (and the stage timers) is N lower than in a straight run. That is the "state
  leaves the straight run in the first frame" of `ROLLBACK.md`. It does not feed back into the fight, but
  a whole-memory comparison sees it and the background animation would slip by N frames at each rollback.
  Fix in the override: for a frame run without drawing, add 1 to `entry+0x1C` of every entry of
  `0x0068A9E8` with `entry+0x44` set (what `0x0041A9B4` does besides drawing). The stage-4 timers only
  delay four background models at fight start.
- GPU work: every draw call of the fight is under the calls above. The update half's only calls into the
  graphics object are the slot releases of section 1. (C) That no update-half function writes to the
  command list is still (I); the run to settle it is a GX-submission count over a pass with `draw = 0`.

## 5. Sound started by the fight

- **Start: `0x0030D370`** [`sound_start`]`(pack, name, player list id, slot, try_other, flags)`: finds a
  free player in the list, stops it if busy, sets the cue (`0x001F017C`) and starts it (`vptr+0x10`).
  It returns 0 without doing anything when **`*0x006823C0 & 0x20000`** is set and `flags & 8` is clear.
  No code in the program sets that bit. (C) So setting it during re-run frames silences them.
  (R): callers get "not started" back; whether any fight code acts on that was not checked.
- Its 8 callers; the ones the fight uses:
  - `0x002FAF04` [`sound_play_name`]`(kind, category, name, &handle, …)`: called by `objmgr_update`,
    `objmgr_assist_request`, characters (`0x001C1B94`, `0x001C206C`, `0x001C2168`, `0x001C35C8`), and
    `0x002E2F80`, `0x002E5A0C`, `0x002E6314`, `0x0043B8A8`, `0x0043C38C`, `0x00440C10`, `0x00445D94`,
    `0x004587B8`.
  - `0x002F1E5C` [`sound_play_name2`]: from `0x002E2380` (script command, reached from `obj_update`),
    `0x0043F684`, `0x004560E0`.
  - `0x00282790` [`sound_play_script`]: from `0x0043F684`, `0x004560E0`.
- Stop: `0x002FF288` [`sound_stop`] (fight callers `0x002DC338`, `0x002E52A8`, `0x002E59D4`, `0x0044A7E8`).
  Volume / parameter: `0x002D5858` [`sound_set_param`].
- **The fight asks whether a sound is still playing**: `0x00282338` [`sound_is_playing`], from
  `0x00446D18`, `0x00449E80`, `0x00450EC0` (script commands). In `0x00446D18` the answer only decides
  whether to change that sound's volume, nothing in the fight state. (C) The other two: (I) the same.
  If one of them did feed back, sound would be a sync input; worth one look by whoever owns rollback.
- The sound manager's table is at `0x00670320` (pairs of player-list id and "present", 0x36 entries);
  categories 0x23–0x2E are the fight's packs (`0x0030935C`).

What a rollback has to do: mute starts while re-running frames that were already heard, and decide what to
do with a start that exists only in the corrected frames (play it late) or only in the discarded ones
(stop it: `sound_stop`, or the player's `vptr+0x14`). The cue name and the frame are available at
`sound_start`, which is the one place to hook.

## 6. The role-dependent parts, event `0x16`, and the warnings at a rematch (round 4)

Answers to the rollback session's questions of round 4 (`ROLLBACK.md`, Open 3 and 4, and the runtime's
finding).

### The start of the object manager: `+0x2A4`…`+0x5B08`

How `0x001DBAD4` [`battle_scene_alloc`] lays out the first `0x56D44` bytes (C):

| Offset | What |
|---|---|
| `+0x18 + i*4` | per member, the number of its file set (files `0xB4 + n`, `0xBE + n`, `0xC8 + n`…) |
| `+0x9C`, `+0xB0`, `+0xC8`, `+0xDC` | per member and team, the slots of the two sound packs, −1 = none (`TEAMS.md` section 3) |
| `+0xF4` | 22 records of `0x18` bytes (to `+0x304`) |
| `+0x354` | 20 words (to `+0x3A4`) |
| `+0x3F4 + n*0x7DF0` | **11 file indexes of `0x7DF0` bytes**, n = `team*5 + slot` (the eleventh: not identified); they end at `+0x56D44` |

A file index is how a character finds a piece of its packs by key: `+0x10` number of direct entries,
`+0x2028` the direct table (pairs: address, key; sorted by key), `+0x14` number of indirect entries,
`+0x20` their table (pairs: number, key), `+0x1020` the addresses those numbers stand for. Lookup:
`0x001FEA74` [`char_index_find`]`(index, key, &out)`, a binary search. `battle_scene_init` fills it from
the member's packs when the fight is built.

So the range the two roles differ in is the end of the record table, the 20 words, and the first part of
member 0's file index: **addresses of loaded data, and counts**. (C) for what is there.

- Is it read by the fight? **Yes, all the time**: every sprite, collision box and script chunk is found
  through an index. What is read is an address. The data behind it is the same on both sides.
- Why it differs: the heaps are laid out differently, because the fight's start loads things for the
  local team only (`battle_scene_init` asks `net_role()` before it loads the bottom screen's cards). (C)
- Why only this part differs and not the other ten indexes: not found. (R)
- (I) Leaving it out of the hash is right, and it has to stay in the saved state (it is inside the
  object manager's block, so it does). An address taken from it and kept in a character or an object
  would show up in the `chars` / `objs` hashes; those were equal, so none is kept there.

### `+0x56DF8` (`rules + 0x68`)

It is not "the local player won". (C)

- Written once, by the round's judge `0x001F33E8` [`rules_round_judge`] (called from `rules_update`), at
  the moment a round is decided: `rules[0x1A] = `**`0x0018FC74`** [`team_life_half`]`(_, team)`, with
  `team = net_role() − 1` in modes 4 / 5 and 0 in every other mode.
- `team_life_half` adds up `char + 0x904` (life) and `char + 0x908` (full life) over the team's fighters
  and returns **0 when the team has less than half its life left, 1 otherwise**.
- So it is 1 on the winner's side when the winner kept half its life, 0 on the loser's side (no life
  left), and **0 on both sides when the winner won with less than half**.
- Read once: `0x001DD194` [`battle_scene_exit`] copies it to `scene + 0x3B70` for what comes after the
  fight. (I) the result screen's rating or reward. Nothing in the fight reads it.

Leaving it out of the hash is right. The value each side shows after the fight is its own.

### Script event `0x16`: no script in the game answers it

An event can act on an object in three ways (`0x0043B1E8` [`obj_script_event`], C):

1. a handler block, `obj + 0x120C + ev*0x18`: set by script command `0xF` (`0x0043F434`
   [`obj_event_on`]), cleared by command `0x11`;
2. a "go to" entry, the s16 at `obj + 0x1210 + ev*0x18` (−1 = none), with the flag at `+0x1214`: set by
   commands `0x1D` (`0x0043E174` [`obj_event_goto`]) and `0x1C`;
3. the native hook: when `obj + 0x74` is not 0, `0x001CBE10` [`obj_event_native`]`(obj, ev)` calls a
   function of the object's class chosen by its state (`0x001D0BA4`, vtable `+0x198 + state*4`).

A script command is a word: id in the low 16 bits, bits 16 and 17 open and close a block, the top byte is
its length in words; arguments follow. The script packs are zlib data behind a 16-byte `ZCMP` header.
With that, every file of the game was searched (base and update, 2,921 files, 638 script packs), in
memory, nothing kept:

- command `0xF` with event `0x16`: **none**. The same search finds about 14,100 handlers for 35 other events
  (0: 6,604, 1: 3,553, `0x17`: 607, `0x15`: 36), so the search reads the format right.
- commands `0x1C`, `0x1D`, `0x1E` with event `0x16`: **none** either.

So ways 1 and 2 cannot happen for event `0x16` with this game's scripts: no fighter, assist or
projectile has such a handler, and **the fix-up for it never has anything to do**. It costs nothing to
keep. Way 3 was not read (about 130 state functions a class). (R) To close it: count, in the override of
`obj_script_event`, the calls with event `0x16` on an object whose `+0x74` is not 0.

### The 153 warnings at a rematch

They are the session's own hash, not the game. (I), from the arithmetic:

- The hashed list is `objmgr=0x52419C>0x6000:0x50DF8; rules=0x52419C>0x56DFC:0x13C8;
  chars=0x52419C>0x56D8C>0:0x986D0; objs=0x52419C>0x56D88>0:0x66C10; …`: three regions reached through
  the pointer `*0x0052419C` [`g_objmgr`].
- With that pointer 0 the list reads `0x6000`…`0x56DF8` (81 pages, the first is `0x6000`: the address
  in the warning), `0x56DFC`…`0x581C4` (2 new pages), then, the pointer at `0x56D8C` reading as 0,
  `0`…`0x986D0` (70 new pages); the objects add none. **81 + 2 + 70 = 153.**
- The pointer is 0 between two fights: `0x001DE610` [`battle_scene_dtor`] sets it to 0 when the battle
  scene goes, and `battle_scene_alloc` sets it again when the next one is made. These two are its only
  writers. (C) At a rematch the session still hashes (or saves) through it in between; a page is
  reported once, so it shows once.

Harmless: both sides read the same zeros. To be clean, skip a region whose pointer chain meets 0, and
do not count such a frame as a compared hash.

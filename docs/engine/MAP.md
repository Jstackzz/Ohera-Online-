# Engine map: One Piece 1.1.0

Binary: **`op-jp update`** (`game\op-jp\update\c0\code.bin`, SHA-1 `0c7830ba1b5580ed5f53391194de89ccbe344009`,
loads at `0x00100000`; text `0x100000`+`0x3BA254`, rodata `0x4BB000`, data `0x519000`+`0x35258`, bss `0x54E258`+`0x1BCB04`: it starts right after the data, not on the next page).
**Every address in this file is from that binary.** Names in `[brackets]` are the signature names in
`tools/sig/sigs.json`; `python -I tools/sig/find.py <code.bin>` gives the address in another build
(carry-over table at the end).

Marks: **(C)** checked = read in the Ghidra project (decompiler and listing); **(I)** inferred = fits what was
read but not proven; **(R)** = can only be settled by running the game (collected in the last section).

How it was made: `tools/ghidra/` (import, naming, export, query scripts; `gh.sh` runs them headless). The
Ghidra project is in `work\opfg-engine-map\` of the main checkout (not in git). File access is in
[FILES.md](FILES.md).

The engine is Arc System Works' BlazBlue engine (source names in assert strings: `battle_ObjectMngr`,
`obj_BBScript.cpp`, `obj_Command.cpp`, `char_Command.cpp`, `inet_NexFacade.cpp`). C++ objects: `vptr[+4]` is
the deleting destructor, `vptr[+8]` the first virtual (for a task: `update()`). (C)

## 1. The frame

| Address | Name | What |
|---|---|---|
| `0x00103D04` | [`nn_main`] | Program main; builds the application object (static at `0x00684EB0`, pointer in `0x00523FD8` [`g_app`]; second object pointer `0x00523FDC` [`g_app2`]). (C) |
| `0x00225904` | [`main_loop`] | The main loop, one pass per frame (table below). (C) |
| `0x002F272C` | [`task_list_update`] | Runs every task of the list in priority order (calls `vptr+8`), deletes finished ones. (C) |
| `0x00335848` | [`task_add`] | `(list, factory, priority)`: adds a task, sorted by priority. (C) |
| `0x0018FF38` | [`scene_update_base`] | `update()` of every scene: a state machine on `scene+0x2C` that calls the scene's virtuals. (C) |
| `0x001DBAD4` | [`battle_scene_alloc`] | Battle scene state 2: allocates the object manager (`0x581C4` bytes) into `0x0052419C` [`g_objmgr`]. (C) |
| `0x001DBE80` | [`battle_scene_init`] | State 7: sets the fight up, calls [`objmgr_init`]. (C) |
| `0x001DD92C` | [`battle_scene_run`] | State 8, every frame of a fight: `battle_frame(scene, draw = !frame_skip_test())`. (C) |
| `0x001DE160` | [`battle_frame`] | **One fight frame; second argument = draw this frame or not.** (C) |
| `0x0030D74C` | [`frame_skip_test`] | Returns `*0x00520DC8 > 1` [`g_frame_skip`]. (C) What sets the counter: (R). |
| `0x001DE610` | [`battle_scene_dtor`] | Frees the fight, clears `g_objmgr`. (C) |

Main loop order (C): [`hid_update`] `0x0040FA20` (reads both pads and the touch panel) → `task_list_update`
→ `0x002EBB50`, `0x001F70C8` → optional debug sequencers → `0x0040FF2C` (home / sleep) → `0x004056C0` (sound
stream poll) → frame counter `loop+0x14` → exit check.

Tasks by priority (C for the address, (I) for the role where marked): `0x1001000` input devices
(`0x001EEC54`); `0x1003000+n` and `0x1003800+n` four pad tasks each; `0x1004000` file loader; `0x1010000`
graphics begin `0x0022F800` [`gfx_begin_task`]; `0x1020000` network session task (I); **`0x8000000` the
scene** (menus and the fight); `0x30000000` render `0x0020A1AC` [`render_task`]; `0x40000005` present /
wait for vsync `0x00238A58` [`present_task`] (I).

`battle_frame(scene, draw)` in order (C):

1. `0x00177350` [`battle_pause_request`]: opens the pause menu when a player asks for it.
2. Modes 4 and 5: `0x00215BD0` [`net_frame`] (section 7).
3. `paused = 0x0016F2D8()` [`battle_pause_check`].
4. For pad 0..3: `0x0024EE54` [`replay_record_input`] (section 2).
5. If not paused: `0x00248F7C(0x00666BCC)`; `0x002447B8` [`objmgr_cmd_queue`] (commands such as "start
   round", dispatcher `0x002442B4` [`objmgr_cmd_dispatch`]); `0x00246990(0x0068AA04)` (camera (I));
   **`0x0024294C` [`objmgr_update`]**; `0x001F18D0` [`rules_update`] (round and timer rules, on
   `objmgr+0x56D90`); `0x002D9D90(0x00697058, 0)` (screen layout / HUD update (I)).
6. **Only if `draw`**: `0x002D9F60`, **`0x002415C4` [`objmgr_draw`]**, `0x0020A5E8(0x0068A9E0, paused)`,
   `0x002049E4(0x00697058, 0)`.
7. `0x001F1740` [`rules_end_check`]: leaves the fight state when the match is over.

**Update and draw are already separate**: the game itself runs `battle_frame` with `draw = 0` when it
skips a frame. (C) That the update half never touches the GPU is (I): steps 1 to 5 were read only at the top
level. Menus were not studied.

## 2. Input

### From the hardware to the pad task (C)

- `hid_update` `0x0040FA20`: touch panel through `0x00260C3C` [`touch_read`] into the touch object at
  `*0x00520F74` [`g_touch`] (`+0` x, `+4` y, `+0xC` touching, `+0x18` press/release state); two HID pads
  through `0x00261034` [`pad_read`] into `0x005A7244 + i*0x44` [`g_hid_pads`] (`+8` held, `+0xC` previous,
  `+0x10` pressed).
- Input device (class vptr `0x00501A48`, pool `0x0055331C` [`g_device_pool`]), update `0x001DE9F8`
  [`device_update`]: turns HID bits into "device keys". Word `+0xC`: key 0 Y, 1 B, 2 X, 3 A, 4 L, 5 R, 10
  Start, 11 Select, **12 to 16 the five touch zones** (section 3). Word `+0x10`: keys `0x20`.. Up, Right,
  Down, Left, then stick directions. `is_down(key)` = `0x001DEDC4` [`device_is_down`].
- **Pad task** (base vptr `0x005029B4`; the fight uses the set at `app+0x20+pad*4`, getter `0x002D98B0`
  [`pad_task_get`]), update `0x002CAF48` [`pad_task_update`]. It maps device keys to **pad bits** through a
  table (`+0x34`, count `+0x38`, default built by `0x002537E4`):

  | Pad bit | Meaning |
  |---|---|
  | 0–3 | d-pad Up, Right, Down, Left |
  | 4–7 | stick directions |
  | `0xC`–`0xF` | X, A, B, Y |
  | `0x12`, `0x13` | L, R |
  | **`0x14`–`0x18`** | **touch zones 12–16** (masks `0x100000` … `0x1000000`) |
  | `0x19`, `0x1A` | Start, Select |

  Fields: `+0x20` pointer to the current history entry (`+0xC` held word, `+0x10` frames held; ring at
  `+0x1C`), `+0x28` pressed this frame, `+0x2C` released, `+0x30` raw device word.
  **Injection: when `+0x54` is non-zero, the word at `+0x50` is used instead of the device for this one
  update** (the flag is cleared by the update). `0x002D7898` [`pad_task_reset`] clears a pad task.
- Key configuration: 0x20 bytes per pad at `0x006681EC + slot*0x8000 + pad*0x20` [`g_keyconfig`], getter
  `0x00300A34` [`keyconfig_get`]; each byte is an index into the mask table `0x00521D9C`
  [`g_pad_mask_table`].

### The 16-bit battle input word (C)

`0x002052F8` [`battle_input_encode`]`(setup, pad, held pad bits, mirror)` → u16: low nibble = direction as
numpad 1–9; buttons `0x10`, `0x20`, `0x40`, `0x80`, `0x1000`, `0x2000`; **bits 8–10 = touch action 1..5
(`0x100`..`0x500`, one at a time)**. `0x002E3B38` [`battle_input_decode`] is the inverse (u16 → pad bits).
This word is the only thing a replay stores and the only thing network play sends per frame.

### Who controls a side

- `g_battle_setup + 0x2AB0 + team*4` (`0x00684E68`, `0x00684E6C`) [`g_team_pad`] = pad index of team 0 / 1;
  `0x00684E64` [`g_local_pad`] = the local player's pad. `0x002DE9E0` [`setup_team_pad`] and `0x002C4BD8`
  [`setup_pad_team`] convert. (C)
- A character is CPU-controlled when `char+0x19AC != 0`, set by `0x0043EF18` [`char_set_cpu`] from the
  team's "human" flag `setup+0x22C+team*0x174`. (C)

### Where input enters the fight: `objmgr_input_stage` `0x002449E4` (C)

Called from `objmgr_update`. In order:

1. Per character: `0x001D94F0` [`char_cpu_think`] (the CPU's decisions; uses random stream 1; returns at
   once for a human) and `0x001C4FA0` [`char_macro_play`] (plays a stored input sequence of the character by
   injecting into its pad task).
2. Per pad 0..3: **`0x0024EBF4` [`replay_feed_input`]**: in modes 4, 5 (network) and 9 (replay) takes the
   u16 of the current frame for that side (from the network queue or the replay buffer), decodes it and
   **injects it into the side's pad task** (`+0x50`, `+0x54 = 1`). Then the training dummy's injection
   (mode `0xB`, side 1), then `pad_task_update` is run again for that pad.
3. `0x0024ED88` [`replay_end_frame`]: network frame advance ([`net_sync_check`], [`net_advance`]), replay
   frame counter +1.
4. Per character: `0x001CD0E4` [`char_read_input`]: reads the team's pad task (held and pressed words),
   applies the key configuration and fills the character's command flags (`char+0xDA98`, 0x206 bytes) and
   button hold counters (`char+0xDA24`…). The command interpreters (`char_Command.cpp`, `obj_Command.cpp`)
   work from there. (C) for the read; the command matching itself was not studied.
5. **Touch actions**: for each pad (in modes 4/5 the two team pads, otherwise pad 0 → team 0 only) the
   pad task's *pressed* word is tested: `0x100000` → switch request to slot 0, `0x600000` → slot 1,
   `0x1800000` → slot 2 (written to `objmgr+0x57E10[team]`); assist request `i` on bit `0x15+i` when the
   team has fewer than 2 fighters, else on bit `0x17+i` (written to `objmgr+0x57E14[team]`). The requests
   are served at the end of `objmgr_update` by `0x00240AB0` [`objmgr_switch_request`] and `0x00241094`
   [`objmgr_assist_request`].

So **every player input, buttons and touch, reaches the fight through the pad task of that side, and the
game already has one place where a recorded or remote u16 is injected into it** (step 2).

### Recording and replays (C)

- Replay object: static `0x00694CF8` [`g_replay`], getter `0x00330FB0` [`replay_get`]. `+0x220`, `+0x224`
  stage ids; `+0x298 + team*300`: fighter ids[3], assist ids[4] (`+0x18`), five 0x1C-byte records (`+0x38`);
  `+0x488 + round*0x6C` round record: `+0` seed of stream 0, `+4` seed of stream 1, `+8` frame count,
  `+0xC` buffer pointer per side, `+0x14` base frame per side; `+0x5B0` current frame, `+0x5B4` round,
  `+0x5B8` flag.
- `0x0024EE54` [`replay_record_input`]`(replay, pad)`: when in mode 4/5 or when recording is on
  (`*0x005216F0 == 1` [`g_record_flag`]): encodes the pad's held word; in network modes sends it
  ([`net_send_input`]) and reads back the word for the current frame ([`net_get_input`]); stores the u16 in
  the round's buffer.
- `0x0024EAF4` [`replay_round_start`]`(replay, round)` (object manager command 2), when recording, replaying
  or in network versus: resets both team pad tasks, **seeds both random streams from the round record**,
  frame = 0.
- A replay (mode 9) therefore is: the fight setup, two seeds per round, and one u16 per side per frame, fed
  back through `replay_feed_input`. **The game's own replays depend on the fight being deterministic from
  exactly these inputs.** (C) for the mechanism; that nothing else leaks in is (R).

## 3. Touch

### In the fight (C)

The bottom screen is five fixed zones tested in `device_update` with `0x002D9708` [`touch_zone_test`],
only for an enabled pad, while the panel is touched:

| Zone (device key) | x | y | Pad bit |
|---|---|---|---|
| 12 | 6–110 | 30–190 | `0x100000` |
| 13 | 110–214 | 30–110 | `0x200000` |
| 14 | 110–214 | 110–190 | `0x400000` |
| 15 | 214–318 | 30–110 | `0x800000` |
| 16 | 214–318 | 110–190 | `0x1000000` |

They end in exactly two engine calls, through the requests of section 2 step 5: **character switch**
`objmgr_switch_request(objmgr, team, slot)` and **assist call** `objmgr_assist_request(objmgr, team, i)`.
Both refuse while the active fighter is in certain states and while `objmgr+0x56E20 > 0x96`. No other use
of the touch panel in the fight code was found: all readers of `g_touch` are listed below. Which zone does what
for each team: [SCREEN.md](SCREEN.md) section 4.

Because the zones are ordinary pad bits and ordinary key-config entries (mask table entries 35..39), a
controller button can be bound to a zone without touching the fight code. (C) for the bits, (I) for
"without side effects".

### In menus (C for the mechanism)

- `0x002F0438` [`touch_pressed`] (panel pressed this frame): 23 callers, all menu screens: `0x00199168`,
  `0x001B4BF4` (character select), `0x001E58C0`, `0x001E6044`, `0x001E73F8`, `0x001EBD5C`, `0x001FEBDC`,
  `0x001FF2B0`, `0x0020AC7C` (room search), `0x0020C44C`, `0x0020CECC`, `0x0020D2FC` (replay player),
  `0x00211364`, `0x002269D0` (room), `0x00230034`, `0x00231078`, `0x002332F0` (**pause menu of the fight**),
  `0x00238F80`, `0x00239F9C`, `0x0024F244`, `0x002EA5B0`, `0x0042735C`, plus the widget below.
- `0x002F5F48` [`touch_buttons_update`]: the generic touch-button list of a screen (button `+0x90` enabled,
  `+0x91` touchable, `+0x92` shown; converts the touch point to layout coordinates and hit-tests). 22
  callers, among them the pause menu opener `0x002FDDF4` and `0x00435800`, which reads the teams from the
  setup ((I): the fight's bottom-screen display; whether it only draws or also acts on a touch: (R)).
- `0x002F5CB8` [`touch_in_rect`] (one caller, `0x00251430`), `0x002F985C` [`touch_active`].
- **Which menus exist only on the bottom screen could not be settled from the code**: the screens are data
  driven (layout files), every one of the 23 handlers also reads the pad, and the layouts name button
  pictures for A / B / L / R. (I): most touch buttons have a pad twin. The list needs a play-through. (R)

## 4. Random numbers

| Address | Name | What |
|---|---|---|
| `*0x00520CE0` | [`g_rng_states`] | Pointer to **two MT19937 states**, 0x9CC bytes each (624 words, `+0x9C0` countdown, `+0x9C8` next pointer); getter `0x00336734` [`rng_get`]. (C) |
| `0x002FA54C` | [`rng_rand`] | `(stream)` → `genrand() >> 1`. The fight's generator. (C) |
| `0x002FA544` | [`rng_rand0`] | Same for stream 0. Callers `0x0017EFCC`, `0x001E3A54`, `0x00223FCC`, `0x003046C4` (menus (I)). (C) |
| `0x0030D1EC` | [`rng_raw`] | `(stream)` → raw 32 bits. (C) |
| `0x0030CD90`, `0x00183F50`, `0x00183F18` | [`rng_genrand`], [`rng_reload`], [`rng_float`] | MT internals; float variant (one caller, `0x0027838C`). (C) |
| `0x002C98F4` | [`rng_seed`] | `(state, seed)`. (C) |

- **Stream 1 is the fight simulation** (C): 49 calling functions, all in the fight code: the CPU
  (`char_cpu_think`, 11 calls), character code `0x001C2B98`–`0x001D64A4`, the script interpreter
  (`0x00283220`, `0x00283888`), `objmgr_update` itself, object code `0x0043A8C8`–`0x00458820`; raw:
  `0x00447BB0`.
- **Stream 0 is mixed** (C): object code `0x0045A72C`, `0x0045B5EC`, `0x0045C0AC`, `0x0045C298`,
  `0x0045CB78` and character code `0x001D3160`, `0x001D6108` (effects (I)), menus (`0x001A76BC`,
  `0x001ED790`, `0x0021D5A8`, `0x0021F4A0`, `0x002CD0D4`, `0x002D01EC`), and raw draws in `0x0019FF34`,
  `0x001A0018`, `0x001A30A4`, `0x00202E90`, `0x00203228`, `0x00203760`, `0x0028F640`, `0x002C3DBC`,
  `0x003FF4F8`, `0x003FF540`, and `0x00214498` [`net_make_header`], which draws the round seeds.
  **Treat both streams as fight state**: the game seeds both at every round start.
- Seeding: at boot in the application's init `0x0022E578` (seed source: (R)); **at every round start** in
  `replay_round_start` from the round record. (C)
- Other generators (constants found; none is called from the fight code ranges; (I) libraries and
  effects): xorshift at `0x0025B9B0` / `0x0026F198` and `0x004881A0`; LCG `0x41C64E6D` at `0x00295DD8`,
  `0x0029630C`, `0x00298D0C`, `0x00299FEC` and about 20 sites `0x003DEEA8`–`0x003EA1F0` (inside the sound /
  effect middleware range); further MT copies at `0x00341780`, `0x004765B8`, `0x0029C1D8`, `0x004882E0`.
  Whether the particle effects draw from one of these and feed anything back: (R).

## 5. Battle state

### Object manager (`battle_ObjectMngr`), `*0x0052419C` [`g_objmgr`], 0x581C4 bytes (C)

| Offset | What |
|---|---|
| `+0x00` | command queue (bytes), `+0x08` count, `+0x0C` flags (bit 0: input enabled) |
| `+0x56D44` | number of active objects; `+0x56D64` free list; `+0x56D70` active list |
| `+0x56D7C`, `+0x56D80` | 74 object pointers in fixed order / in update order |
| `+0x56D88` | → **64 objects, 0x19B0 bytes each** (own heap block of 0x66C10 bytes) |
| `+0x56D8C` | → **10 characters, 0xF3E0 bytes each** (own heap block of 0x986D0 bytes); index = `team*5 + slot`: slots 0–2 fighters, then assists |
| `+0x56D90` | rule flags; `+0x56D98` round; `+0x56DB4` phase (3 = fighting); `+0x56E20` countdown |
| `+0x57DEC` | byte per team: current fighter slot |
| `+0x57DF0` | int per team: fighter count; `+0x57DF8` assist count; `+0x57E00` characters per team |
| `+0x57E10` | s16 per team: **switch request** (−1 none); `+0x57E14`: **assist request** |
| `+0x57E18` | s16[2][5] cooldowns; `+0x57E44` timer; `+0x57E6E` slot → character index tables |

- `0x00242414` [`objmgr_init`]: allocates the two blocks and builds the objects (`0x00459B1C` [`obj_ctor`],
  class vptr `0x005045B8`; `0x001DB504` [`char_ctor`], class vptr `0x005015FC`). (C)
- `0x0024294C` [`objmgr_update`], in order: free finished objects → `0x00241AB4` → **`objmgr_input_stage`**
  → timer / judge → for every object in update order `vptr+0x1C` (characters `0x001D64A4`
  [`char_pre_update`], objects `0x00451E4C` [`obj_pre_update`]) → `vptr+0x18` (`0x0044ECE4` [`obj_update`])
  → `0x00241628` → `vptr+0x48` → `0x004426C4` → sort `0x002C7274` → `0x00244804`, `0x00243E04`,
  `0x002455D0`, `0x002439DC` (collision and hit resolution (I)) → `vptr+0x24` → switch and assist requests.
  (C) for the order, (I) for the roles marked.
- Object fields (C unless marked): `+0x18` state (8 = unused), `+0x78` team, `+0x84` slot (I), `+0x180`
  owning character, `+0x11C0` script flags, `+0x11C8` subroutine table, `+0x11D0` script pc, `+0x11D8` frame
  inside the current sprite, `+0x11E0` sprite duration, `+0x19AC` CPU flag, `+0x19C8` facing (mirror).
  Character extras: `+0x1F88 + n*0x194` stored input sequences, `+0xD990`… sequence player, `+0xDA24`…
  button counters, `+0xDA98` command flags.

### BBScript (C)

Script = 32-bit words; command id in the low 16 bits, command length in words in the top byte.
`0x00283B9C` [`bbs_step`]`(obj, pc, 0, &out, flag)` runs one command and returns the next pc;
`0x004420D4` [`bbs_frame`] is the per-frame script update of an object (from `vptr+0x20`, `0x00454F0C`
[`obj_script_update`]); `0x00277F1C` [`bbs_find_label`]; `0x002829C8` [`bbs_call`] (subroutine table at
`obj+0x11C8`: `+4` base, `+0xC` count, `+0x14` entries of {hash, offset}).

### Memory (C)

- One general heap: object pointer in `0x00529210` [`g_heap`] (lock at `+0x58`), allocation `0x0032AE90`
  [`heap_alloc`]`(heap, size, 4, …)`; `new` = `0x00338340` [`heap_new`], array `new` = `0x003352F0`
  [`heap_new_array`]. There is no arena reserved for the fight: the object manager and its two blocks are
  three ordinary allocations made when the fight starts, so **their addresses differ between runs but do
  not move during a fight**. Objects hold raw pointers to each other.
- What a save state has to cover, as far as found: the object manager (0x581C4), the character block
  (0x986D0), the object block (0x66C10) — about 1.4 MB together — the two random states (2 × 0x9CC), the
  pad tasks of both teams (history ring), the replay object's frame counters, the network queue, and the
  module objects the frame touches outside the manager: `0x00666BCC`, camera `0x0068AA04`, `0x0068A9E0`,
  layout `0x00697058`, `*0x005268E4`. **Whether those hold simulation state or only presentation: (R)**
  (compare memory between two runs with the same inputs).
- The story mode has its own 64 objects of 0x1DE0 bytes (ctor `0x0023CFD0`); not part of a versus fight.

### Clock and other outside sources

- (C) The program reads the system tick (`svc 0x28`) at 23 places in 17 functions. None of them is called
  from the fight code (callers are the OS layer, threads, the file loader, the network library
  `0x0029xxxx`–`0x002Axxxx`, sound and movie code). (I) The fight does not read the clock.
- (C) The fight's random numbers are reseeded from recorded seeds each round (section 4).
- Not ruled out (R): uninitialised memory in freshly allocated blocks, float rounding mode differences
  between threads, and effects that depend on the frame-skip counter.

## 6. Fight setup (located; partly read)

Battle setup struct: static `0x006823B8` [`g_battle_setup`] (about 0x2AC0 bytes). (C)

| Offset (address) | What |
|---|---|
| `+0x000`, `+0x004` | frame counters; `+0x008` flags |
| `+0x00C` (`0x006823C4`) [`g_game_mode`] | **game mode**: 3 versus CPU, 4 and 5 network versus, 9 replay, `0xB` training, `0x1A` and others not identified |
| `+0x22C + t*0x174` | team `t` is human (1) or CPU (0) |
| `+0x23C + t*0x174` | fighter ids [3]; `+0x248` per-fighter value (7 for a guest fighter); `+0x254` assist ids [4] |
| `+0x274`, `+0x276` (+ t*0x174) | s16 fighter count, assist count |
| `+0x278 + t*0x174` | byte per fighter: **comes from the other game's roster** |
| `+0x508` (`0x006828C0`) | local side (I); `+0x50C`, `+0x510` stage ids |
| `+0x58C` | s16 per team, set at character select in a crew battle (I) |
| `+0x2A0C`, `+0x2A10` | `+0x2A0C` **cross battle** (network play with the other game); `+0x2A10` crew battle (VS menu, second entry). `0x002F1F80` [`setup_is_crew_battle`] = `+0x2A10` set and `+0x2A0C` clear. (C, run) |
| `+0x2AAC`, `+0x2AB0`, `+0x2AB4` | local pad, pad of team 0, pad of team 1 |

- `0x00224D6C` [`main_menu_start_mode`]: the main menu's dispatch: sets the mode and starts the scene
  (menu entry 2 → mode 4, entry 3 → mode 3, entry 4 → mode 5, entry 5 → mode `0xB`, entry 1 → `0x1A`).
  **Mode 4 is internet play, mode 5 local wireless** ([NETSTART.md](NETSTART.md)).
- Character select: `0x001B86B4` [`charsel_init`]; `0x001BA42C` [`charsel_commit_team`]`(screen, team)`
  copies the picks into the setup: ids below 523 are fighters, 523 and up assists; in mode 3 team 1 is CPU.
  (C)
- `0x0024E554` [`setup_from_session`]: in modes 4, 5, 9 fills both teams from the replay / session object
  (section 2). **A fighter id of 200..224 there means "fighter 0..24 of the other game"**: the id is
  reduced by 200 and the per-fighter guest flag is set. Then `0x002C3E38` [`setup_assign_pads`] gives the
  local pad to the local side. (C)
- `0x001F9838` [`battle_load_fighter_files`] builds the file list from the setup ([FILES.md](FILES.md)).
  The object manager creates the characters from the setup in `0x0023F714`, `0x00240024`, `0x00240800`
  (located, not read).
- **One roster per team**: no check was found in the setup, the loader or the object manager. The setup
  stores the origin **per fighter**, not per team, so the engine side looks able to mix (I). The rule is
  most likely in the character select screen (handler `0x001B4BF4`, commit above), not found there yet. (R)
- **Cross battle** (corrected in round 3, [CROSS.md](CROSS.md)): the flag is `setup+0x2A0C`, set in
  network play when the session type is 5 or `0xF`; guest fighters have ids 0..24, the per-fighter flag
  and files from the update. Goku was run as the CPU's fighter in a versus-CPU fight.

## 7. Network versus (the seam)

The original is **delay-based lockstep**: each side sends its 16-bit input word per frame, the fight
advances only when both words for the frame are present, and the input delay is adjusted while playing. (C)

| Address | Name | What |
|---|---|---|
| `0x00666BF8` | [`g_net_fight`] | Fight-side network object (getter `0x002FD534` [`net_fight_get`]); `+0x10` / `+0x14`: waiting for the other side's input. (C) |
| `0x00666D70` | [`g_net_session`] | Session data (getter `0x0033110C` [`net_session_get`]): the **input queue** `*(+0x24C)` (class `0x00503A08`, allocated at boot; `*0x00520FA4` = 1 from boot on, the object at `+0x250` is an empty stand-in), `+0x358` local station (`+0x39` bit `0x10` = player, bit 0 = side), `+0x35C`, `+0x360` peers. (C) |
| `0x002FD4F0` | [`net_role`] | 1 = side 0, 2 = side 1, 3 = spectator, −1 = no session. (C) |
| `0x00215BD0` | [`net_frame`] | Once per frame: if the other side's input for the current frame is missing, sets the waiting flags and asks again; every 20 / 40 frames raises or lowers the delay byte `queue+0xC`. (C) |
| `0x00213A64` | [`net_send_input`] | `(net, side, u16)` for the local side: appends to the queue and sends it. Side 0 uses bits `0x8000` / `0x4000` of the word to tell the other side to change the delay. (C) |
| `0x002143A8` | [`net_get_input`] | `(net, side)` → the u16 of the current frame (`queue+0xA`), delay bits removed. (C) |
| `0x0021421C` | [`net_advance`] | `queue+0xA` (frame) + 1. (C) |
| `0x002CDF48` | [`net_sync_check`] | Every 10 frames sends a small packet with the lower of the two frame counts (I: keep-alive / spectators). |
| `0x002D99C8` | [`net_round_reset`] | Resets the queue at a round start. (located) |
| `0x00214498` | [`net_make_header`] | Builds the session header (teams, stage, round seeds from `rng_raw(0)`); reached from a packet handler table. (I for the role) |
| `0x0023EB3C` | [`net_sync_task`] | Exit step of the stage select scene (class `0x00503460`), in every mode; in modes 4 / 5 it is `net_sync_done`. The waiting for the header is that scene's step 10, `0x0023EE00`. (C) |
| `0x0023EE88` | [`net_sync_done`] | **The start of a synced fight**: `0x0024E808` [`replay_init_rounds`], `setup_from_session`, then adds the **VERSUS screen** (factory `0x00503B94`) at priority `0x8000000`; that screen adds the battle scene (factory `0x005033DC`), whose init waits on the network once more (`0x001DE3E4`). (C) Corrected in round 2: see [NETSTART.md](NETSTART.md). |

The seam for our own netcode: after `net_sync_done` both sides hold the same setup and the same round
seeds; from then on the only per-frame exchange is the u16 per side, and it enters the fight in one place
(`replay_feed_input`). Replacing `net_frame` / `net_send_input` / `net_get_input` / `net_advance` and
keeping the rest is the smallest cut. The queue's own methods are virtual (`vptr+0x14` get, `+0x1C` put,
`+0x24` count per side, `+0x2C` advance); its class and layout are in [NETSTART.md](NETSTART.md), with
everything that has to be filled in and replaced to start such a fight ourselves. Transport (UDS / NEX /
Pia) was not studied.

## 8. Files

Done: [FILES.md](FILES.md).

## What only a run can settle

1. **Determinism**: record a fight (`g_record_flag`), replay it (mode 9) twice, and compare the three
   fight blocks and both random states frame by frame. This also bounds the save-state set (section 5).
2. Answered by reading in [STATE.md](STATE.md) (`0x0068AA04` and `0x0068A9E0` are simulation state);
   a dump comparison would confirm it.
3. That `battle_frame(scene, 0)` issues no GPU commands ([STATE.md](STATE.md) section 4).
4. The touch zones on screen: which zone is which fighter / assist with 1, 2 and 3 fighters.
5. Which menus can only be used with the touch panel.
6. Modes: the meaning of the mode numbers other than 3, 4, 5, 9, `0xB`.
7. Where character select refuses a mixed team, and whether the fight works with one.
8. That a fight started as [NETSTART.md](NETSTART.md) says runs; `replay+0x218` (rounds to win).
9. The boot seed source of the random streams.

## Signatures: what carries over

`python -I tools/sig/find.py <code.bin>` (314 signatures: 274 functions, 40 globals).

| Binary | Found | Not found |
|---|---|---|
| `op-jp update` (source) | 314 / 314, all at the recorded address (`--check`) | – |
| `op-jp base` (One Piece 1.0) | 293 | `charsel_update`, `battle_load_voice_files`, `file_thread_main`, `loader_read_by_prefix`, `battle_load_fighter_files`, `story_script_load`, `objmgr_assist_request`, `char_cpu_think`, `setup_team_pad`, `setup_pad_team`, `setup_is_crew_battle`, `main_menu_start_mode`, `g_record_flag`, `g_save_block`, `camera_update`, `battle_scene_new`, `vs_menu_exit`, `stage_draw`, `net_menu_scene_start`, `net_page_room`, `g_assist_names` |
| `dbz-jp update` (Dragon Ball JP 1.6.0) | 184 | `main_menu_update`, `main_menu_move`, `main_menu_load`, `online_unlock`, `charsel_update`, `charsel_plate_set`, `charsel_plate_clear`, `charsel_scene_run`, `layout_make`, `g_layout_mgr`, `g_main_menu_cursor`, `g_charsel`, `g_charsel_data`, `cards_init`, `g_pause_menu`, `team_life_half`, `obj_event_on`, `obj_event_goto`, `charsel_pick`, `charsel_free_plate`, `charsel_plate_of`, `charsel_cost`, `charsel_pick_update`, `battle_load_voice_files`, `file_thread_main`, `loader_set_path`, `battle_load_fighter_files`, `story_script_load`, `battle_scene_alloc`, `battle_pause_check`, `objmgr_init`, `objmgr_update`, `objmgr_switch_request`, `objmgr_assist_request`, `rules_update`, `replay_get`, `replay_feed_input`, `replay_init_rounds`, `char_cpu_think`, `char_set_cpu`, `setup_team_pad`, `setup_pad_team`, `rng_rand`, `setup_from_session`, `setup_is_crew_battle`, `charsel_init`, `charsel_commit_team`, `main_menu_start_mode`, `net_sync_task`, `net_sync_done`, `g_app2`, `g_replay`, `g_record_flag`, `g_keyconfig`, `save_request_task`, `save_demo_check`, `g_save_block`, `g_save_request`, `g_save_mgr`, `battle_scene_exit`, `battle_scene_new`, `versus_scene_exit`, `result_scene_new`, `result_scene_init`, `result_scene_exit`, `result_count_record`, `net_result_get`, `rules_setup`, `pause_who`, `g_net_result`, `versus_screen_update`, `versus_screen_load`, `versus_scene_alloc`, `bottom_cards_load`, `vs_menu_exit`, `save_new`, `save_unlock_fighter`, `save_fighter_unlocked`, `save_item_add`, `save_item_take`, `save_flag_test`, `roster_list`, `stage_entry_draw`, `stage_draw`, `pause_menu_update`, `pad_map_set`, `charsel_scene_exit`, `charsel_plates_restore`, `setup_members_clear`, `charsel_list_update` |

A signature that is not found means the code differs there (other structure offsets or sizes, as expected
for the setup and object manager in Dragon Ball), not that the function is missing. Those need their own
pattern made on that binary; nothing was looked up in the Dragon Ball program beyond this run. Three globals
(`g_game_mode`, `g_local_pad`, `g_team_pad`) are found as `g_battle_setup` plus a fixed offset, so in
another build their offset is an assumption until checked.

### Dragon Ball 1.6.0, function by function

**Round 12: this section is replaced by `DBZ.md`.** Dragon Ball's program was analysed in Ghidra and every
function paired with One Piece's by `tools\sig\match.py`; 253 of the 314 names now have a Dragon Ball
address, and `tools\sig\addresses-dbz.tsv` is made from that (columns: name, kind, One Piece, Dragon Ball,
how, class, alike). What follows is the signature run of round 9, kept for its numbers.

`tools\sig\addresses-dbz.tsv` is the table: every name with its address on `op-jp update` and on
`dbz-jp update`, made by `python -I tools/sig/compare.py <op code.bin> <dbz code.bin> --sizes funcs.tsv`.
For a function that is found it also walks both copies from the entry and says how many words are the same
code (branch and literal offsets and addresses inside the image do not count as a difference):
`same N/M`, and `N == M` means the whole function is the same code.

Of 258: **172 found** (150 functions, 22 globals), 86 not. Of the 150 functions **111 are the same in
whole**, 39 from the entry up to a first difference.

For what the rollback overrides and the runtime depend on:

| | Names |
|---|---|
| **The same code in whole** (26) | `frame_skip_test`, `battle_input_encode`, `battle_input_decode`, `net_fight_get`, `net_role`, `net_session_get`, `net_frame`, `net_send_input`, `net_get_input`, `net_advance`, `net_sync_check`, `net_round_reset`, `net_make_header`, `net_conn_ready`, `net_loaded_notify`, `net_all_in_state`, `net_sender_get`, `net_sender_send`, `net_send_to`, `net_buffers_ready`, `net_queue_get_word`, `net_queue_put_word`, `save_mgr_set`, `save_mount`, `save_format`, `save_commit` |
| **Found, differs after the entry** (15; words the same / words in all) | `battle_frame` 25/124, `battle_scene_run` 42/43, `battle_scene_init` 11/1179, `battle_scene_dtor` 7/216, `objmgr_input_stage` 274/747, `replay_end_frame` 13/49, `replay_round_start` 14/59, `replay_record_input` 10/139, `replay_summary` 9/69, `stage_scene_run` 29/53, `stage_scene_wait_sync` 13/28, `net_send_go` 7/42, `net_buffers_init` 70/142, `save_thread_main` 7/360, `save_sequence_run` 29/1052 |
| **Not found** (24) | `replay_feed_input`, `replay_get`, `replay_init_rounds`, `setup_from_session`, `net_sync_task` (the stage select's exit), `net_sync_done`, `net_result_get`, `objmgr_update`, `battle_scene_alloc`, `battle_scene_exit`, `battle_scene_new`, `versus_scene_alloc`, `versus_scene_exit`, `result_scene_new`, `result_scene_init`, `result_scene_exit`, `save_request_task`, `save_demo_check`, `save_new`, `save_unlock_fighter`, `save_fighter_unlocked`, `save_item_add`, `save_item_take`, `save_flag_test` |

- So **the network layer, the input word and the frame-skip test are the same code** in Dragon Ball: an
  override of those carries over with only the address changed.
- "Differs after the entry" does not say how much: the walk stops at the first word that differs, and one
  other structure offset is enough. Whether those 15 do the same thing, and where the 24 are, needs the
  Dragon Ball program read in Ghidra. **Not done**: no Dragon Ball export was made.
- Globals not found: `g_app2`, `g_replay`, `g_record_flag`, `g_keyconfig`, `g_save_block`,
  `g_save_request`, `g_save_mgr`, `g_net_result`, `g_pause_menu`, `g_layout_mgr`, `g_main_menu_cursor`,
  `g_charsel`, `g_charsel_data`. Found, among others: `g_objmgr` `0x0051670C`, `g_battle_setup`
  `0x00670118`.

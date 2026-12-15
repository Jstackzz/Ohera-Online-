# Dragon Ball Z: Extreme Butoden (Japan, 1.6.0): the second address table

Binary `dbz-jp update` (`docs\TARGETS.md`). Every Dragon Ball address here is for that binary; the One Piece
address beside it is `op-jp update`. **Nothing here was run**: the classes are (C) read in the code or made by
a tool that compares code, as said for each.

## 1. How the table was made

The signatures of `tools\sig` find 184 of the 314 names: a signature needs the bytes around a function to be
the same. For the rest, `tools\sig\match.py` pairs **every** function of the two programs, without
signatures, from the two Ghidra exports:

    python -I tools/sig/compare.py <op code.bin> <dbz code.bin> --sizes <out>/funcs.tsv --out cmp.tsv
    python -I tools/sig/match.py --a <op code.bin> --a-out <out> --b <dbz code.bin> --b-out <out-dbz>
           --seeds cmp.tsv --names tools/sig/addresses.tsv --out map-dbz.tsv --table names.tsv

It starts from the functions that are the same code word for word (apart from branch offsets and addresses,
which a relink changes) and exist once on each side: 8,759. From there it walks: the n-th call of two paired
functions that are the same code is a pair; so is the n-th slot of two paired tables (vtables); so are the
functions left between two pairs in link order when they are the same code or alike enough; so, last, is the
one function left that has the same paired callers and callees. Data addresses are paired by their place in
the literal pools of paired functions.

Result: **13,460 of One Piece's 15,213 functions have a counterpart** (Dragon Ball has 15,538):

| Class | Functions | Meaning |
|---|---|---|
| same | 12,521 | the same code; an override carries over with only the address changed |
| const | 402 | the same instructions, other constants (structure offsets, sizes, a mode number) |
| changed | 537 | paired, the bodies differ |
| none | 1,753 | no counterpart found: absent, or changed too much to pair |

The whole map is `work\opfg-engine-map\map-dbz.tsv` in the main checkout (not in git; `match.py` makes it
again), Dragon Ball's export is `work\opfg-engine-map\out-dbz\` (never in git).

The "How" column of the table in section 6: `same` the code itself; `sig` a signature; `call`, `callx`,
`vtab`, `order`, `graph`, `ptr` as in `match.py`'s header (from strong to weak: `graph` rests on callers and
callees alone); `lit` a literal pool; `table` its slot in a scene class (section 4); `read` I read the
function; `neighbours` the best candidate by paired callers and callees, not confirmed by the tool's
two-way test. **A changed pair below 50 % alike, and every `graph` and `neighbours` pair, is (I) until
read.**

One fault of the Dragon Ball analysis to know: in places a stray table word made Ghidra start a second
function in the middle of a body, so a size in `out-dbz\funcs.tsv` can be too small. `match.py` compares
over the longer of the two bodies, so the pairs hold.

## 2. The names: from 184 to 253 of 314

| | Functions (274) | Globals (40) |
|---|---|---|
| same code | 122 | |
| same but for constants | 23 | |
| changed, paired | 76 | |
| found | | 32 |
| absent | 3 | |
| no counterpart found | 50 | 8 |

**Absent** (C or I, see the table): `net_timers_tick` (Dragon Ball's main loop has no such call),
`setup_members_clear` (its setup has no member records), `setup_is_crew_battle` (the crew editor's fights
are One Piece's; read in one caller).

**No counterpart found**, by group. None of these was looked for one by one; "another screen" is (C) for the
scene (section 4) and (I) for each function in it:

- **The character select** (`charsel_*`, `g_charsel`, `g_charsel_data`, `roster_list`): another screen,
  with other layouts (`charasele`, `charasere`). Its scene is found (`charsel_scene_run`, `_exit`).
  **Everything `TEAMS.md` says about plates, the pick and the commit is One Piece's.**
- **The main menu** (`main_menu_*`, `g_main_menu_cursor`, `menu_sound`, `online_unlock`,
  `save_flag_test`): another screen (mode pictures, an option window).
- **The network menus' pages** (`net_page_*`, `g_net_pages`, `net_list_fill`, `pane_set_message`,
  `net_timers_get`): the menu scene and its manager are found (`net_menu_scene_load`, `net_menu_mgr`,
  `net_msg_push` / `_pop`), the pages are other classes with other layouts (`VSBattle_online_*`).
- **The result and VERSUS screens** (`result_screen_update`, `result_scene_new`, `result_count_record`,
  `versus_screen_update`, `versus_screen_load`, `vs_menu_exit`): other screens; their scenes are found.
- **The save** (`save_new`, `save_unlock_fighter`, `save_fighter_unlocked`, `save_item_add`,
  `save_item_take`, `save_demo_check`, `saved_teams_dlc_clean`): the save thread and sequence are found
  (changed 77 and 84); the save's content is another game's.
- **Left in the fight code**: `team_life_half` (three candidates beside each other, `0x00194CF8`,
  `0x00194EA8`, `0x00194F3C`), `net_sync_done`, `session_is_crew`, `layout_draw_top`, and the globals
  `g_record_flag`, `g_keyconfig`, `g_fighter_names`, `g_assist_names` (Dragon Ball's code tables are in
  `CROSS.md`).

## 3. Layouts that differ (C)

Read in Dragon Ball's functions beside One Piece's; details and the evidence are in the shared note of
2026-12-04 (`engine-dbz-first.md`) and repeated here.

| Structure | One Piece | Dragon Ball |
|---|---|---|
| `g_battle_setup` | `0x006823B8` | `0x00670118`; `g_game_mode` at `+0xC` in both |
| a team in the setup | `setup + 0x22C`, `0x174` bytes | `setup + 0x234`, **`0x68` bytes**: no member records |
| fighter ids / colours | team `+0x10` / `+0x1C` | the same |
| EX flags (3 bytes) | team `+0x4C` | team `+0x28` |
| assist ids | team `+0x28` | team `+0x2C` |
| fighter count, assist count | team `+0x48`, `+0x4A` | team `+0x4C`, `+0x4E` |
| cross-battle flag | `setup + 0x2A0C` | `setup + 0x27FC` (`0x00672914`) |
| the session's team block | 300 bytes a team | `0xA0` bytes a team |
| replay object, round records | `g_replay + 0x488` | `g_replay + 0x370` (`0x6C` each in both) |
| replay frame counter, round index | `+0x5B0`, `+0x5B4` | `+0x498`, `+0x49C` |
| object manager | `0x581C4` bytes | `0x58184`: the same to `+0x57E78` at least, `0x40` lower from One Piece's `+0x57F20` |
| characters, objects | 10 × `0xF3E0`, `0x66C10` | the same |
| rules | `om + 0x56D90` | the same |
| game mode of the crew battle | `0x1A` | `0x1B` stands in its place in `battle_frame`'s list (what it is here: not read) |

How structure offsets move was also counted over all changed pairs (same instruction, other offset):
`0xA0C → 0x7FC` 36 times, `0x508 → 0x2F8` 25, `0x2C4 → 0x2A0` 24, `0xA84 → 0x870` 22, `0xAAC → 0x898` 16,
`0xF24 → 0xEE4` 14. The first, second, fourth and fifth are the setup's upper part (`− 0x210`); the last is
the object manager's tail (`− 0x40`).

## 4. The scene classes (C)

A scene class is a table of functions: `+0x04` destructor, `+0x08` the common update
(`scene_update_base`), `+0x0C` init, `+0x10` load wait, `+0x14` start, `+0x18` run, `+0x1C` exit. Dragon Ball
has 26 (One Piece 15). Which is which: from the layout and file names their functions use.

| Scene | One Piece | Dragon Ball | init | run | exit | screen object |
|---|---|---|---|---|---|---|
| Title (the opening movie) | `0x00501C3C` | `0x004F4B80` | `0x001E7EC8` | `0x001E8138` | `0x001E8084` | |
| Main menu (C, round 14) | `0x00502AA8` | `0x004F5B00` | `0x00227AD8` | `0x0022830C` | `0x00227F08` | `*0x0051912C` |
| Extras menu (was taken for the main menu) | | `0x004F6048` | `0x0023BD98` | `0x0023C178` | `0x0023BFC0` | `*0x00519070` |
| Character select | `0x0050325C` | `0x004F61C8` | `0x00241D84` | `0x00242558` | `0x002420F4` | `*0x00519000` (I) |
| Stage select | `0x00503460` | `0x004F67BC` | `0x0024EA98` | `0x0024EDE4` | `0x0024EC14` | `*0x005191C0` |
| VERSUS | `0x00501F44` | `0x004F4F38` | `0x001FF7C0` | `0x001FFAB0` | `0x001FF930` | `*0x00519978` |
| Fight | `0x00501A0C` | `0x004F4504` | `0x001C3FD0` (alloc `0x001C3C54`) | `0x001C5BD8` | `0x001C52D8` | `g_objmgr` `0x0051670C` |
| Result | `0x00503424` | `0x004F6774` | `0x0024E29C` | `0x0024E800` | `0x0024E700` | `*0x0051915C` |
| Before a fight (story script head) | `0x005033E8` | `0x004F6204` | `0x00242B6C` | `0x00242F84` | `0x00242F2C` | |
| Network menus | `0x00502248` | `0x004F4EFC` | `0x001FF3C8` | `0x001FF5D8` | `0x002FDF88` | `g_net_menu` `0x0069158C` |
| Story script | `0x00500CF8` | `0x004F380C` | `0x0018FAEC` | `0x0020975C` | `0x001925E8` | |
| Local wireless warning | | `0x004F600C` | `0x0023B9AC` | `0x0023BC38` | `0x0023BA68` | |

Dragon Ball only, by their files (not read further): adventure map `0x004F44C8`, `0x004F6BBC`; a menu with
the menu voice pack `0x004F5B00` (the versus menu?); item shop `0x004F5A88`; continue `0x004F5AC4`; staff
roll `0x004F5FD0`; QR code reader `0x004F4B44`; character list `0x004F6DF4`; and eight more.

## 5. The fight code: the same engine, not the same function for function

From the roots of a simulation frame (`objmgr_update`, `objmgr_input_stage`, `rules_update`,
`objmgr_cmd_queue`, `camera_update`), following direct calls only (virtual calls are not followed, so this
is a part of the fight code, 1,415 functions):

| | Functions | Words of code |
|---|---|---|
| same | 1,134 (80 %) | 46,263 |
| same but for constants | 61 (4 %) | 3,494 |
| changed | 90 (6 %) | 17,915 |
| no counterpart | 130 (9 %) | 11,009 |

- The script interpreter (`bbs_exec`, `bbs_frame`, `obj_script_update`, `obj_script_event`), the input
  path, the random generator, the network layer and the object pools are the same code.
- **The big functions are the changed ones**: `objmgr_update` (62 % alike), `rules_update` (64) and the
  rules' phase functions, a character function of 1,300 words (`0x001D94F0` ↔ `0x001C08F0`, 77), an object
  function of 1,600 (`0x00442FDC` ↔ `0x00437774`, 70). Read in three of them (C): One Piece has blocks
  Dragon Ball has not, behind tests of its own features (an item of a crew member: ids `0x1027`,
  `0x1029` asked of `0x002F1F80`'s neighbours; a block for game mode 4 in `objmgr_update`), and Dragon
  Ball has lines One Piece has not. Which of these run in a cross battle was not read.
- So a fight is **the same machine built twice from sources that had drifted apart**, not one build of
  the fight in two programs. What that means for a Dragon Ball team against a One Piece team is in
  `CROSS.md`, section "The two programs".

## 6. The table

`tools\sig\addresses-dbz.tsv` has the same rows for tools. Classes as in section 1; `changed NN` is how
alike the two bodies are in per cent.

| Name | One Piece | Dragon Ball | Class | How |
|---|---|---|---|---|
| `battle_input_decode` | `0x002E3B38` | `0x002ED138` | same | same |
| `battle_input_encode` | `0x002052F8` | `0x001FB7BC` | same | same |
| `battle_pause_request` | `0x00177350` | `0x0017D564` | same | same |
| `battle_subobjs_update` | `0x00248F7C` | `0x0024DE90` | same | same |
| `bbs_call` | `0x002829C8` | `0x002825E0` | same | same |
| `bbs_exec` | `0x00278470` | `0x0027604C` | same | sig |
| `bbs_find_label` | `0x00277F1C` | `0x00275A6C` | same | same |
| `bbs_frame` | `0x004420D4` | `0x00436990` | same | sig |
| `bbs_step` | `0x00283B9C` | `0x00283940` | same | same |
| `button_by_id` | `0x00300FE4` | `0x002F4FEC` | same | same |
| `char_assist_left` | `0x001CB8F0` | `0x001B5058` | same | same |
| `char_ctor` | `0x001DB504` | `0x001C2710` | same | same |
| `char_index_find` | `0x001FEA74` | `0x001EFC04` | same | same |
| `char_macro_play` | `0x001C4FA0` | `0x001AEE58` | same | same |
| `char_pad_task` | `0x002DE9F0` | `0x002E6A10` | same | sig |
| `char_read_input` | `0x001CD0E4` | `0x001B6114` | same | same |
| `demo_archive_open` | `0x0025AE40` | `0x00265E20` | same | same |
| `device_is_down` | `0x001DEDC4` | `0x001C70B4` | same | same |
| `device_update` | `0x001DE9F8` | `0x001C6CE8` | same | same |
| `dialog_answer` | `0x002F1B18` | `0x002F20A0` | same | same |
| `dialog_desc` | `0x0030B298` | `0x00307F28` | same | sig |
| `dialog_get` | `0x002FDAE8` | `0x002FE5EC` | same | same |
| `draw_state_ctor` | `0x0040747C` | `0x0040F6A4` | same | same |
| `file_request_add` | `0x003301BC` | `0x0032C70C` | same | same |
| `file_request_content` | `0x002FF2C8` | `0x00300028` | same | sig |
| `file_request_rom` | `0x002FF5C0` | `0x00300C88` | same | same |
| `file_request_rom2` | `0x002FF2FC` | `0x0030005C` | same | same |
| `file_size_rom` | `0x0024D6EC` | `0x00255EE0` | same | same |
| `file_size_rom2` | `0x0024D940` | `0x00256134` | same | same |
| `frame_pace` | `0x00183208` | `0x0018B7C0` | same | same |
| `frame_skip_test` | `0x0030D74C` | `0x00309394` | same | same |
| `fs_mount_rom` | `0x00107404` | `0x00108BA0` | same | same |
| `fs_mount_rom2` | `0x002FEEE4` | `0x00329020` | same | same |
| `fs_open_selfncch` | `0x00109E68` | `0x00110778` | same | sig |
| `fs_register_archive` | `0x0032FD5C` | `0x0032C38C` | same | same |
| `fs_unmount` | `0x002F98E8` | `0x00328D40` | same | same |
| `fullscreen_picture_draw` | `0x00248D78` | `0x0024DC8C` | same | same |
| `gfx_begin_task` | `0x0022F800` | `0x0022D7F0` | same | same |
| `heap_alloc` | `0x0032AE90` | `0x00326D3C` | same | same |
| `heap_free` | `0x00337200` | `0x00331CB8` | same | same |
| `heap_new` | `0x00338340` | `0x00332CFC` | same | same |
| `heap_new_array` | `0x003352F0` | `0x0032F3A0` | same | sig |
| `hid_update` | `0x0040FA20` | `0x004165A0` | same | same |
| `hud_draw` | `0x002049E4` | `0x001FADFC` | same | same |
| `hud_make` | `0x001F2358` | `0x001DBD70` | same | callx |
| `loader_read_by_prefix` | `0x002D72E4` | `0x002F825C` | same | same |
| `net_advance` | `0x0021421C` | `0x0020C8AC` | same | same |
| `net_all_in_state` | `0x002D9920` | `0x002E024C` | same | same |
| `net_buffers_ready` | `0x003310F0` | `0x0032DC48` | same | sig |
| `net_conn_ready` | `0x00216C10` | `0x0020F140` | same | same |
| `net_fight_get` | `0x002FD534` | `0x002FFBD0` | same | same |
| `net_frame` | `0x00215BD0` | `0x0020E13C` | same | same |
| `net_get_input` | `0x002143A8` | `0x0020CA38` | same | same |
| `net_loaded_notify` | `0x00216654` | `0x0020EBB0` | same | same |
| `net_make_header` | `0x00214498` | `0x0020CB28` | same | same |
| `net_queue_get_word` | `0x00249580` | `0x0024F780` | same | same |
| `net_queue_put_word` | `0x0024960C` | `0x0024F80C` | same | same |
| `net_result_get` | `0x002FD498` | `0x002FFB78` | same | call |
| `net_role` | `0x002FD4F0` | `0x002F5860` | same | same |
| `net_round_reset` | `0x002D99C8` | `0x002E02F4` | same | same |
| `net_send_input` | `0x00213A64` | `0x0020C0F4` | same | same |
| `net_send_to` | `0x002CD950` | `0x002CBB08` | same | same |
| `net_sender_get` | `0x002CF690` | `0x002CE444` | same | same |
| `net_sender_send` | `0x0023F0F8` | `0x00243150` | same | same |
| `net_session_get` | `0x0033110C` | `0x0032DC64` | same | sig |
| `net_state_run` | `0x002CD4B4` | `0x0024E100` | same | same |
| `net_sync_check` | `0x002CDF48` | `0x002CC100` | same | same |
| `obj_ctor` | `0x00459B1C` | `0x002E2DE0` | same | same |
| `obj_draw` | `0x0043D8BC` | `0x00432EDC` | same | same |
| `obj_event_native` | `0x001CBE10` | `0x001B53E0` | same | same |
| `obj_pose_push` | `0x004545A0` | `0x00447634` | same | sig |
| `obj_script_event` | `0x0043B1E8` | `0x00430AD8` | same | same |
| `obj_script_update` | `0x00454F0C` | `0x00447FA0` | same | sig |
| `obj_sprite_draw` | `0x00456300` | `0x00449394` | same | same |
| `obj_update` | `0x0044ECE4` | `0x004421DC` | same | same |
| `objmgr_char` | `0x002FBD2C` | `0x002FA740` | same | same |
| `objmgr_cmd_queue` | `0x002447B8` | `0x002473A8` | same | same |
| `objmgr_draw` | `0x002415C4` | `0x00244068` | same | same |
| `objmgr_member` | `0x002FC080` | `0x002FAA94` | same | same |
| `pack_pool_register` | `0x002FF740` | `0x00300F98` | same | same |
| `pad_map_set` | `0x002C328C` | `0x002BF6BC` | same | call |
| `pad_read` | `0x00261034` | `0x003344E4` | same | same |
| `pad_task_get` | `0x002D98B0` | `0x002E01DC` | same | sig |
| `pad_task_reset` | `0x002D7898` | `0x002BFA40` | same | same |
| `pad_task_update` | `0x002CAF48` | `0x002C9674` | same | same |
| `pane_find` | `0x0030D7DC` | `0x002F7A7C` | same | same |
| `present_task` | `0x00238A58` | `0x0023C6B4` | same | same |
| `render_task` | `0x0020A1AC` | `0x00200974` | same | same |
| `rng_float` | `0x00183F18` | `0x0018DF40` | same | same |
| `rng_genrand` | `0x0030CD90` | `0x00308D04` | same | same |
| `rng_get` | `0x00336734` | `0x00331200` | same | sig |
| `rng_rand` | `0x002FA54C` | `0x00308D64` | same | call |
| `rng_rand0` | `0x002FA544` | `0x00308D5C` | same | same |
| `rng_raw` | `0x0030D1EC` | `0x00308DDC` | same | sig |
| `rng_reload` | `0x00183F50` | `0x0018DF78` | same | same |
| `rng_seed` | `0x002C98F4` | `0x002C60F8` | same | same |
| `rules_end_check` | `0x001F1740` | `0x001DB08C` | same | same |
| `rules_setup` | `0x001F2358` | `0x001DBD70` | same | callx |
| `save_commit` | `0x0025AAAC` | `0x00265A8C` | same | same |
| `save_format` | `0x0025AB08` | `0x00265AE8` | same | same |
| `save_mgr_set` | `0x002FE8D8` | `0x002FF668` | same | sig |
| `save_mount` | `0x0025AA30` | `0x00265A10` | same | same |
| `scratch_get` | `0x0033103C` | `0x0032DB94` | same | same |
| `screen_wait_tick` | `0x002F4790` | `0x002F857C` | same | same |
| `session_is_cross` | `0x00300BC8` | `0x002DBA24` | same | same |
| `sound_is_playing` | `0x00282338` | `0x0027FF14` | same | same |
| `sound_play` | `0x0030AF2C` | `0x00309088` | same | same |
| `sound_play_name` | `0x002FAF04` | `0x00300200` | same | same |
| `sound_play_name2` | `0x002F1E5C` | `0x002E5A34` | same | same |
| `sound_play_script` | `0x00282790` | `0x0028236C` | same | same |
| `sound_record` | `0x0030D768` | `0x003093B0` | same | call |
| `sound_set_param` | `0x002D5858` | `0x002F1130` | same | same |
| `sound_start` | `0x0030D370` | `0x00308F60` | same | same |
| `sound_stop` | `0x002FF288` | `0x002FFFE8` | same | same |
| `stage_list_draw` | `0x0020A5E8` | `0x00200DB0` | same | same |
| `task_add` | `0x00335848` | `0x0032F920` | same | same |
| `task_list_update` | `0x002F272C` | `0x002F57CC` | same | same |
| `touch_active` | `0x002F985C` | `0x002F7A60` | same | same |
| `touch_in_rect` | `0x002F5CB8` | `0x002C5A94` | same | same |
| `touch_pressed` | `0x002F0438` | `0x002F53D8` | same | same |
| `touch_read` | `0x00260C3C` | `0x003340EC` | same | same |
| `touch_zone_test` | `0x002D9708` | `0x002E0034` | same | sig |
| `battle_draw_prelude` | `0x002D9F60` | `0x002E13B8` | const 98 | sig |
| `battle_frame` | `0x001DE160` | `0x001C648C` | const 97 | sig |
| `battle_net_ready_step` | `0x001DE3E4` | `0x001C6710` | const 98 | sig |
| `battle_pause_check` | `0x0016F2D8` | `0x00173E6C` | const 97 | callx |
| `dialog_open` | `0x002F1C1C` | `0x002F1A58` | const 94 | sig |
| `file_table_get` | `0x0033636C` | `0x00330E38` | const 95 | sig |
| `file_table_ptr` | `0x003002BC` | `0x00301AA0` | const 86 | sig |
| `layout_draw_bottom` | `0x004094C4` | `0x00410FDC` | const 97 | sig |
| `menu_key_pressed` | `0x0030AC0C` | `0x00307C08` | const 98 | sig |
| `menu_key_test` | `0x003018E0` | `0x002F4574` | const 99 | sig |
| `net_msg_pop` | `0x002C32F0` | `0x0028B8FC` | const 91 | callx |
| `net_msg_push` | `0x002D84CC` | `0x002FE01C` | const 96 | callx |
| `net_room_row` | `0x002E9308` | `0x002DAE5C` | const 99 | sig |
| `net_send_go` | `0x00214A2C` | `0x0020D0BC` | const 98 | sig |
| `obj_pre_update` | `0x00451E4C` | `0x00444EF8` | const 99 | sig |
| `obj_release` | `0x00457840` | `0x0044A8D4` | const 98 | sig |
| `objmgr_cmd_dispatch` | `0x002442B4` | `0x00246EA4` | const 97 | sig |
| `objmgr_init` | `0x00242414` | `0x00244E44` | const 98 | callx |
| `objmgr_input_stage` | `0x002449E4` | `0x002475D4` | const 99 | sig |
| `replay_end_frame` | `0x0024ED88` | `0x0025757C` | const 86 | sig |
| `setup_assign_pads` | `0x002C3E38` | `0x002BFAF4` | const 81 | sig |
| `setup_pad_team` | `0x002C4BD8` | `0x002C2228` | const 80 | callx |
| `setup_team_pad` | `0x002DE9E0` | `0x002E6A00` | const 75 | call |
| `battle_load_fighter_files` | `0x001F9838` | `0x001EA13C` | changed | neighbours |
| `battle_load_voice_files` | `0x001FB960` | `0x001EC168` | changed 48 | callx |
| `battle_scene_alloc` | `0x001DBAD4` | `0x001C3C54` | changed 78 | vtab |
| `battle_scene_dtor` | `0x001DE610` | `0x001C693C` | changed 73 | sig |
| `battle_scene_exit` | `0x001DD194` | `0x001C52D8` | changed 52 | vtab |
| `battle_scene_init` | `0x001DBE80` | `0x001C3FD0` | changed 78 | sig |
| `battle_scene_new` | `0x0023D2C8` | `0x00241D14` | changed 88 | vtab |
| `battle_scene_run` | `0x001DD92C` | `0x001C5BD8` | changed 98 | sig |
| `bottom_cards_load` | `0x0024B818` | `0x00252588` | changed 49 | graph |
| `camera_update` | `0x00246990` | `0x002E07BC` | changed 99 | sig |
| `cards_init` | `0x004125B8` | `0x0041900C` | changed 19 | graph |
| `cards_update` | `0x00412180` | `0x00418C18` | changed 65 | sig |
| `char_cpu_think` | `0x001D94F0` | `0x001C08F0` | changed 77 | callx |
| `char_pre_update` | `0x001D64A4` | `0x001BDFE8` | changed 99 | sig |
| `char_set_cpu` | `0x0043EF18` | `0x00434390` | changed 83 | callx |
| `charsel_scene_exit` | `0x002381A4` | `0x002420F4` | changed | table |
| `charsel_scene_run` | `0x0023849C` | `0x00242558` | changed 23 | graph |
| `dlc_check` | `0x001EDD18` | `0x0042A3A4` | changed 32 | graph |
| `file_thread_main` | `0x0024DCD4` | `0x002564C8` | changed 87 | order |
| `frame_draw` | `0x001E0458` | `0x001C8748` | changed 85 | sig |
| `hud_make_b` | `0x001F2370` | `0x001DBD88` | changed 62 | graph |
| `keyconfig_get` | `0x00300A34` | `0x00301B68` | changed 82 | sig |
| `layout_archive_load` | `0x002F4368` | `0x002FCD98` | changed 89 | sig |
| `layout_make` | `0x002F4458` | `0x002FCE88` | changed 85 | callx |
| `loader_set_path` | `0x002D2C74` | `0x002D3F50` | changed | neighbours |
| `main_loop` | `0x00225904` | `0x0021C0C8` | changed 92 | sig |
| `main_menu_start_mode` | `0x00224D6C` | `0x0023BFC0` | changed | table |
| `menu_key_mask` | `0x0030D95C` | `0x00309424` | changed 82 | sig |
| `net_buffers_init` | `0x00335F08` | `0x00330980` | changed 87 | sig |
| `net_connect_enter` | `0x00254058` | `0x0025D678` | changed 64 | graph |
| `net_dialog` | `0x002D9B30` | `0x002E045C` | changed 22 | graph |
| `net_match_enter` | `0x0040CBF0` | `0x0040947C` | changed 24 | vtab |
| `net_menu_cmd` | `0x002D1078` | `0x002D3884` | changed 71 | call |
| `net_menu_mgr` | `0x002D20EC` | `0x002D3E04` | changed 34 | call |
| `net_menu_scene_load` | `0x00209178` | `0x001FF600` | changed 58 | vtab |
| `net_menu_scene_start` | `0x00209038` | `0x001FF4A8` | changed 47 | vtab |
| `net_sync_task` | `0x0023EB3C` | `0x0024EC14` | changed | read |
| `net_task_ctor` | `0x0021855C` | `0x00210A40` | changed 98 | sig |
| `net_task_update` | `0x00217284` | `0x0020F7E0` | changed 87 | sig |
| `nn_main` | `0x00103D04` | `0x00103C60` | changed 97 | sig |
| `obj_event_goto` | `0x0043E174` | `0x00433634` | changed 93 | order |
| `obj_event_on` | `0x0043F434` | `0x00434818` | changed | neighbours |
| `objmgr_assist_request` | `0x00241094` | `0x00243C60` | changed 57 | callx |
| `objmgr_switch_request` | `0x00240AB0` | `0x00243788` | changed 62 | callx |
| `objmgr_update` | `0x0024294C` | `0x0024537C` | changed 62 | callx |
| `pause_menu_update` | `0x002332F0` | `0x00233CEC` | changed 62 | order |
| `pause_set` | `0x002FDDF4` | `0x002FE8F8` | changed 92 | sig |
| `pause_who` | `0x001750E8` | `0x0017A030` | changed 85 | call |
| `replay_feed_input` | `0x0024EBF4` | `0x002573E8` | changed 79 | callx |
| `replay_get` | `0x00330FB0` | `0x0032DB04` | changed 84 | callx |
| `replay_init_rounds` | `0x0024E808` | `0x00256FD8` | changed 54 | order |
| `replay_record_input` | `0x0024EE54` | `0x00257648` | changed 88 | sig |
| `replay_round_start` | `0x0024EAF4` | `0x002572EC` | changed 90 | sig |
| `replay_summary` | `0x0024E6F0` | `0x00256EBC` | changed 94 | sig |
| `result_scene_exit` | `0x0023DBA0` | `0x0024E700` | changed | table |
| `result_scene_init` | `0x0023D910` | `0x0024E29C` | changed | read |
| `result_scene_update` | `0x0023DD38` | `0x0024E800` | changed | table |
| `rules_round_end` | `0x002D543C` | `0x002D89F8` | changed 80 | sig |
| `rules_round_judge` | `0x001F33E8` | `0x001DCEAC` | changed 41 | sig |
| `rules_update` | `0x001F18D0` | `0x001DB21C` | changed 64 | callx |
| `save_language` | `0x0032BB78` | `0x00327B60` | changed 43 | call |
| `save_request_task` | `0x001EE8BC` | `0x001D827C` | changed 77 | order |
| `save_sequence_run` | `0x001BDD8C` | `0x001A7FAC` | changed 81 | sig |
| `save_thread_main` | `0x00410A74` | `0x00417630` | changed 71 | sig |
| `scene_update_base` | `0x0018FF38` | `0x00195188` | changed 93 | sig |
| `setup_from_session` | `0x0024E554` | `0x00256D54` | changed | read |
| `spinner_draw` | `0x0016D950` | `0x00304FA8` | changed 14 | graph |
| `stage_draw` | `0x0040407C` | `0x0040C8E4` | changed 24 | graph |
| `stage_entry_draw` | `0x0041A9B4` | `0x00420C74` | changed 73 | call |
| `stage_scene_run` | `0x0023ECC8` | `0x0024EDE4` | changed 65 | sig |
| `stage_scene_wait_sync` | `0x0023EE00` | `0x0024EF18` | changed 77 | sig |
| `story_script_load` | `0x00184950` | `0x0018FAEC` | changed 56 | vtab |
| `stream_open` | `0x002DA24C` | `0x002E17D4` | changed 89 | sig |
| `touch_buttons_update` | `0x002F5F48` | `0x002F85AC` | changed 83 | sig |
| `versus_scene_alloc` | `0x001F7428` | `0x001FF7C0` | changed | table |
| `versus_scene_exit` | `0x001F7554` | `0x001FF930` | changed 68 | graph |
| `net_timers_tick` | `0x001F70C8` | - | absent | absent: the main loop has no such call (read) |
| `setup_is_crew_battle` | `0x002F1F80` | - | absent | absent (I): the counterparts of its callers have no such call (read in one) |
| `setup_members_clear` | `0x002E9940` | - | absent | absent: the setup has no member records (read: a team is 0x68 bytes) |
| `charsel_commit_team` | `0x001BA42C` | - | none | - |
| `charsel_cost` | `0x00302A64` | - | none | - |
| `charsel_free_plate` | `0x00302498` | - | none | - |
| `charsel_init` | `0x001B86B4` | - | none | - |
| `charsel_list_update` | `0x001B883C` | - | none | - |
| `charsel_pick` | `0x0017197C` | - | none | - |
| `charsel_pick_update` | `0x001B92D4` | - | none | - |
| `charsel_plate_clear` | `0x003025B0` | - | none | - |
| `charsel_plate_of` | `0x003028F0` | - | none | - |
| `charsel_plate_set` | `0x00301E78` | - | none | - |
| `charsel_plates_restore` | `0x002E72E0` | - | none | - |
| `charsel_timer` | `0x001B8B08` | - | none | - |
| `charsel_update` | `0x001BB6E8` | - | none | - |
| `layout_draw_top` | `0x00408FA0` | - | none | - |
| `main_menu_load` | `0x0018CAD8` | - | none | - |
| `main_menu_move` | `0x002F2B08` | - | none | - |
| `main_menu_update` | `0x0018D1C4` | - | none | - |
| `menu_sound` | `0x00302B5C` | - | none | - |
| `net_list_fill` | `0x0020B8B4` | - | none | - |
| `net_page_create_local` | `0x00230B08` | - | none | - |
| `net_page_create_online` | `0x002399A4` | - | none | - |
| `net_page_local_top` | `0x001FF0FC` | - | none | - |
| `net_page_online_top` | `0x0020CD4C` | - | none | - |
| `net_page_ranking` | `0x0023BBD8` | - | none | - |
| `net_page_room` | `0x00226E54` | - | none | - |
| `net_page_search_list` | `0x0020C1F0` | - | none | - |
| `net_page_search_rule_local` | `0x00231730` | - | none | - |
| `net_page_search_rule_online` | `0x0023A71C` | - | none | - |
| `net_page_searching` | `0x00227898` | - | none | - |
| `net_sync_done` | `0x0023EE88` | - | none | - |
| `net_timers_get` | `0x002EBB50` | - | none | - |
| `online_unlock` | `0x001E4EA0` | - | none | - |
| `pane_set_message` | `0x002D8048` | - | none | - |
| `result_count_record` | `0x0023E5A8` | - | none | - |
| `result_scene_new` | `0x0023E8E4` | - | none | - |
| `result_screen_update` | `0x001E7AB0` | - | none | - |
| `roster_list` | `0x003013E8` | - | none | - |
| `save_demo_check` | `0x00202FBC` | - | none | - |
| `save_fighter_unlocked` | `0x00300BA0` | - | none | - |
| `save_flag_test` | `0x002F33E8` | - | none | - |
| `save_item_add` | `0x002F46D8` | - | none | - |
| `save_item_take` | `0x002EE608` | - | none | - |
| `save_new` | `0x0020330C` | - | none | - |
| `save_unlock_fighter` | `0x002EEE34` | - | none | - |
| `saved_teams_dlc_clean` | `0x001EBAF0` | - | none | - |
| `session_is_crew` | `0x001E4CEC` | - | none | - |
| `team_life_half` | `0x0018FC74` | - | none | - |
| `versus_screen_load` | `0x00436178` | - | none | - |
| `versus_screen_update` | `0x00435800` | - | none | - |
| `vs_menu_exit` | `0x00225528` | - | none | - |
| `g_app` | `0x00523FD8` | `0x00516184` | found | sig |
| `g_app2` | `0x00523FDC` | `0x00516188` | found | lit |
| `g_battle_misc` | `0x0068A9E0` | `0x00684F60` | found | sig |
| `g_battle_setup` | `0x006823B8` | `0x00670118` | found | sig |
| `g_battle_subobjs` | `0x00666BCC` | `0x00658BCC` | found | sig |
| `g_bottom_sprites` | `0x00706EC0` | `0x006C4768` | found | sig |
| `g_camera` | `0x0068AA04` | `0x00684F84` | found | sig |
| `g_device_pool` | `0x0055331C` | `0x00545150` | found | sig |
| `g_frame_skip` | `0x00520DC8` | `0x00512DF0` | found | sig |
| `g_game_mode` | `0x006823C4` | `0x00670124` | found | sig |
| `g_heap` | `0x00529210` | `0x0051ACD8` | found | sig |
| `g_hid_pads` | `0x005A7244` | `0x00599084` | found | sig |
| `g_layout_mgr` | `0x00520E3C` | `0x00512E64` | found | lit |
| `g_local_pad` | `0x00684E64` | `0x00672BC4` | found | sig |
| `g_net_fight` | `0x00666BF8` | `0x00658BF8` | found | sig |
| `g_net_lib` | `0x00521C30` | `0x00513C20` | found | sig |
| `g_net_menu` | `0x00696F50` | `0x0069158C` | found | lit |
| `g_net_result` | `0x00667378` | `0x00659378` | found | lit |
| `g_net_sender` | `0x005ABBC8` | `0x0059DA50` | found | sig |
| `g_net_session` | `0x00666D70` | `0x00658D70` | found | sig |
| `g_objmgr` | `0x0052419C` | `0x0051670C` | found | sig |
| `g_pad_mask_table` | `0x00521D9C` | `0x00513D8C` | found | sig |
| `g_pause_menu` | `0x005265D8` | `0x00518C24` | found | lit |
| `g_replay` | `0x00694CF8` | `0x0068F3F8` | found | lit |
| `g_rng_states` | `0x00520CE0` | `0x00512CE0` | found | sig |
| `g_save_block` | `0x006681C0` | `0x0065A0C8` | found | lit |
| `g_save_mgr` | `0x00705E10` | `0x006C36B8` | found | lit |
| `g_save_request` | `0x006701C0` | `0x006620C8` | found | lit |
| `g_sound_table` | `0x00670320` | `0x006624F0` | found | sig |
| `g_task_id_counter` | `0x00520CBC` | `0x00512CBC` | found | sig |
| `g_team_pad` | `0x00684E68` | `0x00672BC8` | found | sig |
| `g_touch` | `0x00520F74` | `0x00512F9C` | found | sig |
| `g_assist_names` | `0x00523DF4` | - | none | - |
| `g_charsel` | `0x005269C8` | - | none | - |
| `g_charsel_data` | `0x00527D84` | - | none | - |
| `g_fighter_names` | `0x005239F8` | - | none | - |
| `g_keyconfig` | `0x006681EC` | - | none | - |
| `g_main_menu_cursor` | `0x00526A00` | - | none | - |
| `g_net_pages` | `0x00525C68` | - | none | - |
| `g_record_flag` | `0x005216F0` | - | none | - |

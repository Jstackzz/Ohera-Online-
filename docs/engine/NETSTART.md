# Starting a synced fight without the game's lobby

Binary: **`op-jp update`** (One Piece 1.1.0); all addresses from it. (C) read in Ghidra, (I) inferred,
(R) needs a run. Nothing here was run: the harness cannot write memory or hook the game yet, so **the recipe
as a whole is (R)**; each fact in it is marked on its own. Extends `MAP.md` sections 2, 6 and 7.

## Short answer

1. **Mode 4 is internet play, mode 5 is local wireless.** (C for 4: its texts are `ModeText_Online`,
   `NTTSK_Connecting`; I for 5, by exclusion and its own win / loss counters.) **The fight does not tell
   them apart**: every test in the fight code is "4 or 5". Use **5**: mode 4 adds online-only messages
   and screens around the fight.
2. **A correction to `MAP.md`**: `net_sync_done` does not add the battle scene. It adds the VERSUS screen
   (factory `0x00503B94`), which adds the battle scene (factory **`0x005033DC`**) when it ends.
3. **The battle scene itself waits on the network before the fight starts**: in modes 4 / 5 its init ends
   in an extra step, `0x001DE3E4` [`battle_net_ready_step`], which talks to the transport. It has to be
   replaced, or the fight never begins. (C) This is the piece the plan did not have.
4. What has to be filled in is small: the mode, the two teams and the stage in the **replay object**, two
   seed pairs, a **role** (one byte of a station record and a pointer to it), and three bytes of the
   session. Table below.
5. **Inputs**: one call per side per frame, `net_get_input(net, side)`, is where each side's word comes
   from; `net_send_input(net, side, word)` hands out the local player's word, already encoded. Replace
   these two and both sides are fed by us. (C)
6. **Rounds** continue inside the same battle scene and are reseeded from the replay object. **After the
   match the result screen ends without starting anything** in modes 4 / 5: the game's session task did
   that, and we have to. (C)

## 1. The scenes, and where the network is asked

A scene is a task with a step number at `+0x2C`, run by `0x0018FF38` [`scene_update_base`]: step 2 →
`vptr+0xC`, 3 → `+0x24`, 4 → `+0x28`, 5 → `+0x2C`, 6 → `+0x10`, 7 → `+0x14`, **8 → `+0x18` (run)**,
**9 → `+0x1C` (exit)**, **10 → `+0x30` (extra)**. `+0x14 = 2` ends the task. (C)

| Scene | Class, factory | Network modes |
|---|---|---|
| Stage select | class `0x00503460` | Run `0x0023ECC8`: when the choice is made, side 0 sends the stage and the step becomes 10. Step 10 `0x0023EE00` shows "synchronizing" and waits for `0x002171CC` (the local station reached state 4). Exit = `net_sync_task` → `net_sync_done`. |
| VERSUS screen | class `0x00501F44`, factory `0x00503B94` | Nothing from the network except the error flag. Exit `0x001F7554` adds the battle scene. |
| Battle | class `0x00501A0C`, factory **`0x005033DC`** (`0x0023D2C8`) | Init `battle_scene_init` sets the step to 10 instead of starting the fade-in. Step 10 = `0x001DE3E4`, below. |
| Result | class `0x00503424`, factory `0x005040D4` (`0x0023E8E4`) | Exit `0x0023DBA0` adds no next scene. |

`net_sync_done` `0x0023EE88` in full (C): unloads the stage select's files, deletes its screen object
(`*0x00526A58`); then, unless the error flag is set, `replay_init_rounds(replay)`,
`setup_from_session(replay)`, adds factory `0x00503B94` at priority `0x8000000`, ends its scene.

`0x001DE3E4` [`battle_net_ready_step`] (C): if the error flag is set → step 9. Otherwise, each pass:
`0x00216C10` (is the connection up; else it starts network calls), `0x00216654` (tells the other side "I
am loaded"), `net_round_reset(net, 0, 1)`, `0x002D9920(net, 6)` (are both sides loaded), `0x00214A2C`
(sends "go"). When all say yes: the fade-in (`0x002F32D4(&0, &0, &0, 0)`, then `vptr+0x54` of the first
entry with `[0x10] == 0` in the list at `0x0068A9E8`), **step = 8**, `*0x00706ECC = 1`. In the other
modes `battle_scene_init` does that same fade-in itself and falls through to step 8.

**Replacement**: a step that waits for our own "both sides are ready" and then does the last line. (I)
Both sides must leave it on the same pass count from then on; from step 8 each pass is one `battle_frame`.

## 2. What to fill in

The objects: battle setup `0x006823B8` [`g_battle_setup`], replay object `0x00694CF8` [`g_replay`],
session `0x00666D70` [`g_net_session`], fight-side network object `0x00666BF8` [`g_net_fight`], and
`0x00667378` [`g_net_result`] (getter `0x002FD498`).

| What | Where | Value | Read by |
|---|---|---|---|
| Mode | `g_game_mode` `0x006823C4`; `setup+0x14` (`0x006823CC`) | 5 | everything; the menu sets both (C) |
| Local side | `0x006828C0` | 0 (the menu's value) | HUD in other modes; in 4 / 5 the role is used instead (C) |
| Teams | `replay+0x298 + t*300`: `+0x00` fighter ids[3] (u32; `0xFFFF` = none; **200..224 = fighter 0..24 of the other game**), `+0x0C` one byte value per fighter[3] (I: colour), `+0x18` assist ids[4], `+0x28` one value per assist[4], `+0x38` five records of 0x1C bytes (handed to `0x00205828`; not read) | the picks | `setup_from_session` (C) |
| Stage | `replay+0x220`, `+0x224` | stage ids (→ `setup+0x50C`, `+0x510`) | `setup_from_session` (C) |
| Seeds | `replay+0x488 + r*0x6C`, r = 0, 1: `+0` seed of stream 1, `+4` seed of stream 2, `+8` frame count = 0, `+0x14` four bytes = 0. **Leave `+0xC`, `+0x10`**: the two input buffers, set at boot. | any two pairs, the same on both PCs | `replay_round_start` (C) |
| Counters | `replay+0x5B0` (frame), `+0x5B4` (round record) | 0 | set again at each round start (C) |
| Rounds to win | `replay+0x218` → `rules[1]` | Versus CPU uses 1. It does not decide the match: **every versus mode ends at the first round's end** (flag 2 of the rules; `ROLLBACK.md`, "How an online match starts"). | rules set-up `0x001F2358` (C) |
| Round time | byte `session+0x289` → `rules[5]`, seconds | 99 in versus CPU when the option is "off" (I) | `0x001F2358` (C) |
| **Role** | byte `P+0x39` of a station record `P`, and `session+0x358 = P`. `P = session+0x298 + i*0x60` (I for the base: matched from two ways of addressing the same fields) | `0x10` (player) + side (bit 0). Bit 1 (`0x02`) marks the side that makes the header; not needed. | `net_role` → **1 = side 0, 2 = side 1**; the fight uses `role − 1` as the local team in the HUD, the camera and voice choices. With `session+0x358 = 0` the role is −1 and `battle_scene_init` indexes with −2. (C) |
| Players | `session+0x360`, `+0x364`: pointers to the two station records; names at `P+0x10` (0x20 bytes), ids at `P+8`, `P+0xC` | optional: null is handled (default names) | `replay_init_rounds`, `0x001F2358` (C) |
| Session in use | u32 `session+0x268` | non-zero, or **the battle scene ends without adding the result screen** | `0x002DA050`, from the battle scene's exit (C) |
| Error flag | `g_net_result+0x864` (`0x00667BDC`) | 0. Non-zero ends the stage select, VERSUS screen and fight at once. | `battle_scene_run` and others (C) |
| Waiting flag | `g_net_fight+0x14` (`0x00666C0C`) | 0 = run; 1 = hold the fight this pass (`battle_pause_check`). `net_frame` clears and sets it. | (C) |
| Buffers ready | `*0x00520FA4` | 1 (set at boot by `0x00335F08`); with 0 no fight runs in any mode | `battle_pause_check`, `replay_feed_input` (C) |
| Team pads | `g_team_pad` `0x00684E68`, `0x00684E6C` | set by `setup_assign_pads` from the role: the local pad goes to the local side, the other pad number to the other side | (C) |

`setup_from_session(replay)` `0x0024E554` then copies teams and stage into the setup, sets
`setup+0x22C + t*0x174 = 1` and the counts, and calls `setup_assign_pads`. It does **not** clear what an
earlier mode left in the setup (CPU flags of a versus-CPU set-up, for one): the menu's
`0x002F2604(*(g_app2+8), team)` for both teams and `0x002F2624(&setup, mode)` do the resetting. (C) for
what is called, (R) for what a stale setup does.

Two ways to supply teams and seeds:

- **Fill the replay object and call `setup_from_session`** (table above), skipping `replay_init_rounds`.
- **Or fill the session header and let `net_sync_done` run**: header at `session+0xE8`: `+2`, `+4` stage
  ids (u16), `+8 + 4r` seed 1 and `+0x10 + 4r` seed 2 of round record r; teams at
  `session+0x100 + t*0xA6`: `+4` fighters[3] (u16), `+0xA` bytes[3], `+0xE` assists[4] (u16), `+0x16`
  bytes[4], `+0x1A` the five 0x1C records. `replay_init_rounds` `0x0024E808` copies all of it and the
  names. (C) The game's own header (`net_make_header`) draws each seed as `rng_raw(0)` xor a tick count.

The least invasive entry (I): go through the game's own versus-CPU menus to the stage select, and at its
exit step (`net_sync_task`, vtable slot `0x0050347C`) switch the mode to 5, fill the session header and
the role, and let `net_sync_done` run. The VERSUS screen and the loading then happen as the game does them.

## 3. Inputs: where each side's word comes from

Every pass of `battle_frame`, in this order (C):

1. `0x0024E6C0` → `net_frame(net)`: clears, and may set, the waiting flag.
2. `battle_pause_check`: holds the fight when the waiting flag is set. The pause menu does **not** hold
   the fight in modes 4 / 5 (`0x003091A0`); while it is open the local word is sent as 0. Only the local
   pad's START opens it (`0x001750E8`).
3. For pad 0..3 `replay_record_input(replay, pad)`, also on a held pass: it encodes the pad's held
   buttons and calls **`net_send_input(net, side, word)`**, **for both team pads on every pass** (seen in
   the rollback session's runs: the game's own function drops the call that is not for the local side,
   and an override has to do the same); then for each of the two team pads it
   calls **`net_get_input(net, side)`** and stores the answer in the replay buffer:
   `*(replay + 0x488 + rec*0x6C + 0xC + side*4)` + `(frame − base[side]) * 2`, frame = `replay+0x5B0`.
4. In the update, `replay_feed_input(replay, pad)` reads that same slot back, decodes it and gives it to
   the team's pad task.
5. `replay_end_frame`: `net_sync_check(net, 0)`, `net_advance(net)`, `replay+0x5B0` + 1, record `+8` + 1.

So `net_get_input` is called exactly once per side per pass and is the one place both sides' words enter
(the decision in `STATUS.md` named `replay_feed_input`; that works too, it is one step later). For a
re-run frame, `replay+0x5B0` has to be set back with the rest of the state; the buffers hold 18,000
frames a side a round (5 minutes; after that only the last 60 are kept) and lie in a 1 MB block
allocated at boot (`*0x00520F94`), outside the three fight blocks.

The game's own queue, for reference (C): class `0x00503A08`, 0x11960 bytes, allocated at boot,
`*(session+0x24C)`; 18,000 words a side at `+0x16` and `+0x8CB6`, counts at `+0x11956`, current frame
`+0xA`, delay byte `+0xC`. The delay is made by starting both counts at the delay (`net_round_reset`),
so a word pressed on frame f is stored at f + delay. (This answers `MAP.md` open items 6 and 8.)

What to replace, and with what:

| Function | Replace with |
|---|---|
| `net_frame` `0x00215BD0` | set `net+0x14` to 1 to hold the fight, 0 to run |
| `net_send_input` `0x00213A64` | take the word (it is the local player's, encoded); send nothing |
| `net_get_input` `0x002143A8` | return our word for `side` at frame `replay+0x5B0` |
| `net_advance` `0x0021421C` | nothing |
| `net_sync_check` `0x002CDF48` | nothing (it sends a packet every 10 frames and at each later round start) |
| `0x001DE3E4` | our ready step (section 1) |
| `0x0023F0F8`, `0x002CD950` | the two send functions of the sender object `0x005ABBC8` (vtable `0x005034C4`): "return 1" as a safety net, so nothing reaches the network library (I) |

`net_round_reset` `0x002D99C8` can stay: without `net_sync_check` it only clears the queue object.

## 4. Round end, match end, rematch

- **Rounds** (C): the rules are a state machine at `rules+0x24` (`rules` = `objmgr+0x56D90`): 3 = fight,
  4 = after the knock-out, 5 and 6 = win, 8 = over. At the end of a round `0x002D543C` resets camera and
  timer and either goes to 8 (flag `0x40`: match decided) or starts the next round in the same scene.
  The round start is object-manager command 2 (`0x002442B4`): `replay_round_start(replay, round − 1)`
  (`round` = `rules+8`), which resets both team pad tasks, **seeds both random streams from round record
  `round − 1`**, sets the frame counter to 0 and calls `net_round_reset`. There are **two** round records
  and two seed pairs in the header. A versus match is one round (run, rollback session): the second record is not used.
- In modes 4 / 5 the round result is also written to `g_net_result` (`+0x8C0`…`+0x8CC + side*0xF8`). (C)
- **Match end** (C): `rules_end_check` → the battle scene's exit `0x001DD194`. Modes 4 / 5: if there is
  no error and `session+0x268` is not 0, the winner (`objmgr+0x56DC8`: 0, 1, other = draw) goes to
  `g_net_result` (`+0x8B8`, `+0x9B0`, `+0x918`, `+0xA10`), `0x0024E6F0` fills the replay's summary (it
  reads the local station record: another reason the role must be set), and the result screen
  `0x005040D4` is added. With an error nothing is added.
- **Result screen** (C): its init `0x0023D910` adds a win or loss to counters in the save block
  (`0x0023E5A8`; one set for mode 4, another for mode 5): **our matches would count in the player's
  wireless record** unless that call is skipped. Its exit `0x0023DBA0` adds `0x0050404C` in every other
  mode and **nothing in modes 4 / 5**.
- **Rematch**: in the game the session task does it (factory `0x00503E94`, priority `0x1020000`,
  `0x0021855C`; not read). (I) Without it, after the result screen's exit we add the next scene
  ourselves: for a rematch new seeds into both round records and factory `0x00503B94` (VERSUS screen)
  or `0x005033DC` (fight) again; to leave, `0x0050404C` ((I) character select: it is where training
  starts and where a cancelled stage select returns to).

## Not known

- Whether a fight started this way runs: the whole recipe. (R)
- `replay+0x218` (rounds to win) and the 0x1C-byte records per team. (R) / not read.
- What the session task does between matches, and the lobby before character select. Not read.
- Whether anything outside the list above reaches the network library during a fight in mode 5 (the
  network library's own threads are not started if the session task never runs: (I)).

# The game's own Grand Online and Local Play, mapped for a take-over

Binary: **`op-jp update`** (One Piece 1.1.0). (C) read in Ghidra, (I) inferred, (R) needs a run, **(run)**
= seen in a headless run on 2026-12-03 (runs `em-o1` to `em-o3`: Online and Local Play entered from the
main menu with the lock bit and the cursor poked). Names in brackets are in `tools\sig\addresses.tsv`.
For decision 23. Adds to `NETSTART.md` (the fight's side of modes 4 and 5) and `MENUS.md` (the main menu).

## Short answer

- Online (entry 2, mode 4) and Local Play (entry 4, mode 5) are **one flow**: one task, a state machine of
  about 28 states, and **one menu scene with ten pages** on one pair of layouts (`localplay_top` above,
  `roomsetting_under` below). The task talks to the pages with numbered commands and gets one-byte
  answers back; the pages never start anything themselves.
- **Everything the flow asks of the network goes through one library object** [`g_net_lib`]; the screens
  ask the system nothing. With no network both modes end in the game's own dialog and go back to the main
  menu. (run)
- **Picks and stage are not chosen in these screens.** When the room says go, the flow closes the menu
  scene and adds the ordinary character select; stage select, VERSUS, fight and result follow as in
  `NETSTART.md`; the result gives the flow one answer and the flow opens the room again.
- **The pages draw without the connect** (run, section 6); section 7 answers the launcher's eight needs
  page by page. Where sections 6 and 7 differ from the table of section 5, they are the newer ones.
- **Cheapest honest take-over: replace the task's update** [`net_task_update`] with our own flow. The game
  still adds the task from the main menu; ours sends the same commands, reads the same answers, puts our
  matchmaking behind them, and starts the fight the way decision 18 says. The two top menus, the two rule
  pages and the busy dialogs can be used as they are; the room list and the room need their data written
  by us (not mapped) or our own drawing.

## 1. From the main menu to the fight and back

| Step | What runs | Seen |
|---|---|---|
| Entry 2 or 4 | [`main_menu_start_mode`] sets mode 4 / 5 and adds the session task (factory `0x00503E94`, priority `0x1020000`). Entry 2 with save byte `0x0066E1F8` = 0 goes to the terms first | (run) |
| Terms | scene class `0x00503EC4`, layouts `graon_kiyaku_top/under`: ten pages, Agree, "yes / no" (cursor on No), "OK". Sets the save byte to 1, then adds the session task. No system call | (run) |
| Session task | class `0x005024EC`, constructor `0x0021855C` [`net_task_ctor`]: **start state 1 in mode 4, `0x21` in mode 5**. Update `0x00217284` [`net_task_update`] | (run) |
| Connect | state 1 (mode 4) or `0x21` (mode 5), then `0x20` / `0x22`; busy dialog "Connecting". Both screens are black behind it: the main menu scene is gone and the menu scene is not there yet | (run) |
| Menu scene | state `0x23` sends command `0x22`: adds the net menu scene (factory `0x00503CB0`, class `0x00502248`, priority `0x8000000`), waits for answer `'1'` | (C) |
| Top menu | state `0x26`: command `0x16` (Grand Online: create, search, rankings) or `0xF` (Local Play: create, search) | (C) |
| Create a room | state `0x28`: rule page (command `0x19` online, `0x13` local), busy dialog "Creating", then the room | (C) |
| Find a room | state `0x2E` or `0x29` (search rule page, command `0x1B` / `0x14`), state `0x27`: "searching" page (command `0x10`) and the list (command `0x11`), then the room | (C) |
| Room | state `0x11` (also `0x2A`): page of command `0x15`; leaving it shows "Finishing" | (C) |
| Fight | state `0x2C`: closes the menu scene, `setup_assign_pads`, adds the **character select** (factory `0x0050404C`, class `0x0050325C`); from there as `NETSTART.md` | (C) |
| After the result | the result scene answers `8`; state `0x25` adds the menu scene again, state `0x11` shows the room | (C) |
| Back out | answer `'9'` on the top menu: state `0x2D` (or `0x1A`) sends command `0x23` (close the scene, answer `'2'`), state `0x1F`: the update adds the main menu (factory `0x00503EAC`) and the task ends | (run) |
| Error | state `0x1B`: closes the scene, shows the game's error dialog, then `0x1E` / `0x1F` | (C) |

Runs: Online, no network: state 1 from the frame the task is added; black screens with the dialog "the
network connection failed, OK"; A gives `0x1A`, three frames later `0x1F` and the main menu, the task is
gone a frame after. A second press of Online skips the terms. Local Play: state `0x21`, the dialog
"wireless is off, turn it on, OK"; A gives `0x2D`, `0x1F`, main menu. (run)

## 2. How the flow is built (C)

- **Flow object** `0x00667378` [`g_net_result`]: `+4` state (byte `0x0066737C`), `+8` "state was just
  set" (`0x00667380`); a ring of `0x80` answers of 12 bytes at `+0xC` (first byte the answer, `'I'` =
  empty; read index `+0x60C`, write index `+0x610`). A state is set by writing both fields
  (`0x00290044(flow, n)`), an answer is taken by `0x002C32F0` [`net_msg_pop`]`(flow, out)` and put in by
  `0x002D84CC` [`net_msg_push`]`(flow, answer, -1)`.
- **States**: the task keeps one small object per state at `task + 0x1C .. + 0x88`, made on the first
  update. `0x002CD4B4` [`net_state_run`] calls one of four virtuals by the object's phase byte `+8`:
  0 enter, 1 run, 2 done, 3 failed. Before that, each frame, the update asks the library for its status
  (virtual `+0x2C`); 100 or more means the line is lost: error kind 9, 10 or 11 into `lib + 0x2C4`,
  state `0x1B`.
- **Menu manager** `0x00696F50` [`g_net_menu`] (`0x002D20EC` [`net_menu_mgr`]) and
  `0x002D1078` [`net_menu_cmd`]`(mgr, command, -1)`:

| Command | Does | Page object | Opened by |
|---|---|---|---|
| `0x22` | adds the menu scene if it is not there (`mgr + 8` = 1) | | |
| `0x23`, `0x24` | closes it; the scene answers `'2'` | | |
| 1, 2, 3 | input off / on, hide the page | | |
| `0xF` | Local Play top menu | `*0x00525C68` | `0x001FF0FC` [`net_page_local_top`] |
| `0x16` | Grand Online top menu | `*0x00525C80` | `0x0020CD4C` [`net_page_online_top`] |
| `0x13` / `0x19` | rule page for a new room, local / online (online also the battle code) | `*0x00525C6C` / `*0x00525C84` | `0x00230B08` / `0x002399A4` |
| `0x14` / `0x1B` | rule page for a search, local / online | `*0x00525C70` / `*0x00525C88` | `0x00231730` / `0x0023A71C` |
| `0x10` | "searching" (animation `search_anm`) | `*0x00525C7C` | `0x00227898` [`net_page_searching`] |
| `0x11` | list of rooms found | `*0x00525C78` | `0x0020C1F0` [`net_page_search_list`] |
| `0x15` | the room: title, rule, time, both players' pictures | `*0x00525C74` | `0x00226E54` [`net_page_room`] |
| `0xD` | rankings and the player's record (run) | `*0x00525C8C` | `0x0023BBD8` [`net_page_ranking`] |

- **Answers** the states wait for: `'1'` scene ready, `'2'` scene closed, `'9'` back, `':'` find,
  `';'` create (top menus), `'?'` `'@'` (rule page of a new room), `'G'` `'H'` (rule page of a search),
  `'<'` `'='` `'>'` (list), `'/'` (page `0xD`), `'3'` `'4'` `'C'` and `8` (from the scenes of a match;
  `8` = the result is over). What each means: section 6.
- **Busy dialogs**: `0x002D9B30` [`net_dialog`]`(name, …)` draws the game's message window with the text
  of that name: `NTTSK_Connecting`, `_Creating`, `_Searching`, `_Finishing`, `_NotFound`, `_NetChecking`,
  `_Registing` (the result's upload). Called every frame while a state waits.
- **Menu scene**: load `0x00209178` [`net_menu_scene_load`] makes the ten pages and layout 7
  (`layout_make(mgr, 7)` = `localplay_top.bflyt` + `roomsetting_under.bflyt`, archives
  `localplay_top_LZ.bin`, `roomsetting_under_LZ.bin`); start `0x00209038` [`net_menu_scene_start`]
  answers `'1'`. The top layout has the panes `graon` and `local` (the mode's picture), `player_profile`
  and `info`; the bottom one `localplay_icons` (create, search), `grandonline_icons` (create, search,
  ranking), `room` (`setting`, `search_list`, `search`, `wait`), `battlecode`, back and enter buttons.
  Rankings have layouts of their own (`ranking_top/under`), the online result too
  (`graon_result_top/under`).

## 3. What each screen asks of the system

The screens themselves ask nothing: all of it is the flow's states calling the network library, the
object behind [`g_net_lib`] (`*0x00521C30`; virtual `+0xC` the control interface, `+0x10` its data), and
reading the answer in the signal word `*net_fight_get()` and the session object `net_session_get()`.

| Screen / state | Asks | Expects back | No network |
|---|---|---|---|
| Terms | nothing (save byte) | | works (run) |
| Connect, mode 4 (state 1) | `0x00237BF0` then `0x002C2FF4(lib data)`; the title has `ac:u` open; (I) the internet library (the binary names its jobs `Nex…`) would open more services once `ac:u` connects | signal bit `0x100` = done, `0x200` = failed with the kind in `lib + 0x2C4` (7, 8, 10, other) | the system's error applet `0x406` is started, then the game's dialog (kind 3 at `0x0066798C`), OK, main menu (run) |
| Connect, mode 5 (state `0x21`) | the same call; the library starts local wireless: `nwm::UDS` command `0x001B` | the same signals | `WIRELESS_OFF` gives the game's dialog "wireless is off", OK, main menu (run) |
| Top menus | nothing | | not reached in the runs; (C) buttons and sounds only |
| Rule pages | nothing until confirmed; then "create" / "search" through `0x0028F…` calls of the library | signals; "Creating" / "Searching" until they come | (C) failure goes back to the page or to state `0x1B` |
| List of rooms | the search's result, kept by the library | (R) the list's layout in memory | "NotFound" dialog (C) |
| Room | the session object: five strings of `0x20` bytes at `session + 0x44 + i*0x20` ((I) names), two member records of `0x60` bytes at `session + 0x298`, settings (C: cleared by state 1; fields not mapped, R) | the signals "session deleted" / "session disconnected" end it | |
| Fight | `NETSTART.md` | | |
| Online result | `NTTSK_Registing`: the result goes to the ranking server (`0x001E4D50`) | | (R) |

Not run: any state after the connect. The harness has no network, and the game checks the line before it
shows the first menu, so the pages were read, not seen.

## 4. Picks and stage

Not in this flow's screens. State `0x2C` (enter `0x0040CBF0` [`net_match_enter`]) does three things:
`setup_assign_pads`, `0x001E4CEC`, and `task_add` of the character select; each player picks on their own
console in the ordinary select (`TEAMS.md`: in a cross-battle room every fighter costs 99), the stage
select waits for the other side at its step 10 (`NETSTART.md`), and the result screen starts nothing in
modes 4 and 5: it answers `8` and the flow reopens the room. The rule (three of them; text ids
`ONLINEBATTLE_INFO_NORMAL`, `_DANTUKU`, `_CROSS`, the last one the cross battle) and the time are the
room's settings, chosen on the rule page before the room exists.

## 5. Take-over points, cheapest first

1. **The entry.** `opfg_menu.c` already owns the list. Online needs the lock off (`menu + 0x261`, or
   bit `0x10` of the save's flag word) and the terms skipped: save byte `0x0066E1F8` (file `0x6030`) = 1
   in the netplay save. The terms' text is about the old online service; do not show it.
2. **The flow: override [`net_task_update`] (`0x00217284`).** One function. The game adds the task for
   entries 2 and 4 and deletes it itself; the constructor only sets the start state; the destructor
   frees state objects that exist (ours never make them) (C). Our update:
   - `net_menu_cmd(net_menu_mgr(), 0x22, -1)`, wait for `'1'`, then the top menu (`0x16` or `0xF`);
   - on `';'` / `':'` the rule page, then our matchmaking (the launcher's client, `LAUNCHER.md`
     section 4) creates or looks for a room while `net_dialog("NTTSK_Creating" / "NTTSK_Searching")`
     is called each frame;
   - on "go": command `0x23`, wait for `'2'`, then the start our session already has (the character
     select in mode 5, the picks in the greeting, the start state: decisions 18 to 22);
   - after the result: `0x22` again and the room; on back: `0x23`, `'2'`, state `0x1F` so that the
     game's own code adds the main menu, or add `0x00503EAC` ourselves.
   It never calls the library, so `nwm::UDS` and `ac:u` are not touched and the dialogs of section 3
   never come. An error of ours can use the game's dialog through state `0x1B` only if the kind at
   `0x0066798C` has a fitting text (R); else our own drawing.
3. **The fight's start** stays where it is (`netplay\`, `opfg_net.c`). The game's state `0x2C` shows the
   order to keep: menu scene closed first, then pads, then the select.
4. **Deep: be the library** (answer every call behind [`g_net_lib`]). Then every screen works unchanged,
   lists and room included. Not cheap: the interface is the whole front of the network library (the
   `0x0028F…` and `0x002C2F…` to `0x002C46…` calls, not counted), and mode 4 also wants rankings and
   profiles. Not worth it while the session is ours anyway.

| Screen | Use |
|---|---|
| Terms | skip (save byte) |
| Busy dialogs (`NTTSK_…`) | **as it is**: one call a frame |
| Top menu, Grand Online or Local Play | **as it is**, driven by commands and answers |
| Rule page for a new room / for a search | **as it is** for choosing; what it writes into the session object has to be read back by us (R: fields not mapped) |
| "Searching" page | **as it is** (an animation) |
| List of rooms | **override or own drawing**: it shows what the library found; either we write our rooms into the library's list (not mapped) or draw the list ourselves over the page |
| Room (waiting) | **override or own drawing**, for the same reason: names and pictures come from the session object. (I) the easier of the two to feed: two names and the two teams' first fighters |
| Battle code entry | (I) part of the online rule page (`Bcode_number`); usable as it is if a code is what our rooms use |
| Rankings, online result | **not usable**: they show the old server's data. Leave them out (the top menu's third button needs hiding or a "not available" answer) and use the ordinary result screen |
| Error dialog | own drawing unless a fitting text exists (R) |

## 6. The pages, seen without the connect (run, 2026-12-03, round 9)

How they were shown: Local Play entered from the main menu; in the frame after the session task was made
its state was poked to `0x23` (state byte `0x0066737C`), so the flow added the menu scene and went on to
the top menu; each further page by poking the state and its "just set" flag (`0x00667380` = 1). Mode 4's
pages by also poking the game mode to 4. **Not "library never started" in the strict sense:** state
`0x21` ran once before the poke and asked for local wireless (`nwm::UDS` `0x001B`), which the harness
refused; nothing else of the library ran. Pictures: `work\opfg-engine-map\online-pages\` (not in git).

**They draw.** No fault, no error state, as long as the state on top does not itself ask the library:

| Command | Page | What it shows (run) | Answers (C) |
|---|---|---|---|
| `0xF` | Local Play top | top: picture, title, the INFO line (a ticker), key hints; bottom: two picture buttons (create a room, find a room), Back. First time a notice about the two games' versions, OK | cursor byte `page + 0x250`: 0 `';'` create, 1 `':'` find, 2 `'9'` back. A chooses, B backs, touch |
| `0x16` | Grand Online top | the same with three buttons (create, find, rankings) and another picture | `page + 0x24C`: 0 `';'`, 1 `':'`, 2 `4` (rankings, state `0x19`), 3 `'9'` |
| `0x13` / `0x19` | rule page for a new room | rows "battle type ◄ value ►" and "time 99"; online a third row, the battle code, an empty box; Back and Enter | `page + 0x250` = the button that ended it: 6 (Enter) `'?'`, else `'@'` (back) |
| `0x14` / `0x1B` | rule page for a search | "battle type" alone; online also the battle code | button 3 (Enter) `'G'`, else `'H'` (back) |
| `0xD` | rankings | top: a WANTED poster and the record (rank, Grand Online, Local Play, VS, crew: wins, losses, per cent, all blank); bottom: a list "player's name" with a scroll bar and two tabs (top 20, ten around me), empty | `'/'` on leaving |
| `0x15` | room | top: the fighter's big picture on a poster, "battle type" and "time"; bottom: the room's title row, "waiting", Back. Seen for a few frames under the game's dialog "the room was disbanded": state `0x11` looks at the session at once | `'A'` when the other side is there (session byte `+0x39`), `'C'` on leaving |
| `0x11` | list of rooms | **not seen**: state `0x27` fails at once with "an error occurred while searching", and the page is hidden again | `'<'` with the row's number (join), button 5 `'='`, button 6 `'>'` ((I) back and search again) |
| `0x10` | "searching" | **not seen**, for the same reason | |

So eight of ten were seen; the list and the searching page need a state of ours on top (they open by
command like the others; it is the game's state `0x27` that closes them).

**Where the words come from, and how ours get in (C):**

- **A text pane takes a wide string**: find the pane (`pane->vt[0x2C](pane, name, 1)` or [`pane_find`]),
  then `vt[0x64](pane)`, `vt[0x58](pane, length, 0)`, `vt[0x68](pane, wide string, 0)`. The room's title
  and time, and every list row, are set this way from strings made with a wide `sprintf`
  (`0x003044CC`). Nothing checks where the string came from: **our text can be put into any text pane**.
- **By message name**: `0x002D8048` [`pane_set_message`]`(page, screen, pane name, message name)` looks
  the name up in the game's text and sets the pane. The rule's value, the INFO line and all dialogs go
  by name. A name the text does not have is drawn as the name itself (run: the room page showed a raw
  name, in Latin letters, digits and underscores, wrapped at 7 to 8 letters in its small pane).
- **Buttons of the top menus are pictures**, not text (the formats session's redrawn ones).
- **List rows**: the bottom layout's part `list_ALL` has **five rows on screen** per kind and a scroll
  bar; a row is a part of its own: `listicon_room` = `room_name` (156 wide) + `time_num` (44 wide),
  `listicon_ranking` = number + name. The room list is filled by `0x0020B8B4` [`net_list_fill`]`(page,
  first row)`: for each of the five it calls `0x002E9308` [`net_room_row`]`(flow, row, record)` and
  writes the record's name (wide, at `+0`) and a number (`+0x30`) into the two panes; the number of
  rows is `page + 0x264`. `net_room_row` reads the library's data (rows up to `lib data + 0x2D4`; row
  −1 is the player's own room from the session object: title at `session + 0x26C`, rule and time at
  `+0x288` to `+0x290`, members from `+0x268`, `0x60` bytes each).
  **One override of `net_room_row` (and the count) puts our lobbies into the game's list.**
- **Dialogs**: `0x0030B298` [`dialog_desc`]`(buffer, message name)` makes the description,
  `0x002FDAE8` [`dialog_get`]`(0)` gives the dialog object, `0x002F1C1C` [`dialog_open`] shows it over
  whatever is on screen, `0x002F1B18` [`dialog_answer`] reads the answer. OK and yes / no forms exist
  (yes / no seen in the terms, OK over five pages). Text by name only, as far as read: our words need
  names of their own in the game's text file (the formats session builds that file), or a description
  filled by hand (its layout was not read, R).
- **Sounds**: a record from `0x0030D768` [`sound_record`]`(buffer, "sys_001.wav")`, played by
  `0x0030AF2C` [`sound_play`]. `sys_001` cursor (as in the main menu), `sys_006` a dialog opening;
  `sys_002` and `sys_003` are choose and back (C: the main menu plays them on A and B), `sys_004` is
  "refused" (C: [`charsel_pick`] plays it when a pick is not taken). Section 8 has the call for our own
  code.

## 7. The launcher's eight needs (`ONLINE-IN-GAME.md` section 3)

| # | Need | Answer | With what |
|---|---|---|---|
| 1 | A list: title, N rows with a cursor, scrolling, a row in two parts | **Yes, with an override of [`net_room_row`]** (and the row count `page + 0x264`) | the list of rooms: five rows on screen, scroll bar, a row = name (156 wide) + value (44 wide), a title row above. Its own page was not seen in a run; the same list part was seen on the rankings page. For settings rows the rule page is nearer ("name ◄ value ►"), but it has room for three and its rows are built in (override of its fill, not read) |
| 2 | A text panel | **With an override: any text pane takes our wide string.** As it is only by message name | the dialog holds 3 rows of about 18 full-width letters (run); the INFO line is one row, 400 wide, and scrolls. Latin letters, digits and underscore were drawn by the game's font (run); the whole of ASCII and the English font are the formats session's to say |
| 3 | A waiting screen with a line that changes | **Yes, as it is**, for the game's own lines: [`net_dialog`]`("NTTSK_Searching", …)` each frame. A line of ours (seconds, a countdown): **with our text in a pane**, or names added to the text file | the busy dialog has a moving part of its own: six 32 × 32 pictures shown in turn, a new one every 6 frames (`0x0016D950` [`spinner_draw`]`(x, y, counter)`). The "searching" page (animation `search_anm`) exists but was not seen |
| 4 | A yes / no box over another screen | **Yes, as it is**: [`dialog_open`] / [`dialog_answer`], text by message name | seen over the terms (yes / no) and over five pages (OK) |
| 5 | A corner box for name, rank and record | **Yes, with our text**, but it is a whole top screen, not a corner | the top screen's `player_profile` part (21 text panes; on the rankings page a poster and the record's rows), blank without data (run). Where the game fills it was not read (R) |
| 6 | A number or name entry | **Partly; our own drawing is likely cheaper** | the online rule pages have a battle code row and the layout has a digit pad (`battlecode`: number, delete and enter icons). Whether the pad works with the controller alone was not read, and it was not seen open (R). No name entry in these screens |
| 7 | Ways in and out; to the character select and back | **Yes** | in: command `0x22` adds the scene (factory `0x00503CB0`); no connect needed (section 6). Out: command `0x23`, answer `'2'`, then the main menu's factory. To the select: close the scene, add `0x0050404C`; after the result add the scene again. **The pages are made again each time** (cursors and contents are lost); what stays is what lives outside the scene: the session task if it runs, the flow object `0x00667378`, our own state. Without the session task somebody else must send the commands and read the answers ([`net_msg_pop`]) every frame |
| 8 | Sounds of cursor, choose, back | **Yes, as they are** | the pages play them themselves; for our own drawing [`sound_record`] + [`sound_play`] with `sys_001` (cursor), `sys_002` / `sys_003` (choose / back), `sys_004` (refused), `sys_006` (dialog); from our code: section 8 |

Page by page, for the runtime session: **top menu** as it is (three picture buttons are what there is: a
fourth entry needs a picture and a place); **rule page** as it is for up to three rows of the game's own
kind; **list** with one override; **room** with the session object's fields written by us (title, rule,
time, two members) or its text panes set after it opens; **rankings / profile** with our text; **dialogs**
as they are, by name.

## 8. Round 10: sounds from our code, battle types, the result screen (C, not run)

**Playing a menu sound from an override.** No word in memory is polled for sounds: every menu calls
`0x00302B5C` [`menu_sound`]`(unused, name, 0)`, which makes the record, adds `.wav`, looks the name up in
bank (2, 2) of the sound manager `0x00670320` and starts a voice at volume 300 (through `0x002F5708`,
`0x002FAF04`, `0x0030D370`, `0x002FA5C4`). Copies of the names in the program: `sys_001` `0x00188950`,
`sys_002` `0x00172098`, `sys_003` `0x00172090`, `sys_004` `0x001720A0`, `sys_006` `0x00171CC0`.

The place to call it from is `0x001F70C8` [`net_timers_tick`]: a leaf with one caller, the main loop at
`0x00225940`, once per frame after the task list; its argument is the object `*0x0052900C` (from
`0x002EBB50` [`net_timers_get`]) and all it does is `v = v > 0 ? v − 1 : 0` on that object's first 15
words; its result is not used. An override that does this work itself and then jumps to [`menu_sound`]
with the link register unchanged plays one sound per frame and returns into the main loop.

- Nothing starts while `g_battle_setup + 8` (`0x006823C0`) has bit `0x20000`, unless the flag word has
  bit 8: [`menu_sound`] uses `0x40000` (no), [`sound_play`] uses `0x19` (yes). Only the fight scene writes
  that word.
- With `0x40000` a name already playing more than once is not started again (`0x0022FAA4`).
- The 21 functions of the chain reference the sound side only (`0x00670320`, `0x005533BC`) and read
  `0x006823C0`: no random numbers, no `heap_new` among the direct calls (virtual calls on the voices not
  followed).

**Battle types** (`session+0x28A`, the rule pages' first row): `0x0B` crew battle, 5 and `0x0F` cross
battle, anything else plain versus (`SAVE.md`, "What else a lock can hide in a match").

**The result screen** (scene class `0x00503424`, update `0x0023DD38`, step `scene+0x44`): steps 0 to 2
only in game mode 4 (a "server access" box, upload, ranking), 3 the save, 5 the screen object
`*0x00526A20` until its update `0x001E7AB0` [`result_screen_update`] returns 1, 6 a second save if asked.
The object's state byte `+0x23C`: 1 and 2 are two pages, each held `+0x24C = 240` frames unless A or a
touch ends the hold, with 40 frames before and 10 after each; 3 is the menu, which waits for the player.
Its limit `+0x264` is `0xFFFF` (none) except in game mode 4, where `0x001E61AC` sets 1,800 frames and at 0
the byte `+0x268` ends the menu by itself.

## Not known

- The list of rooms and the "searching" page were not seen in a run (section 6).
- The dialog's description (to give it words that have no message name), the digit pad of the battle
  code with a controller, where the profile's text is filled, and the fill of the rule page's rows.
- The online top menu's hint "START: block list" (run): what Start does there was not read.
- Two more state objects are made (`task + 0x44`, `+ 0x48`) that the update's switch never runs, and
  states 2 to `0x19` look like an older local flow (connect, menu `0xF`, create, search, room, match)
  that the constructor never starts. (C)

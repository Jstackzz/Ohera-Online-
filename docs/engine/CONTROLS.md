# Controls in the menus, the pause menu, and the team rule

Binary: **`op-jp update`** (One Piece 1.1.0). (C) read in Ghidra, (I) inferred, (R) needs a run, **(run)**
= seen in a headless run on 2026-12-02. Adds to `MAP.md` section 2 (device keys, pad bits, key
configuration).

## Short answer

- **The pause menu works with the pad alone**: Up and Down move, A chooses. Touch is a second way in, not
  the only one. (C)
- `0x00435800` is not the fight's bottom screen: it is the VERSUS screen's update (`CROSS.md`). The
  fight's bottom screen (the cards of `0x0024B818`) takes the five zones as pad bits (`MAP.md` section 3).
- Two pad bits have no button in the default map, **`0x10` and `0x11`** (masks `0x10000`, `0x20000`): the
  free places for extra controller buttons inside the game. Decision 10 (zones on the host side) does not
  need them.
- **The character select never offers a fighter of the other game**: its lists are built from ids 500 and
  up only. There is no "refuse a mixed team" test to remove; a mixed team is made by writing the fight
  setup (`CROSS.md`).

## Menu keys (C)

Menus ask for a **menu key code**, not a pad bit: `0x0030AC0C` [`menu_key_pressed`]`(pad, code, name)`
(pressed this frame) and `0x003018E0` [`menu_key_test`]`(pad, code, mode, name)` (mode 1 pressed, 2 with
repeat); pad −100 = the local pad (`g_local_pad`); `name` must be the menu that has the focus.
`0x0030D95C` [`menu_key_mask`] turns a code into a pad mask:

| Code | Pad mask | Button |
|---|---|---|
| 1, 3 | `0x2000` | A (choose) |
| 2, 4 | `0x4000` | B (back) |
| 5, 6 | `0x2000000`, `0x4000000` | Start, Select |
| 7, 8, 9, 10 | `1`, `4`, `8`, `2` | Up, Down, Left, Right |
| 11, 12, 13, 14 | `0x1000`, `0x4000`, `0x2000`, `0x8000` | X, B, A, Y |
| 15, 16 | `0x40000`, `0x80000` | L, R |
| 17, 18 | `0x10000`, `0x20000` | **no button in the default map** |
| 19, 20 and 35 to 39 | `0x100000` and up | touch zones |
| 21, 22, 23, 24 | `0x100`, `0x400`, `0x800`, `0x200` | pad bits 8 to 11, not named |
| `0x20`, `0x21` | from key configuration bytes 9 and 10 | |

Codes 5 to 39 are entries of `0x00521D9C` [`g_pad_mask_table`], the same table the key configuration
indexes.

## The default maps (C)

- Device key → pad bit, built by `0x002537E4` [`pad_default_map`] with `0x002C328C(pad, bit, key)`: bits
  0–3 ← keys `0x20`–`0x23` (d-pad), 4–7 ← `0x28`–`0x2B` (stick), `0xC` ← 2 (X), `0xD` ← 3 (A), `0xE` ← 1
  (B), `0xF` ← 0 (Y), `0x12` ← 4 (L), `0x13` ← 5 (R), `0x14`–`0x18` ← 12–16 (touch zones), `0x19` ← 10
  (Start), `0x1A` ← 11 (Select). **Bits `0x10` and `0x11` get no key.** One more call there, for example
  `0x002C328C(pad, 0x10, key)`, gives a new device key a pad bit of its own.
- Key configuration, 0x14 bytes, default at `0x00522070`: fight functions 0 to 3 = mask entries `0x0E`,
  `0x0B`, `0x0D`, `0x0C` (Y, X, A, B); 4 to 10 = 0; 11, 12 = `0x0F`, `0x10` (L, R); **13 to 17 = `0x23` to
  `0x27`, the five touch zones**; 18, 19 = `0xFF`. So the five touch functions are ordinary entries of the
  key configuration: writing mask entry 17 or 18 into one of bytes 13 to 17 would put that function on
  pad bit `0x10` or `0x11`. (I: not run; which fight function each byte is was not read.)

## The pause menu (C)

Class with vtable slot `0x00503078` → `0x002332F0` [`pause_menu_update`]. Opened by Start of the local pad
(`pause_who`, `MAP.md`).

- `menu_key_test(-100, 8, 2, …)` (Down, with repeat) and code 7 (Up) move the cursor `+0x246` through 4
  entries (3 in mode `0x1A`); `menu_key_pressed(-100, 3, …)` (A) chooses; only when A was not pressed does
  it look at a touch (`touch_pressed`, then `0x00232694(menu, button id)`).
- What an entry does: `+0x245` = 0 go on with the fight, 1 end the fight, 2 back to the title, 3 back to
  the main menu, 4 leave a player match, 5 a sub-menu of training mode (`0xB`; (I) its settings); 1 to 4
  ask yes / no through the
  common dialog (`0x002F1C1C`, answer read by `0x002F1B18`). (I) the dialog takes A / B like every other
  one in the menus; the runs answer such dialogs with A.
- There is a short form (`+0x26D` set): the cursor stays on entries 1 and 2, and entry 1 is "leave the
  player match". (I) that is the network modes' menu.

## The team rule in the character select

- Lists: `0x003013E8` [`roster_list`] (`SAVE.md`): fighters are ids 500..522, assists 523..624, each
  listed when unlocked; the cost filter is the row of GP buttons on the bottom screen. **No id below 500
  is ever listed.** (C)
- Grand Power (run `em-u2`): each fighter and assist has a cost (Luffy 9, Zoro 7, Vergo 1…). The top
  screen shows `assist cost / fighter cost`: `00/09` with Luffy alone, `01/09` after adding Vergo. The two
  sums are `*0x00527D84 + 0x254` (assists) and `+0x252` (fighters). The assists' sum may not pass the
  fighters' sum, and a team is three columns of one fighter or two assists: `TEAMS.md` (C).
- In a cross-battle session (modes 4 / 5, session type 5 or `0xF`) `roster_list` gives every fighter the
  cost 99 (C), so any assists fit (`TEAMS.md`).
- Crews (`SAVE.md`, 100 of them) are whole teams with items, chosen in the crew battle instead of this
  list.

## When a switch is refused (round 13, C)

`objmgr_switch_request` (`0x00240AB0`) refuses outside fight phase 3; while `om + 0x56E20 > 150` (a
countdown set to 180 at a knock-out and by a character event with a camera move, so 30 frames for both
teams); while the rules' flag `om + 0x56D90 & 0x10000` is set (a whole-screen event, `0x001C7930`); and while
the requesting team's fighter in play is in a refusing state (`char + 0x1E0` bits 2, 4, `0x100` unless
`char + 0x1E8 & 0x200`; `char + 0x1DC & 0x800`; `char + 0x19C4 & 0x100`; `char + 0x15C != 0`; some bits of
`char + 0xF4`; `0x002E6D80(char) != 0`). Nothing tests the other team's switch as such; a switch refused 37
frames after the other side's is one of these (which one: R).

## Not done

- Closing the pause menu: **Start closes it, B does not** (run of 2026-12-03, `SCREEN.md` section 1). The
  code of it was not read.

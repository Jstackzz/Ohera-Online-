# The character select on one screen: three proposals

For decisions 30 and 35 (the bottom screen is gone; keep the three slots as the main thing; the list, its tabs,
Info, Crew and Back on the main picture in the game's own style). Nothing is built yet.

**Pictures** (not in git, made from real frames of driver runs on the all-unlocked save of `tools\save\mksave.py`):
`work\opfg-formats-text\select-proposals\` holds the following, each at 1280 × 720 (a 16:9 window):

- `a-column-*.png`, `b-band-*.png` and `c-wide-*.png`, each for two moments: `fighter` (picking the first
  fighter) and `assist` (Luffy picked, two assists picked, Assist tab open).
- `overview.png`: the three proposals at the assist moment.
- `raw-*.png`: the two source frames (top over bottom) the proposals are made from.

The pictures are cut and pasted, so a scaled part looks soft in them. In the game, a scaled pane is drawn by the
GPU at the internal resolution. At 400 × 240 a list at 0.5 loses detail; drawn at a higher resolution
(decision 36) it stays sharp.

Facts used (`engine\MENUS.md` section 3): the top layout `battle_charselect_top` is 400 × 240, and its slots
(`charplate`) are 320 × 192. The bottom layout `battle_charselect_under` is 320 × 240. In it:

| Pane | Size | At | What |
|---|---|---|---|
| `list_bg` | 240 × 218 | 38, −6 | the paper behind the list |
| `character_list` | 230 × 170 | | the list |
| `tab_icons` | | | the two tabs |
| `tab_gp` | | | the GP filter row |
| `icon_underinfo` | | | Info |
| `pirates` | | | Crew |
| `icon_back` | | | Back |

Positions are in layout units, with the origin in the middle and y up. Setting the bottom layout object's
field `+0x8C` to 0 makes the game draw that layout on the top screen (run `em-d2`).

## (a) The list as a column beside narrower slots

**What the player sees:**
- The slots are scaled to 0.58 and placed on the left.
- The list (paper, tabs, GP filter row) is scaled to 0.8 on the right.
- Info, Crew and Back sit in one row under the slots, with the button-hint line under them.
- The title line and the GRAND POWER bar stay where they are.
- It is one 400 × 240 picture, shown at 3× in a 16:9 window with 40-pixel bands at the sides.

**Layout files and game (our tools: `bflyt.py` writes pane translate/scale):**
- Bottom layout `+0x8C = 0`: one write in the scene's setup, by an override.
- `battle_charselect_top`: `charplate` gets scale 0.58 at (−101, 31).
- `battle_charselect_under`:
  - The list group (`list_bg`, `character_list`, `tab_icons`, `tab_gp`): scale × 0.8, each position
    becomes (p − (38, −6)) × 0.8 + (100, 1).
  - `icon_underinfo` (−162, −52), `pirates` (−93, −52), `icon_back` (−26, −52), all at scale 0.9.
  - The hint line at 0.6 under them.
  - The bottom layout's own full-screen background pane hidden, so it does not cover the top.
- Any `.bflan` animation that moves these panes (slide-ins, the cursor) must get the same offsets. Otherwise an
  override writes the positions every frame after the animations. Checking the animations is the first step.

**The host draws:** the top screen only, as for every one-screen scene (decision 38). Nothing special.

**For and against:** one picture in the game's own drawing. The list stays readable (0.8). The slots lose about
40 % of their size, which is the main cost against "keep the slots the main thing".

## (b) The list as a band under smaller slots

**What the player sees:**
- The slots are scaled to 0.45 and centred at the top.
- The list is scaled to 0.48, centred under them.
- Info and Crew are on the left, Back on the right.
- The GRAND POWER bar is scaled to 0.6 at the bottom.

**Layout files and game:**
- The same mechanism as (a), with other numbers.
- `charplate` gets scale 0.45 at (0, 63).
- The list group gets scale 0.48 around (2, −41).
- `grandpower` gets scale 0.6 at (0, −110).
- Info, Crew and Back are moved to the sides.

**The host draws:** the top screen only.

**For and against:** the list has five rows and is taller than it is wide, so as a band it has to be small. At
0.48 the names are about 1.4 times their 3DS size in a 720p window, and only sharp at a higher internal
resolution. The slots shrink the most of the three proposals. **Not recommended.**

## (c) Top screen and list side by side, a wider picture

**What the player sees:** a 640 × 360 picture (16:9) shown at 2×:
- The whole top screen at full size: title, slots, GRAND POWER bar.
- Next to it, the list part of the bottom screen at full size (240 × 220: paper, tabs, GP filter row).
- Info, Crew and Back in a row under the list.
- The rest filled with the red pattern of the top screen.

**Layout files and game:** none. The game keeps drawing both screens as today.

**The host draws:**
- It composes the window from the two screens: the top screen at (0, 60), and these parts of the bottom
  screen, cut by fixed rectangles:
  - the list, bottom-screen pixels x 78..318, y 15..237, at (400, 64);
  - Info, Crew and Back at (404..560, 285..330);
  - the free area tiled with a background (from the top screen's margin, or our own).
- It does this only while the character select scene is up. Decision 38 already follows the scene.
- The same rule fits every menu that uses the bottom screen: each scene gets its own list of rectangles.

**For and against:**
- No game change, and nothing can break in the menu.
- Slots and list are both at the game's own size and in its own drawing.
- In a 720p window everything is at 2× instead of the 3× of a one-screen picture. The slots are about 2/3 the
  size they have when the top screen fills the window alone.
- The bottom screen's background is cut away, so the list sits on our background, not the game's.

## Recommendation

**(c) to start:**
- no game change;
- full-size slots and list;
- the same tool for every menu.

**(a) if the owner prefers one game picture at 3×.** (a) needs the `.bflan` check and the pane writes; our
tools can already write pane positions and scales into `.bflyt`.

(b) is shown because it was asked for, but its list is too small.

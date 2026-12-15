# The fight rules of the two programs: what differs (round 15)

For Phase 4's "one set of rules". One Piece = `op-jp update`, Dragon Ball = `dbz-jp update` (1.6.0). (C) read
in the code (Ghidra exports, compared side by side), (I) inferred, (R) needs a run. Nothing run. Addresses
One Piece / Dragon Ball. `DBZ.md` section 5 has the counts (80 % of the fight code the same).

> **Corrected in round 17.** Rounds 15 and 16 called the rules of sections 1 and 2 cross-battle rules. They are
> **crew-battle rules**: every one of them hangs on `0x002F1F80` [`setup_is_crew_battle`], true when
> `g_battle_setup + 0x2A10` (the crew battle, VS menu's second entry) is set and `+0x2A0C` (the cross battle) is
> not (`CROSS.md`, "crew battle"; C: `objmgr_update`, `objmgr_switch_request`, `objmgr_assist_request` and
> `0x002C66D8` each call it, none reads `+0x2A0C` for these rules). The rollback session measured it
> (`docs\ROLLBACK.md`, "What a cross battle changes in the fight", run): in our cross battles `+0x2A0C` = 1 and
> `+0x2A10` = 0, the member records are empty (`0xFF`), and none of these rules applies. Poking the word on
> moved one hit by a tick and changed no damage. What the cross flag itself changes is `CROSS.md` section
> "What the cross flag changes" (round 17).
>
> | Words | Flag | Rules |
> |---|---|---|
> | **Crew battle** | `+0x2A10` = 1, `+0x2A0C` = 0 (One Piece's VS menu, crew editor) | sections 1 and 2 below: crew bonuses from the member records, waits scaled and requests refused by the members' crew abilities. One Piece's program only. |
> | **Cross battle** | `+0x2A0C` = 1 (One Piece) / `+0x27FC` (Dragon Ball) | the crew rules are off by definition; the cross flag's own effects are in `CROSS.md`. Our netplay's mixed fights are this. |

## Short answer

- **The controls and the input path are the same code** (`DBZ-SCREEN.md` section 6).
- **One Piece's program has a crew-battle rule set that Dragon Ball's program does not have at all**: in a
  crew battle (`setup_is_crew_battle`) it adds team bonuses every frame and scales the waits after a switch
  or an assist by the crew abilities in the members' records. Dragon Ball's program has no such test in
  these functions (it has no crew battle); its only scaling is for its adventure mode (`0x12`), from save
  flags. **A cross battle applies none of it** (run, rollback).
- The rules' phase machine is the same; the phases 0, 1, 2 (before the fight) are different functions.

## 1. `objmgr_update` (`0x0024294C` / `0x0024537C`, 62 % alike)

One Piece only, **in a crew battle, every frame** (C; earlier written "cross"):

- for every character not in state 8, when `0x002E4504(char) == 0`: `0x002C6878(om, script + 0x78, script
  + 0x84, 1)` (I: puts a crew-battle state on the character's script);
- `0x002C66D8(om, team)` for both teams: sums bytes of **the team's member records in the fight setup**
  (setup team `+0x50 + i*0x1C`: bytes `+0x09`..`+0x0D` of each record, and two bytes per member of the
  upper part) and writes six per-team values at **`om + 0x57EE4 + team * 0x1C`** (`+0x57EE4`..`+0x57EE9`),
  scaled by 15 (I: the crew's bonuses of One Piece's members).

Dragon Ball's program does neither, and its setup has no member records (`DBZ.md` section 3). The rest of
the function is the same but for addresses, and three blocks where One Piece picks the local side by
`net_role` in modes 4 / 5 for a sound or effect after a switch or assist (presentation only, C).

## 2. The waits after a switch and an assist

`objmgr_switch_request` `0x00240AB0` / `0x00243788` and `objmgr_assist_request` `0x00241094` / `0x00243C60`
(62 % and 57 % alike). The refusal tests are the same (`CONTROLS.md`, "When a switch is refused") but for
these lines (C):

| | One Piece's program | Dragon Ball's program |
|---|---|---|
| Switch: refused | also, in a crew battle, on crew abilities `0x1030` and `0x2E` of the member in play (the decompiled condition is garbled: whether it can refuse is R) | – |
| Switch: the wait set on the member leaving (`om + 0x57E18 + …`, `+0x57E2C`) | in a crew battle: × 75 % when the member has crew ability `0x1023` or `0x1025` | in mode `0x12`, local team only: × 75 % with save flag `0x13`, × 50 % with `0x14` |
| Assist: refused | also, in a crew battle, on crew ability `0x1031` | – |
| Assist: the wait | in a crew battle: 100 %, 90 % with flag `0x1024` or `0x1025`, then − 5 % for each of flags 7, `0xC`, `0x4E` (and more lines of the same kind) | in mode `0x12`, local team only: × 75 % with save flag `0x12`, × 50 % with `0x14` |

The "flags" are not the fighters' scripts' (corrected after the rollback session's reading): the test
`0x002E469C` reads the two ability ids of the member's record in the setup (record `+0x18`, `+0x1A`), and
`0x2E` (`0x002E4514`) looks at the record's name bytes. So they are One Piece's crew abilities, and a member
without a record has none.

In a versus fight that is not a crew battle, a cross battle included, both programs apply no scaling: the
rules are the same.

## 3. `rules_update` (`0x001F18D0` / `0x001DB21C`, 64 % alike)

The same phase machine (`rules + 0x24`: 0 .. 8, 3 = fighting, 8 = over; `engine-fight-end.md`). Differences
(C): phases 0, 1 and 2 are other functions (One Piece `0x001F1540`, `0x001F2044`, inline; Dragon Ball
`0x001DAD20`, `0x001DBA5C`, `0x001DAF34`: the intro and READY, not compared); One Piece has a block for
mode 10 and calls `0x002D5690(rules, 9)` / `0x002D5B80(om, 5)` at the end of phase 2 outside modes `0xB` and
10; Dragon Ball has a test of `rules & 0x20` with `0x00178FF0` that ends the fight (phase 8) in a mode of
its own (I).

## 4. What "one set of rules" has to settle (rewritten in round 17)

- **Crew-battle rules** (sections 1 and 2): One Piece's program, crew battle only. A cross battle never meets
  them (C: the test; run: rollback, both rosters). Our sessions also carry empty member records, so even a
  crew battle would find no bonus or ability (run). Nothing to settle for netplay.
- **Cross-battle rules**: what the flag `+0x2A0C` changes, sorted in `CROSS.md` (round 17). That is the
  only set a mixed fight in the One Piece program differs by from a plain One Piece fight.
- In the original game each console ran its own program. Both read their own cross flag; how the original
  link kept the two in step was not read.
- For our netplay both consoles run one program, so the question does not arise inside a session.

## 5. Proposal: one set of rules when both rosters fight in the One Piece program (round 16, corrected in 17)

| Difference a player would feel | Mixed fight in the One Piece program today | Dragon Ball's own program | Proposal |
|---|---|---|---|
| **Crew bonuses and crew abilities** (sections 1, 2) | off: not a crew battle, and the records are empty (run) | none | nothing to do. Round 16 proposed clearing the records; they are already empty |
| **Cross-flag effects** | on (`+0x2A0C` = 1) | its own cross flag `+0x27FC` | see `CROSS.md`, round 17: the presentation ones are harmless; the few that touch the fight are listed there |
| **Team building**: Grand Power | in a cross session every fighter costs 99 in the list (C), so the GP sum of a mixed team is not One Piece's usual one | Dragon Ball's shapes (up to 3 fighters, `(3 − fighters) * 2` assists) | one rule for both rosters: Dragon Ball's shapes, which our team rule (`opfg_ids`) already checks |
| **Before the fight** (phases 0..2) | One Piece's | Dragon Ball's own | nothing: presentation |
| **Life, damage, guard, gauges** | One Piece's version of the changed big functions (`DBZ.md` section 5) | Dragon Ball's version | accept One Piece's. Run: the EX form of a Dragon Ball fighter changed no hit, life, gauge or wait in a 1,693-tick fight (rollback) |
| Adventure-mode wait scaling (Dragon Ball, mode `0x12`) | not in the One Piece program | adventure only | nothing: not a versus rule |

**In one line**: a mixed fight in the One Piece program is a plain versus fight plus the cross flag's own
effects (`CROSS.md`); no crew rule is involved.

/* One Piece: Great Pirate Colosseum 1.1.0 (op-jp): the main menu's entries as one list (STATUS.md decision
   35). The facts are docs\engine\MENUS.md section 2; this file is the runtime session's.

   The game's main menu is laid out for the touch screen: two rows of mode buttons and a row of small ones,
   and each direction of the pad goes where a `switch` in main_menu_move says. Our player sees the top screen
   alone there, which shows the entry under the cursor (its art, its name, the INFO line) and not the buttons,
   so the entries are walked as a list instead: Down is the next of 1 to 8, Up the one before, Left and Right
   do nothing. Entry 2 (Grand Online) is left out while the game has it locked, as the game's own moves leave
   it out. Entry 9 (Back) was never reached with a direction and is not here either: B goes back.

   Like every override of this library it is a leaf or ends in the game's own code (opfg_net.c says why). The
   move itself (the entry before into the menu object, the cursor byte, the sound) stays the game's: this
   function does what main_menu_move's first instructions do and goes on in it at the place where it makes
   a move, with the entry we chose. */
#include "overrides.h"

#define MENU_CURSOR 0x00526A00u /* g_main_menu_cursor: one byte, 1 to 9 */
#define MENU_LOCKED 0x261u      /* in the menu object: entry 2 is locked */
#define MOVE_MAKE   0x002F2B70u /* in main_menu_move: r0 the entry before, r1 the new one, r2 the cursor's
                                   address, r4 the menu, r5 0, the frame made; it stores them, plays sys_001
                                   and returns */
#define KEY_UP      7u
#define KEY_DOWN    8u
#define ENTRIES     8u

RECOMP_OVERRIDE(0x002F2B08) {
    uint32_t menu = ctx->r[0], key = ctx->r[1];
    uint32_t at = mem_read8(ctx, MENU_CURSOR), to = at;
    int locked = mem_read8(ctx, menu + MENU_LOCKED) != 0;

    if (at >= 1 && at <= ENTRIES) {
        if (key == KEY_DOWN) {
            to = at + 1;
            if (to == 2 && locked)
                to = 3;
        } else if (key == KEY_UP) {
            to = at - 1;
            if (to == 2 && locked)
                to = 1;
        }
    }
    if (to == at || to < 1 || to > ENTRIES)
        RETURN_TO(ctx->r[14]); /* no move: the original returns without a write or a sound, too */

    /* push {r4, r5, lr}; sub sp, sp, #0x5C: the frame the original's own return takes down again */
    uint32_t sp = ctx->r[13] - 12;
    mem_write32(ctx, sp, ctx->r[4]);
    mem_write32(ctx, sp + 4, ctx->r[5]);
    mem_write32(ctx, sp + 8, ctx->r[14]);
    ctx->r[13] = sp - 0x5C;
    ctx->r[0] = at;
    ctx->r[1] = to;
    ctx->r[2] = MENU_CURSOR;
    ctx->r[4] = menu;
    ctx->r[5] = 0;
    /* the generated function starts at whatever address of its own r15 names */
    ctx->r[15] = MOVE_MAKE;
    ctx->thumb = 0;
    TAIL_CALL(f_002F2B08);
}

/* A cross session's character select (rounds 21 and 22; docs\engine\TEAMS.md section 7): the app lists Dragon
   Ball's 25 fighters after One Piece's own, as 200 and their id (the id of their EX form, which a session carries;
   the select's plates take 0 for an empty one, so Goku's own id could never be picked), and writes 1 into
   CROSS_SELECT while that select and its stage select are up (the switch OPFG_CROSS; the byte lies in the unused
   end of the page the program's BSS ends in, and is 0 in every other screen and in a fight). charsel_cost(table,
   id) gives 0 for every id below 500, so a Dragon Ball fighter would add nothing to the fighters' Grand Power and
   no assist could be picked beside it. The game prices every fighter of its own cross battles at 99, but only in
   its network modes, and our select runs in the versus mode: so here every fighter of both games costs 99 while
   the byte is 1. A leaf, like the game's own function. */
#define CROSS_SELECT 0x0070AFF0u
#define CROSS_COSTS 0x0070AF60u

RECOMP_OVERRIDE(0x00302A64) {
    uint32_t id = ctx->r[1];
    if (mem_read8(ctx, CROSS_SELECT) == 1 && ((id >= 200 && id < 225) || (id >= 500 && id < 523))) {
        ctx->r[0] = 99;
        RETURN_TO(ctx->r[14]);
    }
    /* a Dragon Ball assist as that select lists it, 1000 and its id: the game would read past its own table.
       Its cost is Dragon Ball's own, which the app laid at CROSS_COSTS (0xFF: no such assist) */
    if (mem_read8(ctx, CROSS_SELECT) == 1 && id >= 1025 && id < 1155) {
        uint32_t cost = mem_read8(ctx, CROSS_COSTS + id - 1025);
        ctx->r[0] = cost == 0xFF ? 0 : cost;
        RETURN_TO(ctx->r[14]);
    }
    TAIL_CALL(RECOMP_ORIGINAL(0x00302A64));
}

/* roster_list(data, out, filter, kind) writes the select's list, rows of {u8 cost, u8 0, s16 id}, and gives their
   count: kind 1 the fighters, 0x10 the assists, of which it keeps those whose cost is the filter (0: all). The
   select of a cross session has four tabs, and while the app's byte after CROSS_SELECT is 1 the rows are Dragon
   Ball's: its 25 fighters as 200 and their id at 99, or its assists 25 to 154 as 1000 and their id at their own
   cost. A leaf, as the game's function (docs\engine\TEAMS.md section 7, round 21). */
RECOMP_OVERRIDE(0x003013E8) {
    uint32_t out = ctx->r[1], filter = ctx->r[2], kind = ctx->r[3], rows = 0;
    if (mem_read8(ctx, CROSS_SELECT) == 1 && mem_read8(ctx, CROSS_SELECT + 1) == 1 && (kind == 1 || kind == 0x10)) {
        if (kind == 1) {
            for (uint32_t id = 0; id < 25; id++, rows++) {
                mem_write16(ctx, out + 4 * rows, 99);
                mem_write16(ctx, out + 4 * rows + 2, (uint16_t)(200 + id));
            }
        } else {
            for (uint32_t id = 25; id < 155; id++) {
                uint32_t cost = mem_read8(ctx, CROSS_COSTS + id - 25);
                if (cost == 0xFF || (filter != 0 && cost != filter))
                    continue;
                mem_write16(ctx, out + 4 * rows, (uint16_t)cost);
                mem_write16(ctx, out + 4 * rows + 2, (uint16_t)(1000 + id));
                rows++;
            }
        }
        ctx->r[0] = rows;
        RETURN_TO(ctx->r[14]);
    }
    TAIL_CALL(RECOMP_ORIGINAL(0x003013E8));
}

/* A picked plate shows its member's Grand Power unless the member is a fighter and the session is a cross battle
   (0x00301E78; the plate prints cost % 10, and a cross battle's fighter costs 99). The game asks the session
   only in its network modes 4 and 5; our select runs in mode 3. The next test of that code hides the same pane
   for a crew battle (0x002F1F80, asked at 0x00301FD8 for fighters only): there the answer is ours. */
RECOMP_OVERRIDE(0x002F1F80) {
    if (ctx->r[14] == 0x00301FDCu && mem_read8(ctx, CROSS_SELECT) == 1) {
        ctx->r[0] = 1;
        RETURN_TO(ctx->r[14]);
    }
    TAIL_CALL(RECOMP_ORIGINAL(0x002F1F80));
}

/* The stage select of that session: its object has a cross mode, the byte +0x263, which its maker sets only in a
   network mode (docs\engine\MENUS.md section 4): six stages, three of them Dragon Ball's, with pictures of their
   own from a third layout that the load's step 2 brings. This is the object's load function, run every frame
   with its step at +0x23C; the byte is set before step 2 reads it. */
RECOMP_OVERRIDE(0x001E8608) {
    uint32_t stage = ctx->r[0];
    if (mem_read8(ctx, CROSS_SELECT) == 1 && (int8_t)mem_read8(ctx, stage + 0x23C) <= 2)
        mem_write8(ctx, stage + 0x263, 1);
    TAIL_CALL(RECOMP_ORIGINAL(0x001E8608));
}

/* The select's cursor on a Dragon Ball row: 0x0018A20C(a, maker, what, d) makes something through its second
   argument's sixth virtual function and gives 0 when that comes back empty. For an id below 500 the game hands
   it a maker that is not there (the address 8: a null record and its offset; seen in a run, round 21), and the
   call through it ends the game. Such a maker gives the function's own answer for nothing made. */
RECOMP_OVERRIDE(0x0018A20C) {
    if (ctx->r[1] < 0x1000) {
        ctx->r[0] = 0;
        RETURN_TO(ctx->r[14]);
    }
    TAIL_CALL(RECOMP_ORIGINAL(0x0018A20C));
}

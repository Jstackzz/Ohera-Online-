/* Dragon Ball Z: Extreme Butoden 1.6.0 (dbz-jp): the main menu's sixth row (entry 5, the game's own network
   row, VS Battle over local wireless) given to us, as overrides\op-jp\opfg_online.c gives us One Piece's Grand
   Online. The facts are engine-map's docs\engine\DBZ-NET.md section 8; what was found by running it is in
   docs\RUNTIME.md, round 20. This file is the runtime session's.

   What the player gets: choosing the row starts neither the warning about local wireless nor the game's
   network pages: the main menu comes back with its cursor on the same row and a counter in memory goes up by
   one, which is what the app looks at to put its own online screen over the top screen. The row is never
   locked, so nothing of the save is asked or changed.

   Like every override of this library each one is a leaf or ends in the game's own code (opfg_net.c says why). */
#include "overrides.h"

#define MENU            0x0051912Cu /* pointer to the main menu's object */
#define MENU_CHOSEN     0x23Eu      /* in it: the entry chosen, 0 to 7, 8 = back to the title */
#define ONLINE_ASKED    0x0051912Au /* ours: how often the row was chosen. Two bytes lie unused between two bytes
                                       of the program's (0x00519128, 0x00519129) and the pointer above */
#define ONLINE_PENDING  0x0051912Bu /* ours: 1 from that choice until the scene after the menu is made */
#define ENTRY_ONLINE    5u
#define MAIN_MENU_MAKE  0x0025AF5Cu /* the main menu's factory (its descriptor is 0x004F6F0C) */

/* The main menu's exit: the choice of entry 5 is counted and marked, and the game's own case 5 runs as it is
   (the clean-up, setup mode 5, the warning scene's descriptor). */
RECOMP_OVERRIDE(0x00227F08) {
    uint32_t menu = mem_read32(ctx, MENU);
    if (menu && mem_read8(ctx, menu + MENU_CHOSEN) == ENTRY_ONLINE) {
        mem_write8(ctx, ONLINE_ASKED, (uint8_t)(mem_read8(ctx, ONLINE_ASKED) + 1));
        mem_write8(ctx, ONLINE_PENDING, 1);
    }
    TAIL_CALL(RECOMP_ORIGINAL(0x00227F08));
}

/* The warning scene's factory: for that choice it makes the main menu instead (the same 0x44 bytes, and the
   factories take no argument). Built with setup mode 5 the menu puts its cursor back on entry 5. */
RECOMP_OVERRIDE(0x0025D024) {
    if (mem_read8(ctx, ONLINE_PENDING)) {
        mem_write8(ctx, ONLINE_PENDING, 0);
        ctx->r[15] = MAIN_MENU_MAKE;
        ctx->thumb = 0;
        TAIL_CALL(f_0025AF5C);
    }
    TAIL_CALL(RECOMP_ORIGINAL(0x0025D024));
}

/* One Piece: Great Pirate Colosseum 1.1.0 (op-jp): the main menu's Grand Online, opened and given to us
   (STATUS.md decision 23, docs\ONLINE-IN-GAME.md step 3). The facts are docs\engine\MENUS.md section 2 and
   docs\engine\ONLINE.md; what was found by running it is in docs\RUNTIME.md, round 13. This file is the runtime
   session's.

   What the player gets: the entry shows without its lock, the cursor walks onto it (opfg_menu.c leaves it out
   only while the menu has it locked), and choosing it starts neither the terms of the old service nor the
   game's network task: the main menu comes back and a counter in memory goes up by one, which is what the app
   looks at to put its own online screen over the top screen. The save is not touched: its "online is open" bit
   stays as it is, and so does its "terms agreed" byte.

   Like every override of this library each one is a leaf or ends in the game's own code (opfg_net.c says why). */
#include "overrides.h"

#define MENU            0x00526A04u /* pointer to the main menu's object */
#define MENU_CHOSEN     0x242u      /* in it: the entry A was pressed on, 1 to 9 */
#define ONLINE_ASKED    0x00526A01u /* ours: how often Grand Online was chosen. Three bytes lie unused between the
                                       menu's cursor (one byte at 0x00526A00) and the pointer above */
#define ONLINE_PENDING  0x00526A02u /* ours: 1 from that choice until the scene after the menu is made */
#define SOUND_ASKED     0x00526A03u /* ours, the third of those bytes: the app writes 1 to 4 here for one of the
                                       game's own menu sounds (below) */
#define LOCK_ASKED_FROM 0x0018D8A0u /* where main_menu_update's save_flag_test(save, 0x10) returns to */
#define ENTRY_ONLINE    2u
#define ENTRY_SHOP      6u
#define MAIN_MENU       0x00503EACu /* the main menu scene's factory; its first word is the function below */
#define MAIN_MENU_MAKE  0x00250E5Cu

/* save_flag_test(save, flag). The main menu asks for flag 0x10, "Grand Online is open" (set by the game after
   enough fights), and locks entry 2 when the answer is no. To that one question the answer is yes; every other
   caller, and the save itself, get what the save says. */
RECOMP_OVERRIDE(0x002F33E8) {
    if (ctx->r[14] == LOCK_ASKED_FROM && ctx->r[1] == 0x10) {
        ctx->r[0] = 1;
        RETURN_TO(ctx->r[14]);
    }
    TAIL_CALL(RECOMP_ORIGINAL(0x002F33E8));
}

/* main_menu_start_mode: the main menu is over and the entry chosen starts its scene. Grand Online would set
   mode 4, change two words of the network setup and start the terms or the network task. Instead it goes the
   way of the Item Shop, whose case changes nothing and only adds one scene, and that scene is turned into the
   main menu below. */
RECOMP_OVERRIDE(0x00224D6C) {
    uint32_t menu = mem_read32(ctx, MENU);
    if (menu && mem_read8(ctx, menu + MENU_CHOSEN) == ENTRY_ONLINE) {
        mem_write8(ctx, menu + MENU_CHOSEN, ENTRY_SHOP);
        mem_write8(ctx, ONLINE_ASKED, (uint8_t)(mem_read8(ctx, ONLINE_ASKED) + 1));
        mem_write8(ctx, ONLINE_PENDING, 1);
    }
    TAIL_CALL(RECOMP_ORIGINAL(0x00224D6C));
}

/* The Item Shop's factory makes its scene: r0 points at the word that holds the factory. For the start above
   the factory becomes the main menu's and its own function makes the scene. */
RECOMP_OVERRIDE(0x00250E3C) {
    if (mem_read8(ctx, ONLINE_PENDING)) {
        mem_write8(ctx, ONLINE_PENDING, 0);
        mem_write32(ctx, ctx->r[0], MAIN_MENU);
        ctx->r[15] = MAIN_MENU_MAKE;
        ctx->thumb = 0;
        TAIL_CALL(f_00250E5C);
    }
    TAIL_CALL(RECOMP_ORIGINAL(0x00250E3C));
}

/* The game's menu sounds for our screens (the online menu, the box of a match found, the after-match menu):
   docs\engine notes of 2026-12-04 (the shared note engine-menu-sounds.md). The game has no word it polls for a
   sound: every menu calls the play function. So the app writes a number into SOUND_ASKED, and the main loop's
   leaf 0x001F70C8 (called once a pass from 0x00225940, every frame in every scene; all it does is count 15
   words of the object in r0 down to 0) takes it: it does the leaf's work itself and ends in the game's own
   "play this name" function 0x00302B5C(r1 = the name, r2 = 0), which returns to the main loop. The names are
   the program's own strings: 1 cursor (sys_001), 2 choose (sys_002), 3 back (sys_003), 4 refused (sys_004).
   The byte is cleared when taken: one sound a frame, and none in a frame the rollback plays again. With the
   byte 0, which it is in every state a match starts from and all through a session, this is the game's leaf. */
RECOMP_OVERRIDE(0x001F70C8) {
    static const uint32_t name[5] = {0, 0x00188950u, 0x00172098u, 0x00172090u, 0x001720A0u};
    uint8_t asked = mem_read8(ctx, SOUND_ASKED);
    if (asked) {
        mem_write8(ctx, SOUND_ASKED, 0);
    }
    if (asked >= 1 && asked <= 4) {
        for (uint32_t i = 0; i < 15; i++) {
            int32_t left = (int32_t)mem_read32(ctx, ctx->r[0] + i * 4);
            mem_write32(ctx, ctx->r[0] + i * 4, left > 0 ? (uint32_t)(left - 1) : 0);
        }
        ctx->r[1] = name[asked];
        ctx->r[2] = 0;
        ctx->r[15] = 0x00302B5C;
        ctx->thumb = 0;
        TAIL_CALL(f_00302B5C);
    }
    TAIL_CALL(RECOMP_ORIGINAL(0x001F70C8));
}

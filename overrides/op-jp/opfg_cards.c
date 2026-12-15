/* The VERSUS screen's bottom-screen cards of a Dragon Ball fighter on the local team (round 11).

   bottom_cards_load (0x0024B818, the VERSUS screen's step 5) preloads a card for each fighter and assist of
   the local team. For an id below 500 (a Dragon Ball fighter or assist) it asks for a file under
   rom:/data_n3ds/Bottom/char/, which the One Piece program does not have, and its size query waits on the
   main thread for ever. The fight's own load already builds no card name for those ids (docs\engine\CROSS.md,
   "the cards"). Here step 2 steps over such entries, so their slots stay empty, as the fight's init takes them.
   Nothing of it is in the state hash: the loader and its slots belong to the VERSUS screen and the resource
   manager, and the fight does not exist yet. A fight of One Piece fighters only never meets it. */
#include "overrides.h"

#define SETUP_TEAM_IDS     0x006825F4u /* g_battle_setup + 0x22C + 0x10: the fighters' ids, a word each */
#define SETUP_TEAM_ASSISTS 0x0068260Cu /* + 0x28: the assists' ids */
#define SETUP_TEAM_SIZE    0x174u

RECOMP_OVERRIDE(0x0024B818) { /* bottom_cards_load(loader) */
    uint32_t loader = ctx->r[0];
    if (mem_read32(ctx, loader + 4) == 2) { /* step 2: build entry +0x14's name, ask its size, request it */
        uint32_t i = mem_read32(ctx, loader + 0x14), n = mem_read32(ctx, loader + 8);
        uint32_t fighters = mem_read32(ctx, loader + 0xC), team = mem_read32(ctx, loader + 0x18) * SETUP_TEAM_SIZE;
        while (i < n) {
            uint32_t id = i < fighters ? mem_read32(ctx, SETUP_TEAM_IDS + team + i * 4)
                                       : mem_read32(ctx, SETUP_TEAM_ASSISTS + team + (i - fighters) * 4);
            if (id >= 500) /* a card of this program's own */
                break;
            i++;
        }
        mem_write32(ctx, loader + 0x14, i);
        if (i >= n) { /* every entry done: what step 3 returns at the end */
            ctx->r[0] = 1;
            RETURN_TO(ctx->r[14]);
        }
    }
    TAIL_CALL(RECOMP_ORIGINAL(0x0024B818));
}

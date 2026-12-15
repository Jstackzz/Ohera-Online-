/* The VERSUS screen's bottom-screen cards of a One Piece fighter or assist on the local team (round 12): the
   mirror of overrides\op-jp\opfg_cards.c in the Dragon Ball program.

   bottom_cards_load (0x00252588, One Piece's 0x0024B818; docs\engine\DBZ.md) preloads a card for each fighter
   and assist of the local team. For an id from 500 up (One Piece's) it asks for Bottom/op_char/char_B_ or
   char_A_<name>.hip, which the Dragon Ball program does not have, and its size query (0x00255EE0) waits on the
   main thread for ever. The fight's own load builds no card name for those ids (the read-only byte
   0x004AFAE4, "this program is One Piece", is 0 here). Here step 2 steps over such entries, so their slots stay
   empty. The loader's layout is One Piece's: +4 step, +8 entries, +0xC fighters, +0x14 the entry, +0x18 the
   team. A fight of Dragon Ball's own only never meets it. */
#include "overrides.h"

#define SETUP_TEAM_IDS     0x0067035Cu /* SETUP_TEAM + 0x10: the fighters' ids, a word each */
#define SETUP_TEAM_ASSISTS 0x00670378u /* SETUP_TEAM + 0x2C: the assists' ids */
#define SETUP_TEAM_SIZE    0x68u

RECOMP_OVERRIDE(0x00252588) { /* bottom_cards_load(loader) */
    uint32_t loader = ctx->r[0];
    if (mem_read32(ctx, loader + 4) == 2) { /* step 2: build entry +0x14's name, ask its size, request it */
        uint32_t i = mem_read32(ctx, loader + 0x14), n = mem_read32(ctx, loader + 8);
        uint32_t fighters = mem_read32(ctx, loader + 0xC), team = mem_read32(ctx, loader + 0x18) * SETUP_TEAM_SIZE;
        while (i < n) {
            uint32_t id = i < fighters ? mem_read32(ctx, SETUP_TEAM_IDS + team + i * 4)
                                       : mem_read32(ctx, SETUP_TEAM_ASSISTS + team + (i - fighters) * 4);
            if (id < 500) /* a card of this program's own */
                break;
            i++;
        }
        mem_write32(ctx, loader + 0x14, i);
        if (i >= n) { /* every entry done: what step 3 returns at the end */
            ctx->r[0] = 1;
            RETURN_TO(ctx->r[14]);
        }
    }
    TAIL_CALL(RECOMP_ORIGINAL(0x00252588));
}

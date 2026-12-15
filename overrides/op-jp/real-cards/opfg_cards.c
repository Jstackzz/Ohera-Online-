/* The real cards of a Dragon Ball fighter on the local team (after round 11): the variant of ..\opfg_cards.c
   for players who all have the cards as a mods folder (formats-text's tools\formats\cross_cards.py lays the
   50 files under rom:/data_n3ds/Bottom/char/). Not built by default: build.py compiles the .c files of
   overrides\op-jp only, not of this folder. To build it, put this file in place of ..\opfg_cards.c in a copy
   of the folder and give that copy to --overrides. Without the mods folder this library hangs where round 10's
   did: the files are asked for.

   The VERSUS screen (bottom_cards_load, 0x0024B818) is left as the game has it: it asks for
   Bottom/char/ch_P_<code>[_EX].hip and finds it in the mods layer.

   The fight's own load (0x001FB960, the one the bottom screen's card slots 0x11A + i come from) has the Dragon
   Ball cards' names built in, behind the read-only byte 0x004C0974 "this program is One Piece" (1 here, 0 in
   the Dragon Ball program; docs\engine\CROSS.md, "the cards"): with it at 1 an id below 500 gets no card,
   with it at 0 an id from 500 up gets none. The byte is read in that function's card part only (two `ldrb` at
   0x001FC2E0 and 0x001FC334, nothing else of the function reads it). So when a team holds an id below 500 the
   function runs twice: first with the byte at 0 (the Dragon Ball cards' slots), then with it at 1 (the One
   Piece cards' slots and everything else again, the same paths into the same slots). The first run returns
   into this override (its lr is the function's own address), which a mark on the stack tells from a call;
   the byte is 1 again before the second run. The function returns 0x26 either way and keeps no count. */
#include "overrides.h"

#define FIGHT_LOAD         0x001FB960u
#define IS_ONE_PIECE       0x004C0974u /* read-only, 1 in this program */
#define SETUP_COUNTS       0x0068262Cu /* g_battle_setup + 0x274: fighters (u16), + 0x276: assists (u16) */
#define SETUP_TEAM_IDS     0x006825F4u /* + 0x23C: the fighters' ids, a word each */
#define SETUP_TEAM_ASSISTS 0x0068260Cu /* + 0x254: the assists' ids */
#define SETUP_TEAM_SIZE    0x174u
#define MARK               0x4F504352u /* "OPCR" */

static int other_game_in_teams(Context *ctx) {
    for (uint32_t team = 0; team < 2; team++) {
        uint32_t base = team * SETUP_TEAM_SIZE;
        uint32_t fighters = mem_read16(ctx, SETUP_COUNTS + base), assists = mem_read16(ctx, SETUP_COUNTS + 2 + base);
        for (uint32_t i = 0; i < fighters && i < 3; i++)
            if (mem_read32(ctx, SETUP_TEAM_IDS + base + i * 4) < 500)
                return 1;
        for (uint32_t i = 0; i < assists && i < 4; i++)
            if (mem_read32(ctx, SETUP_TEAM_ASSISTS + base + i * 4) < 500)
                return 1;
    }
    return 0;
}

RECOMP_OVERRIDE(0x001FB960) { /* the fight's file list (loader) */
    uint8_t *flag = (uint8_t *)mem_read_span(ctx, IS_ONE_PIECE, 1);
    uint32_t sp = ctx->r[13];
    if (mem_read32(ctx, sp + 8) == MARK && mem_read32(ctx, sp + 12) == (sp ^ MARK)) {
        /* the run with the byte at 0 came back: the run with it at 1, returning to the real caller */
        if (flag)
            *flag = 1;
        ctx->r[0] = mem_read32(ctx, sp);
        ctx->r[14] = mem_read32(ctx, sp + 4);
        mem_write32(ctx, sp + 8, 0);
        mem_write32(ctx, sp + 12, 0);
        ctx->r[13] = sp + 16;
        TAIL_CALL(RECOMP_ORIGINAL(0x001FB960));
    }
    if (!flag || *flag != 1 || !other_game_in_teams(ctx))
        TAIL_CALL(RECOMP_ORIGINAL(0x001FB960));
    sp -= 16;
    mem_write32(ctx, sp, ctx->r[0]);
    mem_write32(ctx, sp + 4, ctx->r[14]);
    mem_write32(ctx, sp + 8, MARK);
    mem_write32(ctx, sp + 12, sp ^ MARK);
    ctx->r[13] = sp;
    ctx->r[14] = FIGHT_LOAD;
    *flag = 0;
    TAIL_CALL(RECOMP_ORIGINAL(0x001FB960));
}

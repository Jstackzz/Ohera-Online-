/* One Piece: Great Pirate Colosseum 1.1.0 (op-jp): a cross battle on any stage of the two games (round 30).
   opfg_stages.h says how; the facts are docs\engine\CROSS.md. As every override here, each ends in the game's
   own function. */
#include "overrides.h"
#include "opfg_stages.h"

#define CROSS_FLAG  0x00684DC4u /* g_battle_setup + 0x2A0C: the fight is a cross battle */
#define OP_STAGES   0x00522B7Cu /* the program's table of its own stages' files: 18 pointers */
#define NAME_ROOM   0x0070AF20u /* 32 bytes of ours for a file's name, below CROSS_COSTS (opfg_menu.c) */
#define STAGE_SLOT  0u          /* the loader's slot of the stage, and its memory tag */
#define STAGE_TAG   0x116u
#define VERSUS_CROSS 0x272u     /* in the VERSUS screen's object: a cross battle's (its maker sets it) */

/* Dragon Ball's others: the files' names in that game's BG folder, in the order of its own table of stages
   (0x00514BEC in its program 1.6.0, without the three the six have) */
static const char *const opfg_db_stage[CROSS_DB] = {
    "iwaba.bch", "kotou.bch", "shigaichi.bch", "tenkaich05.bch", "shinden.bch", "seishintoki.bch", "nameck2.bch",
    "nameckend.bch", "kaiousei.bch", "kaioushinkai.bch", "hebi.bch", "babidySpaceShip.bch", "ucyuichi.bch",
};

/* our number of a cross battle's stage when it is not one of the game's six, else 0 */
static uint32_t far_stage(Context *ctx) {
    uint32_t said = mem_read8(ctx, CROSS_STAGE);
    return said > CROSS_OWN && said <= CROSS_OWN + CROSS_OP + CROSS_DB ? said - 1 : 0;
}

/* loader_set_path(loader, slot, memory tag, folder, name, is_content, content_arg, is_update): one file of a
   load. battle_load_fighter_files asks for the stage by the game's number; for a stage of ours the name is the
   chosen one's, from the game's own files (the mods folder lies over them) */
RECOMP_OVERRIDE(0x002D2C74) {
    uint32_t stage;
    if (ctx->r[1] == STAGE_SLOT && ctx->r[2] == STAGE_TAG && mem_read32(ctx, CROSS_FLAG) && (stage = far_stage(ctx)) != 0) {
        uint32_t sp = ctx->r[13];
        if (stage < CROSS_OWN + CROSS_OP) {
            mem_write32(ctx, sp, mem_read32(ctx, OP_STAGES + 4 * opfg_op_stage[stage - CROSS_OWN]));
        } else {
            const char *name = opfg_db_stage[stage - CROSS_OWN - CROSS_OP];
            uint32_t i = 0;
            do
                mem_write8(ctx, NAME_ROOM + i, (uint8_t)name[i]);
            while (name[i++]);
            mem_write32(ctx, sp, NAME_ROOM);
        }
        mem_write32(ctx, sp + 12, 0);
    }
    TAIL_CALL(RECOMP_ORIGINAL(0x002D2C74));
}

/* The VERSUS screen's two pictures of the stage, (screen, the game's number). For a cross battle it has six
   names on its stack and reads past them for a higher number; the game's number never is one. One of One
   Piece's others is shown as the game shows it outside a cross battle: by its place in the game's own list,
   from the same archive as the three of the six. The object's byte is read by this function alone. One of
   Dragon Ball's others has no picture in One Piece's files: the stand-in's is shown */
RECOMP_OVERRIDE(0x00435268) {
    uint32_t stage = far_stage(ctx);
    if (stage && stage < CROSS_OWN + CROSS_OP && mem_read8(ctx, ctx->r[0] + VERSUS_CROSS)) {
        mem_write8(ctx, ctx->r[0] + VERSUS_CROSS, 0);
        ctx->r[1] = opfg_op_stage[stage - CROSS_OWN];
    }
    TAIL_CALL(RECOMP_ORIGINAL(0x00435268));
}

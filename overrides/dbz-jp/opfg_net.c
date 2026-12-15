/* Dragon Ball Z: Extreme Butoden 1.6.0 (dbz-jp): the game's network-versus path with its transport cut out,
   as overrides\op-jp\opfg_net.c does for One Piece. The two programs are one source built twice
   (docs\engine\DBZ.md); every address here is from docs\engine\DBZ-NET.md (engine-map), what was found by
   running it is in docs\ROLLBACK.md ("Dragon Ball's own netplay").

   The same rules as One Piece's file: an override is a leaf or ends in TAIL_CALL of the original.

   The battle points the result scene adds inline (0x0024E570) are kept and written back at the next step
   (round 13). The stage the player chose is read since round 12 (+0x245 of the stage select); the host's
   stage wins. */
#include "overrides.h"
#include "opfg_link.h"

RECOMP_EXPORT struct opfg_link opfg_link = { .version = OPFG_LINK_VERSION };

/* What two consoles compare: One Piece's list at Dragon Ball's addresses (engine-dbz-first.md section 6; the
   rules, camera and misc lengths measured in round 11). */
RECOMP_EXPORT const char opfg_sim[] =
    "objmgr=0x51670C>0x6000:0x50DF8;rules=0x51670C>0x56DFC:0x1388;chars=0x51670C>0x56D8C>0:0x986D0;"
    "objs=0x51670C>0x56D88>0:0x66C10;rng=0x512CE0>0:0x1398;camera=0x684F84:0xA40;misc=0x684F60:0x24";

/* The ids of the team rule: Dragon Ball's 25 fighters and its assists (0x19..0x9A, docs\engine\CROSS.md)
   without the 8 empty places of the assist code table 0x00515B2C (49, 50, 104, 110, 122, 123, 126, 134,
   docs\engine\DBZ-NET.md section 7: the loader waits for ever on the files of an empty code), and One Piece's
   fighters (500..522, as guests) and assists (523..624) by their own ids: Dragon Ball's code tables have them
   (0x00515B34, 0x00515FA0, CROSS.md). Several ranges to a name need the core of Zakuro opfg-rollback 4d3dc15 or
   later; an older core cannot read this text and keeps One Piece's ids. */
RECOMP_EXPORT const char opfg_ids[] =
    "fighters=0..25;assists=25..49,51..104,105..110,111..122,124..126,127..134,135..155,523..625;guests=500..523";

#define GAME_MODE      0x00670124u /* g_battle_setup + 0xC */
#define SETUP_MODE     0x0067012Cu /* g_battle_setup + 0x14 */
#define SETUP_TEAM     0x0067034Cu /* 0x68 a team: ids +0x10, colours +0x1C, EX flags +0x28, assists +0x2C,
                                      assist values +0x3C, counts +0x4C / +0x4E (DBZ.md section 3) */
#define SETUP_STRIDE   0x68u
#define SESSION        0x00658D70u /* g_net_session */
#define SESSION_GUARD  0x00513F28u /* bit 0: the session object was constructed */
#define REPLAY_ROUNDS  0x0068F768u /* g_replay + 0x370: two round records of 0x6C bytes, seeds at +0 and +4 */
#define MODE_VERSUS    3u          /* Free Battle against the CPU, as the menus leave it (seen in round 11) */
#define OBJMGR_WINNER  0x56DC8u
#define OBJMGR         0x0051670Cu
#define STAGE_LIST     0x00684F68u
#define STAGE_SCREEN   0x005191C0u /* the stage select's screen object */
#define SCENE_RUN_SKIP 0x001C5C3Cu
#define SESSION_TYPE   0x28Au      /* in the session: 5 or 0xF is a cross battle (CROSS.md, Dragon Ball's side) */

static inline int net_mode(Context *ctx) {
    uint32_t mode = mem_read32(ctx, GAME_MODE);
    return mode == 4 || mode == 5;
}

static void write_header_seeds(Context *ctx) {
    uint32_t header = SESSION + 0xE8;
    for (uint32_t r = 0; r < 2; r++) {
        mem_write32(ctx, header + 0x08 + 4 * r, opfg_link.seed[r][0]);
        mem_write32(ctx, header + 0x10 + 4 * r, opfg_link.seed[r][1]);
    }
}

/* The session header is laid out as One Piece's: Dragon Ball's replay_init_rounds (0x00256FD8) reads the
   stage at +2 / +4, the seeds at +8 / +0x10, team t at t * 0xA6 with ids +0x1C, colours +0x22, assists +0x26,
   assist values +0x2E (read in round 11). Dragon Ball's teams have no member records. */
static void start_net_fight(Context *ctx, uint32_t screen) {
    uint32_t header = SESSION + 0xE8;
    /* the stage the player chose (round 12): the list +0x254 (s16, +0x252 of them) at the cursor +0x245, as One
       Piece's +0x251; the host's stage takes its place below */
    uint32_t at = mem_read8(ctx, screen + 0x245);
    if (at < (uint32_t)(int16_t)mem_read16(ctx, screen + 0x252)) {
        mem_write16(ctx, header + 2, mem_read16(ctx, screen + 0x254 + 2 * at));
        mem_write16(ctx, header + 4, mem_read16(ctx, screen + 0x254 + 2 * at));
    }
    write_header_seeds(ctx);
    for (uint32_t t = 0; t < 2; t++) {
        uint32_t team = SETUP_TEAM + t * SETUP_STRIDE, to = header + t * 0xA6;
        if (opfg_link.teams) { /* the host's teams */
            const struct opfg_team *from = &opfg_link.team[t];
            for (uint32_t i = 0; i < 3; i++) {
                mem_write16(ctx, to + 0x1C + 2 * i, (uint16_t)from->fighters[i]);
                mem_write8(ctx, to + 0x22 + i, (uint8_t)from->colours[i]);
            }
            for (uint32_t i = 0; i < 4; i++) {
                mem_write16(ctx, to + 0x26 + 2 * i, (uint16_t)from->assists[i]);
                mem_write8(ctx, to + 0x2E + i, (uint8_t)from->assist_values[i]);
            }
            continue;
        }
        uint32_t fighters = mem_read16(ctx, team + 0x4C), assists = mem_read16(ctx, team + 0x4E);
        for (uint32_t i = 0; i < 3; i++) {
            mem_write16(ctx, to + 0x1C + 2 * i, (uint16_t)(i < fighters ? mem_read32(ctx, team + 0x10 + 4 * i) : 0xFFFF));
            mem_write8(ctx, to + 0x22 + i, (uint8_t)mem_read32(ctx, team + 0x1C + 4 * i));
        }
        for (uint32_t i = 0; i < 4; i++) {
            mem_write16(ctx, to + 0x26 + 2 * i, (uint16_t)(i < assists ? mem_read32(ctx, team + 0x2C + 4 * i) : 0xFFFF));
            mem_write8(ctx, to + 0x2E + i, (uint8_t)mem_read32(ctx, team + 0x3C + 4 * i));
        }
    }
    if (opfg_link.teams) {
        mem_write16(ctx, header + 2, (uint16_t)opfg_link.stage);
        mem_write16(ctx, header + 4, (uint16_t)opfg_link.stage);
    }
    /* a One Piece fighter (500..522) or assist (523..624; both programs number them alike, docs\engine\CROSS.md)
       makes it a cross battle, as in One Piece's file: the session's type byte 5. Nothing is written for a
       fight of Dragon Ball's own only */
    for (uint32_t t = 0; t < 2; t++) {
        for (uint32_t i = 0; i < 3; i++) {
            uint32_t id = mem_read16(ctx, header + t * 0xA6 + 0x1C + 2 * i);
            if (id >= 500 && id < 523)
                mem_write8(ctx, SESSION + SESSION_TYPE, 5);
        }
        for (uint32_t i = 0; i < 4; i++) {
            uint32_t id = mem_read16(ctx, header + t * 0xA6 + 0x26 + 2 * i);
            if (id >= 523 && id < 625)
                mem_write8(ctx, SESSION + SESSION_TYPE, 5);
        }
    }

    /* the role: a station record that says "player, side n", and the pointer to it (the network code that
       reads these is the same in both programs) */
    uint32_t side = opfg_link.side & 1, station = SESSION + 0x298 + side * 0x60;
    mem_write8(ctx, station + 0x39, (uint8_t)(0x10 | side));
    mem_write8(ctx, station + 0x4E, 0);
    mem_write32(ctx, SESSION + 0x358, station);
    mem_write32(ctx, SESSION + 0x360, 0);
    mem_write32(ctx, SESSION + 0x364, 0);
    mem_write32(ctx, SESSION + 0x268, 1);
    mem_write8(ctx, SESSION + 0x289, (uint8_t)(opfg_link.round_time ? opfg_link.round_time : 99));
    mem_write32(ctx, GAME_MODE, 5);
    mem_write32(ctx, SETUP_MODE, 5);
    opfg_link.started++;
    opfg_link.waiting = 0;
}

/* The stage select's exit. Offline it goes back (+0x24E is 0) or on to the VERSUS screen; in a network mode it
   fills the replay record from the header and adds the VERSUS screen. When the host asked for a network
   fight and the player chose a stage, the mode is switched here, so the original takes the second way. */
RECOMP_OVERRIDE(0x0024EC14) {
    if (opfg_link.net && !net_mode(ctx)) {
        uint32_t screen = mem_read32(ctx, STAGE_SCREEN);
        if (!screen)
            opfg_link.problem = 1;
        else if (!(mem_read8(ctx, SESSION_GUARD) & 1))
            opfg_link.problem = 2;
        else if (mem_read8(ctx, screen + 0x24E) != 0) /* 0: the player backed out */
            start_net_fight(ctx, screen);
    }
    TAIL_CALL(RECOMP_ORIGINAL(0x0024EC14));
}

RECOMP_OVERRIDE(0x0020F140) { /* is the connection up: the host's `ready` */
    if (!net_mode(ctx))
        TAIL_CALL(RECOMP_ORIGINAL(0x0020F140));
    if (!opfg_link.ready) {
        opfg_link.waiting++;
    } else {
        write_header_seeds(ctx);
        for (uint32_t r = 0; r < 2; r++) {
            mem_write32(ctx, REPLAY_ROUNDS + r * 0x6C, opfg_link.seed[r][0]);
            mem_write32(ctx, REPLAY_ROUNDS + r * 0x6C + 4, opfg_link.seed[r][1]);
        }
    }
    ctx->r[0] = opfg_link.ready != 0;
    RETURN_TO(ctx->r[14]);
}

RECOMP_OVERRIDE(0x0020EBB0) { /* tells the other side "I am loaded" */
    if (!net_mode(ctx))
        TAIL_CALL(RECOMP_ORIGINAL(0x0020EBB0));
    ctx->r[0] = 1;
    RETURN_TO(ctx->r[14]);
}

RECOMP_OVERRIDE(0x002E024C) { /* are both sides in state r1: yes, and the local record moves to it */
    if (!net_mode(ctx))
        TAIL_CALL(RECOMP_ORIGINAL(0x002E024C));
    uint32_t station = mem_read32(ctx, SESSION + 0x358);
    if (station) {
        mem_write8(ctx, station + 0x38, (uint8_t)ctx->r[1]);
        mem_write8(ctx, station + 0x4E, 0);
    }
    ctx->r[0] = station != 0;
    RETURN_TO(ctx->r[14]);
}

RECOMP_OVERRIDE(0x0020D0BC) { /* sends "go" */
    if (!net_mode(ctx))
        TAIL_CALL(RECOMP_ORIGINAL(0x0020D0BC));
    ctx->r[0] = 1;
    RETURN_TO(ctx->r[14]);
}

RECOMP_OVERRIDE(0x0020E13C) { /* net_frame: the waiting flag holds the fight */
    if (!net_mode(ctx))
        TAIL_CALL(RECOMP_ORIGINAL(0x0020E13C));
    mem_write32(ctx, ctx->r[0] + 0x14, opfg_link.hold != 0);
    RETURN_TO(ctx->r[14]);
}

RECOMP_OVERRIDE(0x0020C0F4) { /* net_send_input(net, side, word) */
    if (!net_mode(ctx))
        TAIL_CALL(RECOMP_ORIGINAL(0x0020C0F4));
    uint32_t station = mem_read32(ctx, SESSION + 0x358);
    uint32_t local = station ? (mem_read8(ctx, station + 0x39) & 1u) : 0;
    ctx->r[0] = 0;
    if (ctx->r[1] == local) {
        opfg_link.sent = ctx->r[2] & 0xFFFF;
        opfg_link.sent_side = local;
        opfg_link.sends++;
        ctx->r[0] = 1;
    }
    RETURN_TO(ctx->r[14]);
}

RECOMP_OVERRIDE(0x0020CA38) { /* net_get_input(net, side): both sides' words enter the fight here */
    if (!net_mode(ctx))
        TAIL_CALL(RECOMP_ORIGINAL(0x0020CA38));
    uint32_t side = ctx->r[1] & 1;
    uint32_t objmgr = mem_read32(ctx, OBJMGR);
    opfg_link.gets[side]++;
    if (objmgr)
        opfg_link.winner = mem_read32(ctx, objmgr + OBJMGR_WINNER);
    ctx->r[0] = opfg_link.input[side] & 0x3FFF;
    RETURN_TO(ctx->r[14]);
}

RECOMP_OVERRIDE(0x0020C8AC) { /* net_advance */
    if (!net_mode(ctx))
        TAIL_CALL(RECOMP_ORIGINAL(0x0020C8AC));
    RETURN_TO(ctx->r[14]);
}

RECOMP_OVERRIDE(0x002CC100) { /* net_sync_check */
    if (!net_mode(ctx))
        TAIL_CALL(RECOMP_ORIGINAL(0x002CC100));
    ctx->r[0] = 1;
    RETURN_TO(ctx->r[14]);
}

RECOMP_OVERRIDE(0x00243150) { /* the sender object's send */
    if (!net_mode(ctx))
        TAIL_CALL(RECOMP_ORIGINAL(0x00243150));
    ctx->r[0] = 1;
    RETURN_TO(ctx->r[14]);
}

RECOMP_OVERRIDE(0x002CBB08) { /* net_send_to */
    if (!net_mode(ctx))
        TAIL_CALL(RECOMP_ORIGINAL(0x002CBB08));
    ctx->r[0] = 1;
    RETURN_TO(ctx->r[14]);
}

/* The stage select's init: the host reads the player's team (Dragon Ball's setup layout). */
RECOMP_OVERRIDE(0x0024EA98) {
    uint32_t team = SETUP_TEAM;
    uint32_t fighters = mem_read16(ctx, team + 0x4C), assists = mem_read16(ctx, team + 0x4E);
    for (uint32_t i = 0; i < 3; i++) {
        opfg_link.pick.fighters[i] = i < fighters ? mem_read32(ctx, team + 0x10 + 4 * i) : 0xFFFF;
        opfg_link.pick.colours[i] = mem_read32(ctx, team + 0x1C + 4 * i) & 0xFF;
    }
    for (uint32_t i = 0; i < 4; i++) {
        opfg_link.pick.assists[i] = i < assists ? mem_read32(ctx, team + 0x2C + 4 * i) : 0xFFFF;
        opfg_link.pick.assist_values[i] = mem_read32(ctx, team + 0x3C + 4 * i) & 0xFF;
    }
    opfg_link.at_stage++;
    TAIL_CALL(RECOMP_ORIGINAL(0x0024EA98));
}

RECOMP_OVERRIDE(0x0024E29C) { /* the result screen's init: the match is over */
    if (net_mode(ctx))
        opfg_link.results++;
    TAIL_CALL(RECOMP_ORIGINAL(0x0024E29C));
}

/* The result scene's step 2 adds the profile's battle points inline (+3 for a win, +1 else, to 99,999,
   docs\engine\DBZ-NET.md "The win count"): there is no function to skip. In a network mode the word is kept
   here and written back at the next step (the run below), so a session leaves the save block in memory as it
   found it and a later save of the game cannot carry a session's points into the file. The word is outside the
   regions compared; a frame run again keeps it again from the memory the checkpoint gave back, the same word. */
#define POINTS  0x0065AC24u /* + profile * 0x2B80: the profile's battle points (g_save_block + 0xB5C) */
#define PROFILE 0x006623B0u /* the profile in use */
static uint32_t points_at, points_before;

RECOMP_OVERRIDE(0x0024E570) {
    if (net_mode(ctx)) {
        points_at = POINTS + mem_read32(ctx, PROFILE) * 0x2B80u;
        points_before = mem_read32(ctx, points_at);
    }
    TAIL_CALL(RECOMP_ORIGINAL(0x0024E570));
}

/* The result screen's run. In a network mode Dragon Ball's result screen has no menu (its init makes the
   screen object in mode 4 only): it saves the win and goes, and the game's session task, which we do not
   run, would say what comes next. Here it waits while the host's session lives, the same frames on both
   sides (the host says `net` before every frame and clears it when the session ends): another match is the
   host's to start (from its kept state), and only after the session the screen goes on to its exit. */
RECOMP_OVERRIDE(0x0024E800) {
    if (net_mode(ctx) && points_at)
        mem_write32(ctx, points_at, points_before);   /* the points of step 2 taken back */
    if (net_mode(ctx) && opfg_link.net)
        RETURN_TO(ctx->r[14]);
    TAIL_CALL(RECOMP_ORIGINAL(0x0024E800));
}

/* The save the result screen asks for (0x002F67FC, called in its run's step 1 before it waits on
   0x002DF498, "is the save still running"): not in a network mode, as One Piece's 0x002F810C. Both sides
   play on the same fixed save, and a frame taken back cannot take a write to a file back. */
RECOMP_OVERRIDE(0x002F67FC) {
    if (!net_mode(ctx))
        TAIL_CALL(RECOMP_ORIGINAL(0x002F67FC));
    RETURN_TO(ctx->r[14]);
}

RECOMP_OVERRIDE(0x0024E700) { /* the result screen's exit: back to the versus mode, as One Piece's */
    if (net_mode(ctx)) {
        opfg_link.exits++;
        if (points_at)
            mem_write32(ctx, points_at, points_before);
        points_at = 0;
        mem_write32(ctx, SESSION + 0x358, 0);
        mem_write32(ctx, SESSION + 0x268, 0);
        mem_write32(ctx, GAME_MODE, MODE_VERSUS);
        mem_write32(ctx, SETUP_MODE, MODE_VERSUS);
    }
    TAIL_CALL(RECOMP_ORIGINAL(0x0024E700));
}

RECOMP_OVERRIDE(0x00309394) { /* frame_skip_test: a frame run again skips the draw only when asked (quiet) */
    if (opfg_link.quiet > 1) {
        ctx->r[0] = 1;
        RETURN_TO(ctx->r[14]);
    }
    if (opfg_link.quiet && ctx->r[14] == SCENE_RUN_SKIP) {
        uint32_t entry = mem_read32(ctx, STAGE_LIST);
        for (uint32_t n = 0; entry && n < 1024; n++, entry = mem_read32(ctx, entry + 4)) {
            if (mem_read32(ctx, entry + 0x44))
                mem_write32(ctx, entry + 0x1C, mem_read32(ctx, entry + 0x1C) + 1);
        }
        opfg_link.skipped++;
        ctx->r[0] = 1;
        RETURN_TO(ctx->r[14]);
    }
    TAIL_CALL(RECOMP_ORIGINAL(0x00309394));
}

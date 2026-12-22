/* One Piece: Great Pirate Colosseum 1.1.0 (op-jp): the game's network-versus path with its transport cut
   out. Every address is from the updated program; what each function is comes from docs\engine\MAP.md,
   NETSTART.md and STATE.md, what was found by running it is in docs\ROLLBACK.md.

   Rules for this file: an override is a leaf (it reads and writes memory and returns) or ends in
   TAIL_CALL of the original. Nothing here calls into the game and goes on afterwards: when the host
   takes over in the middle of such a call, the rest of the override would be lost. */
#include "overrides.h"
#include "opfg_link.h"
#include "opfg_stages.h"

RECOMP_EXPORT struct opfg_link opfg_link = { .version = OPFG_LINK_VERSION };

/* The ids of the team rule: this program's fighters and assists, Dragon Ball's assists (0x19..0x9A, numbered
   alike in both programs, without the 8 empty places of the code table, docs\engine\DBZ-NET.md section 7) and
   Dragon Ball's 25 fighters as guests (200 + n). Several ranges to a name need Zakuro opfg-rollback 4d3dc15 or
   later; an older core cannot read this and keeps its default (this program's own ids and guests 200..300).
   A cross battle has every stage of the two games, the last thirteen in Dragon Ball's files alone
   (opfg_stages.h, round 30): a core that cannot read those two numbers refuses the library's ids as a whole. */
RECOMP_EXPORT const char opfg_ids[] =
    "fighters=500..523;assists=523..625,25..49,51..104,105..110,111..122,124..126,127..134,135..155;guests=200..225;"
    "cross_stages=31;guest_stages=13";

/* What two consoles have to agree on, each with its own role (docs\ROLLBACK.md, "The role"): the object manager
   without three parts that depend on which team is the local one (its first 0x6000 bytes, a work area that holds
   heap addresses; the word at +0x56DF8, "the local player won", set at the knock-out; and since round 15 the word
   at +0x56DD8, rules + 0x48, the handle of the HUD layout the winner's scene shows, which is numbered in the HUD's
   list at 0x00697058, a list that holds the local team's own layouts), the characters, the objects, both random
   states, the camera and the small block beside it. */
RECOMP_EXPORT const char opfg_sim[] =
    "objmgr=0x52419C>0x6000:0x50DD8;result=0x52419C>0x56DDC:0x1C;rules=0x52419C>0x56DFC:0x13C8;chars=0x52419C>0x56D8C>0:0x986D0;"
    "objs=0x52419C>0x56D88>0:0x66C10;rng=0x520CE0>0:0x1398;camera=0x68AA04:0xA40;misc=0x68A9E0:0x24";

#define GAME_MODE      0x006823C4u /* g_game_mode */
#define SETUP_MODE     0x006823CCu /* g_battle_setup + 0x14 */
#define SETUP_TEAM     0x006825E4u /* g_battle_setup + 0x22C, 0x174 a team */
#define SESSION        0x00666D70u /* g_net_session */
#define SESSION_GUARD  0x00521F38u /* bit 0: the session object was constructed */
#define REPLAY_ROUNDS  0x00695180u /* g_replay + 0x488: two round records of 0x6C bytes, seeds at +0 and +4 */
#define MODE_VERSUS    3u          /* versus CPU, the mode the fight was started from */
#define OBJMGR_WINNER  0x56DC8u     /* in the object manager: the side that won, -1 while the fight is on */
#define OBJMGR         0x0052419Cu /* pointer to the object manager */
#define STAGE_LIST     0x0068A9E8u /* first entry of the stage and background models, next at +4 */
#define STAGE_SCREEN   0x00526A58u /* pointer to the stage select's screen object */
#define SCENE_RUN_SKIP 0x001DD990u /* where battle_scene_run's call of frame_skip_test returns to */
#define SAVE           0x006681C0u /* the save block in memory, 0x8000 bytes a slot (docs\engine\SAVE.md) */
#define SAVE_SLOT      0x006701E4u
#define PROFILE_CAPTAIN 0x6030u    /* in the block: the fighter of the player's profile, u16, 500 in a new save */
#define POSTER_SET_FROM 0x001E7390u /* where result_fill's setting of the poster's texture returns to */
#define SESSION_TYPE   0x28Au      /* in the session: 5 or 0xF is a cross battle (docs\engine\CROSS.md) */

static inline int net_mode(Context *ctx) {
    uint32_t mode = mem_read32(ctx, GAME_MODE);
    return mode == 4 || mode == 5;
}

/* Fills in what the game's lobby and character select would have: the session header (stage, seeds, both
   teams) from the battle setup the versus menus left, the role, and the mode. The game's own code then
   copies header -> replay object -> battle setup (replay_init_rounds, setup_from_session). */
static void write_header_seeds(Context *ctx) {
    uint32_t header = SESSION + 0xE8;
    for (uint32_t r = 0; r < 2; r++) {
        mem_write32(ctx, header + 0x08 + 4 * r, opfg_link.seed[r][0]);
        mem_write32(ctx, header + 0x10 + 4 * r, opfg_link.seed[r][1]);
    }
}

/* The select's ids, mapped back to the wire's where a team leaves the select (docs\engine\TEAMS.md 7, round 21):
   a Dragon Ball fighter is listed as 200 + n (kept: that is its wire id; with the EX flag set as well it is not
   200 more), a Dragon Ball assist as 1000 + n (n = 0x19..0x9A: its own id). Any other id is as the game has it. */
static uint32_t wire_fighter(Context *ctx, uint32_t team, uint32_t i) {
    uint32_t id = mem_read32(ctx, team + 0x10 + 4 * i);
    if (id >= 200 && id < 225)
        return id;
    return id + (mem_read8(ctx, team + 0x4C + i) ? 200 : 0);
}

static uint32_t wire_assist(uint32_t id) {
    return id >= 1000 + 0x19 && id <= 1000 + 0x9A ? id - 1000 : id;
}

static void start_net_fight(Context *ctx, uint32_t screen) {
    uint32_t header = SESSION + 0xE8;
    uint32_t stage = mem_read8(ctx, screen + 0x251);
    mem_write16(ctx, header + 2, (uint16_t)stage);
    mem_write16(ctx, header + 4, (uint16_t)stage);
    write_header_seeds(ctx);
    for (uint32_t t = 0; t < 2; t++) {
        uint32_t team = SETUP_TEAM + t * 0x174, to = header + t * 0xA6;
        uint32_t fighters = mem_read16(ctx, team + 0x48), assists = mem_read16(ctx, team + 0x4A);
        for (uint32_t i = 0; i < 5 * 0x1C; i++) /* five records of 0x1C bytes, taken as they are */
            mem_write8(ctx, to + 0x32 + i, mem_read8(ctx, team + 0x50 + i));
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
        for (uint32_t i = 0; i < 3; i++) {
            uint32_t id = 0xFFFF;
            if (i < fighters) /* a fighter of the other game travels as 200 + its number */
                id = wire_fighter(ctx, team, i);
            mem_write16(ctx, to + 0x1C + 2 * i, (uint16_t)id);
            mem_write8(ctx, to + 0x22 + i, (uint8_t)mem_read32(ctx, team + 0x1C + 4 * i));
        }
        for (uint32_t i = 0; i < 4; i++) {
            mem_write16(ctx, to + 0x26 + 2 * i, (uint16_t)(i < assists ? wire_assist(mem_read32(ctx, team + 0x28 + 4 * i)) : 0xFFFF));
            mem_write8(ctx, to + 0x2E + i, (uint8_t)mem_read32(ctx, team + 0x38 + 4 * i));
        }
    }
    /* a fighter of the other game (200 + its number) or an assist of it (its own id, 0x19..0x9A: both programs
       number them alike) makes it a cross battle, as the game's own lobby would: the VERSUS screen loads the
       other game's portraits, the fight its stages, HUD and rules for it. Nothing is written for a fight of this
       game's fighters and assists only, which stays as it was */
    int cross = 0;
    for (uint32_t t = 0; t < 2; t++) {
        for (uint32_t i = 0; i < 3; i++) {
            uint32_t id = mem_read16(ctx, header + t * 0xA6 + 0x1C + 2 * i);
            if (id >= 200 && id < 225)
                cross = 1;
        }
        for (uint32_t i = 0; i < 4; i++)
            if (mem_read16(ctx, header + t * 0xA6 + 0x26 + 2 * i) < 500)
                cross = 1;
    }
    if (cross)
        mem_write8(ctx, SESSION + SESSION_TYPE, 5);
    if (opfg_link.teams)
        stage = opfg_link.stage;
    /* a cross battle's stage is ours (opfg_stages.h): the game gets the one of its six that stands in, as the
       stage and as the music's number; any other fight has the game's own number and no stage of ours */
    mem_write8(ctx, CROSS_STAGE, cross && stage < CROSS_OWN + CROSS_OP + CROSS_DB ? (uint8_t)(stage + 1) : 0);
    if (cross)
        stage = opfg_stage_in_game(stage);
    mem_write16(ctx, header + 2, (uint16_t)stage);
    mem_write16(ctx, header + 4, (uint16_t)stage);

    /* the role: a station record that says "player, side n", and the pointer to it */
    uint32_t side = opfg_link.side & 1, station = SESSION + 0x298 + side * 0x60;
    mem_write8(ctx, station + 0x39, (uint8_t)(0x10 | side));
    mem_write8(ctx, station + 0x4E, 0);
    mem_write32(ctx, SESSION + 0x358, station);
    mem_write32(ctx, SESSION + 0x360, 0); /* no player records: the game uses its default names */
    mem_write32(ctx, SESSION + 0x364, 0);
    mem_write32(ctx, SESSION + 0x268, 1); /* session in use, or the fight ends without a result screen */
    mem_write8(ctx, SESSION + 0x289, (uint8_t)(opfg_link.round_time ? opfg_link.round_time : 99));
    mem_write32(ctx, GAME_MODE, 5);
    mem_write32(ctx, SETUP_MODE, 5);
    opfg_link.started++;
    opfg_link.waiting = 0;
}

/* The stage select's exit step. In the versus menus it starts the VERSUS screen of an offline fight; in a
   network mode it goes through net_sync_done. When the host asked for a network fight, the mode is
   switched here, so the original takes the second way with what start_net_fight filled in. */
RECOMP_OVERRIDE(0x0023EB3C) {
    uint32_t chose = mem_read32(ctx, STAGE_SCREEN);
    if (chose && !opfg_link.net && !net_mode(ctx)) {
        /* a fight of the game's own menus. The stage select of a cross battle (the app's training: the screen's
           cross mode, which opfg_menu.c sets at its load) has the app's list, and the app's byte names the
           stage: the game's own number, which the original reads from the screen next, is the one that stands
           in. After any other stage select there is no stage of ours */
        uint32_t said = mem_read8(ctx, CROSS_STAGE);
        if (mem_read8(ctx, chose + 0x263) != 1)
            mem_write8(ctx, CROSS_STAGE, 0);
        else if (said && said <= CROSS_OWN + CROSS_OP + CROSS_DB)
            mem_write8(ctx, chose + 0x251, (uint8_t)opfg_stage_in_game(said - 1));
    }
    if (opfg_link.net && !net_mode(ctx)) {
        uint32_t screen = mem_read32(ctx, STAGE_SCREEN);
        if (!screen)
            opfg_link.problem = 1;
        else if (!(mem_read8(ctx, SESSION_GUARD) & 1))
            opfg_link.problem = 2; /* the session object does not exist yet: it would be wiped when made */
        else if (mem_read8(ctx, screen + 0x250) != 1) /* 1: the player backed out of the stage select */
            start_net_fight(ctx, screen);
    }
    TAIL_CALL(RECOMP_ORIGINAL(0x0023EB3C));
}

/* The battle scene's wait (0x001DE3E4, not replaced) asks these four in turn and starts the fight when all
   say yes. "Is the connection up" becomes the host's `ready`; the other three talk to the other console. */
RECOMP_OVERRIDE(0x00216C10) {
    if (!net_mode(ctx))
        TAIL_CALL(RECOMP_ORIGINAL(0x00216C10));
    if (!opfg_link.ready) {
        opfg_link.waiting++;
    } else {
        /* the fight starts with this pass. The seeds go in once more, into the header and into the round
           records the game filled from it: a state kept at this wait starts any number of fights, each
           with the seeds the host has now (the first round takes them at its start, after this). */
        write_header_seeds(ctx);
        for (uint32_t r = 0; r < 2; r++) {
            mem_write32(ctx, REPLAY_ROUNDS + r * 0x6C, opfg_link.seed[r][0]);
            mem_write32(ctx, REPLAY_ROUNDS + r * 0x6C + 4, opfg_link.seed[r][1]);
        }
    }
    ctx->r[0] = opfg_link.ready != 0;
    RETURN_TO(ctx->r[14]);
}

RECOMP_OVERRIDE(0x00216654) { /* tells the other side "I am loaded" */
    if (!net_mode(ctx))
        TAIL_CALL(RECOMP_ORIGINAL(0x00216654));
    ctx->r[0] = 1;
    RETURN_TO(ctx->r[14]);
}

RECOMP_OVERRIDE(0x002D9920) { /* are both sides in state r1: yes, and the local record moves to it */
    if (!net_mode(ctx))
        TAIL_CALL(RECOMP_ORIGINAL(0x002D9920));
    uint32_t station = mem_read32(ctx, SESSION + 0x358);
    if (station) {
        mem_write8(ctx, station + 0x38, (uint8_t)ctx->r[1]);
        mem_write8(ctx, station + 0x4E, 0);
    }
    ctx->r[0] = station != 0;
    RETURN_TO(ctx->r[14]);
}

RECOMP_OVERRIDE(0x00214A2C) { /* sends "go" */
    if (!net_mode(ctx))
        TAIL_CALL(RECOMP_ORIGINAL(0x00214A2C));
    ctx->r[0] = 1;
    RETURN_TO(ctx->r[14]);
}

/* net_frame: once a pass, before the fight's pause check. The waiting flag holds the fight. */
RECOMP_OVERRIDE(0x00215BD0) {
    if (!net_mode(ctx))
        TAIL_CALL(RECOMP_ORIGINAL(0x00215BD0));
    mem_write32(ctx, ctx->r[0] + 0x14, opfg_link.hold != 0);
    RETURN_TO(ctx->r[14]);
}

/* net_send_input(net, side, word): called for both team pads every pass, each with the word the game made
   from that pad's own buttons; the game's own function drops the call that is not for the local side.
   Nothing is sent; the host can read the local one (it makes its own words from the keys, this one is
   there to compare). */
RECOMP_OVERRIDE(0x00213A64) {
    if (!net_mode(ctx))
        TAIL_CALL(RECOMP_ORIGINAL(0x00213A64));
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

/* net_get_input(net, side): the one place both sides' words enter the fight, once a side a pass. */
RECOMP_OVERRIDE(0x002143A8) {
    if (!net_mode(ctx))
        TAIL_CALL(RECOMP_ORIGINAL(0x002143A8));
    uint32_t side = ctx->r[1] & 1;
    uint32_t objmgr = mem_read32(ctx, OBJMGR);
    opfg_link.gets[side]++;
    if (objmgr) /* the result screen comes up after the object manager is gone: the host learns the winner here */
        opfg_link.winner = mem_read32(ctx, objmgr + OBJMGR_WINNER);
    ctx->r[0] = opfg_link.input[side] & 0x3FFF; /* the top two bits are the game's own link signals */
    RETURN_TO(ctx->r[14]);
}

RECOMP_OVERRIDE(0x0021421C) { /* net_advance: the game's input queue moves on a frame */
    if (!net_mode(ctx))
        TAIL_CALL(RECOMP_ORIGINAL(0x0021421C));
    RETURN_TO(ctx->r[14]);
}

RECOMP_OVERRIDE(0x002CDF48) { /* net_sync_check: a packet every 10 frames and at each round start */
    if (!net_mode(ctx))
        TAIL_CALL(RECOMP_ORIGINAL(0x002CDF48));
    ctx->r[0] = 1;
    RETURN_TO(ctx->r[14]);
}

/* the two send functions of the game's sender object: nothing may reach the network library */
RECOMP_OVERRIDE(0x0023F0F8) {
    if (!net_mode(ctx))
        TAIL_CALL(RECOMP_ORIGINAL(0x0023F0F8));
    ctx->r[0] = 1;
    RETURN_TO(ctx->r[14]);
}

RECOMP_OVERRIDE(0x002CD950) {
    if (!net_mode(ctx))
        TAIL_CALL(RECOMP_ORIGINAL(0x002CD950));
    ctx->r[0] = 1;
    RETURN_TO(ctx->r[14]);
}

/* The stage select's init: the player has been through the character select, and the first team of the
   fight setup is the choice. The host reads it here (the two games tell each other their teams). */
RECOMP_OVERRIDE(0x0023EA08) {
    uint32_t team = SETUP_TEAM;
    uint32_t fighters = mem_read16(ctx, team + 0x48), assists = mem_read16(ctx, team + 0x4A);
    for (uint32_t i = 0; i < 3; i++) {
        opfg_link.pick.fighters[i] = i < fighters ? wire_fighter(ctx, team, i) : 0xFFFF;
        opfg_link.pick.colours[i] = mem_read32(ctx, team + 0x1C + 4 * i) & 0xFF;
    }
    for (uint32_t i = 0; i < 4; i++) {
        opfg_link.pick.assists[i] = i < assists ? wire_assist(mem_read32(ctx, team + 0x28 + 4 * i)) : 0xFFFF;
        opfg_link.pick.assist_values[i] = mem_read32(ctx, team + 0x38 + 4 * i) & 0xFF;
    }
    opfg_link.at_stage++;
    TAIL_CALL(RECOMP_ORIGINAL(0x0023EA08));
}

/* The result screen's init: the host learns that the match is over. */
RECOMP_OVERRIDE(0x0023D910) {
    if (net_mode(ctx)) {
        opfg_link.results++;
    }
    TAIL_CALL(RECOMP_ORIGINAL(0x0023D910));
}

/* Called by that init in the network modes: adds a win or a loss to the player's wireless record in the
   save data. Our matches are not the game's wireless matches, and the save stays as it was. */
RECOMP_OVERRIDE(0x0023E5A8) {
    if (!net_mode(ctx))
        TAIL_CALL(RECOMP_ORIGINAL(0x0023E5A8));
    RETURN_TO(ctx->r[14]);
}

/* The save started by the result screen (and by whatever else saves by itself): not in a network mode.
   Both sides play on the same fixed save and it stays as it is; and a frame the host takes back cannot
   take a write to a file back. The screen's "is the save still running" then says no at once. */
RECOMP_OVERRIDE(0x002F810C) {
    if (!net_mode(ctx))
        TAIL_CALL(RECOMP_ORIGINAL(0x002F810C));
    RETURN_TO(ctx->r[14]);
}

/* The result screen's exit. In a network mode the game adds no scene after it (its session task, which
   we do not run, would): here the game is put back into versus CPU first, so the original adds the
   character select. The role pointer goes too, which keeps the exit's own goodbye message unsent. */
RECOMP_OVERRIDE(0x0023DBA0) {
    if (net_mode(ctx)) {
        opfg_link.exits++;
        mem_write32(ctx, SESSION + 0x358, 0);
        mem_write32(ctx, SESSION + 0x268, 0);
        mem_write32(ctx, GAME_MODE, MODE_VERSUS);
        mem_write32(ctx, SETUP_MODE, MODE_VERSUS);
    }
    TAIL_CALL(RECOMP_ORIGINAL(0x0023DBA0));
}

/* frame_skip_test: "is the game late, skip the drawing of this pass". For a frame the host runs again the
   answer to the battle scene is yes, so it calls battle_frame(scene, 0); with quiet = 2 every module that
   asks is told to skip (an experiment: not safe).

   One thing the game does only in its drawing still has to happen (docs\engine\STATE.md section 4): the
   animation frame of every stage and background model counts up in the draw, so it is done here instead.
   (Round 4 also drew the pass when an object had a script handler for event 0x16, which only the draw
   raises. No script of the game has one, STATE.md section 6, so that check had no work and is gone.) */
RECOMP_OVERRIDE(0x0030D74C) {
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
    TAIL_CALL(RECOMP_ORIGINAL(0x0030D74C));
}

/* result_fill(layout): the result screen's texts and its poster, the picture of the player's own captain beside their
   own bounty. The game takes the captain from the save's profile, which in a fight online is the one save both
   sides start from: Luffy for everybody. Here it is the first fighter of the local player's team. */
static inline uint32_t own_captain(void) {
    return opfg_link.net && opfg_link.teams ? opfg_link.team[opfg_link.side & 1].fighters[0] : 0xFFFF;
}

RECOMP_OVERRIDE(0x001E6DBC) {
    uint32_t id = own_captain();
    if (id >= 500 && id < 523)
        mem_write16(ctx, SAVE + (mem_read32(ctx, SAVE_SLOT) << 15) + PROFILE_CAPTAIN, (uint16_t)id);
    TAIL_CALL(RECOMP_ORIGINAL(0x001E6DBC));
}

/* pane_picture(pane): the pane as a picture, 0 for another kind. layout_set_texture (0x002D8140) asks it b4 it sets
   the poster. The game has no poster of a fighter of the other game, and would show Luffy for one: w/ a guest the
   pane is hidden (pane+0x44 bit 0: shown) and its texture left, and the app puts the guest's card there. */
RECOMP_OVERRIDE(0x002F5C5C) {
    if (ctx->r[14] == 0x002D81A8 && mem_read32(ctx, ctx->r[13] + 0x114) == POSTER_SET_FROM) {
        uint32_t pane = ctx->r[0], id = own_captain(), guest = id >= 200 && id < 225;
        mem_write8(ctx, pane + 0x44, (uint8_t)((mem_read8(ctx, pane + 0x44) & ~1u) | !guest));
        if (guest) {
            ctx->r[0] = 0;
            RETURN_TO(ctx->r[14]);
        }
    }
    TAIL_CALL(RECOMP_ORIGINAL(0x002F5C5C));
}

/* obj_script_event(obj, event): event 0x16 is raised by the draw only. No script handles it; what is left is
   the object's native hook (obj+0x74 not 0: a function of its class gets the event). Counted, so a drawn run
   can say whether the fighters it played have one: a pass run without the draw would miss it. */
RECOMP_OVERRIDE(0x0043B1E8) {
    if (ctx->r[1] == 0x16 && (mem_read32(ctx, ctx->r[0] + 0x74) || mem_read32(ctx, ctx->r[0] + 0x120C + 0x16 * 0x18)))
        opfg_link.event16++;
    TAIL_CALL(RECOMP_ORIGINAL(0x0043B1E8));
}

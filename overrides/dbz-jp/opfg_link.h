/* What the host and the hand-written functions of this library share: one struct, exported from the
   library as `opfg_link`. The host (Zakuro's core) finds it by name and reads and writes it between
   frames; the functions in opfg_net.c read and write it while the game runs. It is host memory: it is
   not part of a save state or a checkpoint, so the host sets it again after loading one, and the
   counters also count frames the host took back and ran again.

   With every field the host writes at 0 the library behaves like one without these files, as long as
   the game is not in a network mode (4 or 5). The mirror of this struct on the Rust side is `GameLink`
   in zakuro-core's rollback/link.rs: change both together and raise `version`. */
#ifndef OPFG_LINK_H
#define OPFG_LINK_H

#include <stdint.h>

#define OPFG_LINK_VERSION 4

/* A team as the game's own network header carries it: fighter ids (0xFFFF none; 500 and up are this game's,
   200 + n is fighter n of the other game), a value per fighter (the colour), assist ids, a value per assist. */
struct opfg_team {
    uint32_t fighters[3];
    uint32_t colours[3];
    uint32_t assists[4];
    uint32_t assist_values[4];
};

struct opfg_link {
    uint32_t version;    /* library: OPFG_LINK_VERSION */

    /* host -> game */
    uint32_t net;        /* 1: the next stage select that ends in a choice starts a mode 5 fight */
    uint32_t side;       /* which side the local player is in that fight (the game's role), 0 or 1 */
    uint32_t seed[2][2]; /* [round record][random stream]: the seeds of that fight, written into the game when
                            it starts the fight and again when the battle scene leaves its wait */
    uint32_t round_time; /* seconds on the round clock, 0: 99 */
    uint32_t rounds;     /* not used: a versus match of this game is one round (the rules decide it at the first
                            round's end in every versus mode) */
    uint32_t teams;      /* 1: `team` and `stage` replace what the menus chose */
    struct opfg_team team[2];
    uint32_t stage;
    uint32_t ready;      /* 1: the battle scene may leave its wait and start the fight */
    uint32_t hold;       /* 1: the fight does not advance this pass */
    uint32_t quiet;      /* 1: this pass does not draw (a frame run again); 2: every drawing module skips */
    uint32_t input[2];   /* the 16-bit word of each side for this pass */

    /* game -> host */
    uint32_t started;    /* fights started through `net` */
    uint32_t waiting;    /* passes the battle scene spent in its wait since the fight was loaded */
    uint32_t sent;       /* the word the game encoded from the local pad this pass */
    uint32_t sent_side;
    uint32_t sends;      /* how often the game handed out a local word */
    uint32_t gets[2];    /* how often the game asked for each side's word */
    uint32_t results;    /* result screens that came up in a network mode */
    uint32_t winner;     /* the fight's winner as the object manager has it, read every frame of a fight: 0, 1,
                            0xFFFFFFFF while it is on; anything else once it is over is a draw */
    uint32_t exits;      /* result screens left in a network mode: the game is in versus CPU's menus from there */
    uint32_t at_stage;   /* stage selects that came up */
    struct opfg_team pick; /* the first team of the fight setup when the last of them came up: the player's choice */
    uint32_t skipped;    /* passes run without the game's drawing (`quiet`) */
    uint32_t kept16;     /* not used since round 5 (was: passes drawn although `quiet`, for script event 0x16) */
    uint32_t event16;    /* script event 0x16 raised on an object that has a native hook or a handler for it */
    uint32_t problem;    /* not 0: the start could not be done, see opfg_net.c */
};

/* Also exported: `opfg_sim`, a string naming the memory that is the fight's simulation, as
   `name=address[>offset...]:length;...` (a>b>c reads the pointer at a, adds b, reads again, adds c). The
   host hashes these blocks to compare two consoles. */

#endif

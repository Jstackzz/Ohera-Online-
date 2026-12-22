/* One Piece: Great Pirate Colosseum 1.1.0 (op-jp): the stages of a cross battle beyond the game's six
   (docs\engine\CROSS.md, "The stages of a cross battle"; round 30). Shared by opfg_stages.c and opfg_net.c.

   The game numbers a cross battle's stages 0 to 5 in a table of their own (0x00522BC4: three of One Piece's,
   three of Dragon Ball's from the update) and reads past that table for a higher number, a file that is not a
   stage: the load never ends. So the game never sees a higher number. A cross battle's stage as the players
   chose it is a byte of ours, and the game's own number is one of its six that stands in for it (its music, and
   whatever else goes by the number); only the file that is loaded is the chosen stage's.

   Our numbers: 0 to 5 the game's six; 6 to 17 One Piece's other twelve, in the order of its own list; 18 to 30
   Dragon Ball's other thirteen, in the order of that game's list. The files of the last thirteen are in no file
   of One Piece's: a player who owns Dragon Ball has them in the mods folder (tools\formats\cross_cards.py), and
   the core lets a match be played there only when both sides have them (Zakuro, rollback\net.rs). */
#ifndef OPFG_STAGES_H
#define OPFG_STAGES_H

#define CROSS_STAGE 0x0070AFE8u /* our byte: a cross battle's stage + 1, 0 for none. In the unused end of the
                                   page the program's BSS ends in, as CROSS_SELECT (opfg_menu.c) */
#define CROSS_OWN   6u          /* the game's six */
#define CROSS_OP    12u         /* One Piece's others */
#define CROSS_DB    13u         /* Dragon Ball's others */

/* One Piece's others by their place in the program's table of its own stages (0x00522B7C); places 4, 7 and 11
   are among the six */
static const uint8_t opfg_op_stage[CROSS_OP] = { 0, 1, 2, 3, 5, 6, 8, 9, 10, 12, 13, 14 };

/* The one of the game's six that stands in: for One Piece's others its second or third (One Piece's, from the
   game's own files, and not the first, which has objects of its own), for Dragon Ball's others one of
   Dragon Ball's three */
static inline uint32_t opfg_stage_in_game(uint32_t stage) {
    if (stage < CROSS_OWN)
        return stage;
    if (stage < CROSS_OWN + CROSS_OP)
        return 1 + (stage - CROSS_OWN) % 2;
    return 3 + (stage - CROSS_OWN - CROSS_OP) % 3;
}

#endif

/* The XU316's side of things, without pins or threads: its end of the link, and the codec's number format.
 * The link runs on tile 0 and the sound on tile 1, so nothing here is shared between the two halves. */
#ifndef CHIP_H
#define CHIP_H
#include "engine.h"
#include "link.h"
#define CHIP_MSGS (LINK_MSGS + 1)
#define CHIP_PATIENCE 250                        /* ms without a good frame before held notes are let go */
#define SLOTS 8                                  /* per sample on each codec data line, 32 bits each */

typedef struct { link_t link; int silent; bool clocks, let_go; } chip_t;

void chip_init(chip_t *c);
void chip_clocks(chip_t *c, bool running);                                           /* the codec's clocks started or stopped */
void chip_reply(chip_t *c, uint8_t out[LINK_BYTES]);                                 /* prepare before the panel starts a frame */
int chip_receive(chip_t *c, const uint8_t in[LINK_BYTES], msg_t out[CHIP_MSGS]);     /* messages for the engine */
int chip_idle(chip_t *c, int ms, msg_t out[1]);                                      /* call now and then, also when frames stop */

void slots_to_sound(const int32_t in[BLOCK][SLOTS], float out[SOUND_IN][BLOCK]);
void sound_to_slots(const float in[SOUND_OUT][BLOCK], int32_t out[BLOCK][SLOTS]);
#endif

/* Decides when the sound chip may run and when the output relays may open. The volume chip wakes at full volume and the
 * codec thumps while it starts, so the sockets stay grounded until every step below has been confirmed. */
#ifndef POWER_H
#define POWER_H
#include <stdbool.h>

enum { PW_WAIT_POWER, PW_WAIT_CHIP, PW_WAIT_CLOCKS, PW_CODEC_WAKE, PW_CODEC_SETUP, PW_SETTLE, PW_ON };
typedef struct { bool power_good, volume_set, link_alive, clocks_ok, codec_set; } power_in_t;
typedef struct {
    int state, ms;
    bool chip_reset, codec_run, unmute;      /* pin levels: hold the XU316 in reset, let the codec run, open the relays */
    bool set_volume, set_codec;              /* please do this over I2C and report it in the next power_in_t */
    int retries;
} power_t;

void power_init(power_t *p);
void power_step(power_t *p, const power_in_t *in, int ms);
const char *power_text(const power_t *p);
#endif

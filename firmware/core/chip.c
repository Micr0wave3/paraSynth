#include "chip.h"

static void report(chip_t *c) { link_send(&c->link, MSG_CLOCKS_OK, 0, c->clocks); }

void chip_init(chip_t *c) {
    *c = (chip_t){.let_go = true};
    link_init(&c->link);
}

void chip_clocks(chip_t *c, bool running) {
    if (running == c->clocks) return;
    c->clocks = running;
    report(c);
}

void chip_reply(chip_t *c, uint8_t out[LINK_BYTES]) { link_build(&c->link, out); }

int chip_receive(chip_t *c, const uint8_t in[LINK_BYTES], msg_t out[CHIP_MSGS]) {
    int extra = 0, n = link_receive(&c->link, in, out + 1);
    if (n < 0) return 0;
    c->silent = 0;
    c->let_go = false;
    if (c->link.peer_restarted) {                /* it has forgotten which keys were down, and that the clocks run */
        c->link.peer_restarted = false;
        out[0] = (msg_t){MSG_ALL_OFF, 0, 0};
        extra = 1;
        report(c);
    }
    if (!extra) for (int i = 0; i < n; i++) out[i] = out[i + 1];
    return n + extra;
}

int chip_idle(chip_t *c, int ms, msg_t out[1]) {
    if (c->let_go || (c->silent += ms) < CHIP_PATIENCE) return 0;
    c->let_go = true;
    out[0] = (msg_t){MSG_ALL_OFF, 0, 0};
    return 1;
}

void slots_to_sound(const int32_t in[BLOCK][SLOTS], float out[SOUND_IN][BLOCK]) {
    for (int s = 0; s < SOUND_IN; s++) for (int i = 0; i < BLOCK; i++) out[s][i] = (float)in[i][s] * (1 / 2147483648.0f);
}

void sound_to_slots(const float in[SOUND_OUT][BLOCK], int32_t out[BLOCK][SLOTS]) {
    for (int s = 0; s < SOUND_OUT; s++) for (int i = 0; i < BLOCK; i++) {
        float x = in[s][i];
        if (x > 1) x = 1;
        if (x < -1) x = -1;
        out[i][s] = x == x ? (int32_t)(x * 8388607.0f + (x < 0 ? -0.5f : 0.5f)) * 256 : 0;      /* the codec takes 24 bits; not-a-number is silence */
    }
}

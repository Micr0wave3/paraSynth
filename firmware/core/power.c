#include "power.h"

void power_init(power_t *p) { *p = (power_t){.state = PW_WAIT_POWER, .chip_reset = true}; }

static void go(power_t *p, int state) { p->state = state; p->ms = 0; }

void power_step(power_t *p, const power_in_t *in, int ms) {
    p->ms += ms;
    p->set_volume = p->set_codec = false;

    /* fall back as far as the fault requires, before anything else */
    if (!in->power_good) go(p, PW_WAIT_POWER);
    else if (p->state > PW_WAIT_CHIP && !in->link_alive) go(p, PW_WAIT_CHIP);
    else if (p->state > PW_WAIT_CLOCKS && !in->clocks_ok) go(p, PW_WAIT_CLOCKS);
    else if (p->state > PW_CODEC_SETUP && !in->codec_set) go(p, PW_CODEC_SETUP);

    switch (p->state) {
    case PW_WAIT_POWER:
        p->retries = 0;
        if (in->power_good && p->ms >= 200) go(p, PW_WAIT_CHIP);
        break;
    case PW_WAIT_CHIP:
        if (in->link_alive) go(p, PW_WAIT_CLOCKS);
        else if (p->ms >= 4000) { p->retries++; go(p, PW_WAIT_CHIP); }
        break;
    case PW_WAIT_CLOCKS:
        if (in->clocks_ok) go(p, PW_CODEC_WAKE);
        break;
    case PW_CODEC_WAKE:                      /* the codec needs 3846 clocks (0.16 ms) after reset before it listens */
        if (p->ms >= 10) go(p, PW_CODEC_SETUP);
        break;
    case PW_CODEC_SETUP:
        if (in->codec_set && in->volume_set) go(p, PW_SETTLE);
        else p->set_codec = !in->codec_set;
        break;
    case PW_SETTLE:                          /* let the coupling capacitors charge behind the closed relays */
        if (p->ms >= 500) go(p, PW_ON);
        break;
    }
    p->set_volume = in->power_good && !in->volume_set;
    p->chip_reset = p->state == PW_WAIT_POWER || (p->state == PW_WAIT_CHIP && p->retries && p->ms < 10);
    p->codec_run = p->state >= PW_CODEC_WAKE;
    p->unmute = p->state == PW_ON && in->volume_set;
}

const char *power_text(const power_t *p) {
    switch (p->state) {
    case PW_WAIT_POWER: return "Waiting for +-12 V";
    case PW_WAIT_CHIP: return p->retries ? "Sound chip silent" : "Starting sound chip";
    case PW_WAIT_CLOCKS: return "No audio clock";
    case PW_CODEC_WAKE:
    case PW_CODEC_SETUP: return p->ms > 100 ? "Codec not answering" : "Starting codec";
    case PW_SETTLE: return "Almost ready";
    default: return "Ready";
    }
}

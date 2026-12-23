#include "panel.h"
#include <stdlib.h>
#include <string.h>

void panel_init(panel_t *p) {
    memset(p, 0, sizeof *p);
    for (int i = 0; i < P_KNOBS; i++) p->smooth[i] = p->sent[i] = -1;
}

int panel_chain(panel_t *p, const uint8_t chain[CHAIN_BYTES], panel_event_t *out) {
    static const uint8_t position[4] = {0, 1, 3, 2};         /* A + 2B, in the order a right turn passes through them */
    uint8_t enc[6] = {0};
    int n = 0;
    for (int i = 0; i < CHAIN_BITS; i++) {
        int c = chain_map[i], closed = !(chain[i / 8] >> (7 - i % 8) & 1);
        if (c < 0) continue;
        if (c >= CHAIN_ENC) { enc[(c - CHAIN_ENC) / 2] |= (uint8_t)(closed << (c & 1)); continue; }
        if (closed == p->down[c]) { p->change[c] = 0; continue; }
        if (++p->change[c] < DEBOUNCE_SCANS) continue;
        p->change[c] = 0;
        p->down[c] = (uint8_t)closed;
        out[n++] = (panel_event_t){closed ? EV_PRESS : EV_RELEASE, (uint8_t)c, 0};
    }
    for (int e = 0; e < 6; e++) {
        int step = (position[enc[e]] - position[p->enc[e]]) & 3;
        p->enc[e] = enc[e];
        if (!p->started || step == 0) continue;
        p->enc_sum[e] = (int8_t)(p->enc_sum[e] + (step == 1 ? 1 : step == 3 ? -1 : 0));
        if (enc[e] == 0 || enc[e] == 3) {                    /* the shaft rests with both contacts open or both closed */
            if (abs(p->enc_sum[e]) >= ENC_STEPS_PER_CLICK) out[n++] = (panel_event_t){EV_TURN, (uint8_t)e, p->enc_sum[e] > 0 ? 1 : -1};
            p->enc_sum[e] = 0;
        }
    }
    p->started = true;
    return n;
}

bool panel_knob(panel_t *p, int board, int channel, uint16_t raw12, panel_event_t *out) {
    if (channel == KNOB_CH_ZERO) p->zero[board] = raw12;
    if (channel == KNOB_CH_FULL) p->full[board] = raw12;
    int k = knob_map[board][channel], span = p->full[board] - p->zero[board];
    if (k < 0 || span < 2000) return false;
    int32_t x = (raw12 - p->zero[board]) * 65535 / span;
    x = (x - 200) * 655 / 651;                               /* a little beyond each end, so both ends are reached exactly */
    if (p->smooth[k] < 0 || abs(x - p->smooth[k]) > 2000) p->smooth[k] = x;
    else p->smooth[k] += (x - p->smooth[k]) / 4;
    int32_t v = p->smooth[k];
    if (v < 0) v = p->smooth[k] = 0;
    if (v > 65535) v = p->smooth[k] = 65535;
    if (p->sent[k] >= 0 && abs(v - p->sent[k]) < 48 && !((v == 0 || v == 65535) && v != p->sent[k])) return false;
    p->sent[k] = v;
    *out = (panel_event_t){EV_KNOB, (uint8_t)k, v};
    return true;
}

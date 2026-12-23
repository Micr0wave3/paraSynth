#include "link.h"
#include <string.h>

/* frame: 0 mark, 1 number (0 = nothing in it), 2 newest number received, 3 message count, 4..59 messages, 60 version, 61 spare, 62..63 checksum */
#define MARK 0xA5
#define VERSION 1

uint16_t link_crc(const uint8_t *data, int n) {
    uint16_t crc = 0xFFFF;
    while (n--) {
        crc ^= (uint16_t)(*data++ << 8);
        for (int i = 0; i < 8; i++) crc = (uint16_t)(crc & 0x8000 ? crc << 1 ^ 0x1021 : crc << 1);
    }
    return crc;
}

void link_init(link_t *l) {
    memset(l, 0, sizeof *l);
    l->bad = LINK_DEAD;
}

bool link_alive(const link_t *l) { return l->bad < LINK_DEAD; }

bool link_send(link_t *l, uint8_t type, uint8_t index, uint16_t value) {
    if (type == MSG_PARAM || type == MSG_BEND || type == MSG_PEAK) {
        /* replace an older value still waiting, but never across a message of another kind: order matters to notes */
        for (int i = l->count - 1; i >= 0; i--) {
            msg_t *m = &l->queue[(l->head + i) % LINK_QUEUE];
            if (m->type != MSG_PARAM && m->type != MSG_BEND && m->type != MSG_PEAK) break;
            if (m->type == type && m->index == index) { m->value = value; return true; }
        }
    }
    if (l->count == LINK_QUEUE) return false;
    l->queue[(l->head + l->count++) % LINK_QUEUE] = (msg_t){type, index, value};
    return true;
}

void link_build(link_t *l, uint8_t out[LINK_BYTES]) {
    uint8_t *f = l->frame;
    if (!l->pending) {
        memset(f, 0, LINK_BYTES);
        f[0] = MARK;
        f[60] = VERSION;
        int n = l->count < LINK_MSGS ? l->count : LINK_MSGS;
        if (n) {
            l->tx_seq = l->tx_seq == 255 ? 1 : (uint8_t)(l->tx_seq + 1);
            f[1] = l->tx_seq;
            f[3] = (uint8_t)n;
            for (int i = 0; i < n; i++) {
                const msg_t *m = &l->queue[l->head];
                l->head = (uint16_t)((l->head + 1) % LINK_QUEUE);
                l->count--;
                uint8_t *p = f + 4 + 4 * i;
                p[0] = m->type; p[1] = m->index; p[2] = (uint8_t)(m->value >> 8); p[3] = (uint8_t)m->value;
            }
            l->pending = true;
        }
    }
    f[2] = l->rx_seq;
    uint16_t crc = link_crc(f, 62);
    f[62] = (uint8_t)(crc >> 8); f[63] = (uint8_t)crc;
    memcpy(out, f, LINK_BYTES);
}

int link_receive(link_t *l, const uint8_t in[LINK_BYTES], msg_t out[LINK_MSGS]) {
    if (in[0] != MARK || in[60] != VERSION || in[3] > LINK_MSGS || link_crc(in, 62) != (in[62] << 8 | in[63])) {
        if (l->bad < LINK_DEAD) l->bad++;
        return -1;
    }
    l->bad = 0;
    if (in[2] == 0 && l->confirmed) {
        l->peer_restarted = true;
        l->confirmed = false;
        l->rx_seq = 0;
    }
    if (in[2]) l->confirmed = true;
    if (l->pending && in[2] == l->tx_seq) l->pending = false;
    if (in[1] == 0 || in[1] == l->rx_seq) return 0;
    l->rx_seq = in[1];
    for (int i = 0; i < in[3]; i++) {
        const uint8_t *p = in + 4 + 4 * i;
        out[i] = (msg_t){p[0], p[1], (uint16_t)(p[2] << 8 | p[3])};
    }
    return in[3];
}

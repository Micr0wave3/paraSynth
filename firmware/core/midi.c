#include "midi.h"

bool midi_byte(midi_t *m, uint8_t b, midi_msg_t *out) {
    if (b >= 0xF8) { *out = (midi_msg_t){b, 0, 0}; return true; }        /* clock and friends may arrive anywhere */
    if (b & 0x80) {
        m->have_d1 = false;
        m->status = b == 0xF7 || b == 0xF4 || b == 0xF5 || b == 0xF6 ? 0 : b;
        if (b == 0xF6) { *out = (midi_msg_t){b, 0, 0}; return true; }
        return false;
    }
    uint8_t s = m->status;
    if (s == 0 || s == 0xF0) return false;
    bool one = (s & 0xE0) == 0xC0 || s == 0xF1 || s == 0xF3;             /* program, channel pressure, time code, song select */
    if (!one && !m->have_d1) { m->d1 = b; m->have_d1 = true; return false; }
    *out = one ? (midi_msg_t){s, b, 0} : (midi_msg_t){s, m->d1, b};
    m->have_d1 = false;
    if (s >= 0xF0) m->status = 0;
    return true;
}

#include "seq.h"
#include <string.h>

void seq_init(seq_t *s) {
    memset(s, 0, sizeof *s);
    s->random = 1;
    for (int t = 0; t < TRACKS; t++) {
        s->track[t].length = 16;
        for (int i = 0; i < STEPS; i++) s->track[t].step[i] = (step_t){.note = 60, .velocity = 100, .gate = 12, .chance = 100, .repeats = 1};
    }
}

void seq_start(seq_t *s) { s->playing = true; s->tick = 0; memset(s->skip, 0, sizeof s->skip); }

static int unlock(seq_t *s, int t, seq_event_t *out) {
    int n = 0;
    for (int i = 0; i < s->now[t].locks; i++) out[n++] = (seq_event_t){SEQ_UNLOCK, (uint8_t)t, s->now[t].lock_param[i], 0};
    s->now[t].locks = 0;
    return n;
}

static int note_off(seq_t *s, int t, seq_event_t *out) {
    if (!s->now[t].sounding) return 0;
    s->now[t].sounding = false;
    *out = (seq_event_t){SEQ_OFF, (uint8_t)t, s->now[t].note, 0};
    return 1;
}

int seq_stop(seq_t *s, seq_event_t *out) {
    int n = 0;
    s->playing = false;
    for (int t = 0; t < TRACKS; t++) { n += note_off(s, t, out + n); n += unlock(s, t, out + n); }
    return n;
}

int seq_tick(seq_t *s, seq_event_t *out) {
    int n = 0;
    if (!s->playing) return 0;
    for (int t = 0; t < TRACKS; t++) {
        uint32_t index = s->tick / STEP_TICKS % s->track[t].length, sub = s->tick % STEP_TICKS;
        const step_t *st = &s->track[t].step[index];
        if (sub == 0) {
            s->random = s->random * 1664525 + 1013904223;
            s->now[t].chosen = st->on && (s->random >> 16) % 100 < st->chance && s->skip[t] != index + 1;
            s->skip[t] = 0;
            n += unlock(s, t, out + n);
            s->now[t].locks = st->locks;
            for (int i = 0; i < st->locks; i++) {
                s->now[t].lock_param[i] = st->lock_param[i];
                out[n++] = (seq_event_t){SEQ_LOCK, (uint8_t)t, st->lock_param[i], st->lock_value[i]};
            }
        }
        uint32_t gap = STEP_TICKS / st->repeats;
        bool start = s->now[t].chosen && st->on && sub % gap == 0;
        if (start || s->tick >= s->now[t].off) n += note_off(s, t, out + n);
        if (start) {
            uint32_t gate = st->gate ? st->gate : 1;
            if (st->repeats > 1 && gate > gap) gate = gap;
            s->now[t].sounding = true;
            s->now[t].note = st->note;
            s->now[t].off = s->tick + gate;
            out[n++] = (seq_event_t){SEQ_ON, (uint8_t)t, st->note, st->velocity};
        }
    }
    s->tick++;
    return n;
}

int seq_position(const seq_t *s, int track) { return s->tick ? (int)((s->tick - 1) / STEP_TICKS % s->track[track].length) : 0; }

bool seq_lock(step_t *st, int param, uint16_t value) {
    int i = 0;
    while (i < st->locks && st->lock_param[i] != param) i++;
    if (i == STEP_LOCKS) return false;
    if (i == st->locks) st->locks++;
    st->lock_param[i] = (uint8_t)param;
    st->lock_value[i] = value;
    return true;
}

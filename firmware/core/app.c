#include "app.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "chips.h"
#include "cv.h"

#define NEAR_ENOUGH 655                                      /* 1% of a turn */

static void send_param(app_t *a, int track, int p, uint16_t value) { link_send(a->link, MSG_PARAM, (uint8_t)(track << 6 | p), value); }

static void set_param(app_t *a, int track, int p, uint16_t value) {
    a->patch[track][p] = value;
    send_param(a, track, p, value);
}

static void note_on(app_t *a, int track, int note, int velocity) {
    int v = alloc_on(&a->alloc, track, note);
    link_send(a->link, MSG_NOTE_ON, (uint8_t)(track << 4 | v), (uint16_t)(note << 8 | velocity));
    if (track == 0) {                                        /* the pitch and gate sockets follow track 1 */
        a->cv_note = (uint8_t)note;
        a->pitch_cv = (float)(note - 60) / 12;
        a->gate = true;
    }
}

static void release(app_t *a, uint8_t voices) {
    for (int v = 0; v < VOICES; v++) if (voices >> v & 1) link_send(a->link, MSG_NOTE_OFF, (uint8_t)v, 0);
}

static void note_off(app_t *a, int track, int note) {
    release(a, alloc_off(&a->alloc, track, note));
    if (track == 0 && note == a->cv_note) a->gate = false;
}

static void sequencer(app_t *a, const seq_event_t *e, int n) {
    for (; n--; e++) {
        if (e->kind == SEQ_ON) note_on(a, e->track, e->a, e->b);
        if (e->kind == SEQ_OFF) note_off(a, e->track, e->a);
        if (e->kind == SEQ_LOCK) send_param(a, e->track, e->a, e->b);
        if (e->kind == SEQ_UNLOCK) send_param(a, e->track, e->a, a->patch[e->track][e->a]);
    }
}

static void stop(app_t *a) {
    seq_event_t ev[SEQ_MAX_EVENTS];
    sequencer(a, ev, seq_stop(&a->seq, ev));
    a->clock_out = false;
}

void app_init(app_t *a, link_t *link) {
    memset(a, 0, sizeof *a);
    a->link = link;
    a->bpm = 120;
    a->shown = -1;
    a->volume_db = volume_knob_db(0);                        /* silent until the volume knob has been read */
    a->resend = TRACKS * P_COUNT;
    seq_init(&a->seq);
    tempo_set(&a->tempo, a->bpm);
    for (int t = 0; t < TRACKS; t++) for (int p = 0; p < P_COUNT; p++) a->patch[t][p] = param_default(p);
    for (int p = 0; p < P_KNOBS; p++) a->knob_at[p] = -1;
}

static bool is_near(int32_t x, int32_t y) { return abs(x - y) <= NEAR_ENOUGH; }

static void knob(app_t *a, int p, int32_t value) {
    int32_t before = a->knob_at[p], stored = a->patch[a->track][p];
    a->knob_at[p] = value;
    a->shown = p;
    if (p == P_VOLUME) { a->volume_db = volume_knob_db((float)value / 65535); a->patch[a->track][p] = (uint16_t)value; a->knob_live[p] = true; return; }
    if (before < 0) {                                        /* first reading after power-up */
        for (int t = 0; t < TRACKS; t++) set_param(a, t, p, (uint16_t)value);
        a->knob_live[p] = true;
        return;
    }
    if (a->held) {                                           /* a held step keeps this position for itself */
        for (int i = 0; i < 16; i++) if (a->held >> i & 1) seq_lock(&a->seq.track[a->track].step[a->page * 16 + i], p, (uint16_t)value);
        a->used |= a->held;
        a->knob_live[p] = is_near(value, stored);
        return;
    }
    if (a->knob_jump || is_near(value, stored) || (before < stored) != (value < stored)) a->knob_live[p] = true;
    if (!a->knob_live[p]) return;
    set_param(a, a->track, p, (uint16_t)value);
    if (a->record && a->seq.playing) seq_lock(&a->seq.track[a->track].step[seq_position(&a->seq, a->track)], p, (uint16_t)value);
}

static uint8_t limit(int x, int low, int high) { return (uint8_t)(x < low ? low : x > high ? high : x); }

static void turn(app_t *a, int enc, int by) {
    seq_track_t *t = &a->seq.track[a->track];
    if (enc == 0) {
        a->bpm += (float)by * (a->shift ? 0.1f : 1.0f);
        if (a->bpm < 20) a->bpm = 20;
        if (a->bpm > 300) a->bpm = 300;
        tempo_set(&a->tempo, a->bpm);
    }
    if (enc == 1) t->length = limit(t->length + by, 1, STEPS);
    for (int i = 0; i < 16 && enc >= 2; i++) {
        step_t *s = &t->step[a->page * 16 + i];
        if (!(a->held >> i & 1)) continue;
        if (enc == 2) s->note = limit(s->note + by, 0, 127);
        if (enc == 3) s->velocity = limit(s->velocity + by, 1, 127);
        if (enc == 4) s->chance = limit(s->chance + 5 * by, 0, 100);
        if (enc == 5) s->repeats = limit(s->repeats + by, 1, 4);
        s->on = 1;
        a->used |= (uint16_t)(1 << i);
    }
}

static void press(app_t *a, int b) {
    if (b <= BTN_STEP_16) { a->held |= (uint16_t)(1 << b); a->used &= (uint16_t)~(1 << b); return; }
    if (b >= BTN_TRACK_1 && b <= BTN_TRACK_4) {
        a->track = (uint8_t)(b - BTN_TRACK_1);
        a->held = 0;
        for (int p = 0; p < P_KNOBS; p++) a->knob_live[p] = is_near(a->knob_at[p], a->patch[a->track][p]);
        return;
    }
    uint16_t *patch = a->patch[a->track];
    switch (b) {
    case BTN_FILTER_MODE: set_param(a, a->track, a->shown = P_F2_MODE, (uint16_t)((patch[P_F2_MODE] + 1) % F2_MODES)); break;
    case BTN_ROUTING: set_param(a, a->track, a->shown = P_ROUTING, (uint16_t)((patch[P_ROUTING] + 1) % ROUTES)); break;
    case BTN_PAGE: a->page = (uint8_t)((a->page + 1) * 16 < a->seq.track[a->track].length ? a->page + 1 : 0); a->held = 0; break;
    case BTN_PLAY: stop(a); seq_start(&a->seq); tempo_restart(&a->tempo); break;
    case BTN_STOP: stop(a); break;
    case BTN_RECORD: a->record = !a->record; break;
    case BTN_SHIFT: a->shift = true; break;
    }
}

void app_panel(app_t *a, const panel_event_t *e) {
    switch (e->kind) {
    case EV_KNOB: knob(a, e->index, e->value); break;
    case EV_TURN: turn(a, e->index, e->value); break;
    case EV_PRESS: press(a, e->index); break;
    case EV_RELEASE:
        if (e->index == BTN_SHIFT) a->shift = false;
        if (e->index <= BTN_STEP_16 && a->held >> e->index & 1) {
            step_t *s = &a->seq.track[a->track].step[a->page * 16 + e->index];
            a->held &= (uint16_t)~(1 << e->index);
            if (!(a->used >> e->index & 1)) s->on = !s->on;
        }
        break;
    }
}

static void played(app_t *a, int track, int note, int velocity) {
    if (velocity == 0) { note_off(a, track, note); return; }
    note_on(a, track, note, velocity);
    seq_track_t *t = &a->seq.track[a->track];
    if (track != a->track) return;
    for (int i = 0; i < 16; i++) {
        step_t *s = &t->step[a->page * 16 + i];
        if (!(a->held >> i & 1)) continue;
        s->note = (uint8_t)note; s->velocity = (uint8_t)velocity; s->on = 1;
        a->used |= (uint16_t)(1 << i);
    }
    if (a->record && a->seq.playing && !a->held && a->seq.tick) {
        int at = seq_position(&a->seq, track);
        if ((a->seq.tick - 1) % STEP_TICKS > STEP_TICKS / 2) {      /* played ahead of the next step: that is the one meant */
            at = (at + 1) % t->length;
            a->seq.skip[track] = (uint8_t)(at + 1);
        }
        step_t *s = &t->step[at];
        s->note = (uint8_t)note; s->velocity = (uint8_t)velocity; s->on = 1;
    }
}

void app_midi(app_t *a, midi_msg_t m) {
    int channel = m.status & 15, track = channel < TRACKS ? channel : a->track;      /* channels 1-4 are the tracks, the rest play the chosen one */
    switch (m.status & 0xF0) {
    case 0x90:
        if (channel >= TRACKS && m.d2) a->key_track[m.d1 & 127] = a->track;
        /* fall through */
    case 0x80:
        if (channel >= TRACKS) track = a->key_track[m.d1 & 127];                     /* a key ends on the track it began on */
        played(a, track, m.d1 & 127, (m.status & 0xF0) == 0x90 ? m.d2 & 127 : 0);
        break;
    case 0xB0:
        if (m.d1 == 64) release(a, alloc_sustain(&a->alloc, track, m.d2 >= 64));
        if (m.d1 == 120 || m.d1 == 123) { release(a, alloc_all_off(&a->alloc, track)); if (track == 0) a->gate = false; }
        break;
    case 0xE0:
        link_send(a->link, MSG_BEND, (uint8_t)track, (uint16_t)(m.d2 << 7 | m.d1));
        break;
    case 0xF0:
        if (m.status == 0xF8) tempo_pulse(&a->tempo, 4);
        if (m.status == 0xFA) { stop(a); seq_start(&a->seq); tempo_wait(&a->tempo); }
        if (m.status == 0xFB) { a->seq.playing = true; tempo_wait(&a->tempo); }
        if (m.status == 0xFC) stop(a);
        break;
    }
}

void app_clock_in(app_t *a) { tempo_pulse(&a->tempo, STEP_TICKS); }

void app_sustain(app_t *a, bool down) {
    for (int t = 0; t < TRACKS; t++) if (!down || t == a->track) release(a, alloc_sustain(&a->alloc, t, down));
}

void app_resend(app_t *a) {
    a->resend = 0;
    alloc_all_off(&a->alloc, -1);
    a->gate = false;
}

void app_run(app_t *a, uint32_t us) {
    seq_event_t ev[SEQ_MAX_EVENTS];
    for (int n = tempo_run(&a->tempo, us); n > 0; n--) sequencer(a, ev, seq_tick(&a->seq, ev));
    a->clock_out = a->seq.playing && a->seq.tick && (a->seq.tick - 1) % STEP_TICKS < STEP_TICKS / 2;
    for (; a->resend < TRACKS * P_COUNT && a->link->count < LINK_QUEUE / 2; a->resend++) {
        int t = a->resend / P_COUNT, p = a->resend % P_COUNT;
        send_param(a, t, p, a->patch[t][p]);
    }
}

void app_lights(const app_t *a, uint8_t rgb[16][3]) {
    static const uint8_t colour[TRACKS][3] = {{40, 6, 0}, {0, 32, 8}, {0, 10, 48}, {30, 0, 30}};
    const seq_track_t *t = &a->seq.track[a->track];
    int now = a->seq.playing ? seq_position(&a->seq, a->track) : -1;
    memset(rgb, 0, 16 * 3);
    for (int i = 0; i < 16; i++) {
        int s = a->page * 16 + i;
        if (s < t->length) memset(rgb[i], 1, 3);
        if (t->step[s].on) memcpy(rgb[i], colour[a->track], 3);
        if (s == now || a->held >> i & 1) memset(rgb[i], 50, 3);
    }
}

void app_text(const app_t *a, int line, char out[TEXT_COLS + 1]) {
    static const char *const key[12] = {"C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"};
    const uint16_t *patch = a->patch[a->track];
    const seq_track_t *t = &a->seq.track[a->track];
    const size_t size = TEXT_COLS + 1;
    int p = a->shown;
    out[0] = 0;
    if (line == 0) snprintf(out, size, "T%d P%d/%d %.1f BPM %s%s", a->track + 1, a->page + 1, (t->length + 15) / 16, (double)tempo_bpm(&a->tempo), a->seq.playing ? "PLAY" : "STOP", a->record ? " REC" : "");
    if (line == 1 && p >= 0) {
        if (p == P_F2_MODE) snprintf(out, size, "Filter 2: %s", f2_mode_name[patch[p]]);
        else if (p == P_ROUTING) snprintf(out, size, "Filters: %s", route_name[patch[p]]);
        else snprintf(out, size, "%-14s%5d%%", param_name[p], (patch[p] * 100 + 32767) / 65535);
    }
    if (line == 2 && p >= 0 && p < P_KNOBS && !a->knob_live[p] && a->knob_at[p] >= 0)
        snprintf(out, size, "turn %s to take over", a->knob_at[p] < patch[p] ? "up" : "down");
    if (line == 3) {
        int i = 0;
        while (i < 16 && !(a->held >> i & 1)) i++;
        const step_t *s = &t->step[a->page * 16 + i % 16];
        if (i < 16) snprintf(out, size, "Step %d %s%d v%d %d%% x%d", a->page * 16 + i + 1, key[s->note % 12], s->note / 12 - 1, s->velocity, s->chance, s->repeats);
        else snprintf(out, size, "%d steps", t->length);
    }
}

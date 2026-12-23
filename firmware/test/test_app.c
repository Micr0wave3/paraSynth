#include "app.h"
#include "cv.h"
#define F2_MODES_TEST F2_MODES
#include "test.h"
static link_t l, far; static app_t a; static msg_t got[2000]; static int n;
static void collect(void) { uint8_t x[LINK_BYTES], y[LINK_BYTES]; msg_t m[LINK_MSGS]; n = 0; for (int i = 0; i < 60; i++) { link_build(&l, x); link_build(&far, y); link_receive(&l, y, m); int k = link_receive(&far, x, m); for (int j = 0; j < k; j++) got[n++] = m[j]; } }
static int find(int type, int index) { for (int i = n - 1; i >= 0; i--) if (got[i].type == type && got[i].index == index) return got[i].value; return -1; }
static int count(int type) { int c = 0; for (int i = 0; i < n; i++) c += got[i].type == type; return c; }
static void fresh(void) { link_init(&l); link_init(&far); app_init(&a, &l); collect(); }
static void ev(int kind, int index, int value) { panel_event_t e = {(uint8_t)kind, (uint8_t)index, value}; app_panel(&a, &e); }
static void tap(int b) { ev(EV_PRESS, b, 0); ev(EV_RELEASE, b, 0); }
static void midi(int s, int x, int y) { app_midi(&a, (midi_msg_t){(uint8_t)s, (uint8_t)x, (uint8_t)y}); }
static void ms(int t) { while (t--) app_run(&a, 1000); }
static const char *text(int i) { static char s[TEXT_COLS + 1]; memset(s, 'x', sizeof s); app_text(&a, i, s); CHECK(strlen(s) <= TEXT_COLS); return s; }
int main(void) {
    /* playing from a keyboard */
    fresh(); midi(0x90, 60, 100); collect(); EQ(count(MSG_NOTE_ON), 1); EQ(got[0].value, 60 << 8 | 100); CHECK(a.gate); NEAR(a.pitch_cv, 0, 1e-6); int v = got[0].index & 15;
    midi(0x90, 60, 0); collect(); EQ(count(MSG_NOTE_OFF), 1); EQ(got[0].index, v); CHECK(!a.gate);
    midi(0x92, 72, 9); collect(); EQ(got[0].index >> 4, 2); midi(0x82, 72, 0); midi(0xE1, 0x7F, 0x7F); collect(); EQ(find(MSG_BEND, 1), 16383);
    midi(0xB0, 64, 127); midi(0x90, 50, 1); midi(0x80, 50, 0); collect(); EQ(count(MSG_NOTE_OFF), 0); midi(0xB0, 64, 0); collect(); EQ(count(MSG_NOTE_OFF), 1);
    midi(0x90, 50, 1); midi(0xB0, 123, 0); collect(); EQ(count(MSG_NOTE_OFF), 1);
    /* the first reading of a knob is the truth, for every track */
    fresh(); ev(EV_KNOB, P_F1_CUTOFF, 1000); collect(); for (int t = 0; t < 4; t++) EQ(find(MSG_PARAM, t * 64 + P_F1_CUTOFF), 1000);
    /* then it belongs to the chosen track, and after changing track it waits until it passes that track's value */
    ev(EV_KNOB, P_F1_CUTOFF, 50000); collect(); EQ(find(MSG_PARAM, P_F1_CUTOFF), 50000); EQ(find(MSG_PARAM, 64 + P_F1_CUTOFF), -1);
    tap(BTN_TRACK_2); EQ(a.track, 1); ev(EV_KNOB, P_F1_CUTOFF, 40000); collect(); EQ(count(MSG_PARAM), 0); EQ(a.patch[1][P_F1_CUTOFF], 1000); CHECK(strstr(text(2), "turn") != NULL);
    ev(EV_KNOB, P_F1_CUTOFF, 900); collect(); EQ(find(MSG_PARAM, 64 + P_F1_CUTOFF), 900); ev(EV_KNOB, P_F1_CUTOFF, 30000); collect(); EQ(find(MSG_PARAM, 64 + P_F1_CUTOFF), 30000);
    tap(BTN_TRACK_1); a.knob_jump = true; ev(EV_KNOB, P_F1_CUTOFF, 100); collect(); EQ(find(MSG_PARAM, P_F1_CUTOFF), 100);
    /* volume is for the whole instrument */
    ev(EV_KNOB, P_VOLUME, 65535); NEAR(a.volume_db, 0, 0.01); ev(EV_KNOB, P_VOLUME, 0); CHECK(a.volume_db < -90); tap(BTN_TRACK_3); a.knob_jump = false; ev(EV_KNOB, P_VOLUME, 65535); NEAR(a.volume_db, 0, 0.01);
    /* mode buttons go round */
    fresh(); for (int i = 1; i <= F2_MODES_TEST; i++) { tap(BTN_FILTER_MODE); collect(); EQ(find(MSG_PARAM, P_F2_MODE), i % F2_MODES_TEST); } for (int i = 1; i <= ROUTES; i++) { tap(BTN_ROUTING); collect(); EQ(find(MSG_PARAM, P_ROUTING), i % ROUTES); }
    CHECK(strstr(text(1), route_name[0]) != NULL);
    /* steps: tap switches, hold and turn edits without switching */
    fresh(); tap(BTN_STEP_5); EQ(a.seq.track[0].step[4].on, 1); tap(BTN_STEP_5); EQ(a.seq.track[0].step[4].on, 0);
    ev(EV_PRESS, BTN_STEP_5, 0); ev(EV_TURN, 2, 1); ev(EV_TURN, 2, 1); ev(EV_TURN, 4, -1); ev(EV_TURN, 5, 1); ev(EV_RELEASE, BTN_STEP_5, 0); { step_t *s = &a.seq.track[0].step[4]; EQ(s->note, 62); EQ(s->on, 1); EQ(s->chance, 95); EQ(s->repeats, 2); }
    ev(EV_PRESS, BTN_STEP_5, 0); for (int i = 0; i < 300; i++) { ev(EV_TURN, 2, 1); ev(EV_TURN, 3, 1); ev(EV_TURN, 4, 1); ev(EV_TURN, 5, 1); } { step_t *s = &a.seq.track[0].step[4]; EQ(s->note, 127); EQ(s->velocity, 127); EQ(s->chance, 100); EQ(s->repeats, 4); }
    midi(0x90, 40, 80); EQ(a.seq.track[0].step[4].note, 40); EQ(a.seq.track[0].step[4].velocity, 80); ev(EV_KNOB, P_DRIVE, 5000); ev(EV_KNOB, P_DRIVE, 7000); EQ(a.seq.track[0].step[4].locks, 1); EQ(a.seq.track[0].step[4].lock_value[0], 7000); ev(EV_RELEASE, BTN_STEP_5, 0); EQ(a.seq.track[0].step[4].on, 1);
    midi(0x80, 40, 0);
    /* length and pages */
    fresh(); for (int i = 0; i < 20; i++) ev(EV_TURN, 1, 1); EQ(a.seq.track[0].length, 36); tap(BTN_PAGE); EQ(a.page, 1); tap(BTN_STEP_1); EQ(a.seq.track[0].step[16].on, 1); tap(BTN_PAGE); tap(BTN_PAGE); EQ(a.page, 0); for (int i = 0; i < 99; i++) ev(EV_TURN, 1, -1); EQ(a.seq.track[0].length, 1);
    /* the sequencer plays through the same voices, locks go out and come back */
    fresh(); ev(EV_KNOB, P_DRIVE, 100); tap(BTN_STEP_1); seq_lock(&a.seq.track[0].step[0], P_DRIVE, 60000); collect(); tap(BTN_PLAY); ms(20); collect(); EQ(count(MSG_NOTE_ON), 1); EQ(find(MSG_PARAM, P_DRIVE), 60000); CHECK(a.clock_out); CHECK(a.gate); ms(180); collect(); EQ(count(MSG_NOTE_OFF), 1); EQ(find(MSG_PARAM, P_DRIVE), 100); CHECK(!a.gate);
    ms(1850); tap(BTN_STOP); ms(10); collect(); EQ(count(MSG_NOTE_ON), 1); EQ(count(MSG_NOTE_OFF), 1); ms(3000); collect(); EQ(count(MSG_NOTE_ON), 0); CHECK(!a.clock_out);
    /* recording notes and knob moves */
    fresh(); ev(EV_KNOB, P_FM, 0); tap(BTN_RECORD); tap(BTN_PLAY); ms(130); midi(0x90, 65, 90); ev(EV_KNOB, P_FM, 30000); EQ(a.seq.track[0].step[1].on, 1); EQ(a.seq.track[0].step[1].note, 65); EQ(a.seq.track[0].step[1].lock_value[0], 30000); midi(0x80, 65, 0); ms(80); midi(0x90, 67, 90); EQ(a.seq.track[0].step[2].on, 1);
    ms(60); collect(); { int c = 0; for (int i = 0; i < n; i++) c += got[i].type == MSG_NOTE_ON && got[i].value >> 8 == 67; EQ(c, 1); }     /* a note played just before its step sounds once, not twice */
    ms(2000); collect(); { int c = 0; for (int i = 0; i < n; i++) c += got[i].type == MSG_NOTE_ON && got[i].value >> 8 == 67; EQ(c, 1); }   /* and plays the next time round */
    /* a knob swept quickly past the stored value takes over although no reading was near it */
    fresh(); ev(EV_KNOB, P_FM, 30000); tap(BTN_TRACK_2); ev(EV_KNOB, P_FM, 30000); tap(BTN_TRACK_1); ev(EV_KNOB, P_FM, 60000); tap(BTN_TRACK_2); collect(); ev(EV_KNOB, P_FM, 45000); collect(); EQ(count(MSG_PARAM), 0); ev(EV_KNOB, P_FM, 10000); collect(); EQ(find(MSG_PARAM, 64 + P_FM), 10000);
    /* changing track while a key is down does not leave its note hanging */
    fresh(); midi(0x99, 60, 100); tap(BTN_TRACK_4); collect(); midi(0x89, 60, 0); collect(); EQ(count(MSG_NOTE_OFF), 1);
    /* outside clock and transport */
    fresh(); tap(BTN_STEP_1); midi(0xFA, 0, 0); for (int i = 0; i < 96; i++) { midi(0xF8, 0, 0); ms(20); } collect(); EQ(count(MSG_NOTE_ON), 1); midi(0xF8, 0, 0); ms(1); collect(); EQ(count(MSG_NOTE_ON), 1); midi(0xFC, 0, 0); CHECK(!a.seq.playing);
    ev(EV_TURN, 0, 1); NEAR(a.bpm, 121, 0.01); ev(EV_PRESS, BTN_SHIFT, 0); ev(EV_TURN, 0, 1); NEAR(a.bpm, 121.1, 0.01); for (int i = 0; i < 5000; i++) ev(EV_TURN, 0, -1); NEAR(a.bpm, 20, 0.01);
    /* lights and text */
    fresh(); tap(BTN_STEP_3); { uint8_t c[16][3]; app_lights(&a, c); CHECK(c[2][0] + c[2][1] + c[2][2] > c[3][0] + c[3][1] + c[3][2]); int sum = 0; for (int i = 0; i < 16; i++) for (int j = 0; j < 3; j++) sum += c[i][j]; CHECK(sum < 16 * 255 * 3 / 4); }
    for (int p = 0; p < P_COUNT; p++) { a.shown = p; for (int i = 0; i < TEXT_LINES; i++) text(i); } a.bpm = 300; a.seq.playing = a.record = true; text(0);
    /* the sound chip restarted: everything it needs is sent again, even with a full queue in between */
    fresh(); ev(EV_KNOB, P_GLIDE, 4321); collect(); midi(0x90, 60, 1); collect(); app_resend(&a); { int seen[256] = {0}; for (int i = 0; i < 40; i++) { ms(5); collect(); for (int j = 0; j < n; j++) if (got[j].type == MSG_PARAM) seen[got[j].index] = 1; } int c = 0; for (int i = 0; i < 256; i++) c += seen[i]; EQ(c, 4 * P_COUNT); }
    return DONE();
}

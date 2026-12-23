#include "panel.h"
#include "test.h"
static panel_t p;
static panel_event_t ev[PANEL_MAX_EVENTS];
static uint8_t chain[CHAIN_BYTES];
static void set(int code, int closed) {
    for (int i = 0; i < CHAIN_BITS; i++) if (chain_map[i] == code) { if (closed) chain[i / 8] &= ~(0x80 >> i % 8); else chain[i / 8] |= 0x80 >> i % 8; }
}
static void fresh(void) { panel_init(&p); memset(chain, 0xFF, sizeof chain); panel_chain(&p, chain, ev); }
static int run(int scans) { int n = 0; for (int i = 0; i < scans; i++) n += panel_chain(&p, chain, ev + n); return n; }
static int turn(int enc, const char *path) {
    int sum = 0;
    for (; *path; path++) {
        set(CHAIN_ENC + 2 * enc, *path == '1' || *path == '3'); set(CHAIN_ENC + 2 * enc + 1, *path == '2' || *path == '3');
        int n = run(1); for (int i = 0; i < n; i++) { EQ(ev[i].kind, EV_TURN); EQ(ev[i].index, enc); sum += ev[i].value; }
    }
    return sum;
}
static int knob(int raw, panel_event_t *e) { return panel_knob(&p, 0, 0, (uint16_t)raw, e); }
int main(void) {
    fresh(); EQ(run(50), 0);
    for (int b = 0; b < BTN_COUNT; b++) {           /* every button is reachable and reports itself, once */
        fresh(); set(b, 1); EQ(run(50), 1); EQ(ev[0].kind, EV_PRESS); EQ(ev[0].index, b);
        set(b, 0); EQ(run(50), 1); EQ(ev[0].kind, EV_RELEASE); EQ(ev[0].index, b);
    }
    { fresh(); int n = 0; for (int i = 0; i < 20; i++) { set(BTN_PLAY, i & 1); n += run(1); } EQ(n, 0); set(BTN_PLAY, 1); EQ(run(20), 1); }   /* bounce */
    { fresh(); set(BTN_STEP_1, 1); set(BTN_SHIFT, 1); EQ(run(10), 2); }                      /* two at once */
    /* encoders: A closes first when turned right. Two contact changes are one click */
    for (int e = 0; e < 6; e++) { fresh(); EQ(turn(e, "13201320"), 4); EQ(turn(e, "23102310"), -4); }
    fresh(); EQ(turn(0, "1010101010"), 0);           /* a chattering contact goes nowhere */
    fresh(); EQ(turn(0, "13"), 1); EQ(turn(0, "10"), -1);
    { panel_init(&p); memset(chain, 0xFF, sizeof chain); set(CHAIN_ENC, 1); set(CHAIN_ENC + 1, 1); EQ(run(10), 0); }      /* resting on the other click at power-up */
    /* knobs: scaled by the board's own zero and full readings */
    panel_event_t e; fresh();
    CHECK(!panel_knob(&p, 0, KNOB_CH_ZERO, 20, &e)); CHECK(!panel_knob(&p, 0, KNOB_CH_FULL, 4000, &e));
    CHECK(knob(2010, &e)); EQ(e.kind, EV_KNOB); EQ(e.index, P_A_COARSE); NEAR(e.value, 32768, 40);
    { int n = 0; for (int i = 0; i < 500; i++) n += knob(2010 + (i % 3) - 1, &e); EQ(n, 0); }                             /* noise is quiet */
    { int last = 0; for (int i = 0; i < 30; i++) if (knob(4000, &e)) last = e.value; EQ(last, 65535); }                   /* reaches both ends exactly */
    { int last = 1; for (int i = 0; i < 30; i++) if (knob(20, &e)) last = e.value; EQ(last, 0); }
    { int last = 0; for (int i = 0; i < 40; i++) if (knob(1000 + i * 4, &e)) { CHECK(e.value > last); last = e.value; } CHECK(last > 0); }   /* slow turn follows */
    CHECK(!panel_knob(&p, 1, 4, 3000, &e)); CHECK(!panel_knob(&p, 5, 15, 3000, &e));         /* empty positions float and are ignored */
    { fresh(); panel_knob(&p, 0, KNOB_CH_ZERO, 0, &e); panel_knob(&p, 0, KNOB_CH_FULL, 0, &e); CHECK(!knob(2000, &e)); }   /* board unplugged */
    return DONE();
}

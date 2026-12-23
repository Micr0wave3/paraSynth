#include "chip.h"
#include "test.h"
static chip_t c; static link_t rp; static msg_t got[CHIP_MSGS], back[LINK_MSGS]; static int n, k;
static void swap(void) { uint8_t a[LINK_BYTES], b[LINK_BYTES]; link_build(&rp, a); chip_reply(&c, b); n = chip_receive(&c, a, got); k = link_receive(&rp, b, back); }
static int clocks(void) { for (int i = 0; i < k; i++) if (back[i].type == MSG_CLOCKS_OK) return back[i].value; return -1; }
static int has(int type) { int x = 0; for (int i = 0; i < n; i++) x += got[i].type == type; return x; }
int main(void) {
    /* the panel hears about the audio clocks when they start, when they stop, and again after it restarts itself */
    chip_init(&c); link_init(&rp); int heard = -1;
    for (int i = 0; i < 9; i++) { swap(); CHECK(clocks() != 1); }
    chip_clocks(&c, true); for (int i = 0; i < 4; i++) { swap(); if (clocks() >= 0) heard = clocks(); } EQ(heard, 1);
    chip_clocks(&c, true); for (int i = 0; i < 4; i++) { swap(); EQ(clocks(), -1); }
    chip_clocks(&c, false); heard = -1; for (int i = 0; i < 4; i++) { swap(); if (clocks() >= 0) heard = clocks(); } EQ(heard, 0);
    chip_clocks(&c, true); for (int i = 0; i < 4; i++) swap();
    link_init(&rp); heard = -1; int off = 0; for (int i = 0; i < 6; i++) { swap(); off += has(MSG_ALL_OFF); if (clocks() >= 0) heard = clocks(); } EQ(heard, 1); EQ(off, 1);
    /* messages come through once and in order, a full frame at a time */
    for (int i = 0; i < 30; i++) link_send(&rp, MSG_NOTE_ON, (uint8_t)(i & 3), (uint16_t)i);
    int next = 0;
    for (int i = 0; i < 9; i++) { swap(); for (int j = 0; j < n; j++) { EQ(got[j].value, next); next++; } } EQ(next, 30);
    /* a panel that falls silent lets go of its notes, once; damaged frames count as silence */
    uint8_t junk[LINK_BYTES]; memset(junk, 0xFF, sizeof junk);
    EQ(chip_idle(&c, 100, got), 0); EQ(chip_receive(&c, junk, got), 0); EQ(chip_idle(&c, 100, got), 0); EQ(chip_idle(&c, 100, got), 1); EQ(got[0].type, MSG_ALL_OFF); EQ(chip_idle(&c, 5000, got), 0);
    swap(); EQ(chip_idle(&c, 249, got), 0); EQ(chip_idle(&c, 1, got), 1);
    /* codec slots: 24 bits at the top of 32, never wrapping round */
    int32_t slots[BLOCK][8] = {{0}}; float in[SOUND_IN][BLOCK], out[SOUND_OUT][BLOCK] = {{0}};
    slots[0][0] = INT32_MIN; slots[1][5] = 1 << 30; slots[2][6] = 99; slots_to_sound(slots, in); NEAR(in[0][0], -1, 0); NEAR(in[5][1], 0.5, 0); NEAR(in[0][1], 0, 0);
    out[0][0] = 1; out[1][0] = -1; out[7][15] = 0.5f; out[2][3] = 7; out[3][3] = -7; out[4][4] = NAN; sound_to_slots(out, slots);
    EQ(slots[0][0], 0x7FFFFF00); EQ(slots[0][1], -0x7FFFFF00); EQ(slots[15][7], 0x40000000); EQ(slots[3][2], 0x7FFFFF00); EQ(slots[3][3], -0x7FFFFF00); EQ(slots[4][4], 0); for (int i = 0; i < BLOCK; i++) for (int s = 0; s < 8; s++) EQ(slots[i][s] & 0xFF, 0);
    /* voices do not depend on one another, so four threads may work on them in any order */
    static engine_t a, b; engine_init(&a, 48000); engine_init(&b, 48000); static float oa[SOUND_OUT][BLOCK], ob[SOUND_OUT][BLOCK]; cv_t va[VOICES], vb[VOICES]; int busy = 0;
    for (int v = 0; v < 4; v++) { msg_t m[] = {{MSG_PARAM, (uint8_t)(v << 6 | P_NOISE_EXT), (uint16_t)(v * 9000)}, {MSG_PARAM, (uint8_t)(v << 6 | P_FM), 30000}, {MSG_PARAM, (uint8_t)(v << 6 | P_FEEDBACK), 40000}, {MSG_NOTE_ON, (uint8_t)(v << 4 | v), (uint16_t)((50 + v) << 8 | 100)}}; for (int i = 0; i < 4; i++) { engine_message(&a, m[i]); engine_message(&b, m[i]); } }
    for (int t = 0; t < 400; t++) {
        for (int s = 0; s < SOUND_IN; s++) for (int i = 0; i < BLOCK; i++) in[s][i] = sinf((float)(t * BLOCK + i) * 0.01f * (float)(s + 1));
        engine_block(&a, in, oa, va); engine_prepare(&b); static const int order[] = {2, 0, 3, 1}; for (int i = 0; i < 4; i++) engine_voice(&b, order[i], in, &ob[2 * order[i]], &vb[order[i]]);
        if (memcmp(oa, ob, sizeof oa) || memcmp(va, vb, sizeof va)) { CHECK(!"order changes the sound"); break; } for (int s = 0; s < SOUND_OUT; s++) busy += fabsf(oa[s][5]) > 0.01f; }
    CHECK(busy > 1000); { int same = 0; for (int i = 0; i < BLOCK; i++) same += a.v[0].noise == a.v[1].noise; EQ(same, 0); }
    return DONE();
}

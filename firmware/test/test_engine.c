#include <stdlib.h>
#include "engine.h"
#include "test.h"
static engine_t e; static float in[SOUND_IN][BLOCK], out[SOUND_OUT][BLOCK]; static cv_t cv[VOICES];
static float peak[SOUND_OUT];
static double volts(int v, int ch) { return cv[v].dac[ch] * 5.0 / 65536; }
static void run(float seconds) { memset(peak, 0, sizeof peak); for (int n = 0; n < seconds * 3000; n++) { engine_block(&e, in, out, cv); for (int c = 0; c < SOUND_OUT; c++) for (int i = 0; i < BLOCK; i++) if (fabsf(out[c][i]) > peak[c]) peak[c] = fabsf(out[c][i]); } }
static void send(int type, int index, int value) { engine_message(&e, (msg_t){(uint8_t)type, (uint8_t)index, (uint16_t)value}); }
static void param(int p, float x) { send(MSG_PARAM, p, (int)(x * 65535)); }
static void note(int v, int n) { send(MSG_NOTE_ON, v, n << 8 | 127); }
static void fresh(void) { engine_init(&e, 48000); memset(in, 0, sizeof in); }
static double pitch(int c) { double first = -1, last = 0; int n = -1; float old = 0; long t = 0; for (int b = 0; b < 3000; b++) { engine_block(&e, in, out, cv); for (int i = 0; i < BLOCK; i++, t++) { float y = out[c][i]; if (old < 0 && y >= 0) { double at = t - y / (y - old); if (first < 0) first = at; last = at; n++; } old = y; } } return n * 48000.0 / (last - first); }
int main(void) {
    /* silent until played */
    fresh(); run(0.1f); for (int c = 0; c < SOUND_OUT; c++) NEAR(peak[c], 0, 0); for (int v = 0; v < 4; v++) for (int k = CV_F1_L; k <= CV_F2_R; k++) CHECK(volts(v, k) > 3.2);
    /* a note sounds on its own voice only, at its pitch, and opens the level controls */
    fresh(); param(P_B_LEVEL, 0); param(P_A_WAVE, 0); note(2, 69); run(0.2f); CHECK(peak[4] > 0.05 && peak[5] > 0.05); for (int c = 0; c < 8; c++) if (c / 2 != 2) NEAR(peak[c], 0, 0);
    NEAR(pitch(4), 440, 0.3); CHECK(volts(2, CV_F1_L) < 1); CHECK(volts(1, CV_F1_L) > 3.2);
    send(MSG_BEND, 0, 16383); run(0.1f); NEAR(pitch(4), 440 * pow(2, 2 / 12.0), 0.5); send(MSG_BEND, 0, 8192);
    param(P_A_COARSE, 1); run(0.1f); NEAR(pitch(4), 1760, 1);
    /* release: closes, then stops computing */
    param(P_E1_R, 0.4f); send(MSG_NOTE_OFF, 2, 0); run(1); CHECK(volts(2, CV_F1_L) > 3.2); run(0.01f); NEAR(peak[4], 0, 0);
    /* cutoffs go the right way, and follow the keys one octave per octave */
    fresh(); param(P_F1_CUTOFF, 0.3f); param(P_F2_CUTOFF, 0.3f); note(0, 60); run(0.5f); { double a = volts(0, CV_F1_CUTOFF), b = volts(0, CV_F2_CUTOFF);
      param(P_F1_CUTOFF, 0.6f); param(P_F2_CUTOFF, 0.6f); run(0.5f); CHECK(volts(0, CV_F1_CUTOFF) > a + 1); CHECK(volts(0, CV_F2_CUTOFF) < b - 0.3); }
    fresh(); param(P_F1_KEY, 1); param(P_F2_KEY, 1); param(P_F1_CUTOFF, 0.4f); note(0, 60); run(0.5f); { double a = volts(0, CV_F1_CUTOFF), b = volts(0, CV_F2_CUTOFF);
      note(0, 72); run(0.5f); NEAR(volts(0, CV_F1_CUTOFF) - a, 0.53306, 0.002); NEAR(volts(0, CV_F2_CUTOFF) - b, -0.2129, 0.002); }
    /* envelope amount: centre does nothing, right opens, left closes */
    fresh(); param(P_E2_S, 1); note(0, 60); run(0.5f); { double a = volts(0, CV_F1_CUTOFF); param(P_F1_ENV, 0.7f); run(0.5f); CHECK(volts(0, CV_F1_CUTOFF) > a + 0.5); param(P_F1_ENV, 0.3f); run(0.5f); CHECK(volts(0, CV_F1_CUTOFF) < a - 0.5); }
    /* routing: parallel puts both filters in the middle, stereo splits them, series closes filter 1's own way out and turns its switch on */
    fresh(); param(P_E1_S, 1); note(0, 60); run(0.5f); for (int k = CV_F1_L; k <= CV_F2_R; k++) CHECK(volts(0, k) < 0.3); EQ(cv[0].sw & 16, 0);
    param(P_WIDTH, 1); send(MSG_PARAM, P_ROUTING, ROUTE_STEREO); run(0.5f); CHECK(volts(0, CV_F1_L) < 0.3 && volts(0, CV_F1_R) > 3.2 && volts(0, CV_F2_L) > 3.2 && volts(0, CV_F2_R) < 0.3);
    send(MSG_PARAM, P_ROUTING, ROUTE_SERIES); run(0.5f); CHECK(volts(0, CV_F1_L) > 3.2 && volts(0, CV_F1_R) > 3.2 && volts(0, CV_F2_L) < 0.3 && volts(0, CV_F2_R) < 0.3); EQ(cv[0].sw & 16, 16);
    send(MSG_PARAM, P_F2_MODE, F2_BP); run(0.01f); EQ(cv[0].sw, 0x16);
    param(P_BLEND, 0); send(MSG_PARAM, P_ROUTING, ROUTE_PARALLEL); run(0.5f); CHECK(volts(0, CV_F1_L) < 0.3 && volts(0, CV_F2_L) > 3.2);
    /* tracks keep their own settings */
    fresh(); send(MSG_PARAM, 64 + P_F1_CUTOFF, 65535); send(MSG_PARAM, P_F1_CUTOFF, 0); note(0, 60); send(MSG_NOTE_ON, 0x11, 60 << 8 | 100); run(0.5f); CHECK(volts(1, CV_F1_CUTOFF) > volts(0, CV_F1_CUTOFF) + 2);
    /* feedback passes the voice's own return and nothing else */
    fresh(); param(P_A_LEVEL, 0); param(P_B_LEVEL, 0); param(P_FEEDBACK, 1); param(P_FB_TONE, 1); note(0, 60); note(1, 60); run(0.5f); run(0.1f); NEAR(peak[0], 0, 1e-6);
    { float hit = 0; for (int n = 0; n < 3000; n++) { for (int i = 0; i < BLOCK; i++) in[0][i] = 0.3f * sinf((float)(n * BLOCK + i) * 0.1f); engine_block(&e, in, out, cv); for (int i = 0; i < BLOCK; i++) { hit = fmaxf(hit, fabsf(out[0][i])); NEAR(out[2][i], 0, 1e-6); } } CHECK(hit > 0.05); }
    /* bench test: raw codes reach the card and the note does not disturb them; ends cleanly */
    fresh(); note(0, 60); send(MSG_TEST_DAC, 0 * 8 + CV_F1_RESO, 1234); send(MSG_TEST_SWITCH, 0, 0x1F); run(0.1f); EQ(cv[0].dac[CV_F1_RESO], 1234); EQ(cv[0].sw, 0x1F); CHECK(volts(0, CV_F1_L) > 3.2);
    send(MSG_TEST_END, 0, 0); run(0.1f); CHECK(cv[0].sw != 0x1F);
    /* nonsense from the link is ignored, and no setting can make the output leave its range or stop being a number */
    fresh(); send(MSG_PARAM, 63, 1); send(MSG_NOTE_ON, 0x0F, 60 << 8); send(MSG_NOTE_OFF, 200, 0); send(MSG_TEST_DAC, 255, 0); send(MSG_TEST_SWITCH, 99, 0); send(MSG_BEND, 77, 0); send(250, 250, 250); run(0.01f);
    srand(1); for (int t = 0; t < 400; t++) { for (int i = 0; i < 12; i++) send(MSG_PARAM, rand() % 256, rand() * 2 + (rand() & 1)); send(MSG_NOTE_ON, rand() % 4 | (rand() % 4) << 4, (rand() & 127) << 8 | (rand() & 127)); if (t % 3 == 0) send(MSG_NOTE_OFF, rand() % 4, 0);
      for (int n = 0; n < 40; n++) { for (int c = 0; c < SOUND_IN; c++) for (int i = 0; i < BLOCK; i++) in[c][i] = (float)rand() / RAND_MAX * 2 - 1; engine_block(&e, in, out, cv); for (int c = 0; c < SOUND_OUT; c++) for (int i = 0; i < BLOCK; i++) CHECK(out[c][i] >= -1 && out[c][i] <= 1); } }
    fresh(); param(P_FEEDBACK, 1); note(0, 60); in[0][0] = NAN; run(0.01f); for (int i = 0; i < BLOCK; i++) CHECK(out[0][i] >= -1 && out[0][i] <= 1);
    return DONE();
}

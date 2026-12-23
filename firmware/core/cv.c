#include "cv.h"
#include <math.h>

/* Filter 1: the board makes 3.6 * (2.5 V - DAC), divided by 101 at the chip, where -19 mV raises the cutoff one octave (SSI2144 datasheet).
   Its cutoff at mid-scale depends on the chip and its capacitors; 632 Hz centres the 1000:1 range on the audio band until calibration measures it.
   Filter 2: 0 V is 24 kHz and 2.5 V is 7 Hz in the hardware simulation. */
const cv_cal_t cv_nominal = {.f1_mid = -0.662f, .f1_volts_per_oct = 0.53306f, .f2_top = 4.585f, .f2_volts_per_oct = 0.2129f};

const char *const f2_mode_name[F2_MODES] = {"Low-pass 3", "Low-pass 2", "High-pass 3", "High-pass 2", "Band-pass", "Notch",
                                            "Band-pass U", "Band-pass L", "All-pass", "Notch + HP", "Notch + LP"};
enum { HP = 1, UBP = 2, LBP = 4, LP = 8, SERIES = 16 };
static const uint8_t mode_bits[F2_MODES] = {LP, LBP | LP, HP, HP | UBP, UBP | LBP, HP | UBP | LBP | LP, UBP, LBP, HP | LP, HP | LBP, LP | UBP};

uint16_t cv_volts(float volts) {
    float code = volts * (65536.0f / 5.0f) + 0.5f;
    return !(code > 0) ? 0 : code >= 65535.0f ? 65535 : (uint16_t)code;
}

uint16_t cv_f1_cutoff(const cv_cal_t *cal, float oct) { return cv_volts(2.5f + (oct - cal->f1_mid) * cal->f1_volts_per_oct); }
uint16_t cv_f2_cutoff(const cv_cal_t *cal, float oct) { return cv_volts((cal->f2_top - oct) * cal->f2_volts_per_oct); }
uint16_t cv_f1_reso(float amount) { return cv_volts(5.0f * amount); }
uint16_t cv_f2_reso(float amount) { return cv_volts(1.75f * (amount > 1 ? 1 : amount)); }

uint16_t cv_level(float gain) {
    if (!(gain > 1e-5f)) return cv_volts(3.3f);              /* also catches not-a-number: a fault must be silent */
    return cv_volts(-20.0f * 0.033f * log10f(gain));
}

uint8_t cv_switches(int f2_mode, bool series) {
    if (f2_mode < 0 || f2_mode >= F2_MODES) f2_mode = F2_LP3;
    return (uint8_t)(mode_bits[f2_mode] | (series ? SERIES : 0));
}

void cv_silent(cv_t *cv) {
    *cv = (cv_t){.dac = {32768, 0, 32768, 0}, .sw = LP};
    for (int i = CV_F1_L; i <= CV_F2_R; i++) cv->dac[i] = cv_level(0);
}

void cv_words(const cv_t *cv, uint32_t out[CV_COUNT]) {
    for (int i = 0; i < CV_COUNT; i++) out[i] = (uint32_t)(8 + i) << 16 | cv->dac[i];
}

void cv_nibbles(const uint32_t word[4], uint8_t out[24]) {
    for (int b = 0; b < 24; b++) {
        out[b] = 0;
        for (int card = 0; card < 4; card++) out[b] |= (uint8_t)((word[card] >> (23 - b) & 1) << card);
    }
}

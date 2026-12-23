#include "cv.h"
#include "test.h"
static double volts(uint16_t code) { return code * 5.0 / 65536; }
int main(void) {
    /* filter 1: the board turns the DAC into 3.6 * (2.5 - v), then divides by 101 at the chip, where -19 mV is one octave up */
    for (double oct = -4; oct <= 4; oct += 0.5) {
        double pin_mv = 3600 * (2.5 - volts(cv_f1_cutoff(&cv_nominal, (float)oct))) / 101;
        NEAR(-pin_mv / 19, oct - cv_nominal.f1_mid, 0.002);
    }
    CHECK(cv_f1_cutoff(&cv_nominal, 1) > cv_f1_cutoff(&cv_nominal, 0));
    EQ(cv_f1_cutoff(&cv_nominal, 50), 65535); EQ(cv_f1_cutoff(&cv_nominal, -50), 0);
    /* filter 2: 0 V is about 24 kHz, 2.5 V about 7 Hz (hardware simulation) */
    NEAR(volts(cv_f2_cutoff(&cv_nominal, log2f(24.0f))), 0, 0.01);
    NEAR(volts(cv_f2_cutoff(&cv_nominal, log2f(0.007f))), 2.5, 0.02);
    EQ(cv_f2_cutoff(&cv_nominal, 9), 0);
    /* resonance: filter 1 uses the whole range, filter 2 is at its maximum at 1.75 V */
    EQ(cv_f1_reso(0), 0); EQ(cv_f1_reso(1), 65535); EQ(cv_f2_reso(0), 0); NEAR(volts(cv_f2_reso(1)), 1.75, 0.001);
    /* levels: 0 V is full, 33 mV per dB down, closed at 3.3 V; nonsense closes rather than opens */
    EQ(cv_level(1), 0); NEAR(volts(cv_level(0.1f)), 0.66, 0.002); NEAR(volts(cv_level(0)), 3.3, 0.001);
    EQ(cv_level(4), 0); NEAR(volts(cv_level(-1)), 3.3, 0.001); NEAR(volts(cv_level(NAN)), 3.3, 0.001); NEAR(volts(cv_level(1e-20f)), 3.3, 0.001);
    /* switches: bit 0 HP, 1 UBP, 2 LBP, 3 LP, 4 series. Every documented response is a different setting */
    EQ(cv_switches(F2_LP3, false), 0x08); EQ(cv_switches(F2_LP2, false), 0x0C); EQ(cv_switches(F2_HP3, false), 0x01);
    EQ(cv_switches(F2_HP2, false), 0x03); EQ(cv_switches(F2_BP, false), 0x06); EQ(cv_switches(F2_NOTCH, true), 0x1F);
    EQ(cv_switches(F2_ALLPASS, false), 0x09); EQ(cv_switches(F2_NOTCH_HP, false), 0x05); EQ(cv_switches(F2_NOTCH_LP, false), 0x0A);
    for (int i = 0; i < F2_MODES; i++) for (int j = 0; j < i; j++) CHECK(cv_switches(i, 0) != cv_switches(j, 0));
    EQ(cv_switches(99, false), 0x08);
    /* silent: all four level controls closed */
    cv_t c; cv_silent(&c); for (int i = CV_F1_L; i <= CV_F2_R; i++) NEAR(volts(c.dac[i]), 3.3, 0.001);
    /* DAC writes: write bit 0, register 8 + channel, then the code */
    uint32_t w[CV_COUNT]; c.dac[0] = 0x1234; c.dac[7] = 0xFFFF; cv_words(&c, w); EQ(w[0], 0x081234); EQ(w[7], 0x0FFFFF);
    /* four cards in parallel, first bit first */
    uint32_t cards[4] = {0x800000, 0, 0x000001, 0xFFFFFF}; uint8_t n[24]; cv_nibbles(cards, n);
    EQ(n[0], 0x9); EQ(n[1], 0x8); EQ(n[23], 0xC);
    return DONE();
}

#include "chips.h"
#include <math.h>

const reg8_t codec_setup[CODEC_SETUP_COUNT] = {
    {0x44, 0xFF},       /* all outputs muted first */
    {0x40, 0xC0},       /* normal operation, speed worked out from the clocks */
    {0x41, 0x86},       /* outputs rest at mid-voltage when idle; clock slave; I2S-style TDM */
    {0x42, 0x00},       /* all outputs running, sharp filter */
    {0x43, 0x00},       /* normal polarity */
    {0x50, 0x00},       /* input speed automatic */
    {0x51, 0x06},       /* inputs: clock slave, I2S-style TDM */
    {0x52, 0x00},       /* inputs running, DC removed */
    {0x53, 0x00},       /* differential inputs */
    {0x54, 0x00},
    {0x55, 0x00},       /* inputs not muted */
};
const reg8_t codec_unmute = {0x44, 0x00};

void volume_bytes(float db, uint8_t out[6]) {
    /* 33 mV per dB at the chip, behind 470 ohm into its 5 k input; the DAC runs from 3.3 V */
    float code = -db * 0.033f * (5.47f / 5.0f) * (4096.0f / 3.3f) + 0.5f;
    int c = code >= 0 && code < 4095 ? (int)code : code < 0 ? 0 : 4095;      /* not-a-number becomes quiet */
    for (int ch = 0; ch < 2; ch++) {
        out[3 * ch] = (uint8_t)(0x40 | ch << 1);
        out[3 * ch + 1] = (uint8_t)(c >> 8);
        out[3 * ch + 2] = (uint8_t)c;
    }
}

float volume_knob_db(float turn) { return turn < 0.005f ? -120.0f : 40.0f * log10f(turn); }

void pitch_cv_setup(uint8_t out[3]) { out[0] = 4; out[1] = 1; out[2] = 1; }      /* halve the reference, gain 2: 0..2.5 V */

void pitch_cv_bytes(float volts, uint8_t out[3]) {
    float code = (volts + 5.0f) * (65536.0f / 15.0f) + 0.5f;
    int c = !(code > 0) ? 0 : code >= 65535.0f ? 65535 : (int)code;
    out[0] = 8; out[1] = (uint8_t)(c >> 8); out[2] = (uint8_t)c;
}

float card_temperature(uint8_t high, uint8_t low) { return (float)((int16_t)(high << 8 | low) >> 5) * 0.125f; }

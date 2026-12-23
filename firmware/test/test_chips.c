#include "chips.h"
#include "test.h"
static int reg(int r) { int v = -1; for (int i = 0; i < CODEC_SETUP_COUNT; i++) if (codec_setup[i].reg == r) v = codec_setup[i].value; return v; }
int main(void) {
    uint8_t b[6];
    /* codec: running, slave, 8-channel TDM in and 6-channel TDM out, differential inputs, muted until told */
    EQ(codec_setup[0].reg, 0x44); EQ(codec_setup[0].value, 0xFF);
    EQ(reg(0x40), 0xC0); EQ(reg(0x41), 0x86); EQ(reg(0x42), 0x00); EQ(reg(0x44), 0xFF); EQ(reg(0x51), 0x06); EQ(reg(0x53), 0x00); EQ(reg(0x55), 0x00);
    EQ(codec_unmute.reg, 0x44); EQ(codec_unmute.value, 0);
    /* volume: channel A then B, supply as reference, outputs change at once. More volts = quieter */
    volume_bytes(0, b); EQ(b[0], 0x40); EQ(b[1], 0); EQ(b[2], 0); EQ(b[3], 0x42);
    volume_bytes(-200, b); EQ(b[1], 0x0F); EQ(b[2], 0xFF); EQ(b[4], 0x0F); EQ(b[5], 0xFF);
    volume_bytes(NAN, b); EQ(b[1], 0x0F); EQ(b[2], 0xFF);
    volume_bytes(-20, b); { double v = (b[1] * 256 + b[2]) * 3.3 / 4096 * 5 / 5.47; NEAR(v / 0.033, 20, 0.05); }
    volume_bytes(6, b); EQ(b[1] | b[2], 0);
    EQ(volume_knob_db(0) <= VOLUME_MIN_DB, 1); NEAR(volume_knob_db(1), 0, 1e-6); NEAR(volume_knob_db(0.5f), -12, 0.1);
    for (int i = 1; i <= 100; i++) CHECK(volume_knob_db(i / 100.f) >= volume_knob_db((i - 1) / 100.f));
    /* pitch CV: out = 6 * DAC - 5 V with the DAC at 0..2.5 V */
    pitch_cv_setup(b); EQ(b[0], 4); EQ(b[1], 1); EQ(b[2], 1);
    for (int v = -5; v <= 9; v++) { pitch_cv_bytes((float)v, b); EQ(b[0], 8); NEAR((b[1] * 256 + b[2]) * 2.5 / 65536 * 6 - 5, v, 0.0003); }
    pitch_cv_bytes(-9, b); EQ(b[1] | b[2], 0); pitch_cv_bytes(99, b); EQ(b[1] & b[2], 0xFF);
    /* temperature: 11 bits, 0.125 degree each, signed */
    NEAR(card_temperature(0x19, 0x20), 25.125, 1e-6); NEAR(card_temperature(0xFF, 0xE0), -0.125, 1e-6);
    return DONE();
}

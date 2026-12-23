#include "bus.h"
#include "chips.h"
#include "hardware/gpio.h"
#include "hardware/i2c.h"
#include "hw_map.h"

static bool send(uint8_t address, const uint8_t *data, size_t n) { return i2c_write_timeout_us(i2c0, address, data, n, false, 1000) == (int)n; }

void bus_init(void) {
    i2c_init(i2c0, 400000);
    gpio_set_function(PIN_SDA, GPIO_FUNC_I2C);
    gpio_set_function(PIN_SCL, GPIO_FUNC_I2C);
    gpio_pull_up(PIN_SDA);
    gpio_pull_up(PIN_SCL);
    uint8_t closed = 0;
    send(I2C_MUX, &closed, 1);                   /* a restart of this chip alone could have left a channel open */
}

bool bus_volume(float db) {
    uint8_t b[6];
    volume_bytes(db, b);
    return send(I2C_VOLUME, b, sizeof b);
}

static bool codec(reg8_t r) { return send(I2C_CODEC, (uint8_t[]){r.reg, r.value}, 2); }

bool bus_codec_setup(void) {
    for (int i = 0; i < CODEC_SETUP_COUNT; i++) if (!codec(codec_setup[i])) return false;
    return codec(codec_unmute);
}

bool bus_pitch_setup(void) {
    uint8_t b[3];
    pitch_cv_setup(b);
    return send(I2C_PITCH_CV, b, sizeof b);
}

bool bus_pitch(float volts) {
    uint8_t b[3];
    pitch_cv_bytes(volts, b);
    return send(I2C_PITCH_CV, b, sizeof b);
}

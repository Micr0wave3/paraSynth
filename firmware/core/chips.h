/* Settings for the chips on the I2C bus. Register values are from the PCM3168A, MCP4728, DAC80501, PCA9548A and LM75B datasheets. */
#ifndef CHIPS_H
#define CHIPS_H
#include <stdint.h>

enum { I2C_CODEC = 0x44, I2C_PITCH_CV = 0x48, I2C_VOLUME = 0x60, I2C_MUX = 0x70,      /* main bus */
       I2C_CARD_TEMP = 0x48, I2C_CARD_EEPROM = 0x50 };                               /* behind the mux, one set per voice card */

typedef struct { uint8_t reg, value; } reg8_t;
#define CODEC_SETUP_COUNT 11
extern const reg8_t codec_setup[CODEC_SETUP_COUNT];           /* leaves the outputs muted */
extern const reg8_t codec_unmute;

#define VOLUME_MIN_DB (-91.0f)
void volume_bytes(float db, uint8_t out[6]);                  /* both channels; 0 dB is full */
float volume_knob_db(float turn);                             /* 0..1 */
void pitch_cv_setup(uint8_t out[3]);
void pitch_cv_bytes(float volts, uint8_t out[3]);             /* -5..+10 V */
float card_temperature(uint8_t high, uint8_t low);
#endif

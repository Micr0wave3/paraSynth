/* The I2C chips. Every call returns within a few milliseconds, even with a chip missing.
 * The voice card channels of the mux stay closed: the cards' temperature sensors have the same address as the pitch CV converter. */
#ifndef BUS_H
#define BUS_H
#include <stdbool.h>
void bus_init(void);
bool bus_volume(float db);
bool bus_codec_setup(void);
bool bus_pitch_setup(void);
bool bus_pitch(float volts);
#endif

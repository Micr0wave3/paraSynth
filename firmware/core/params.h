/* What each knob position means. Positions are 0..65535 everywhere outside this file. */
#ifndef PARAMS_H
#define PARAMS_H
#include <stdint.h>
#include "hw_map.h"

enum { ROUTE_PARALLEL, ROUTE_STEREO, ROUTE_SERIES, ROUTES };
extern const char *const route_name[ROUTES];

uint16_t param_default(int param);
float param_time(float x);              /* 0..1 to 1 ms .. 10 s */
float param_cutoff(float x);            /* 0..1 to 20 Hz .. 20 kHz, as octaves above 1 kHz */
float param_lfo_hz(float x);            /* 0.05 .. 20 Hz */
float param_centre(float x);            /* -1..1 with a small dead zone in the middle */
#endif

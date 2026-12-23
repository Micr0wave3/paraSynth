/* Everything the XU316 computes for the four voices: the sound sent to the filters and the control voltages that steer them.
 * Call engine_block once per block of BLOCK samples; at 48 kHz that updates the control voltages 3000 times a second. */
#ifndef ENGINE_H
#define ENGINE_H
#include "alloc.h"
#include "cv.h"
#include "env.h"
#include "link.h"
#include "osc.h"
#include "params.h"
#define BLOCK 16
#define SOUND_OUT 8              /* codec outputs: voice n drives filter 1 from 2n and filter 2 from 2n + 1 */
#define SOUND_IN 6               /* codec inputs: four voice returns, then external left and right */

typedef struct {
    osc_t a[2], b[2];
    env_t env[3];
    float pitch, target, velocity, fb_low, fb_dc;
    uint8_t track;
    bool testing;
    cv_t test;
} voice_t;

typedef struct {
    float rate;
    voice_t v[VOICES];
    float set[TRACKS][P_COUNT], now[TRACKS][P_COUNT];
    float bend[TRACKS];
    lfo_t lfo[TRACKS][2];
    cv_cal_t cal[VOICES];
    uint32_t noise;
} engine_t;

void engine_init(engine_t *e, float rate);
void engine_message(engine_t *e, msg_t m);
void engine_block(engine_t *e, const float in[SOUND_IN][BLOCK], float out[SOUND_OUT][BLOCK], cv_t cv[VOICES]);
#endif

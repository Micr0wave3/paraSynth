#include "params.h"
#include <math.h>

const char *const route_name[ROUTES] = {"Parallel", "Stereo", "Series"};

uint16_t param_default(int p) {
    static const uint8_t percent[P_COUNT] = {
        [P_A_COARSE] = 50, [P_A_FINE] = 50, [P_A_WAVE] = 67, [P_A_SHAPE] = 50, [P_A_LEVEL] = 80,
        [P_B_COARSE] = 50, [P_B_FINE] = 50, [P_B_WAVE] = 67, [P_B_SHAPE] = 50, [P_B_LEVEL] = 50,
        [P_RING_SYNC] = 50, [P_NOISE_EXT] = 50, [P_BLEND] = 50, [P_WIDTH] = 100, [P_FB_TONE] = 50, [P_INPUT_GAIN] = 25,
        [P_F1_CUTOFF] = 70, [P_F1_RESO] = 10, [P_F1_ENV] = 50, [P_DRIVE] = 50, [P_F2_CUTOFF] = 80, [P_F2_RESO] = 10, [P_F2_ENV] = 50,
        [P_E1_A] = 10, [P_E1_D] = 50, [P_E1_S] = 80, [P_E1_R] = 40, [P_E2_A] = 10, [P_E2_D] = 60, [P_E2_S] = 40, [P_E2_R] = 40,
        [P_E3_A] = 10, [P_E3_D] = 60, [P_E3_S] = 40, [P_E3_R] = 40, [P_LFO1_RATE] = 75, [P_LFO2_RATE] = 50};
    return p >= P_KNOBS ? 0 : (uint16_t)((percent[p] * 65535 + 50) / 100);
}

float param_time(float x) { return 0.001f * exp2f(13.2877f * x); }
float param_cutoff(float x) { return -5.6439f + 9.9658f * x; }
float param_lfo_hz(float x) { return 0.05f * exp2f(8.6439f * x); }

float param_centre(float x) {
    float y = 2 * x - 1, m = fabsf(y);
    return m < 0.04f ? 0 : copysignf((m - 0.04f) / 0.96f, y);
}

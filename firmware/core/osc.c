#include "osc.h"
#include <math.h>

float sine1(float p) {
    float q = p < 0.25f ? p : p < 0.75f ? 0.5f - p : p - 1.0f, z = q * 6.2831853f, zz = z * z;
    return z * (1 - zz * (1 / 6.f) * (1 - zz * (1 / 20.f) * (1 - zz * (1 / 42.f))));
}

static float frac(float x) { x -= floorf(x); return x < 1 ? x : 0; }

static float shape(int kind, float p) {
    switch (kind) {
    case 0: return sine1(p);
    case 1: return p < 0.25f ? 4 * p : p < 0.75f ? 2 - 4 * p : 4 * p - 4;
    case 2: return 2 * p - 1;
    default: return p < 0.5f ? 1 : -1;
    }
}

static float value(float u, float mid, int kind, float mix) {
    float p = u < mid ? 0.5f * u / mid : 0.5f + 0.5f * (u - mid) / (1 - mid);
    float y = shape(kind, p);
    return mix > 0 ? y + mix * (shape(kind + 1, p) - y) : y;
}

float osc_run(osc_t *o, float step, float wave, float mid, float pm, float sync, float *wrapped) {
    int kind = wave >= 3 ? 3 : (int)wave;
    float mix = kind == 3 ? 0 : wave - (float)kind;
    float saw = kind == 2 ? 1 - mix : kind == 1 ? mix : 0, pulse = kind == 3 ? 1 : kind == 2 ? mix : 0;
    float u0 = frac(o->phase + o->pm), du = step + pm - o->pm, before = 0, after = 0, y;
#define JUMP(size, d) (before += (size) * (d) * (d) * 0.5f, after -= (size) * (1 - (d)) * (1 - (d)) * 0.5f)

    *wrapped = -1;
    if (sync >= 0) {
        float from = value(frac(u0 + du * (1 - sync)), mid, kind, mix), to = value(frac(pm), mid, kind, mix);
        o->phase = sync * step;
        JUMP(to - from, sync);
        y = value(frac(o->phase + pm), mid, kind, mix);
    } else {
        o->phase += step;
        if (o->phase >= 1) { o->phase -= 1; *wrapped = o->phase / step; }
        float u1 = u0 + du, up = 2 * (pulse - saw), whole = floorf(u1);
        if (whole > 0) JUMP(up, (u1 - whole) / du);
        else if (whole < 0) JUMP(-up, (u1 - whole - 1) / du);
        if (pulse > 0 && du != 0) {                          /* the pulse falls where the phase passes mid */
            float edge = mid + (du > 0 ? floorf(u1 - mid) : ceilf(u1 - mid));
            if (du > 0 ? edge > u0 : edge < u0) JUMP(du > 0 ? -2 * pulse : 2 * pulse, (u1 - edge) / du);
        }
        y = value(frac(u1), mid, kind, mix);
    }
    o->pm = pm;
    float out = o->held + before;
    o->held = y + after;
    return out;
#undef JUMP
}

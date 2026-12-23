#include "env.h"
#include <math.h>
#include "osc.h"

void env_gate(env_t *e, bool on) {
    if (on) e->stage = ENV_ATTACK;
    else if (e->stage != ENV_IDLE) e->stage = ENV_RELEASE;
}

static float toward(float level, float goal, float seconds, float dt) { return level + (goal - level) * (1 - expf(-4.6f * dt / seconds)); }

float env_run(env_t *e, const env_set_t *s, float dt) {
    switch (e->stage) {
    case ENV_ATTACK:
        e->level += dt / s->attack;
        if (e->level >= 1) { e->level = 1; e->stage = ENV_DECAY; }
        break;
    case ENV_DECAY:
        e->level = toward(e->level, s->sustain, s->decay, dt);
        break;
    case ENV_RELEASE:
        e->level = toward(e->level, 0, s->release, dt);
        if (e->level < 1e-4f) { e->level = 0; e->stage = ENV_IDLE; }
        break;
    }
    return e->level;
}

float lfo_run(lfo_t *l, float hz, float dt) {
    l->phase += hz * dt;
    l->phase -= floorf(l->phase);
    return sine1(l->phase);
}

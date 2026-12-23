#include "engine.h"
#include <math.h>
#include <string.h>

void engine_init(engine_t *e, float rate) {
    memset(e, 0, sizeof *e);
    e->rate = rate;
    e->noise = 1;
    for (int v = 0; v < VOICES; v++) e->cal[v] = cv_nominal;
    for (int t = 0; t < TRACKS; t++)
        for (int p = 0; p < P_COUNT; p++) e->set[t][p] = e->now[t][p] = p < P_KNOBS ? param_default(p) / 65535.0f : 0;
}

void engine_message(engine_t *e, msg_t m) {
    int track = m.index >> 6, param = m.index & 63, voice = m.index & 15;
    switch (m.type) {
    case MSG_PARAM:
        if (param < P_KNOBS) e->set[track][param] = m.value / 65535.0f;
        else if (param < P_COUNT) e->set[track][param] = e->now[track][param] = m.value;
        break;
    case MSG_NOTE_ON: {
        if (voice >= VOICES || m.index >> 4 >= TRACKS) break;
        voice_t *v = &e->v[voice];
        float hit = (m.value & 127) / 127.0f;
        v->track = m.index >> 4;
        v->target = (float)(m.value >> 8 & 127);
        v->velocity = 0.2f + 0.8f * hit * hit;
        if (v->env[0].stage == ENV_IDLE) {                   /* from silence: start clean, so the same note always sounds the same */
            v->pitch = v->target;
            memset(v->a, 0, sizeof v->a);
            memset(v->b, 0, sizeof v->b);
            v->fb_low = v->fb_dc = 0;
        }
        for (int i = 0; i < 3; i++) env_gate(&v->env[i], true);
        break;
    }
    case MSG_NOTE_OFF:
        if (m.index < VOICES) for (int i = 0; i < 3; i++) env_gate(&e->v[m.index].env[i], false);
        break;
    case MSG_BEND:
        if (m.index < TRACKS) e->bend[m.index] = ((float)m.value - 8192) / 4096;       /* +-2 semitones */
        break;
    case MSG_ALL_OFF:
        for (int v = 0; v < VOICES; v++) for (int i = 0; i < 3; i++) env_gate(&e->v[v].env[i], false);
        break;
    case MSG_TEST_DAC:
    case MSG_TEST_SWITCH:
        voice = m.type == MSG_TEST_DAC ? m.index >> 3 : m.index;
        if (voice >= VOICES) break;
        if (!e->v[voice].testing) { e->v[voice].testing = true; cv_silent(&e->v[voice].test); }
        if (m.type == MSG_TEST_DAC) e->v[voice].test.dac[m.index & 7] = m.value;
        else e->v[voice].test.sw = (uint8_t)(m.value & 31);
        break;
    case MSG_TEST_END:
        for (int v = 0; v < VOICES; v++) e->v[v].testing = false;
        break;
    }
}

static float soft_clip(float x) {                            /* close to tanh; reaches exactly +-1 at +-3 */
    if (!(x > -3)) return -1;
    if (x > 3) return 1;
    return x * (27 + x * x) / (27 + 9 * x * x);
}

static void levels(const float *p, float amp, cv_t *cv) {
    int route = (int)p[P_ROUTING];
    float angle = p[P_BLEND] * 0.25f, one = sine1(0.25f - angle), two = sine1(angle), other = 1;
    if (route == ROUTE_STEREO) other = 1 - p[P_WIDTH];
    if (route == ROUTE_SERIES) { one = 0; two = 1; }
    cv->dac[CV_F1_L] = cv_level(amp * one);
    cv->dac[CV_F1_R] = cv_level(amp * one * other);
    cv->dac[CV_F2_L] = cv_level(amp * two * other);
    cv->dac[CV_F2_R] = cv_level(amp * two);
}

static float semitones(float n) { return exp2f(n * (1 / 12.0f)); }

void engine_block(engine_t *e, const float in[SOUND_IN][BLOCK], float out[SOUND_OUT][BLOCK], cv_t cv[VOICES]) {
    const float dt = BLOCK / e->rate;
    float wobble[TRACKS][2];
    memset(out, 0, sizeof(float) * SOUND_OUT * BLOCK);
    for (int t = 0; t < TRACKS; t++) {
        for (int p = 0; p < P_KNOBS; p++) e->now[t][p] += (e->set[t][p] - e->now[t][p]) * 0.03f;
        for (int i = 0; i < 2; i++) wobble[t][i] = lfo_run(&e->lfo[t][i], param_lfo_hz(e->now[t][i ? P_LFO2_RATE : P_LFO1_RATE]), dt);
    }
    for (int n = 0; n < VOICES; n++) {
        voice_t *v = &e->v[n];
        const float *p = e->now[v->track];
        float env[3];
        cv_silent(&cv[n]);
        for (int i = 0; i < 3; i++) {
            const float *k = p + P_E1_A + 4 * i;
            env_set_t s = {param_time(k[0]), param_time(k[1]), k[2], param_time(k[3])};
            env[i] = env_run(&v->env[i], &s, dt);
        }
        cv[n].sw = cv_switches((int)p[P_F2_MODE], (int)p[P_ROUTING] == ROUTE_SERIES);
        if (v->env[0].stage == ENV_IDLE) {
            if (v->testing) cv[n] = v->test;
            continue;
        }

        /* control voltages */
        if (p[P_GLIDE] < 0.01f) v->pitch = v->target;
        else v->pitch += (v->target - v->pitch) * (1 - expf(-4.6f * dt / param_time(0.8f * p[P_GLIDE])));
        float key = (v->pitch - 60) / 12, sweep = 3 * p[P_LFO2_DEPTH] * p[P_LFO2_DEPTH] * wobble[v->track][1];
        cv[n].dac[CV_F1_CUTOFF] = cv_f1_cutoff(&e->cal[n], param_cutoff(p[P_F1_CUTOFF]) + 8 * param_centre(p[P_F1_ENV]) * env[1] + key * p[P_F1_KEY] + sweep);
        cv[n].dac[CV_F2_CUTOFF] = cv_f2_cutoff(&e->cal[n], param_cutoff(p[P_F2_CUTOFF]) + 8 * param_centre(p[P_F2_ENV]) * env[2] + key * p[P_F2_KEY] + sweep);
        cv[n].dac[CV_F1_RESO] = cv_f1_reso(p[P_F1_RESO]);
        cv[n].dac[CV_F2_RESO] = cv_f2_reso(p[P_F2_RESO]);
        levels(p, env[0] * v->velocity, &cv[n]);
        if (v->testing) cv[n] = v->test;

        /* sound: the two sides are the same patch detuned apart, one for each filter */
        float base = v->pitch + e->bend[v->track] + p[P_LFO1_DEPTH] * p[P_LFO1_DEPTH] * wobble[v->track][0] - 69;
        float ring = param_centre(p[P_RING_SYNC]), noise = param_centre(p[P_NOISE_EXT]);
        float sync = ring > 0 ? ring : 0, ext = noise > 0 ? noise : 0;
        ring = ring < 0 ? -ring : 0; noise = noise < 0 ? -noise : 0;
        float detune = 0.5f * p[P_DETUNE] * p[P_DETUNE], hz = 440 / e->rate;
        float a_note = base + roundf(48 * p[P_A_COARSE] - 24) + 2 * p[P_A_FINE] - 1 + 24 * sync;
        float b_note = base + roundf(48 * p[P_B_COARSE] - 24) + 2 * p[P_B_FINE] - 1;
        float a_level = p[P_A_LEVEL] * p[P_A_LEVEL], b_level = p[P_B_LEVEL] * p[P_B_LEVEL], fm = p[P_FM] * p[P_FM];
        float a_mid = 0.05f + 0.9f * p[P_A_SHAPE], b_mid = 0.05f + 0.9f * p[P_B_SHAPE];
        float gain = 2 * p[P_INPUT_GAIN], drive = 0.7f * exp2f(-3.32f + 3.32f * p[P_DRIVE]);
        float tone = 1 - expf(-6.2832f * 200 * exp2f(6 * p[P_FB_TONE]) / e->rate), feedback = p[P_FEEDBACK] / drive;
        for (int s = 0; s < 2; s++) {
            float apart = s ? -detune : detune, a_step = hz * semitones(a_note + apart), b_step = hz * semitones(b_note - apart);
            if (a_step > 0.45f) a_step = 0.45f;
            if (b_step > 0.45f) b_step = 0.45f;
            for (int i = 0; i < BLOCK; i++) {
                float wrap, unused;
                float b = osc_run(&v->b[s], b_step, 3 * p[P_B_WAVE], b_mid, 0, -1, &wrap);
                float a = osc_run(&v->a[s], a_step, 3 * p[P_A_WAVE], a_mid, fm * b, sync > 0 ? wrap : -1, &unused);
                out[2 * n + s][i] = a * a_level + b * b_level + a * b * ring + in[4 + s][i] * ext * gain * gain;
            }
        }
        for (int i = 0; i < BLOCK; i++) {
            e->noise = e->noise * 1664525 + 1013904223;
            v->fb_low += tone * (in[n][i] - v->fb_low);
            v->fb_dc += 0.001f * (v->fb_low - v->fb_dc);
            float extra = noise * (float)(int32_t)e->noise * (1 / 2147483648.0f) + feedback * (v->fb_low - v->fb_dc);
            for (int s = 0; s < 2; s++) out[2 * n + s][i] = soft_clip(drive * (out[2 * n + s][i] + extra));
        }
    }
}

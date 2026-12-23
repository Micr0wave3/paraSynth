#include "tempo.h"

void tempo_set(tempo_t *t, float bpm) { t->us_per_tick = 60e6f / 96 / bpm; }
void tempo_restart(tempo_t *t) { t->acc = t->us_per_tick; t->owed = 0; }        /* the first tick is due at once */

void tempo_wait(tempo_t *t) {
    t->external = true;
    t->since = 0;
    t->owed = 0;
    t->given = t->per_pulse;
}

void tempo_pulse(tempo_t *t, int ticks) {
    if (t->external && t->interval && t->since > t->interval / 8) t->interval = t->since;
    else if (!t->external || !t->interval) t->interval = (uint32_t)(t->us_per_tick * (float)ticks);
    if (t->external && t->per_pulse > t->given) t->owed += t->per_pulse - t->given;      /* the clock sped up: catch up */
    t->external = true;
    t->per_pulse = ticks;
    t->since = 0;
    t->given = 1;
    t->owed++;
}

int tempo_run(tempo_t *t, uint32_t us) {
    int n = 0;
    if (t->external) {
        t->since += us;
        if (t->since > 2000000) { t->external = false; t->interval = 0; t->acc = 0; }
        else if (t->interval) {
            uint64_t due = 1 + (uint64_t)t->since * (uint32_t)t->per_pulse / t->interval;
            int want = due > (uint64_t)t->per_pulse ? t->per_pulse : (int)due;
            if (want > t->given) { t->owed += want - t->given; t->given = want; }
        }
        n = t->owed;
        t->owed = 0;
        return n;
    }
    t->acc += (float)us;
    while (t->acc >= t->us_per_tick) { t->acc -= t->us_per_tick; n++; }
    return n;
}

float tempo_bpm(const tempo_t *t) {
    float us = t->external && t->interval ? (float)t->interval / (float)t->per_pulse : t->us_per_tick;
    return 60e6f / 96 / us;
}

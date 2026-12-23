#include "alloc.h"

static uint8_t release(alloc_t *a, int v) {
    a->v[v].held = a->v[v].key = false;
    a->v[v].when = ++a->now;
    return (uint8_t)(1 << v);
}

int alloc_on(alloc_t *a, int track, int note) {
    int best = -1;
    for (int i = 0; i < VOICES && best < 0; i++)
        if (a->v[i].held && a->v[i].track == track && a->v[i].note == note) best = i;
    for (int held = 0; held < 2 && best < 0; held++)         /* longest-released voice first, then the oldest note */
        for (int i = 0; i < VOICES; i++)
            if (a->v[i].held == held && (best < 0 || a->v[i].when < a->v[best].when)) best = i;
    a->v[best] = (alloc_voice_t){.note = (uint8_t)note, .track = (uint8_t)track, .held = true, .key = true, .when = ++a->now};
    return best;
}

uint8_t alloc_off(alloc_t *a, int track, int note) {
    uint8_t mask = 0;
    for (int i = 0; i < VOICES; i++) {
        alloc_voice_t *v = &a->v[i];
        if (!v->key || v->track != track || v->note != note) continue;
        v->key = false;
        if (!a->sustain[track]) mask |= release(a, i);
    }
    return mask;
}

uint8_t alloc_sustain(alloc_t *a, int track, bool down) {
    uint8_t mask = 0;
    a->sustain[track] = down;
    for (int i = 0; i < VOICES && !down; i++)
        if (a->v[i].track == track && a->v[i].held && !a->v[i].key) mask |= release(a, i);
    return mask;
}

uint8_t alloc_all_off(alloc_t *a, int track) {
    uint8_t mask = 0;
    for (int i = 0; i < VOICES; i++)
        if (a->v[i].held && (track < 0 || a->v[i].track == track)) mask |= release(a, i);
    return mask;
}

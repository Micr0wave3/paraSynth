/* Four tracks of up to 64 steps, with chance, repeats and recorded knob moves per step. */
#ifndef SEQ_H
#define SEQ_H
#include <stdbool.h>
#include <stdint.h>
#include "alloc.h"
#define STEPS 64
#define STEP_TICKS 24
#define STEP_LOCKS 4

typedef struct { uint8_t on, note, velocity, gate, chance, repeats, locks, lock_param[STEP_LOCKS]; uint16_t lock_value[STEP_LOCKS]; } step_t;
typedef struct { step_t step[STEPS]; uint8_t length; } seq_track_t;
enum { SEQ_ON, SEQ_OFF, SEQ_LOCK, SEQ_UNLOCK };
typedef struct { uint8_t kind, track, a; uint16_t b; } seq_event_t;             /* ON: note, velocity. LOCK: parameter, value */
#define SEQ_MAX_EVENTS (TRACKS * (2 + 2 * STEP_LOCKS))
typedef struct {
    seq_track_t track[TRACKS];
    bool playing;
    uint32_t tick, random;
    uint8_t skip[TRACKS];                /* step + 1 not to play the next time: it was just recorded slightly early */
    struct { bool sounding, chosen; uint8_t note, locks, lock_param[STEP_LOCKS]; uint32_t off; } now[TRACKS];
} seq_t;

void seq_init(seq_t *s);
void seq_start(seq_t *s);
int seq_stop(seq_t *s, seq_event_t *out);
int seq_tick(seq_t *s, seq_event_t *out);
int seq_position(const seq_t *s, int track);                                    /* step now playing */
bool seq_lock(step_t *st, int param, uint16_t value);                           /* false when the step's four places are taken */
#endif

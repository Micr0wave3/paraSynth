/* Sequencer time: 96 ticks per quarter note, from the internal tempo or from outside clock pulses. */
#ifndef TEMPO_H
#define TEMPO_H
#include <stdbool.h>
#include <stdint.h>
typedef struct { float us_per_tick, acc; uint32_t since, interval; int per_pulse, given, owed; bool external; } tempo_t;

void tempo_set(tempo_t *t, float bpm);
void tempo_pulse(tempo_t *t, int ticks);           /* outside clock: 4 ticks per MIDI clock, 24 per pulse at the clock socket */
int tempo_run(tempo_t *t, uint32_t us);            /* ticks due now */
void tempo_restart(tempo_t *t);
void tempo_wait(tempo_t *t);                       /* stand still until the first outside pulse */
float tempo_bpm(const tempo_t *t);
#endif

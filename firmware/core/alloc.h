/* Shares the four voices between the four tracks. */
#ifndef ALLOC_H
#define ALLOC_H
#include <stdbool.h>
#include <stdint.h>
#define VOICES 4
#define TRACKS 4

typedef struct { uint8_t note, track; bool held, key; uint32_t when; } alloc_voice_t;     /* held: key or pedal; key: the key itself */
typedef struct { alloc_voice_t v[VOICES]; bool sustain[TRACKS]; uint32_t now; } alloc_t;

int alloc_on(alloc_t *a, int track, int note);                       /* voice to start */
uint8_t alloc_off(alloc_t *a, int track, int note);                  /* bit mask of voices to release */
uint8_t alloc_sustain(alloc_t *a, int track, bool down);             /* the same */
uint8_t alloc_all_off(alloc_t *a, int track);                        /* the same; track -1 = all */
#endif

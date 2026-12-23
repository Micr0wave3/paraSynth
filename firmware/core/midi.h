/* MIDI byte stream to messages: handles running status, clock bytes in the middle of messages, and skips system exclusive. */
#ifndef MIDI_H
#define MIDI_H
#include <stdbool.h>
#include <stdint.h>

typedef struct { uint8_t status, d1, d2; } midi_msg_t;
typedef struct { uint8_t status, d1; bool have_d1; } midi_t;

bool midi_byte(midi_t *m, uint8_t b, midi_msg_t *out);
#endif

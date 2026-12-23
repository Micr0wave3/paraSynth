/* Turns raw panel readings into events: buttons (with contact bounce removed), encoders and knobs. */
#ifndef PANEL_H
#define PANEL_H
#include <stdbool.h>
#include <stdint.h>
#include "hw_map.h"

enum { EV_PRESS, EV_RELEASE, EV_TURN, EV_KNOB };
typedef struct { uint8_t kind, index; int32_t value; } panel_event_t;      /* EV_TURN: +-1; EV_KNOB: 0..65535 */
#define PANEL_MAX_EVENTS (BTN_COUNT + 6)

#define DEBOUNCE_SCANS 5
#define ENC_STEPS_PER_CLICK 2     /* EC11E15244B2: 15 pulses, 30 clicks. Confirm on the first panel */

typedef struct {
    uint8_t down[BTN_COUNT], change[BTN_COUNT];
    uint8_t enc[6];
    int8_t enc_sum[6];
    bool started;
    uint16_t zero[KNOB_BOARDS], full[KNOB_BOARDS];
    int32_t smooth[P_KNOBS], sent[P_KNOBS];
} panel_t;

void panel_init(panel_t *p);
int panel_chain(panel_t *p, const uint8_t chain[CHAIN_BYTES], panel_event_t *out);     /* call every millisecond; first bit in is bit 7 of byte 0 */
bool panel_knob(panel_t *p, int board, int channel, uint16_t raw12, panel_event_t *out);
#endif

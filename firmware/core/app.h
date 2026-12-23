/* What the instrument does with its controls. Knows nothing about pins, so all of it runs in the tests. */
#ifndef APP_H
#define APP_H
#include "link.h"
#include "midi.h"
#include "panel.h"
#include "params.h"
#include "seq.h"
#include "tempo.h"
#define TEXT_COLS 26
#define TEXT_LINES 4

typedef struct {
    link_t *link;
    seq_t seq;
    alloc_t alloc;
    tempo_t tempo;
    uint16_t patch[TRACKS][P_COUNT];
    int32_t knob_at[P_KNOBS];
    bool knob_live[P_KNOBS];
    bool knob_jump;                      /* option: knobs act at once instead of waiting to pass the stored value */
    uint8_t track, page;
    bool shift, record;
    uint16_t held, used;                 /* step buttons down, and those that did something other than switch a step */
    int shown;                           /* parameter on the screen, or -1 */
    float bpm, volume_db, pitch_cv;
    bool gate, clock_out;
    uint8_t cv_note, key_track[128];
    int resend;                          /* how far a full resend has got */
} app_t;

void app_init(app_t *a, link_t *link);
void app_panel(app_t *a, const panel_event_t *e);
void app_midi(app_t *a, midi_msg_t m);
void app_clock_in(app_t *a);
void app_sustain(app_t *a, bool down);
void app_run(app_t *a, uint32_t us);
void app_resend(app_t *a);               /* after the sound chip starts or restarts */
void app_lights(const app_t *a, uint8_t rgb[16][3]);        /* indexed by step button */
void app_text(const app_t *a, int line, char out[TEXT_COLS + 1]);
#endif

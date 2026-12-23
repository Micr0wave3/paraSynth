#include "seq.h"
#include "tempo.h"
#include "test.h"
static seq_t s; static seq_event_t ev[SEQ_MAX_EVENTS];
static struct { int tick, kind, track, a, b; } log_[4000]; static int n;
static void play(int ticks) { for (int t = 0; t < ticks; t++) { int at = (int)s.tick, k = seq_tick(&s, ev); CHECK(k <= SEQ_MAX_EVENTS); for (int i = 0; i < k && n < 4000; i++) { log_[n].tick = at; log_[n].kind = ev[i].kind; log_[n].track = ev[i].track; log_[n].a = ev[i].a; log_[n++].b = ev[i].b; } } }
static void fresh(void) { seq_init(&s); seq_start(&s); n = 0; }
static int count(int kind) { int c = 0; for (int i = 0; i < n; i++) c += log_[i].kind == kind; return c; }
#define IS(i, t, k, x) do { EQ(log_[i].tick, t); EQ(log_[i].kind, k); EQ(log_[i].a, x); } while (0)
int main(void) {
    fresh(); play(1000); EQ(n, 0);
    fresh(); EQ(s.track[0].length, 16); s.track[0].step[0].on = 1; s.track[0].step[0].note = 60; s.track[0].step[3].on = 1; s.track[0].step[3].note = 64; s.track[0].step[3].gate = 6; play(16 * 24 + 1);
    EQ(n, 5); IS(0, 0, SEQ_ON, 60); IS(1, 12, SEQ_OFF, 60); IS(2, 72, SEQ_ON, 64); IS(3, 78, SEQ_OFF, 64); IS(4, 384, SEQ_ON, 60);
    fresh(); s.track[1].length = 3; s.track[1].step[0].on = 1; s.track[0].step[0].on = 1; play(48 * 24); { int c = 0; for (int i = 0; i < n; i++) c += log_[i].kind == SEQ_ON && log_[i].track == 1; EQ(c, 16); }     /* tracks of different length */
    for (int r = 1; r <= 4; r++) { fresh(); step_t *st = &s.track[0].step[0]; st->on = 1; st->repeats = (uint8_t)r; st->gate = 24; play(24); EQ(count(SEQ_ON), r); play(24); EQ(count(SEQ_OFF), r); for (int i = 0, k = 0; i < n; i++) if (log_[i].kind == SEQ_ON) EQ(log_[i].tick, k++ * 24 / r); }
    fresh(); s.track[0].step[0].on = 1; s.track[0].step[0].gate = 60; s.track[0].step[1].on = 1; s.track[0].step[1].note = 62; play(48); EQ(log_[1].kind, SEQ_OFF); EQ(log_[1].tick, 24); EQ(log_[2].kind, SEQ_ON);    /* the old note ends before the new one starts */
    fresh(); s.track[0].length = 1; s.track[0].step[0].on = 1; s.track[0].step[0].chance = 0; play(2400); EQ(n, 0);
    fresh(); s.track[0].length = 1; s.track[0].step[0].on = 1; s.track[0].step[0].chance = 50; play(24000); CHECK(count(SEQ_ON) > 430 && count(SEQ_ON) < 570); EQ(count(SEQ_ON) - count(SEQ_OFF) <= 1, 1);
    fresh(); { step_t *st = &s.track[2].step[1]; CHECK(seq_lock(st, 5, 111)); CHECK(seq_lock(st, 5, 222)); EQ(st->locks, 1); for (int i = 6; i < 9; i++) CHECK(seq_lock(st, i, 0)); CHECK(!seq_lock(st, 20, 0));
      st->locks = 1; play(72); EQ(n, 2); IS(0, 24, SEQ_LOCK, 5); EQ(log_[0].b, 222); IS(1, 48, SEQ_UNLOCK, 5); }                                  /* a knob move works on a step without a note */
    fresh(); s.track[0].step[0].on = 1; seq_lock(&s.track[0].step[0], 9, 1); play(5); { int k = seq_stop(&s, ev); EQ(k, 2); int seen = 0; for (int i = 0; i < k; i++) seen |= 1 << ev[i].kind; EQ(seen, 1 << SEQ_OFF | 1 << SEQ_UNLOCK); EQ(seq_tick(&s, ev), 0); }
    fresh(); play(24 * 17 + 3); EQ(seq_position(&s, 0), 1);
    /* time */
    tempo_t t = {0}; tempo_set(&t, 120); { int c = 0; for (int i = 0; i < 10000; i++) c += tempo_run(&t, 1000); NEAR(c, 1920, 1); }
    { tempo_t x = {0}; tempo_set(&x, 120); int c = 0, most = 0; for (int ms = 0; ms < 10000; ms++) { if (ms % 25 == 0) tempo_pulse(&x, 4); int k = tempo_run(&x, 1000); c += k; if (ms > 60 && k > most) most = k; } NEAR(c, 1600, 4); EQ(most, 1); NEAR(tempo_bpm(&x), 100, 0.5); }      /* follows an outside clock, evenly */
    { tempo_t x = {0}; tempo_set(&x, 120); int c = 0; for (int i = 0; i < 100; i++) { tempo_pulse(&x, 24); c += tempo_run(&x, i & 1 ? 90000 : 160000); } NEAR(c, 2400, 24); }                                                                    /* uneven pulses lose nothing */
    { tempo_t x = {0}; tempo_set(&x, 120); tempo_pulse(&x, 4); int c = 0; for (int i = 0; i < 1500; i++) c += tempo_run(&x, 1000); CHECK(c <= 4); for (int i = 0; i < 3000; i++) c += tempo_run(&x, 1000); CHECK(c > 100); }           /* clock pulled out: waits, then carries on alone */
    return DONE();
}

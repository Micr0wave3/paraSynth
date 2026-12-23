#include "env.h"
#include "params.h"
#include "test.h"
#define DT (1 / 3000.f)
static float run(env_t *e, const env_set_t *s, float seconds) { float y = e->level; for (int i = 0; i < seconds / DT; i++) y = env_run(e, s, DT); return y; }
int main(void) {
    env_set_t s = {0.1f, 0.2f, 0.5f, 0.3f}; env_t e = {0};
    EQ(e.stage, ENV_IDLE); NEAR(run(&e, &s, 1), 0, 0);
    env_gate(&e, true); NEAR(run(&e, &s, 0.05f), 0.5, 0.02); NEAR(run(&e, &s, 0.05f), 1, 0.03); NEAR(run(&e, &s, 0.2f), 0.5, 0.02); NEAR(run(&e, &s, 5), 0.5, 0.001);
    env_gate(&e, false); NEAR(run(&e, &s, 0.3f), 0, 0.01); run(&e, &s, 1); EQ(e.stage, ENV_IDLE); NEAR(e.level, 0, 0);
    env_gate(&e, true); run(&e, &s, 0.05f); { float l = e.level; env_gate(&e, true); NEAR(env_run(&e, &s, DT), l, 0.01); }      /* starting again does not drop to zero */
    { env_t f = {0}; env_set_t q = {0.0001f, 0.0001f, 0, 0.0001f}; env_gate(&f, true); for (int i = 0; i < 100; i++) { float y = env_run(&f, &q, DT); CHECK(y >= 0 && y <= 1); } }
    { lfo_t l = {0}; int up = 0; float last = 0; for (int i = 0; i < 30000; i++) { float y = lfo_run(&l, 5, DT); CHECK(fabsf(y) <= 1.001f); up += last < 0 && y >= 0; last = y; } CHECK(up >= 49 && up <= 51); }
    NEAR(param_time(0), 0.001, 1e-6); NEAR(param_time(1), 10, 0.01); NEAR(1000 * pow(2, param_cutoff(0)), 20, 0.1); NEAR(1000 * pow(2, param_cutoff(1)), 20000, 50);
    NEAR(param_centre(0.5f), 0, 0); NEAR(param_centre(0.515f), 0, 0); NEAR(param_centre(0), -1, 1e-6); NEAR(param_centre(1), 1, 1e-6);
    return DONE();
}

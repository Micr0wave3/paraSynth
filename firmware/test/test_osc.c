#include "osc.h"
#include "test.h"
#define N 4800
#define PI2 6.283185307179586
static double power(const float *x, int bin) { double c = 0, s = 0; for (int i = 0; i < N; i++) { double w = PI2 * ((long long)i * bin % N) / N; c += x[i] * cos(w); s += x[i] * sin(w); } return (c * c + s * s) / ((double)N * N / 2); }
static float x[N], naive[N];
/* share of the sound below 15 kHz that is not a harmonic of bin k, in dB */
static double dirt(const float *y, int k) { double h = 0, r = 0; for (int b = 1; b < 1500; b++) { double p = power(y, b); if (b % k == 0) h += p; else r += p; } return 10 * log10(r / h + 1e-15); }
static void render(float step, float wave, float mid) { osc_t o = {0}; for (int i = 0; i < N + 100; i++) { float w, y = osc_run(&o, step, wave, mid, 0, -1, &w); if (i >= 100) x[i - 100] = y; } }
int main(void) {
    for (int i = 0; i <= 1000; i++) NEAR(sine1(i / 1000.f), sin(PI2 * i / 1000), 3e-4);
    float step = 201.f / N;                                                  /* 2010 Hz at 48 kHz */
    render(step, 0, 0.5f); CHECK(dirt(x, 201) < -60); NEAR(power(x, 201), 0.5, 0.01);
    for (int i = 0; i < N; i++) { double p = fmod(i * 201.0 / N, 1); naive[i] = (float)(2 * p - 1); }
    render(step, 2, 0.5f); CHECK(dirt(x, 201) < dirt(naive, 201) - 15); NEAR(power(x, 201) / (2 / 9.8696), 1, 0.08);
    for (int i = 0; i < N; i++) naive[i] = fmod(i * 201.0 / N, 1) < 0.3 ? 1 : -1;
    render(step, 3, 0.3f); CHECK(dirt(x, 201) < dirt(naive, 201) - 15);
    { double dc = 0; for (int i = 0; i < N; i++) dc += x[i]; NEAR(dc / N, -0.4, 0.01); }                       /* pulse width is right */
    for (float w = 0; w <= 3; w += 0.25f) for (float m = 0.05f; m < 0.96f; m += 0.15f) { render(0.3f, w, m); for (int i = 0; i < N; i++) CHECK(fabsf(x[i]) < 1.6f); }
    /* sync: a slave at 2.6 times the master's pitch repeats at the master's pitch, and its hard edges are softened too */
    { osc_t m = {0}, s = {0}; float ms, ss; double pm = 0;
      for (int i = 0; i < N + 100; i++) { osc_run(&m, step, 2, 0.5f, 0, -1, &ms); float y = osc_run(&s, step * 2.6f, 2, 0.5f, 0, ms, &ss); if (i >= 100) x[i - 100] = y; }
      for (int i = 0; i < N; i++) { double p = pm; naive[i] = (float)(2 * fmod(p * 2.6, 1) - 1); pm = fmod(pm + 201.0 / N, 1); }
      CHECK(dirt(x, 201) < dirt(naive, 201) - 12); }
    /* FM: deep modulation stays finite and in range */
    { osc_t m = {0}, c = {0}; float w; for (int i = 0; i < 48000; i++) { float y = osc_run(&m, 0.031f, 0, 0.5f, 0, -1, &w); y = osc_run(&c, 0.01f, 2, 0.5f, 4 * y, -1, &w); CHECK(fabsf(y) < 3); } }
    return DONE();
}

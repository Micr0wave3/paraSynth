/* One oscillator with low aliasing: every jump in the wave is rounded over two samples (polyBLEP), including jumps made by sync and FM. */
#ifndef OSC_H
#define OSC_H
typedef struct { float phase, pm, held; } osc_t;

/* wave: 0 sine, 1 triangle, 2 saw, 3 pulse, blending in between. mid: 0.05..0.95, where the half-way point of the cycle falls
   (pulse width for the pulse, a bent phase for the others). pm: phase shift in cycles.
   sync: how long ago, in samples, the master restarted this one (0..1), or negative for no restart.
   *wrapped tells the same about this oscillator, for use as a master. Output is one sample late. */
float osc_run(osc_t *o, float step, float wave, float mid, float pm, float sync, float *wrapped);
float sine1(float cycles);              /* cycles in 0..1 */
#endif

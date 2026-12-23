#ifndef ENV_H
#define ENV_H
#include <stdbool.h>
enum { ENV_IDLE, ENV_ATTACK, ENV_DECAY, ENV_RELEASE };
typedef struct { float level; int stage; } env_t;
typedef struct { float attack, decay, sustain, release; } env_set_t;             /* seconds, sustain 0..1 */

void env_gate(env_t *e, bool on);
float env_run(env_t *e, const env_set_t *s, float dt);
typedef struct { float phase; } lfo_t;
float lfo_run(lfo_t *l, float hz, float dt);                                     /* -1..1 */
#endif
